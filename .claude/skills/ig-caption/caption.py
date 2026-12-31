#!/usr/bin/env python3
"""
caption.py - contrôle une légende Instagram et montre ce que le fil affiche
avant le « ... plus ».

Instagram montre environ 125 caractères de la légende dans le fil et cache le
reste. Une légende ratée l'est presque toujours là : l'accroche est à la
troisième phrase, ou la première ligne dit bonjour. Le script encadre la partie
visible, puis vérifie huit points.

125 est une approximation : la vraie coupe change avec le téléphone, la taille
du texte et les retours à la ligne. Garde de la marge, ou teste plus court avec
--truncate.

Usage
  python3 caption.py legende.txt
  python3 caption.py legende.txt --keywords "devis client,tarif agence"
  python3 caption.py legende.txt --json
"""

import argparse
import json
import re
import sys
import textwrap

LIMIT = 2200             # Instagram's hard caption limit.
TRUNCATE = 125           # Roughly where the feed cuts to "... more".
HASHTAG_LIMIT = 5        # Instagram's cap per post or reel since 18 Dec 2025,
                         # down from 30. Announced by the @Creators account:
                         # "using fewer (up to 5) more targeted hashtags,
                         # rather than many generic ones, can improve both your
                         # content's performance and people's experience".

HASHTAG_RE = re.compile(r"(?:^|\s)(#\w+)")          # \w: accented tags like #vieprivée stay whole
MENTION_RE = re.compile(r"(?:^|\s)(@[A-Za-z0-9_.]+)")
LINK_RE = re.compile(r"https?://\S+|\bwww\.\S+|\b[a-z0-9-]+\.(?:com|co|io|net|org|ai|app)/\S*",
                     re.IGNORECASE)
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿←-⇿️]")
CONCRETE_RE = re.compile(r"[$€]\s?\d|\b\d[\d,.\s]*\b|(?<!^)\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}\b|\b[A-Z][a-z]+[A-Z]\w*\b|\b[A-Z]{2,}[A-Za-z0-9-]*\b", re.MULTILINE)

ASKS = [
    (re.compile(r"(?i)\bcomment (?:the word |\")?[A-Z0-9]{2,}\b"), "commenter un mot-clé"),
    (re.compile(r"(?i)\b(?:dm|message) me\b"), "m'écrire en privé"),
    (re.compile(r"(?i)\bsave (?:this|it)\b"), "enregistrer"),
    (re.compile(r"(?i)\bshare (?:this|it)\b"), "partager"),
    (re.compile(r"(?i)\bfollow (?:me|for)\b"), "s'abonner"),
    (re.compile(r"(?i)\blink in (?:my )?bio\b"), "lien en bio"),
    (re.compile(r"(?i)\b(?:swipe|tap) (?:through|left|right|for|to)\b"), "glisser ou toucher"),
    (re.compile(r"(?i)\btell me\b|\bwhat would you\b|\bwhich one\b"), "répondre à une question"),
    # French
    (re.compile(r"\b[ÉéEe]cris (?:le mot )?[A-ZÉ0-9]{2,}\b|\b[Cc]ommente(?:z)? (?:le mot )?[A-ZÉ0-9]{2,}\b"), "commenter un mot-clé"),
    (re.compile(r"(?i)\b(?:envoie|écris)[- ]moi (?:un )?(?:message|dm|mp)\b"), "m'écrire en privé"),
    (re.compile(r"(?i)\b(?:enregistre|sauvegarde) (?:ce|cette|ça|ce reel|cette vidéo)\b"), "enregistrer"),
    (re.compile(r"(?i)\bpartage (?:ce|cette|ça|le|la)\b"), "partager"),
    (re.compile(r"(?i)\babonne[- ]toi\b|\bsuis[- ]moi\b"), "s'abonner"),
    (re.compile(r"(?i)\blien en bio\b|\blien dans (?:ma )?bio\b"), "lien en bio"),
    (re.compile(r"(?i)\bdis[- ]moi\b|\br[ée]ponds\b|\bqu['’]en penses-tu\b|\btu en penses quoi\b"), "répondre à une question"),
]

