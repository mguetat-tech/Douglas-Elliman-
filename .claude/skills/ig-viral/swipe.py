#!/usr/bin/env python3
"""
swipe.py - classe les reels que tu as relevés selon l'écart avec la moyenne de
LEUR compte, nomme la formule d'accroche de chacun et écrit ton carnet.

L'idée tient en une correction : les vues brutes ne prouvent rien. Un compte de
2 000 000 d'abonnés qui fait 400 000 vues a passé une journée calme. Un compte
de 4 000 abonnés qui fait 400 000 vues a trouvé quelque chose.

En entrée : un fichier à tabulations rempli pendant que tu regardes, un reel par
ligne, avec cette ligne de titres :

    account   followers   median   views    hook
    @quelquun 48000       11000    412000   personne ne te dit que tes 30 premiers floppent

`median` = les vues habituelles récentes du compte (le meilleur repère). Si tu
n'as que `followers`, laisse median vide. `hook` = la première phrase du reel.

Usage
  python3 swipe.py releve.tsv
  python3 swipe.py releve.tsv --out ~/.claude/instagram/swipe.md
  python3 swipe.py releve.tsv --json
"""

import argparse
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(HERE, "..", "ig-reel",
                     "hooks.json" if os.environ.get("IG_LANG") == "en" else "hooks_fr.json")
WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9$€%'’-]+")

try:                                              # optional: score the hooks too
    sys.path.insert(0, os.path.join(HERE, "..", "ig-reel"))
    from hookscore import run as score_hook       # noqa: E402
except Exception:                                 # ig-viral copied on its own
    score_hook = None


def load_formulas(path):
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception:
        return None
    by_id = {h["id"]: h for h in d["hooks"]}
    order = d.get("classify_order") or sorted(by_id)
    return [(by_id[i]["id"], by_id[i]["name"],
             re.compile(by_id[i]["match"], re.IGNORECASE)) for i in order if i in by_id]


def classify(hook, formulas):
    if not formulas:
        return None, "non classée"
    for fid, name, pattern in formulas:
        if pattern.search(hook):
            return fid, name
    return None, "non classée"


