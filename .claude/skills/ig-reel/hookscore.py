#!/usr/bin/env python3
"""
hookscore.py - note la première phrase d'un reel sur les cinq choses que les
accroches fortes ont en commun, et classe tes accroches entre elles.

Ce que c'est : cinq contrôles faits sur ta machine, à partir du texte seul. Ils
mesurent une longueur qui se dit en moins de trois secondes, un repère concret,
un enjeu, le mot fort au début plutôt qu'à la fin, et quelqu'un à qui ça parle.

Ce que ce n'est PAS : une prédiction de vues. L'auteur d'origine l'a essayé sur
74 vraies accroches : l'outil sépare bien une vraie accroche d'une mauvaise, et
presque pas une bonne d'une très bonne. Sers-t'en pour attraper les bonjours,
les introductions et les phrases où rien n'est concret. Le reste dépend de ton
visage, de ton montage et de ton son : ta courbe de rétention passe avant.

Chaque contrôle donne une note de 0 à 100. Plus haut = mieux.

Usage
  python3 hookscore.py accroches.txt          # une accroche par ligne, classées
  python3 hookscore.py --hook "18 000 euros, c'est ce qu'une clause m'a coûté."
  python3 hookscore.py accroches.txt --json
"""

import argparse
import json
import os
import re
import statistics
import sys

WORD_RE = re.compile(r"[A-Za-z0-9$%'’-]+")
NUMBER_RE = re.compile(
    r"\$\s?\d[\d,]*(?:\.\d+)?"                       # money, whole
    r"|\b\d[\d,]*(?:\.\d+)?\s?"                      # a figure, with or
    r"(?:%|k\b|x\b|hrs?\b|hours?\b|mins?\b|minutes?\b"  # without a unit
    r"|days?\b|weeks?\b|months?\b|years?\b)?",
    re.IGNORECASE)
PROPER_RE = re.compile(r"(?<!^)\b[A-Z][a-z]{2,}\b")
HASHTAG_RE = re.compile(r"(?:^|\s)#\w+")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")

# Spoken hooks say their numbers out loud. "Zero dollars" and "twenty grand"
# are as concrete as "$0" and "$20,000", and counting only digits missed them.
# "one" and "first" are deliberately absent: they are filler far more often
# than they are a quantity.
SPOKEN_NUMBERS = {
    "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "fifteen", "twenty", "thirty", "forty", "fifty",
    "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million",
    "billion", "dozen", "half", "twice", "triple",
}
MONEY_WORDS = {
    "dollars", "dollar", "bucks", "grand", "percent", "cents",
    "millionaire", "billionaire", "revenue", "profit", "salary", "rent",
}

# Words that put something on the line. A hook with none of these is a
# statement; a hook with one is a reason to keep watching.
STAKES = {
    "stop", "never", "wrong", "mistake", "mistakes", "lost", "lose", "losing",
    "cost", "costs", "broke", "broken", "failed", "failure", "fail", "nobody",
    "no", "not", "don't", "dont", "doesn't", "didn't", "can't", "won't",
    "quit", "quitting", "fired", "deleted", "delete", "killed", "kills", "kill",
    "replaced", "replaces", "cut", "beat", "free", "paid", "charged", "hired",
    "saved", "first",
    "banned", "illegal", "worst", "hate", "hated", "wasted", "waste", "scam",
    "lie", "lied", "lying", "truth", "secret", "hidden", "stole", "stolen",
    "before", "until", "instead", "but", "except", "unless", "problem",
    "risk", "danger", "warning", "regret", "wish", "should", "shouldn't",
    "still", "already", "only", "without", "versus", "vs", "actually",
}

# Openers that spend the first second saying nothing.
WEAK_OPENERS = [
    "so", "ok", "okay", "hey", "hi", "hello", "guys", "yo", "alright",
    "welcome", "today", "basically", "honestly", "look", "listen", "um",
    "just", "let", "lets", "let's", "i wanted", "i want", "one of",
    "have you", "did you", "do you", "are you", "in this", "in today",
    "the thing", "a lot", "there is", "there are", "this is", "it is",
    "as a", "when it", "if you've", "you know",
]

