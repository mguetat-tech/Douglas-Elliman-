#!/usr/bin/env python3
"""
beats.py - transforme un script de reel en feuille de minutage avant de filmer.

Estime le temps de chaque ligne, additionne, et signale les quatre choses qui
tuent un reel au montage : une accroche qui dépasse trois secondes, un passage
assez long pour qu'on parte, plusieurs lignes de suite sans rien de concret, et
une durée totale qui n'est pas celle que tu voulais.

Les temps sont une estimation d'après le nombre de mots. Mesure ton propre débit
en lisant un script à voix haute, puis donne-le avec --wpm (222 par défaut en
français).

Usage
  python3 beats.py script.txt
  python3 beats.py script.txt --target 30
  python3 beats.py script.txt --wpm 200 --target 45
  python3 beats.py script.txt --json
"""

import argparse
import json
import os
import re
import sys

LANG = os.environ.get("IG_LANG", "fr")        # fr or en (original)
if LANG == "fr":
    # The apostrophe splits words (l'IA = l + IA), the way it is read aloud.
    WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9€$%-]+")
    NUMSEP_RE = re.compile(r"(?<=\d)[\s\u202f\u00a0.,](?=\d{3}\b)")
    DEFAULT_WPM = 222                          # about 3.7 words/s
    CONCRETE_RE = re.compile(
        r"[$€]\s?\d|\b\d[\d\s.,]*\b|(?<!^)\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}\b|\b[A-Z][a-z]+[A-Z]\w*\b|\b[A-Z]{2,}[A-Za-z0-9-]*\b",
        re.MULTILINE)
else:
    WORD_RE = re.compile(r"[A-Za-z0-9$%'’-]+")
    NUMSEP_RE = re.compile(r"(?<=\d),(?=\d)")
    DEFAULT_WPM = 165
    CONCRETE_RE = re.compile(r"\$\s?\d|\b\d[\d,.]*\b|(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)
SENT_RE = re.compile(r"[^.!?]+[.!?]*")
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for",
    "with", "that", "this", "it", "is", "are", "was", "were", "be", "been",
    "you", "your", "i", "my", "me", "we", "our", "they", "them", "he", "she",
    "so", "just", "not", "no", "do", "did", "does", "have", "has", "had",
    "will", "can", "at", "as", "by", "from", "out", "up", "off", "one", "all",
}

if LANG == "fr":
    STOPWORDS = {
        "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "et", "ou", "mais",
        "si", "que", "qu", "qui", "à", "a", "au", "aux", "en", "dans", "sur", "pour",
        "par", "avec", "sans", "ce", "cet", "cette", "ces", "c", "est", "sont", "été",
        "être", "ai", "as", "ont", "avoir", "tu", "te", "t", "ton", "ta", "tes", "toi",
        "je", "j", "me", "m", "mon", "ma", "mes", "nous", "notre", "vous", "votre",
        "il", "elle", "ils", "elles", "on", "se", "s", "y", "ne", "n", "pas", "plus",
        "pas", "ça", "tout", "tous", "très", "aussi", "comme", "mais", "donc", "alors",
        "va", "vas", "fait", "peut", "peux", "faut", "même", "lui", "leur",
    }

HOOK_WINDOW = 3.0        # seconds. Past this, the thumb has already decided.
MAX_BEAT = 4.0           # seconds on one idea with no change on screen.
ABSTRACT_RUN = 3         # beats in a row with nothing checkable in them.


def words(text):
    # "$18,000" is one word when it is spoken, so it is one word here too.
    return WORD_RE.findall(NUMSEP_RE.sub("", text))


def pretty(token):
    """Put the thousands separator back for display."""
    return re.sub(r"(\d)(?=(\d{3})+$)", r"\1,", token)


def tc(seconds):
    m, s = divmod(seconds, 60)
    return f"{int(m)}:{s:04.1f}"


def split_beats(raw, wps):
    """One line is one beat, unless a line is too long to be one."""
    beats = []
    for line in [l.strip() for l in raw.splitlines()]:
        if not line:
            continue
        if len(words(line)) / wps <= MAX_BEAT * 1.5:
            beats.append(line)
            continue
        # Long paragraph: break it at sentence ends so the timings mean
        # something, and let the report say it was split.
        parts = [p.strip() for p in SENT_RE.findall(line) if p.strip()]
        buf = ""
        for part in parts:
            candidate = (buf + " " + part).strip()
            if buf and len(words(candidate)) / wps > MAX_BEAT:
                beats.append(buf)
                buf = part
            else:
                buf = candidate
        if buf:
            beats.append(buf)
    return beats


