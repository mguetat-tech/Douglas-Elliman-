#!/usr/bin/env python3
"""Étape 2 : rattache chaque ligne à une adresse BAN, reliée à son bâtiment OSM.

Clés, dans l'ordre : identifiant BAN, adresse normalisée, distance au bâtiment
OSM le plus proche (30 m). Ce qui reste est compté « non rattaché », jamais deviné.
Écrit data/immeubles.csv, data/evenements.csv et data/rattachement.json.
"""
import json
import math
import re
import unicodedata

import numpy as np
import pandas as pd
import shapely
from shapely import STRtree

import config as C

DATA = C.RACINE / "data"
RAYON_M = 30
# Projection locale en mètres, suffisante à l'échelle de l'agglomération.
LAT0 = 45.2
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111132

NON_HABITATION = {"commercial", "civic", "education", "industrial", "entertainment",
                  "agricultural", "transportation", "religious", "medical", "service",
                  "outbuilding", "military"}
CLASSES_ANNEXES = {
    "roof", "shelter", "garage", "garages", "shed", "greenhouse", "parking", "carport",
    "service", "outbuilding", "hut", "kiosk", "retail", "office", "school", "industrial",
    "commercial", "university", "warehouse", "public", "government", "civic", "hospital",
    "church", "chapel", "sports_hall", "sports_centre", "hotel", "college", "kindergarten",
    "train_station", "transformer_tower", "supermarket", "stadium", "construction", "ruins"}

ABREV = {"av": "avenue", "ave": "avenue", "bd": "boulevard", "bld": "boulevard",
         "boul": "boulevard", "ch": "chemin", "che": "chemin", "chem": "chemin", "pl": "place",
         "r": "rue", "all": "allee", "imp": "impasse", "crs": "cours", "qu": "quai",
         "rte": "route", "sq": "square", "mte": "montee", "pass": "passage", "res": "residence",
         "st": "saint", "ste": "sainte", "dr": "docteur", "doct": "docteur", "gal": "general",
         "gen": "general", "mal": "marechal", "prof": "professeur", "pdt": "president",
         "cdt": "commandant", "cap": "capitaine", "col": "colonel", "lt": "lieutenant"}
MOTS_VIDES = {"de", "du", "des", "la", "le", "les", "l", "d", "et", "a", "au", "aux"}
SUFFIXES = {"b": "bis", "t": "ter", "q": "quater", "bis": "bis", "ter": "ter", "quater": "quater"}


def voie_norme(v):
    v = unicodedata.normalize("NFD", str(v or "")).encode("ascii", "ignore").decode().lower()
    mots = [ABREV.get(m, m) for m in re.findall(r"[a-z0-9]+", v)]
    return " ".join(m for m in mots if m not in MOTS_VIDES)


def suffixe(s):
    s = "" if s is None or s != s else str(s).strip().lower()
    return SUFFIXES.get(s, s)


def entier(n):
    m = re.match(r"\s*(\d+)", "" if n is None or n != n else str(n))
    return int(m[1]) if m else None


def cle(insee, numero, rep, voie):
    n = entier(numero)
    v = voie_norme(voie)
    return f"{insee}|{n}{suffixe(rep)}|{v}" if n and v else None


def decouper(adresse):
    """'10 bis bd X' -> (10, 'bis', 'bd X') ; une plage '10-12' garde le premier numéro."""
    m = re.match(r"\s*(\d+)\s*(?:[-/,à]\s*\d+)*\s*(?:(bis|ter|quater|[a-dA-D])\b)?[\s,]*(.*)",
                 str(adresse or ""), re.I)
    return (m[1], m[2], m[3]) if m else (None, None, adresse)


def xy(lon, lat):
    return np.asarray(lon, float) * KX, np.asarray(lat, float) * KY


def metres(geom):
    return shapely.transform(geom, lambda c: c * [KX, KY])