# Imperatives that earn the front position.
IMPERATIVES = {
    "stop", "steal", "copy", "delete", "try", "watch", "read", "save",
    "use", "build", "make", "write", "send", "take", "start", "quit",
    "never", "always", "don't", "dont", "do", "put", "run", "check",
}

DEALBREAKERS = [
    (re.compile(r"(?i)^\s*(?:stop scrolling|don'?t scroll)"),
     "Opens with \"stop scrolling\". Asking for attention proves you have not earned it."),
    (re.compile(r"(?i)\b(?:in (?:this|today'?s) (?:video|reel)|i'?m going to show you|i'?ll show you how)\b"),
     "Video preamble. Delete it and open on the payoff."),
    (re.compile(r"(?i)^\s*(?:hey |hi |what'?s up |welcome )"),
     "Greeting. Nobody came to the feed to be greeted."),
    (HASHTAG_RE,
     "Hashtag in the hook. Hashtags belong at the bottom of the caption, if anywhere."),
    (EMOJI_RE,
     "Emoji in the hook. On-screen text at hook size has room for words or for an emoji, not both."),
]


# ---------------------------------------------------------------------------
# Language profiles. `en` is the original. `fr` is the French profile added in
# this adaptation: same five checks, French vocabulary and French speech rate.
# Choose with --lang or the IG_LANG environment variable (default: fr).
# These are still heuristics. They catch greetings, preambles, hooks with
# nothing concrete in them and hooks that take too long to say. They do not
# predict views.
# ---------------------------------------------------------------------------
_EN = dict(
    WORD_RE=WORD_RE, NUMBER_RE=NUMBER_RE, PROPER_RE=PROPER_RE,
    NUMSEP_RE=re.compile(r"(?<=\d),(?=\d)"),
    SPOKEN_NUMBERS=SPOKEN_NUMBERS, MONEY_WORDS=MONEY_WORDS, STAKES=STAKES,
    WEAK_OPENERS=WEAK_OPENERS, IMPERATIVES=IMPERATIVES, DEALBREAKERS=DEALBREAKERS,
    VIEWER_RE=re.compile(r"\b(you|your|you're|youre|yourself)\b"),
    SELF_RE=re.compile(r"\b(i|my|me|we|our)\b"),
    LMIN=5, LMAX=12, WPS=2.75, CHARMAX=60,
)