def analyse(raw, wpm=None, target=None):
    wpm = wpm or DEFAULT_WPM
    wps = wpm / 60.0
    beats = split_beats(raw, wps)
    if not beats:
        return None

    rows, clock = [], 0.0
    for i, text in enumerate(beats):
        n = len(words(text))
        dur = n / wps
        rows.append({
            "n": i + 1,
            "start": round(clock, 2),
            "dur": round(dur, 2),
            "words": n,
            "text": text,
            "concrete": len(CONCRETE_RE.findall(text)),
            "label": "",
            "flags": [],
        })
        clock += dur
    total = clock

    # Label the structural positions a Reel is actually built around.
    for r in rows:
        if r["n"] == 1 or r["start"] + r["dur"] <= HOOK_WINDOW:
            r["label"] = "ACCROCHE"
    rows[-1]["label"] = "APPEL" if rows[-1]["label"] != "ACCROCHE" else "ACCROCHE"
    half = total / 2
    for r in rows:
        if not r["label"] and r["start"] <= half < r["start"] + r["dur"]:
            r["label"] = "MILIEU"

    notes = []
    if rows[0]["dur"] > HOOK_WINDOW:
        rows[0]["flags"].append(f"accroche de {rows[0]['dur']:.1f} s, au-delà des {HOOK_WINDOW:.0f} s")
        notes.append(f"La phrase 1 prend {rows[0]['dur']:.1f} s à dire. Coupe-la à "
                     f"{int(HOOK_WINDOW * wps)} mots au plus, sinon elle arrive après "
                     "que la personne a décidé de partir.")
    if rows[0]["concrete"] == 0:
        notes.append("La phrase 1 n'a ni chiffre ni nom. Les accroches sans rien de "
                     "vérifiable sont celles qu'on passe.")

    for r in rows:
        if r["dur"] > MAX_BEAT:
            r["flags"].append(f"{r['dur']:.1f} s sur une seule idée")
    long_beats = [r["n"] for r in rows if r["dur"] > MAX_BEAT]
    if long_beats:
        notes.append(f"Phrase(s) {', '.join(map(str, long_beats))} : plus de {MAX_BEAT:.0f} s. "
                     "Coupe la phrase ou change ce qu'on voit au milieu. "
                     "C'est sur une image fixe que les gens partent.")

    run, start = 0, None
    for r in rows:
        if r["concrete"] == 0:
            run += 1
            start = start if start is not None else r["n"]
            if run == ABSTRACT_RUN:
                notes.append(f"Phrases {start} à {r['n']} : rien de concret. "
                             "Mets un chiffre, un nom ou un prix dans l'une d'elles.")
        else:
            run, start = 0, None

    # Does the last line hand you back to the first one?
    first = {w.lower() for w in words(rows[0]["text"]) if w.lower() not in STOPWORDS}
    last = {w.lower() for w in words(rows[-1]["text"]) if w.lower() not in STOPWORDS}
    loop = sorted(pretty(w) for w in first & last)
    if loop:
        notes.append(f"Boucle : la fin reprend « {', '.join(loop[:3])} » de l'accroche. "
                     "Une deuxième lecture, c'est de la portée gratuite.")
    else:
        notes.append("Pas de boucle : la fin ne reprend aucun mot de l'accroche. "
                     "En reprendre un seul suffit pour donner envie de revoir le début.")

    if target:
        delta = total - target
        if abs(delta) <= target * 0.1:
            notes.append(f"Durée dans la cible ({total:.1f} s pour {target:.0f} s).")
        elif delta > 0:
            notes.append(f"{delta:.1f} s de trop. Coupe environ {int(delta * wps)} mots.")
        else:
            notes.append(f"{-delta:.1f} s de moins que prévu. Ajoute {int(-delta * wps)} mots "
                         "ou filme-le court : court est souvent le bon choix.")

    return {
        "wpm": wpm, "target": target,
        "total_seconds": round(total, 2),
        "total_words": sum(r["words"] for r in rows),
        "beats": rows,
        "notes": notes,
    }


def render(a, out=sys.stdout):
    head = (f"MINUTAGE  ·  {a['total_words']} mots  ·  environ {a['total_seconds']:.1f} s "
            f"à {a['wpm']} mots/min" + (f"  ·  cible {a['target']:.0f} s" if a["target"] else ""))
    print("\n" + head, file=out)
    print("=" * max(len(head), 72), file=out)
    for r in a["beats"]:
        label = f"{r['label']:<9}" if r["label"] else " " * 9
        print(f"  {tc(r['start'])}  {r['dur']:4.1f}s  {label}{r['text']}", file=out)
        for f in r["flags"]:
            print(f"  {'':>6}  {'':>5}  {'':<9}^ {f}", file=out)
    print("-" * max(len(head), 72), file=out)
    for n in a["notes"]:
        print(f"  - {n}", file=out)
    print("", file=out)


def main():
    for flux in (sys.stdout, sys.stderr, sys.stdin):   # accents sous Windows
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Minute un script de reel.")
    ap.add_argument("input", nargs="?", default="-", help="fichier du script, ou -")
    ap.add_argument("--wpm", type=float, default=None, help=f"débit en mots par minute (par défaut {DEFAULT_WPM})")
    ap.add_argument("--target", type=float, help="durée voulue en secondes")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    a = analyse(raw, wpm=args.wpm, target=args.target)
    if not a:
        print("script vide", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    sys.exit(0)


if __name__ == "__main__":
    main()
