#!/usr/bin/env python3
"""Étape 5 : prépare les fichiers lus par la page web (web/data)."""
import json
from datetime import date

import numpy as np
import pandas as pd
import shapely

import config as C
from equipe import preparer
from rattacher import charger_index
from signaux import DATA, charger

WEB = C.RACINE / "web" / "data"
MAX_LIGNES = 12


def ecrire(nom, lignes):
    """Un tableau JSON, un enregistrement par ligne."""
    texte = "[\n" + ",\n".join(json.dumps(l, ensure_ascii=False, separators=(",", ":"))
                               for l in lignes) + "\n]\n"
    (WEB / nom).write_text(texte, encoding="utf-8")


def nb(v):
    return None if pd.isna(v) else round(float(v))


def fiche(g):
    """Lignes d'un immeuble, les plus récentes d'abord : [date, type, texte, réf., distance?]."""
    f = {}
    v = g[g.source == "dvf"].sort_values("date", ascending=False)
    f["v"] = [[str(r.date.date()), r.type, r.logement, nb(r.surface), nb(r.pieces), nb(r.prix),
               r.ref, int(r.via == "distance"), int(r.biens_acte)] for r in v.head(MAX_LIGNES).itertuples()]
    f["nv"] = len(v)
    d = g[g.type == "dpe"].sort_values("date", ascending=False)
    seuls = d[~d.groupe]
    f["d"] = [[str(r.date.date()), r.classe, nb(r.surface), r.ref, int(r.via == "distance")]
              for r in seuls.head(MAX_LIGNES).itertuples()]
    f["nd"] = len(seuls)
    f["g"] = [[str(j.date()), int(n)] for j, n in
              d[d.groupe].groupby("date").size().sort_index(ascending=False).head(3).items()]
    a = g[g.type == "audits"].sort_values("date", ascending=False)
    f["a"] = [[str(r.date.date()), nb(r.surface), r.ref] for r in a.head(MAX_LIGNES).itertuples()]
    s = g[g.source == "bodacc"].sort_values("date", ascending=False)
    f["s"] = [[str(r.date.date()), r.type[4:], r.ref] for r in s.head(MAX_LIGNES).itertuples()]
    c = g[g.source == "rnic_actuel"]
    f["c"] = [[r.ref, nb(r.lots), None if pd.isna(r.mandat) else r.mandat,
               int(str(r.aidee).lower() == "oui"), None if pd.isna(r.periode) else r.periode]
              for r in c.itertuples()]
    return {k: x for k, x in f.items() if x}


def main():
    WEB.mkdir(parents=True, exist_ok=True)
    im, e = preparer()
    _, ev = charger()
    semaine = pd.read_csv(DATA / "liste_semaine.csv", dtype=str)
    liste = set(semaine.id)
    num = {i: k for k, i in enumerate(im.id)}

    ecrire("adresses.json", [
        [r.adresse, r.nom_commune, r.quartier, r.negociateur, round(r.score, 3), round(r.indice, 1),
         int(r.logements), r.pourquoi, round(r.lon, 6), round(r.lat, 6), int(r.id in liste)]
        for r in im.itertuples()])

    # DVF donne le prix de l'acte entier : on signale les actes de plusieurs logements
    ev["biens_acte"] = ev[ev.source == "dvf"].groupby("ref").ref.transform("size")
    ev = ev[ev.id.isin(num)]
    fiches = [{} for _ in num]
    for i, g in ev.groupby("id"):
        fiches[num[i]] = fiche(g)
    ecrire("fiches.json", fiches)

    # Bâtiments : ceux qui portent une adresse scorée, et le reste du secteur en gris
    bats = charger_index().bats.set_index("osm")
    bats = bats[~bats.index.duplicated()]
    par_bat = im.groupby("osm").id.apply(lambda s: [num[i] for i in s])
    lignes = []
    for osm, b in bats.loc[par_bat.index].iterrows():
        nums = sorted(par_bat[osm], key=lambda k: -im.score.values[k])
        maison = b.classe in ("house", "detached", "semidetached_house", "terrace")
        connue = pd.notna(b.hauteur) or pd.notna(b.etages)
        h = b.hauteur if pd.notna(b.hauteur) else 3 * (b.etages if pd.notna(b.etages) else 2 if maison else 4)
        geo = shapely.set_precision(b.geom, 1e-6)
        lignes.append({"type": "Feature", "id": len(lignes),
                       "properties": {"s": round(im.score.values[nums[0]], 3), "h": round(float(h), 1),
                                      "e": int(not connue), "a": nums},
                       "geometry": json.loads(shapely.to_geojson(geo))})
    (WEB / "batiments.geojson").write_text(json.dumps(
        {"type": "FeatureCollection", "features": lignes}, separators=(",", ":")))
    (WEB / "fond.geojson").write_bytes((C.RAW / "fond.geojson").read_bytes())

    val = json.loads((DATA / "validation.json").read_text())
    ventes = ev[ev.source == "dvf"].date.max()
    (WEB / "infos.json").write_text(json.dumps({
        "jour": str(date.today()), "semaine": semaine.semaine.iloc[0], "ventes_jusqu_au": str(ventes.date()),
        "negociateurs": e["negociateurs"], "quartiers": e["quartiers"],
        "validation": {k: val[k] for k in ("annee_cible", "principal", "coproprietes",
                                           "taille_seule_coproprietes", "temporel") if k in val}},
        ensure_ascii=False, default=float))
    for f in sorted(WEB.iterdir()):
        print(f"{f.name} : {f.stat().st_size / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()
