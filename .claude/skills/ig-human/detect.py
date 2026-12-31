#!/usr/bin/env python3
"""
detect.py - cinq contrôles qui notent à quel point un texte sent la machine.

Ce que c'est : cinq mesures faites sur ta machine, sur ce que regardent les
détecteurs publics : la variation de longueur des phrases, le concret, le
vocabulaire tout fait, la typographie et la voix. Rien n'est envoyé.

Ce que ce n'est PAS : GPTZero, Originality, Copyleaks, Winston ou Turnitin. Le
script ne les appelle pas et ne promet pas leur verdict.

Chaque contrôle donne une note HUMAINE de 0 à 100. Plus haut = mieux.

Usage
  python3 detect.py brouillon.txt
  python3 detect.py brouillon.txt --json
  python3 detect.py avant.txt apres.txt      # compare deux versions
"""

import argparse
import json
import os
import re
import statistics
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LANG = os.environ.get("IG_LANG", "fr")        # fr or en (original)
LEX = os.path.join(HERE, "slop_fr.json" if LANG == "fr" else "slop.json")

SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")
WORD_RE = re.compile(r"[A-Za-z']+")
CONTRACTIONS = re.compile(r"\b\w+'(?:s|t|re|ve|ll|d|m)\b", re.IGNORECASE)
PRONOUNS = re.compile(r"\b(i|me|my|mine|we|us|our|you|your)\b", re.IGNORECASE)
NUMBERS = re.compile(r"\b\d[\d,.]*%?\b|\$\d")
PROPER = re.compile(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)
CONTRACTION_HUMAN = 3.0          # per 100 words: where text reads as spoken
if LANG == "fr":
    # In French the elision (j'ai, c'est) is in every text, human or not, so it
    # proves nothing. What marks spoken, unpolished French is the colloquial layer.
    WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ']+")
    CONTRACTIONS = re.compile(
        r"\b(?:t['’]as|t['’]es|y['’]a|j['’]sais|j['’]suis|chuis|faut|ouais|bah|ben|genre|"
        r"truc|machin|carrément|grave|trop|vachement|du coup|franchement|en vrai|"
        r"j['’]avoue|pas mal|nul|dingue|ouf)\b", re.IGNORECASE)
    CONTRACTION_HUMAN = 1.5
    PRONOUNS = re.compile(r"\b(je|j|moi|mon|ma|mes|nous|notre|nos|tu|toi|ton|ta|tes|vous|votre|vos)\b", re.IGNORECASE)
    NUMBERS = re.compile(r"\b\d[\d\s.,]*%?|[€$]")
    PROPER = re.compile(
        r"(?<![.!?]\s)(?<!^)\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}\b|\b[A-Z][a-z]+[A-Z]\w*\b|\b[A-Z]{2,}[A-Za-z0-9-]*\b",
        re.MULTILINE)


def clamp(n):
    return max(0.0, min(100.0, n))


def scale(value, human, machine):
    """Map value onto 0-100 where `human` -> 100 and `machine` -> 0."""
    if human == machine:
        return 50.0
    return clamp((value - machine) / (human - machine) * 100)


def sentences(text):
    return [s.strip() for s in SENT_RE.findall(text) if len(s.split()) > 2]


def words(text):
    return WORD_RE.findall(text)


def check_burstiness(text):
    """Humans vary sentence length hard. Models write even."""
    lens = [len(s.split()) for s in sentences(text)]
    if len(lens) < 4:
        return 50.0, "trop court pour juger"
    mean = statistics.mean(lens)
    cv = statistics.pstdev(lens) / mean if mean else 0
    score = scale(cv, human=0.70, machine=0.22)
    return score, f"variation {cv:.2f} sur {len(lens)} phrases (vise 0,55 et plus)"


def check_specificity(text):
    """Numbers, names and concrete nouns. Slop is abstract."""
    w = words(text)
    if len(w) < 25:
        return 50.0, "trop court pour juger"
    per100 = 100 / len(w)
    hits = len(NUMBERS.findall(text)) + len(set(PROPER.findall(text)))
    density = hits * per100
    score = scale(density, human=6.0, machine=0.5)
    return score, f"{hits} repères concrets, {density:.1f} pour 100 mots (vise 4 et plus)"


def check_slop(text, lex):
    """Stock vocabulary density against the lexicon."""
    w = words(text)
    if not w:
        return 50.0, "vide"
    hits, found = 0, []
    for entry in lex["words"] + lex["phrases"]:
        pattern = re.compile(r"\b" + re.escape(entry["find"]).replace(r"\ ", r"\s+") + r"\b",
                             re.IGNORECASE)
        n = len(pattern.findall(text))
        if n:
            hits += n
            found.append(entry["find"])
    density = hits * 100 / len(w)
    score = scale(density, human=0.0, machine=4.0)
    detail = f"{hits} mots tout faits, {density:.1f} pour 100 mots"
    if found:
        detail += " (" + ", ".join(sorted(found)[:4]) + (", ..." if len(found) > 4 else "") + ")"
    return score, detail