_FR_LETTERS = "A-Za-zÀ-ÖØ-öø-ÿ"
_FR_UP = "A-ZÀ-ÖØ-Þ"
_FR_LOW = "a-zà-öø-ÿ"
_FR = dict(
    # The apostrophe splits words (l'IA = l + IA), like the way it is read aloud.
    WORD_RE=re.compile(r"[" + _FR_LETTERS + r"0-9€$%-]+"),
    NUMBER_RE=re.compile(
        r"\$\s?\d[\d,]*(?:\.\d+)?"
        r"|\d+(?:[\s\u202f.,]\d{3})*(?:[.,]\d+)?\s?"
        r"(?:€|k€|%|k\b|x\b|euros?|dollars?|h\b|heures?|min\b|minutes?|jours?|"
        r"semaines?|mois|ans?|ann[ée]es?|secondes?)?",
        re.IGNORECASE),
    # Capitalised name, brand with an inner capital (ChatGPT), or acronym (IA, GPT-5).
    PROPER_RE=re.compile(
        r"(?<!^)\b[" + _FR_UP + r"][" + _FR_LOW + r"]{2,}\b"
        r"|\b[A-Z][a-z]+[A-Z]\w*\b|\b[A-Z]{2,}[A-Za-z0-9-]*\b"),
    NUMSEP_RE=re.compile(r"(?<=\d)[\s\u202f\u00a0.,](?=\d{3}\b)"),
    SPOKEN_NUMBERS={
        "zéro", "zero", "deux", "trois", "quatre", "cinq", "six", "sept", "huit",
        "neuf", "dix", "onze", "douze", "quinze", "vingt", "trente", "quarante",
        "cinquante", "soixante", "cent", "cents", "mille", "million", "millions",
        "milliard", "milliards", "douzaine", "moitié", "double", "triple",
    },
    MONEY_WORDS={
        "euro", "euros", "balles", "dollar", "dollars", "pourcent", "centimes",
        "millionnaire", "milliardaire", "salaire", "loyer", "abonnement", "facture",
        "prix", "gratuit", "gratuite", "gratuits", "gratuites", "gratuitement",
    },
    STAKES={
        "stop", "arrête", "arrêtez", "jamais", "faux", "fausse", "erreur", "erreurs",
        "perdu", "perdre", "perds", "perdez", "coûté", "coûte", "coûter", "couté",
        "cassé", "échoué", "échec", "personne", "aucun", "aucune", "rien", "pas",
        "ne", "n", "non", "interdit", "interdite", "supprimé", "supprimer", "tué",
        "remplacé", "remplace", "payé", "payer", "paies", "paie", "payes", "facturé", "viré", "sauvé", "banni",
        "illégal", "pire", "gaspillé", "arnaque", "mensonge", "menti", "vérité",
        "secret", "caché", "cachée", "cachés", "volé", "avant", "jusqu", "sinon",
        "mais", "sauf", "problème", "risque", "danger", "dangereux", "attention",
        "regret", "devrais", "encore", "déjà", "seulement", "sans", "contre", "vs",
        "vraiment", "piège", "fuite", "bridé", "bridée", "alerte", "attends",
        "plutôt", "enfin", "finalement", "trop", "tort",
    },
    WEAK_OPENERS=[
        "alors", "ok", "okay", "salut", "bonjour", "coucou", "hello", "hey", "les amis",
        "tout le monde", "bienvenue", "aujourd", "dans cette", "dans cet", "dans ce",
        "en fait", "franchement", "écoute", "écoutez", "bon", "euh", "hum", "juste",
        "je voulais", "je veux", "est ce que", "est-ce que", "as tu", "avez vous",
        "tu savais", "vous savez", "tu sais", "c est", "il y a", "en tant que",
    ],
    IMPERATIVES={
        "arrête", "arrêtez", "vole", "copie", "supprime", "essaie", "essaye", "regarde",
        "regardez", "lis", "enregistre", "utilise", "construis", "fais", "écris",
        "envoie", "prends", "commence", "quitte", "jamais", "toujours", "mets", "lance",
        "vérifie", "écoute", "stop",
    },
    DEALBREAKERS=[
        (re.compile(r"(?i)^\s*(?:arr[êe]te(?:z)? (?:de )?scroll|ne scroll\w* pas|stop scroll)"),
         "Commence par « arrête de scroller ». Demander l'attention prouve qu'on ne l'a pas méritée."),
        (re.compile(r"(?i)\b(?:dans (?:cette|cet|la) (?:vidéo|reel)|aujourd['’]hui,? (?:je|on|nous|tu)\b|je vais (?:te|vous) (?:montrer|expliquer))"),
         "Préambule vidéo. Supprime-le et commence par ce qui est promis."),
        (re.compile(r"(?i)^\s*(?:salut|bonjour|coucou|hello|hey|bienvenue|les amis|tout le monde)\b"),
         "Salutation. Personne n'est venu dans le fil pour être salué."),
        (HASHTAG_RE,
         "Mot-dièse dans l'accroche. Les mots-dièse vont en bas de la description."),
        (EMOJI_RE,
         "Emoji dans l'accroche. À cette taille, le texte à l'écran a la place pour des mots ou un emoji, pas les deux."),
    ],
    VIEWER_RE=re.compile(r"\b(tu|toi|ton|ta|tes|te|t|vous|votre|vos)\b"),
    SELF_RE=re.compile(r"\b(je|j|moi|mon|ma|mes|me|m|nous|notre|nos|on)\b"),
    # French is wordier and spoken faster (about 3.7 words/s).
    LMIN=6, LMAX=14, WPS=3.7, CHARMAX=75,
)
PROFILES = {"en": _EN, "fr": _FR}
LANG = "en"