def read_rows(path):
    raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    lines = [l for l in raw.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if not lines:
        return []
    head = [c.strip().lower() for c in lines[0].split("\t")]
    if "views" in head and "hook" in head:
        cols, body = head, lines[1:]
    else:
        cols, body = ["account", "followers", "views", "hook"], lines
    rows = []
    for line in body:
        cells = line.split("\t")
        if len(cells) < len(cols):
            cells += [""] * (len(cols) - len(cells))
        r = dict(zip(cols, [c.strip() for c in cells]))
        try:
            r["views"] = int(re.sub(r"[^\d]", "", r.get("views", "")) or 0)
        except ValueError:
            continue
        for k in ("followers", "median"):
            digits = re.sub(r"[^\d]", "", r.get(k, "") or "")
            r[k] = int(digits) if digits else None
        if r["views"] and r.get("hook"):
            rows.append(r)
    return rows


def analyse(rows, formulas):
    used_median = any(r.get("median") for r in rows)
    for r in rows:
        base = r.get("median") or r.get("followers") or 0
        r["baseline"] = base
        r["outlier"] = round(r["views"] / base, 2) if base else None
        r["formula_id"], r["formula"] = classify(r["hook"], formulas)
        r["words"] = len(WORD_RE.findall(r["hook"]))
        if score_hook:
            _, overall, verdict, _ = score_hook(r["hook"])
            r["hook_score"], r["hook_verdict"] = round(overall, 1), verdict
        else:
            r["hook_score"], r["hook_verdict"] = None, None
    ranked = sorted(rows, key=lambda r: -(r["outlier"] or 0))
    third = max(1, len(ranked) // 3)
    top, bottom = ranked[:third], ranked[-third:]

    def med(items, key):
        vals = [i[key] for i in items if i.get(key) is not None]
        return round(statistics.median(vals), 1) if vals else None

    counts = {}
    for r in top:
        counts[r["formula"]] = counts.get(r["formula"], 0) + 1
    return {
        "baseline": "médiane du compte" if used_median else "nombre d'abonnés",
        "n": len(ranked),
        "accounts": len({r.get("account", "") for r in ranked}),
        "reels": ranked,
        "top_formulas": sorted(counts.items(), key=lambda kv: -kv[1]),
        "top_hook_score": med(top, "hook_score"),
        "bottom_hook_score": med(bottom, "hook_score"),
        "top_words": med(top, "words"),
        "bottom_words": med(bottom, "words"),
        "unclassified": sum(1 for r in ranked if r["formula"] == "non classée"),
    }


def render(a, out=sys.stdout):
    head = (f"CARNET  ·  {a['n']} reels  ·  {a['accounts']} comptes  ·  "
            f"repère : {a['baseline']}")
    print("\n" + head, file=out)
    print("=" * max(len(head), 78), file=out)
    for r in a["reels"]:
        mult = f"x{r['outlier']:.1f}" if r["outlier"] else "   ?"
        score = f"{r['hook_score']:.0f}" if r["hook_score"] is not None else " -"
        fid = f"#{r['formula_id']:<2}" if r["formula_id"] else "-  "
        print(f"  {mult:>7}  accroche {score:>3}  {fid} {r['formula'][:22]:<22} "
              f"{r.get('account', '')[:16]:<16} {r['views']:>9,}", file=out)
        print(f"           \"{r['hook'][:96]}\"", file=out)
    print("-" * max(len(head), 78), file=out)
    print("CE QUI MARCHE DANS CE LOT", file=out)
    if a["top_formulas"]:
        print("  meilleur tiers :       "
              + ", ".join(f"{n} x{c}" for n, c in a["top_formulas"][:4]), file=out)
    if a["top_hook_score"] is not None:
        print(f"  note des accroches :   en haut {a['top_hook_score']:.0f}  "
              f"contre {a['bottom_hook_score']:.0f}", file=out)
    print(f"  longueur :             en haut {a['top_words']} mots  "
          f"contre {a['bottom_words']} mots", file=out)
    print(f"  non classées :         {a['unclassified']} sur {a['n']}. Lis-les toi-même : "
          "c'est là que se cache une formule que tu n'as pas encore.", file=out)
    print("\n  Un lot relevé à la main est un indice, pas une preuve. Douze reels ne "
          "montrent rien ;\n  quarante sur six comptes montrent quelque chose.\n", file=out)


def to_markdown(a):
    lines = ["# Carnet d'accroches", "",
             f"{a['n']} reels sur {a['accounts']} comptes. "
             f"Classés par écart avec : {a['baseline']}.", ""]
    for r in a["reels"]:
        mult = f"x{r['outlier']:.1f}" if r["outlier"] else "?"
        lines += [f"## {mult}  {r['formula']}  ({r.get('account', '')})",
                  f"- vues : {r['views']:,}  repère : {r['baseline']:,}",
                  f"- note : {r['hook_score']}  mots : {r['words']}",
                  f"- accroche : « {r['hook']} »", ""]
    return "\n".join(lines) + "\n"


def main():
    for flux in (sys.stdout, sys.stderr, sys.stdin):   # accents sous Windows
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Classe des reels relevés selon l'écart avec leur compte.")
    ap.add_argument("input", nargs="?", default="-", help="fichier TSV, ou -")
    ap.add_argument("--hooks", default=HOOKS, help="chemin du fichier de formules")
    ap.add_argument("--out", help="écrit aussi le carnet ici")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rows = read_rows(args.input)
    if not rows:
        print("aucune ligne utilisable : il faut un fichier à tabulations avec au moins views et hook.",
              file=sys.stderr)
        sys.exit(2)
    formulas = load_formulas(args.hooks)
    a = analyse(rows, formulas)
    if not formulas:
        print("note : fichier de formules introuvable, accroches non nommées (--hooks).", file=sys.stderr)
    if score_hook is None:
        print("note : hookscore.py introuvable, accroches non notées.", file=sys.stderr)

    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    if args.out:
        path = os.path.expanduser(args.out)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(to_markdown(a))
        print(f"écrit : {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