def check_fingerprint(text):
    """Characters a phone keyboard does not produce."""
    invisible = sum(1 for c in text if unicodedata.category(c) == "Cf")
    em = text.count("—")
    curly = sum(text.count(c) for c in "‘’“”")
    ellip = text.count("…")
    nbsp = sum(text.count(c) for c in "   ")
    total = invisible * 4 + em * 2 + curly + ellip + nbsp
    per1k = total * 1000 / max(len(text), 1)
    score = scale(per1k, human=0.0, machine=12.0)
    detail = (f"{invisible} invisible(s), {em} tiret(s) long(s), {curly} guillemet(s) courbe(s), "
              f"{ellip} points de suspension, {nbsp} espace(s) insécable(s)")
    return score, detail


def check_voice(text, lex):
    """Contractions, person, and the shapes models default to."""
    w = words(text)
    if len(w) < 25:
        return 50.0, "trop court pour juger"
    per100 = 100 / len(w)
    contractions = len(CONTRACTIONS.findall(text)) * per100
    person = len(PRONOUNS.findall(text)) * per100
    tells = 0
    names = []
    for s in lex["structures"]:
        try:
            n = len(re.compile(s["regex"], re.MULTILINE).findall(text))
        except re.error:
            continue
        if n:
            tells += n
            names.append(s["id"])
    bullets = [len(b.split()) for b in re.findall(r"(?m)^\s*[-*•]\s+(.+)$", text)]
    uniform = (len(bullets) >= 3 and statistics.pstdev(bullets) < 1.6)
    score = (scale(contractions, human=CONTRACTION_HUMAN, machine=0.0) * 0.35
             + scale(person, human=8.0, machine=1.0) * 0.35
             + clamp(100 - tells * 22) * 0.30)
    if uniform:
        score -= 12
        names.append("puces-identiques")
    detail = (f"{contractions:.1f} tournure(s) parlée(s), {person:.1f} pronoms personnels "
              f"pour 100 mots, {tells} tic(s) de structure")
    if names:
        detail += " [" + ", ".join(names[:4]) + "]"
    return clamp(score), detail


CHECKS = ["RYTHME", "CONCRET", "MOTS FAITS", "TYPOGRAPHIE", "VOIX"]


def run(text, lex):
    results = {}
    results["RYTHME"] = check_burstiness(text)
    results["CONCRET"] = check_specificity(text)
    results["MOTS FAITS"] = check_slop(text, lex)
    results["TYPOGRAPHIE"] = check_fingerprint(text)
    results["VOIX"] = check_voice(text, lex)
    scores = [results[c][0] for c in CHECKS]
    # The weakest check drags the verdict: a detector only needs one signal.
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4
    verdict = "BON" if overall >= 70 and min(scores) >= 55 else (
        "À RELIRE" if overall >= 50 else "SENT LA MACHINE")
    return results, overall, verdict


def bar(score, width=24):
    filled = round(score / 100 * width)
    return "#" * filled + "." * (width - filled)


def render(results, overall, verdict, label=None, out=sys.stdout):
    title = "CONTRÔLE « ÇA SENT LA MACHINE »" + (f"  -  {label}" if label else "")
    print("\n" + title, file=out)
    print("=" * max(len(title), 62), file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {name:<13} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<13} {detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'NOTE HUMAINE':<13} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    if verdict != "BON":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        print(f"\n  Point le plus faible : {weakest}. Commence par là.", file=out)
    print("", file=out)


def main():
    for flux in (sys.stdout, sys.stderr, sys.stdin):   # accents sous Windows
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Note à quel point un texte sent la machine.")
    ap.add_argument("input", nargs="?", default="-", help="fichier, ou -")
    ap.add_argument("compare", nargs="?", help="deuxième fichier, pour l'avant / après")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lexicon", default=LEX)
    args = ap.parse_args()

    lex = json.load(open(args.lexicon, encoding="utf-8"))
    read = lambda p: sys.stdin.read() if p == "-" else open(p, encoding="utf-8").read()

    targets = [(args.input, read(args.input))]
    if args.compare:
        targets.append((args.compare, read(args.compare)))

    payload = []
    for name, text in targets:
        results, overall, verdict = run(text, lex)
        payload.append({
            "source": name,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "human_score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if args.compare else payload[0], indent=2))
        return

    for (name, text), p in zip(targets, payload):
        results, overall, verdict = run(text, lex)
        render(results, overall, verdict, label=os.path.basename(name) if args.compare else None)
    if args.compare:
        a, b = payload
        delta = b["human_score"] - a["human_score"]
        print(f"  {a['human_score']:.1f} {a['verdict']}  ->  "
              f"{b['human_score']:.1f} {b['verdict']}   ({delta:+.1f})\n")

    sys.exit(0 if payload[-1]["verdict"] == "BON" else 1)


if __name__ == "__main__":
    main()