FILLER_TAGS = {"#viral", "#fyp", "#explore", "#explorepage", "#foryou", "#foryoupage",
               "#trending", "#instagood", "#love", "#follow", "#like4like", "#reels",
               "#reelsinstagram", "#viralreels", "#instadaily", "#pourtoi", "#abonnetoi",
               "#viralvideo", "#followme"}


def visible_window(text, cut):
    """What the feed shows. Instagram cuts mid-word, so this does too."""
    flat = text.strip()
    return flat if len(flat) <= cut else flat[:cut]


def render_box(window, truncated, out=sys.stdout, width=52):
    print("\n  CE QUE LE FIL AFFICHE", file=out)
    print("  +" + "-" * (width + 2) + "+", file=out)
    lines = []
    for raw in window.split("\n"):
        lines.extend(textwrap.wrap(raw, width) or [""])
    for line in lines[:8]:
        print(f"  | {line:<{width}} |", file=out)
    tail = "... plus" if truncated else "(la légende tient en entier)"
    print("  +" + "-" * (width + 2 - len(tail) - 2) + f" {tail} " + "+", file=out)


def analyse(text, cut=TRUNCATE, keywords=None):
    text = text.rstrip()
    stripped = text.strip()
    chars = len(stripped)
    lines = [l for l in stripped.split("\n")]
    first_line = lines[0].strip() if lines else ""
    tags = HASHTAG_RE.findall(stripped)
    mentions = MENTION_RE.findall(stripped)
    links = LINK_RE.findall(stripped)
    emoji = EMOJI_RE.findall(stripped)
    window = visible_window(stripped, cut)
    truncated = chars > cut
    asks = [name for pattern, name in ASKS if pattern.search(stripped)]
    filler = [t for t in tags if t.lower() in FILLER_TAGS]
    keywords = [k.strip() for k in (keywords or []) if k.strip()]

    checks = []

    def add(name, status, detail):
        checks.append({"check": name, "status": status, "detail": detail})

    add("LONGUEUR", "RATÉ" if chars > LIMIT else "BON",
        f"{chars} / {LIMIT} caractères" + (f", {chars - LIMIT} de trop"
                                           if chars > LIMIT else ""))

    if not first_line:
        add("PREMIÈRE LIGNE", "RATÉ", "la légende commence par une ligne vide")
    elif first_line.startswith("#") or first_line.startswith("@"):
        add("PREMIÈRE LIGNE", "RATÉ",
            "commence par un mot-dièse ou une mention, à la seule place qui mérite une phrase")
    elif len(first_line) > cut:
        add("PREMIÈRE LIGNE", "À VOIR",
            f"{len(first_line)} caractères : coupée à {cut}, au milieu de l'idée. "
            "Très bien si la coupe crée du suspense, raté sinon")
    else:
        add("PREMIÈRE LIGNE", "BON", f"{len(first_line)} caractères, visible en entier")

    add("ACCROCHE CONCRÈTE", "BON" if CONCRETE_RE.search(window) else "À VOIR",
        f"{len(CONCRETE_RE.findall(window))} chiffre(s) ou nom(s) dans la partie visible"
        + ("" if CONCRETE_RE.search(window) else " - rien de vérifiable avant le « plus »"))

    if len(tags) > HASHTAG_LIMIT:
        add("MOTS-DIÈSE", "RATÉ", f"{len(tags)} mots-dièse, au-dessus de la limite d'Instagram ({HASHTAG_LIMIT}). "
                                "Un pavé de mots-dièse fait vieux compte")
    elif len(tags) == HASHTAG_LIMIT and filler:
        add("MOTS-DIÈSE", "À VOIR", f"{len(tags)} mots-dièse, à la limite, dont "
                                f"{len(filler)} passe-partout. Garde les cinq pour ton sujet")
    elif filler:
        add("MOTS-DIÈSE", "À VOIR", f"{len(tags)} mots-dièse, dont {len(filler)} passe-partout "
                                f"({', '.join(filler[:3])}). Ils ne décrivent rien")
    else:
        add("MOTS-DIÈSE", "BON", f"{len(tags)} mot(s)-dièse" + (f" : {' '.join(tags)}" if tags else ""))

    if not tags:
        add("PLACE DES #", "BON", "aucun mot-dièse à placer")
    elif any(re.search(r"(?:^|\s)" + re.escape(t) + r"\b", window) for t in tags):
        add("PLACE DES #", "À VOIR", "un mot-dièse est dans la partie visible : "
                                     "il prend la place d'une phrase")
    else:
        add("PLACE DES #", "BON", "mots-dièse sous la coupe")

    add("LIENS", "À VOIR" if links else "BON",
        f"{len(links)} lien(s), et une légende n'est pas cliquable. "
        f"Mets-le en bio ou en DM" if links else "aucun lien mort dans le texte")

    if len(asks) == 1:
        add("UNE DEMANDE", "BON", f"une seule demande : {asks[0]}")
    elif not asks:
        add("UNE DEMANDE", "À VOIR", "aucune demande. Décide à quoi sert ce post")
    else:
        add("UNE DEMANDE", "À VOIR", f"{len(asks)} demandes ({', '.join(asks)}). "
                               "Deux demandes, c'est comme aucune")

    density = len(emoji) * 100 / max(chars, 1)
    add("EMOJI", "À VOIR" if density > 4 else "BON",
        f"{len(emoji)} emoji, {density:.1f} pour 100 caractères"
        + (" - ça fait décoration" if density > 4 else ""))

    if keywords:
        low = stripped.lower()
        found = [k for k in keywords if k.lower() in low]
        missing = [k for k in keywords if k.lower() not in low]
        in_window = [k for k in found if k.lower() in window.lower()]
        status = "BON" if not missing else ("À VOIR" if found else "RATÉ")
        add("MOTS CHERCHÉS", status,
            f"{len(found)}/{len(keywords)} présents"
            + (f", {len(in_window)} dans la partie visible" if found else "")
            + (f". Manque : {', '.join(missing)}" if missing else ""))

    fails = sum(1 for c in checks if c["status"] == "RATÉ")
    warns = sum(1 for c in checks if c["status"] == "À VOIR")
    verdict = "À CORRIGER" if fails else ("À RELIRE" if warns else "PRÊTE")

    return {
        "characters": chars, "limit": LIMIT, "truncate_at": cut,
        "visible": window, "truncated": truncated,
        "first_line_chars": len(first_line),
        "hashtags": tags, "mentions": mentions, "links": links,
        "emoji": len(emoji), "asks": asks,
        "checks": checks, "verdict": verdict,
    }


