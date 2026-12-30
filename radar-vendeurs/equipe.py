#!/usr/bin/env python3
"""Étape 6 : quartiers, négociateurs et liste de la semaine.

equipe.json est le seul fichier à modifier : la liste des négociateurs et, pour
chaque quartier, le nom de celui qui le suit. Supprimez "quartiers" pour une
nouvelle répartition automatique, équilibrée en ventes attendues.
"""
import csv
import json
from datetime import date

import pandas as pd
import shapely
from shapely import STRtree

import config as C
from rattacher import xy
from signaux import DATA

EQUIPE = C.RACINE / "equipe.json"
HISTORIQUE = DATA / "historique_listes.csv"
LISTES = C.RACINE / "listes"


def quartier_de(im):
    """Quartier du lieu OSM le plus proche, parmi ceux de la même commune."""
    lieux = pd.DataFrame(json.loads((C.RAW / "quartiers.json").read_text()))
    res = pd.Series(index=im.index, dtype=object)
    for insee, g in im.groupby("code_insee"):
        pts, noms = [], []
        for commune, quartier, sources in C.QUARTIERS:
            if commune != insee:
                continue
            l = lieux[lieux.nom.isin(sources)]
            manque = set(sources) - set(l.nom)
            if manque:
                print(f"  lieux OSM introuvables pour {quartier} : {sorted(manque)}")
            pts += list(shapely.points(*xy(l.lon, l.lat)))
            noms += [quartier] * len(l)
        i = STRtree(pts).nearest(shapely.points(*xy(g.lon, g.lat)))
        res.loc[g.index] = [noms[k] for k in i]
    return res


def repartir(charge, equipe):
    """Découpe la suite des quartiers (d'ouest en est) en blocs voisins de charge égale."""
    total, cumul, res = sum(charge.values()), 0, {}
    for q, w in charge.items():
        k = min(int((cumul + w / 2) / total * len(equipe)), len(equipe) - 1)
        res[q] = equipe[k]
        cumul += w
    return res


def charger_equipe(im):
    e = json.loads(EQUIPE.read_text()) if EQUIPE.exists() else \
        {"negociateurs": ["Négociateur 1"]}
    ordre = [q for _, q, _ in C.QUARTIERS]
    if not e.get("quartiers"):
        attendu = im.groupby("quartier").score.sum()
        e["quartiers"] = repartir({q: attendu.get(q, 0) for q in ordre}, e["negociateurs"])
        EQUIPE.write_text(json.dumps(e, ensure_ascii=False, indent=2) + "\n")
    inconnus = set(e["quartiers"].values()) - set(e["negociateurs"])
    oublies = set(ordre) - set(e["quartiers"])
    if inconnus or oublies:
        raise SystemExit(f"equipe.json : négociateurs inconnus {sorted(inconnus)}, "
                         f"quartiers sans négociateur {sorted(oublies)}")
    return e


def selection(im, historique, jour, semaine):
    """Meilleures adresses par négociateur, hors celles déjà données récemment."""
    h = historique[historique.semaine != semaine]  # relancer la même semaine redonne la même liste
    limite = pd.Timestamp(jour) - pd.Timedelta(weeks=C.SEMAINES_DE_REPOS)
    deja = set(h[pd.to_datetime(h.date) > limite].id)
    d = im[~im.id.isin(deja)].sort_values("score", ascending=False)
    listes = []
    for _, g in d.groupby("negociateur"):
        prises = pd.concat([g[g.code_insee == c].head(n) for c, n in C.PLACES.items()])
        # commune non suivie ou épuisée : on complète avec les meilleures restantes
        reste = g.drop(prises.index).head(max(0, C.ADRESSES_PAR_LISTE - len(prises)))
        listes.append(pd.concat([prises, reste]))
    return pd.concat(listes).sort_values("score", ascending=False)


def phrase(r, x):
    """Explication en clair, à partir des signaux réellement présents."""
    import math
    n = lambda c: round(math.expm1(x[c]))
    pl = lambda k, s, p=None: f"{k} {s if k < 2 else (p or s + 's')}"
    m = []
    if n("dpe_3m"):
        m.append(pl(n("dpe_3m"), "DPE de moins de 3 mois", "DPE de moins de 3 mois"))
    if n("audits"):
        m.append(pl(n("audits"), "audit énergétique récent", "audits énergétiques récents"))
    if n("sci"):
        m.append("SCI dissoute, radiée ou cédée")
    if n("encheres"):
        m.append(pl(n("encheres"), "vente aux enchères", "ventes aux enchères"))
    if n("reventes"):
        m.append(pl(n("reventes"), "bien revendu", "biens revendus"))
    if n("ventes_36m"):
        m.append(pl(n("ventes_36m"), "vente sur 3 ans", "ventes sur 3 ans"))
    if n("passoires"):
        m.append(pl(n("passoires"), "logement classé F ou G", "logements classés F ou G"))
    if n("dpe_36m") and not n("dpe_3m"):
        m.append(pl(n("dpe_36m"), "DPE sur 3 ans", "DPE sur 3 ans"))
    if x["sans_syndic"]:
        m.append("sans syndic déclaré")
    if x["aidee"]:
        m.append("copropriété aidée")
    return ", ".join(m[:4]) or ("grand immeuble" if r.logements >= 20 else "aucun signal")


def preparer():
    im = pd.read_csv(DATA / "scores.csv", dtype={"id": str, "code_insee": str, "code_postal": str})
    x = pd.read_csv(DATA / "signaux.csv", dtype={"id": str}).set_index("id")
    im["quartier"] = quartier_de(im)
    e = charger_equipe(im)
    im["negociateur"] = im.quartier.map(e["quartiers"])
    im["pourquoi"] = [phrase(r, x.loc[r.id]) for r in im.itertuples()]
    return im, e


def main(jour=None):
    jour = jour or date.today()
    an, sem, _ = jour.isocalendar()
    semaine = f"{an}-S{sem:02d}"
    im, e = preparer()
    h = pd.read_csv(HISTORIQUE, dtype=str) if HISTORIQUE.exists() else \
        pd.DataFrame(columns=["semaine", "date", "id"])
    s = selection(im, h, jour, semaine)
    LISTES.mkdir(exist_ok=True)
    for nom in e["negociateurs"]:
        l = s[s.negociateur == nom]
        f = LISTES / f"{semaine} {nom}.csv"
        with open(f, "w", newline="", encoding="utf-8-sig") as g:  # lisible par Excel
            w = csv.writer(g, delimiter=";")
            w.writerow(["Rang", "Adresse", "Commune", "Quartier", "Chances de vente à 12 mois",
                        "Fois la normale à taille égale", "Logements (estimation)", "Pourquoi"])
            for i, r in enumerate(l.itertuples(), 1):
                w.writerow([i, r.adresse, f"{r.code_postal} {r.nom_commune}", r.quartier,
                            f"{r.score:.0%}", f"{r.indice:.1f}".replace(".", ","),
                            r.logements, r.pourquoi])
        print(f"{f.name} : {len(l)} adresses, {im[im.negociateur == nom].score.sum():.0f} immeubles "
              f"avec vente attendus sur 12 mois ; {', '.join(q for q, n in e['quartiers'].items() if n == nom)}")
    h = pd.concat([h[h.semaine != semaine],
                   pd.DataFrame({"semaine": semaine, "date": str(jour), "id": s.id})])
    h.to_csv(HISTORIQUE, index=False)
    s[["id", "negociateur"]].assign(semaine=semaine).to_csv(DATA / "liste_semaine.csv", index=False)


if __name__ == "__main__":
    main()