class Index:
    """Référentiel BAN + bâtiments, et les trois façons de s'y rattacher."""

    def __init__(self, ban, bats):
        self.ban, self.bats = ban, bats
        self.ids = dict(zip(ban.id, range(len(ban))))
        self.cles = {}
        for i, k in enumerate(ban.cle):
            if k:
                self.cles.setdefault(k, i)
        self.pts = shapely.points(*xy(ban.lon, ban.lat))
        self.a_pts = STRtree(self.pts)
        self.a_bat = STRtree(bats.m.values)

    def batiment(self, points, rayon):
        """Indice du bâtiment d'habitation le plus proche de chaque point (-1 si aucun)."""
        res, dist = np.full(len(points), -1), np.full(len(points), np.nan)
        (q, b), d = self.a_bat.query_nearest(points, max_distance=rayon, return_distance=True,
                                             all_matches=False)
        res[q], dist[q] = b, d
        return res, dist

    def par_distance(self, lon, lat):
        """Point -> bâtiment le plus proche -> adresse la plus proche de ce bâtiment."""
        ok = np.isfinite(lon) & np.isfinite(lat)
        out = np.full(len(lon), -1)
        idx = np.flatnonzero(ok)
        pts = shapely.points(*xy(lon[idx], lat[idx]))
        bat, _ = self.batiment(pts, RAYON_M)
        for i, p, b in zip(idx, pts, bat):
            if b < 0:
                continue
            siennes = self.adresses_du_bat.get(b)
            if siennes is None:  # bâtiment sans adresse : la plus proche alentour
                proche = self.a_pts.query_nearest(self.bats.m.values[b], max_distance=RAYON_M,
                                                  all_matches=False)
                out[i] = proche[0] if len(proche) else -1
            else:
                out[i] = min(siennes, key=lambda a: p.distance(self.pts[a]))
        return out

    def rattacher(self, df, id_ban=None, cles=None, distance=True):
        n = len(df)
        res, via = np.full(n, -1), np.full(n, "", object)
        for nom, valeurs, table in (("identifiant", id_ban, self.ids), ("adresse", cles, self.cles)):
            if valeurs is None:
                continue
            for i, v in enumerate(valeurs):
                if res[i] < 0 and v in table:
                    res[i], via[i] = table[v], nom
        reste = np.flatnonzero(res < 0)
        if distance and len(reste):
            r = self.par_distance(df.lon.values.astype(float)[reste], df.lat.values.astype(float)[reste])
            res[reste] = r
            via[reste[r >= 0]] = "distance"
        return res, via


def charger_batiments():
    fs = json.loads((C.RAW / "batiments.geojson").read_text())["features"]
    d = pd.DataFrame([f["properties"] for f in fs])
    d["geom"] = shapely.from_geojson([json.dumps(f["geometry"]) for f in fs])
    hors = d.sous_type.isin(NON_HABITATION) | d.classe.isin(CLASSES_ANNEXES)
    d = d[~hors].copy()
    d["m"] = shapely.make_valid(metres(d.geom.values))
    d["emprise"] = shapely.area(d.m.values)
    return d[d.emprise >= 25].reset_index(drop=True)


def charger_ban():
    b = pd.read_csv(C.RAW / "ban.csv", dtype=str).drop_duplicates("id")
    b = b[b.numero.map(entier).fillna(0) > 0].reset_index(drop=True)  # sans numéro : lieu-dit
    b["lon"], b["lat"] = b.lon.astype(float), b.lat.astype(float)
    b["cle"] = [cle(*x) for x in zip(b.code_insee, b.numero, b.rep, b.nom_voie)]
    b["adresse"] = [f"{n}{' ' + suffixe(r) if suffixe(r) else ''} {v}" for n, r, v in
                    zip(b.numero, b.rep, b.nom_voie)]
    return b


def charger_index():
    ban, bats = charger_ban(), charger_batiments()
    ix = Index(ban, bats)
    bat, d = ix.batiment(ix.pts, RAYON_M)
    ban["bat"], ban["bat_dist"] = bat, d
    ix.adresses_du_bat = {b: list(g) for b, g in ban[ban.bat >= 0].groupby("bat").groups.items()}
    return ix


def hors_secteur(insee, cp):
    """Vrai si la ligne est clairement hors secteur (Grenoble 38100, par exemple)."""
    return pd.Series([pd.notna(c) and not C.dans_secteur(i, c) for i, c in zip(insee, cp)])


def jsonl(nom):
    return pd.read_json(C.RAW / nom, lines=True, dtype=False)


def lire_dvf():
    v = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(C.RAW.glob("dvf-*.csv"))])
    v = v[v.type_local.isin(["Appartement", "Maison"])
          & v.nature_mutation.isin(["Vente", "Adjudication"])].copy()
    lots = [f"lot{i}_numero" for i in range(1, 6)]
    # l'export répète une ligne par type de lot : un logement = parcelle + lots + surface
    v = v.drop_duplicates(["id_mutation", "id_parcelle", *lots, "type_local",
                           "surface_reelle_bati", "nombre_pieces_principales"])
    v = v[~hors_secteur(v.code_commune, v.code_postal).values].reset_index(drop=True)
    v["id_ban"] = [f"{c}_{str(w).zfill(4)}_{entier(n):05d}{'_' + suffixe(s) if suffixe(s) else ''}"
                   if entier(n) and w == w else None for c, w, n, s in
                   zip(v.code_commune, v.adresse_code_voie, v.adresse_numero, v.adresse_suffixe)]
    v["cle"] = [cle(*x) for x in zip(v.code_commune, v.adresse_numero, v.adresse_suffixe,
                                     v.adresse_nom_voie)]
    # empreinte du bien : même parcelle, mêmes lots, même surface = même bien
    v["bien"] = v.id_parcelle + "/" + v[lots].fillna("").agg("-".join, axis=1) + "/" + \
        v.surface_reelle_bati.fillna("")
    return v.rename(columns={"longitude": "lon", "latitude": "lat"})