def use_lang(lang):
    """Switch the module to a language profile (rebinds the constants)."""
    global LANG
    prof = PROFILES[lang]
    globals().update(prof)
    LANG = lang


def clamp(n):
    return max(0.0, min(100.0, n))


def words(text):
    # "$18,000" / "18 000 €" is one word when it is spoken, so it is one word here too.
    return WORD_RE.findall(NUMSEP_RE.sub("", text))


def check_length(text):
    """A hook has to land before the thumb moves. Roughly two seconds."""
    w = words(text)
    n = len(w)
    secs = n / WPS                       # spoken rate of the active profile
    chars = len(text.strip())
    if LMIN <= n <= LMAX:
        score = 100.0
    elif n < LMIN:
        score = clamp(100 - (LMIN - n) * 20)
    else:
        score = clamp(100 - (n - LMAX) * 11)
    if chars > CHARMAX:                       # two lines of big on-screen text
        score -= 12
    return clamp(score), f"{n} mots, {chars} caractères, environ {secs:.1f} s à dire (vise {LMIN} à {LMAX} mots)"


def check_specificity(text):
    """One concrete thing beats three abstract ones."""
    nums = [n.strip() for n in NUMBER_RE.findall(text) if n.strip()]
    propers = set(PROPER_RE.findall(text))
    low = [w.lower().strip("'’") for w in words(text)]
    spoken = [w for w in low if w in SPOKEN_NUMBERS or w in MONEY_WORDS]
    hits = len(nums) + len(propers) + len(spoken)
    score = 15.0 if hits == 0 else clamp(45 + hits * 30)
    found = ", ".join(nums[:2] + sorted(propers)[:2] + spoken[:2])
    return score, (f"{hits} repère(s) concret(s)" + (f" : {found}" if found else
                   " - ni chiffre, ni nom, rien de vérifiable"))


def check_stakes(text):
    """Tension, cost, negation. Something the viewer might lose."""
    w = [x.lower().strip("'’") for x in words(text)]
    hits = [x for x in w if x in STAKES]
    markers = sorted(set(hits))
    if re.search(r"\$\s?\d", text):
        markers.append("un prix")
    n = len(markers)
    score = {0: 20.0, 1: 70.0}.get(n, 100.0)
    detail = f"{n} mot(s) de tension" + (f": {', '.join(markers[:4])}" if markers else
                                         " - rien n'est en jeu dans cette phrase")
    return clamp(score), detail


def check_frontload(text):
    """The interesting word cannot be in position nine."""
    w = words(text)
    if not w:
        return 0.0, "vide"
    low = [x.lower().strip("'’") for x in w]
    opener = " ".join(low[:2])
    penalty = 0
    hit_opener = None
    for weak in WEAK_OPENERS:
        if opener.startswith(weak) or low[0] == weak:
            penalty, hit_opener = 30, weak
            break
    payload = None
    for i, token in enumerate(low):
        if (token in STAKES or token in SPOKEN_NUMBERS or token in MONEY_WORDS
                or NUMBER_RE.match(w[i]) or (i and PROPER_RE.match(w[i]))):
            payload = i
            break
    if payload is None:
        base = 30.0
        where = "aucun mot fort dans la phrase"
    elif payload <= 3:
        base = 100.0
        where = f"mot fort en position {payload + 1}"
    elif payload <= 6:
        base = 70.0
        where = f"mot fort en position {payload + 1}, à avancer"
    else:
        base = 40.0
        where = f"mot fort en position {payload + 1}, trop tard"
    detail = where + (f" ; début mou « {hit_opener} »" if hit_opener else "")
    return clamp(base - penalty), detail