def render(a, out=sys.stdout):
    head = (f"CONTRÔLE DE LA LÉGENDE  ·  {a['characters']} / {a['limit']} caractères  ·  "
            f"{len(a['hashtags'])} mots-dièse  ·  {len(a['asks'])} demande(s)")
    print("\n" + head, file=out)
    print("=" * max(len(head), 62), file=out)
    render_box(a["visible"], a["truncated"], out=out)
    print("", file=out)
    for c in a["checks"]:
        print(f"  {c['status']:<6} {c['check']:<17} {c['detail']}", file=out)
    print("-" * max(len(head), 62), file=out)
    print(f"  VERDICT  {a['verdict']}\n", file=out)


def main():
    for flux in (sys.stdout, sys.stderr, sys.stdin):   # accents sous Windows
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Contrôle une légende Instagram.")
    ap.add_argument("input", nargs="?", default="-", help="fichier de la légende, ou -")
    ap.add_argument("--truncate", type=int, default=TRUNCATE,
                    help=f"caractères visibles avant « ... plus » (par défaut {TRUNCATE})")
    ap.add_argument("--keywords", default="", help="mots sur lesquels tu veux être trouvé, séparés par des virgules")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    a = analyse(raw, cut=args.truncate, keywords=args.keywords.split(","))
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    sys.exit(0 if a["verdict"] == "PRÊTE" else 1)


if __name__ == "__main__":
    main()