def main():
    ix = charger_index()
    ban = ix.ban
    bilan, ev = {}, []

    def noter(nom, df, res, via):
        c = pd.Series(np.where(res >= 0, via, "non rattaché")).value_counts().to_dict()
        bilan[nom] = {"lignes": len(df), **{k: int(x) for k, x in c.items()}}

    v = lire_dvf()
    res, via = ix.rattacher(v, v.id_ban, v.cle)
    noter("ventes", v, res, via)
    ev.append(pd.DataFrame({
        "i": res, "via": via, "source": "dvf", "date": v.date_mutation, "ref": v.id_mutation,
        "type": np.where(v.nature_mutation == "Adjudication", "enchere", "vente"),
        "bien": v.bien, "logement": v.type_local, "surface": v.surface_reelle_bati,
        "pieces": v.nombre_pieces_principales, "prix": v.valeur_fonciere}))

    for nom, fic, ref, jour, classe in (
            ("dpe", "dpe.jsonl", "numero_dpe", "date_etablissement_dpe", "etiquette_dpe"),
            ("audits", "audit.jsonl", "n_audit", "date_etablissement_audit", None)):
        d = jsonl(fic)
        d = d[~hors_secteur(d.code_insee_ban, d.code_postal_ban).values]
        d = d.drop_duplicates(ref).reset_index(drop=True)
        geo = d._geopoint.str.split(",", expand=True).astype(float)
        d["lat"], d["lon"] = geo[0], geo[1]
        parts = [decouper(re.split(r"\s\d{5}\s", str(a))[0]) for a in d.adresse_ban]
        cles = [cle(i, *p) for i, p in zip(d.code_insee_ban, parts)]
        # sans numéro, le point est le milieu de la rue : la distance n'aurait aucun sens
        sans_num = np.array([p[0] is None for p in parts])
        d.loc[sans_num, ["lon", "lat"]] = np.nan
        res, via = ix.rattacher(d, d.identifiant_ban, cles)
        noter(nom, d, res, via)
        ev.append(pd.DataFrame({
            "i": res, "via": via, "source": nom, "date": d[jour], "ref": d[ref],
            "type": nom, "classe": d[classe] if classe else None,
            "surface": d.surface_habitable_logement,
            "logement": d.type_batiment if "type_batiment" in d else None}))

    b = jsonl("bodacc.jsonl")
    insee = {voie_norme(n): i for i, (n, _) in C.COMMUNES.items()}
    b["insee"] = [insee.get(voie_norme(re.sub(r"(?i)cedex.*|\d+", "", str(x)))) for x in b.ville]
    b = b[[C.dans_secteur(i, c) for i, c in zip(b.insee, b.code_postal)]]
    b = b.reset_index(drop=True)
    cles = []
    for i, n, t, w in zip(b.insee, b.numero, b.type_voie, b.voie):
        num, rep, _ = decouper(n) if n else (None, None, None)
        cles.append(cle(i, num, rep, f"{t or ''} {w or ''}"))
    res, via = ix.rattacher(b, b.get("id_ban"), cles, distance=False)
    noter("sci", b, res, via)
    ev.append(pd.DataFrame({"i": res, "via": via, "source": "bodacc", "date": b.date,
                            "ref": b.id, "type": "sci_" + b.signal}))

    for photo in ("avant", "actuel"):
        r = pd.read_csv(C.RAW / f"rnic-{photo}.csv", dtype=str)
        r = r[~hors_secteur(r.commune, r.code_postal_adresse).values].reset_index(drop=True)
        r["lon"], r["lat"] = pd.to_numeric(r.longitude), pd.to_numeric(r.latitude)
        cles = [cle(i, *decouper(a)) for i, a in zip(r.commune, r.numero_voie_adresse)]
        res, via = ix.rattacher(r, None, cles)
        noter(f"coproprietes_{photo}", r, res, via)
        ev.append(pd.DataFrame({
            "i": res, "via": via, "source": f"rnic_{photo}", "ref": r.numero_immatriculation,
            "type": "copro", "lots": r.nombre_lots_habitation, "mandat": r.mandat_en_cours,
            "aidee": r.copro_aidee, "periode": r.periode_construction}))

    e = pd.concat([x.astype(object) for x in ev], ignore_index=True)
    e = e[e.i >= 0].copy()
    e["id"] = ban.id.values[e.i.astype(int)]
    e.drop(columns="i").to_csv(DATA / "evenements.csv", index=False)

    # Quartier = lieu nommé OSM le plus proche dans la même commune (voir quartiers.py)
    im = ban[["id", "adresse", "code_postal", "code_insee", "nom_commune", "lon", "lat"]].copy()
    a = ban.bat.values
    for col in ("osm", "emprise", "etages", "hauteur", "classe"):
        im[col] = np.where(a >= 0, ix.bats[col].values.astype(object)[a], None)
    im["adresses_bat"] = [len(ix.adresses_du_bat.get(x, [1])) for x in a]
    im.to_csv(DATA / "immeubles.csv", index=False)
    bilan["adresses"] = {"total": len(im), "avec_batiment": int((a >= 0).sum())}
    (DATA / "rattachement.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=1))
    for k, x in bilan.items():
        print(k, x)


if __name__ == "__main__":
    main()