def check_address(text):
    """Aimed at one viewer, or floating in the air."""
    low = text.lower()
    w = [x.lower().strip("'’") for x in words(text)]
    if VIEWER_RE.search(low):
        return 100.0, "parle au spectateur"
    if w and w[0] in IMPERATIVES:
        return 90.0, f"commence par un ordre (« {w[0]} »)"
    if SELF_RE.search(low):
        return 70.0, "à la première personne, sans s'adresser à quelqu'un"
    return 35.0, "à la troisième personne, ça ne parle à personne"


CHECKS = ["LONGUEUR", "CONCRET", "ENJEU", "DÉBUT", "ADRESSE"]


def run(text):
    results = {
        "LONGUEUR": check_length(text),
        "CONCRET": check_specificity(text),
        "ENJEU": check_stakes(text),
        "DÉBUT": check_frontload(text),
        "ADRESSE": check_address(text),
    }
    flags = [msg for pattern, msg in DEALBREAKERS if pattern.search(text)]
    scores = [results[c][0] for c in CHECKS]
    # The weakest property caps the hook, same logic as detect.py: one bad
    # property is enough for the thumb to keep moving.
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4 - len(flags) * 15
    overall = clamp(overall)
    verdict = "FORTE" if overall >= 70 and min(scores) >= 55 and not flags else (
        "CORRECTE" if overall >= 50 else "FAIBLE")
    return results, overall, verdict, flags


def bar(score, width=24):
    filled = round(score / 100 * width)
    return "#" * filled + "." * (width - filled)


def render_one(text, results, overall, verdict, flags, out=sys.stdout):
    print("\nNOTE DE L'ACCROCHE", file=out)
    print("=" * 62, file=out)
    print(f"  \"{text.strip()}\"\n", file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {name:<13} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<13} {detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'NOTE':<13} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    for f in flags:
        print(f"\n  ÉLIMINATOIRE  {f}", file=out)
    if verdict != "FORTE":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        print(f"\n  Point le plus faible : {weakest}. Corrige-le et relance.", file=out)
    print("", file=out)


def render_table(rows, out=sys.stdout):
    print("\nCLASSEMENT DES ACCROCHES\n" + "=" * 78, file=out)
    for i, r in enumerate(rows, 1):
        mark = "->" if i == 1 else "  "
        hook = r["hook"] if len(r["hook"]) <= 62 else r["hook"][:59] + "..."
        print(f"{mark} {r['score']:5.1f} {r['verdict']:<8} {hook}", file=out)
        print(f"        point faible : {r['weakest']} ({r['checks'][r['weakest']]['score']:.0f})", file=out)
        for f in r["flags"]:
            print(f"        éliminatoire : {f}", file=out)
    print("\nFilme la première. Si elle est sous 50, aucune de celles-là n'est ton accroche.\n",
          file=out)


def main():
    for flux in (sys.stdout, sys.stderr, sys.stdin):   # accents sous Windows
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Note une accroche de reel sur cinq points.")
    ap.add_argument("input", nargs="?", default="-", help="fichier, une accroche par ligne, ou -")
    ap.add_argument("--hook", help="note une seule accroche")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lang", choices=sorted(PROFILES), default=None,
                    help="langue : fr (par défaut) ou en")
    args = ap.parse_args()
    if args.lang:
        use_lang(args.lang)

    if args.hook:
        lines = [args.hook]
    else:
        raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        print("rien à noter", file=sys.stderr)
        sys.exit(2)

    payload = []
    for line in lines:
        results, overall, verdict, flags = run(line)
        payload.append({
            "hook": line,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "weakest": min(CHECKS, key=lambda c: results[c][0]),
            "flags": flags,
            "score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if len(payload) > 1 else payload[0], indent=2, ensure_ascii=False))
        return

    if len(payload) == 1:
        results, overall, verdict, flags = run(lines[0])
        render_one(lines[0], results, overall, verdict, flags)
    else:
        render_table(sorted(payload, key=lambda r: -r["score"]))

    sys.exit(0 if max(p["score"] for p in payload) >= 70 else 1)


use_lang(os.environ.get("IG_LANG", "fr"))


if __name__ == "__main__":
    main()
