#!/usr/bin/env python3
"""Télécharge les sources publiques dans data/raw, une à la fois, avec reprise.

  python3 fetch.py               # ne reprend que ce qui manque ou a échoué
  python3 fetch.py --only dvf    # une seule source
  python3 fetch.py --force       # tout retélécharger

Aucun nom n'est conservé (le registre brut est effacé dès qu'il est filtré) : les champs nominatifs (BODACC, syndics)
sont retirés à la volée, et les fichiers nationaux sont réduits au secteur.
"""
import argparse
import csv
import gzip
import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone

import requests

import config as C

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "radar-immo/1.0"
MANIFESTE = C.RAW / "_manifeste.json"
csv.field_size_limit(10**8)


# ---------- outils ----------

def requete(url, methode="GET", essais=5, **kw):
    """Requête avec nouvelles tentatives sur panne passagère (429, 5xx, réseau)."""
    kw.setdefault("timeout", 180)
    for n in range(essais):
        attente = 2 ** (n + 1)
        try:
            r = SESSION.request(methode, url, **kw)
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                return r
            erreur = f"HTTP {r.status_code}"
            if r.headers.get("Retry-After", "").isdigit():
                attente = min(int(r.headers["Retry-After"]), 120)
        except (requests.ConnectionError, requests.Timeout) as e:
            if "403" in str(e):  # refus du pare-feu : inutile d'insister
                raise
            erreur = type(e).__name__
        if n < essais - 1:
            print(f"    {erreur}, nouvel essai dans {attente} s")
            time.sleep(attente)
    raise RuntimeError(f"{erreur} après {essais} essais : {url.split('?')[0]}")


def telecharger(url, dest, essais=6):
    """Gros fichier : reprend au dernier octet reçu (fichier .part)."""
    part = dest.with_name(dest.name + ".part")
    marque = dest.with_name(dest.name + ".url")
    if part.exists() and (not marque.exists() or marque.read_text() != url):
        part.unlink()  # reste d'une autre version du fichier
    marque.write_text(url)
    for n in range(essais):
        pos = part.stat().st_size if part.exists() else 0
        # identity : la reprise par octets n'a de sens que sans recompression
        entetes = {"Accept-Encoding": "identity"}
        if pos:
            entetes["Range"] = f"bytes={pos}-"
        try:
            with SESSION.get(url, headers=entetes, stream=True, timeout=120) as r:
                if r.status_code == 416:  # déjà complet
                    break
                r.raise_for_status()
                reprise = r.status_code == 206
                attendu = int(r.headers.get("Content-Length") or 0)
                recu = 0
                with open(part, "ab" if reprise else "wb") as f:
                    for bloc in r.iter_content(1 << 16):
                        f.write(bloc)
                        recu += len(bloc)
                if attendu and recu < attendu:
                    raise requests.ConnectionError("transfert coupé")
                break
        except (requests.ConnectionError, requests.Timeout,
                requests.exceptions.ChunkedEncodingError) as e:
            if n == essais - 1 or "403" in str(e):
                raise
            print(f"    {type(e).__name__}, reprise dans {2 ** (n + 1)} s")
            time.sleep(2 ** (n + 1))
    part.replace(dest)
    marque.unlink()
    return dest


def ouvrir(chemin):
    with open(chemin, "rb") as f:
        gz = f.read(2) == b"\x1f\x8b"
    return io.TextIOWrapper(gzip.open(chemin) if gz else open(chemin, "rb"),
                            encoding="utf-8-sig", newline="")


def filtrer_csv(source, dest, garder, colonnes, sep=None):
    """Réduit un CSV national au secteur et aux seules colonnes utiles."""
    n = 0
    tmp = dest.with_name(dest.name + ".tmp")
    with ouvrir(source) as f, open(tmp, "w", newline="", encoding="utf-8") as g:
        if sep is None:
            entete = f.readline()
            sep = max(",;\t|", key=entete.count)
            champs = next(csv.reader([entete], delimiter=sep))
            lecteur = csv.DictReader(f, fieldnames=champs, delimiter=sep)
        else:
            lecteur = csv.DictReader(f, delimiter=sep)
            champs = lecteur.fieldnames
        manque = [c for c in colonnes if c not in champs]
        if manque:
            raise RuntimeError(f"colonnes absentes de {source.name} : {manque} "
                               f"(disponibles : {champs})")
        w = csv.DictWriter(g, colonnes, extrasaction="ignore")
        w.writeheader()
        for ligne in lecteur:
            if garder(ligne):
                w.writerow(ligne)
                n += 1
    if not n:
        raise RuntimeError(f"aucune ligne du secteur dans {source.name}")
    tmp.replace(dest)
    return n


def ecrire_jsonl(lignes, dest):
    tmp = dest.with_name(dest.name + ".tmp")
    n = 0
    with open(tmp, "w", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
            n += 1
    if not n:
        raise RuntimeError(f"aucune ligne pour {dest.name}")
    tmp.replace(dest)
    return n


def ressources(dataset):
    return requete(C.DATAGOUV_API.format(dataset)).json()["resources"]


# ---------- sources ----------

def ban():
    brut = telecharger(C.BAN_URL, C.RAW / "ban-38.csv.gz")
    n = filtrer_csv(brut, C.RAW / "ban.csv",
                    lambda l: C.dans_secteur(l["code_insee"], l["code_postal"]),
                    ["id", "numero", "rep", "nom_voie", "code_postal", "code_insee",
                     "nom_commune", "lon", "lat"], ";")
    brut.unlink()
    return {"lignes": n, "url": C.BAN_URL}


DVF_COLONNES = [
    "id_mutation", "date_mutation", "nature_mutation", "valeur_fonciere",
    "adresse_numero", "adresse_suffixe", "adresse_nom_voie", "adresse_code_voie", "code_postal",
    "code_commune", "id_parcelle", "lot1_numero", "lot2_numero", "lot3_numero",
    "lot4_numero", "lot5_numero", "lot1_surface_carrez", "nombre_lots", "type_local",
    "surface_reelle_bati", "nombre_pieces_principales", "longitude", "latitude"]


def dvf():
    """Un fichier par millésime ; le code postal est filtré au rattachement."""
    fichiers = {}
    for r in ressources(C.DVF_DATASET):
        m = re.search(r"/full-(\d{4}(?:-s[12])?)\.csv\.gz$", r["url"])
        if m:
            fichiers[m[1]] = r["url"]
    if not fichiers:
        raise RuntimeError("aucun millésime DVF trouvé sur data.gouv.fr")
    total = {}
    for an, url in sorted(fichiers.items()):
        dest = C.RAW / f"dvf-{an}.csv"
        marque = C.RAW / f"dvf-{an}.source"
        # le secteur fait partie de la marque : ajouter une commune recharge les ventes
        etat = url + " " + ",".join(sorted(C.COMMUNES))
        if dest.exists() and marque.exists() and marque.read_text() == etat:
            print(f"    {an} : déjà là")
        else:
            brut = telecharger(url, C.RAW / f"full-{an}.csv.gz")
            n = filtrer_csv(brut, dest, lambda l: l["code_commune"] in C.COMMUNES,
                            DVF_COLONNES, ",")
            brut.unlink()
            marque.write_text(etat)
            print(f"    {an} : {n} lignes")
        with open(dest, encoding="utf-8") as f:
            total[an] = sum(1 for _ in f) - 1
    return {"lignes": sum(total.values()), "millesimes": total, "url": fichiers}


def ademe(dataset, dest, voulus, essentiels):
    """API data-fair : lit le schéma réel, puis pagine par commune."""
    base = f"{C.ADEME}/{dataset}"
    schema = {c["key"] for c in requete(base).json()["schema"]}
    manque = [c for c in essentiels if c not in schema]
    if manque:
        raise RuntimeError(f"{dataset} : champs absents {manque} ; schéma : {sorted(schema)}")
    select = ",".join(c for c in voulus if c in schema)

    def lignes():
        for insee in C.COMMUNES:
            url = f"{base}/lines"
            params = {"size": 5000, "select": select, "qs": f'code_insee_ban:"{insee}"'}
            attendu, recu = None, 0
            while url:
                j = requete(url, params=params).json()
                attendu = j.get("total") if attendu is None else attendu
                recu += len(j["results"])
                yield from j["results"]
                url, params = j.get("next"), None
                if not j["results"]:
                    break
            print(f"    {C.COMMUNES[insee][0]} : {recu} / {attendu}")
            if attendu and recu < attendu:
                raise RuntimeError(f"pagination incomplète : {recu}/{attendu}")

    return {"lignes": ecrire_jsonl(lignes(), dest), "url": base,
            "champs_ignores": [c for c in voulus if c not in schema]}


GEO_ADEME = ["identifiant_ban", "adresse_ban", "code_insee_ban", "code_postal_ban",
             "coordonnee_cartographique_x_ban", "coordonnee_cartographique_y_ban",
             "score_ban", "statut_geocodage", "_geopoint"]


def dpe():
    return ademe(C.DPE_DATASET, C.RAW / "dpe.jsonl", GEO_ADEME + [
        "numero_dpe", "numero_dpe_remplace", "date_etablissement_dpe", "date_reception_dpe",
        "etiquette_dpe", "etiquette_ges", "type_batiment", "typologie_logement",
        "surface_habitable_logement", "periode_construction", "nombre_appartement",
        "numero_immatriculation_copropriete"],
        ["numero_dpe", "date_etablissement_dpe", "etiquette_dpe", "code_insee_ban"])


def audit():
    return ademe(C.AUDIT_DATASET, C.RAW / "audit.jsonl", GEO_ADEME + [
        "numero_audit", "n_audit", "date_etablissement_audit", "date_reception_audit",
        "classe_bilan_dpe", "etiquette_dpe", "type_batiment", "surface_habitable_logement"],
        ["code_insee_ban", "date_etablissement_audit"])


SCI = re.compile(r"soci[ée]t[ée]\s+civile\s+immobili[èe]re|\bSCI\b", re.I)


def objet(v):
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            return {}
    return v or {}


def adresse_bodacc(p):
    ad = p.get("adresseSiegeSocial") or p.get("adressePM") or {}
    if not isinstance(ad, dict) or not ad.get("codePostal"):
        return None
    return {"numero": ad.get("numeroVoie"), "type_voie": ad.get("typeVoie"),
            "voie": ad.get("nomVoie"), "code_postal": str(ad["codePostal"]),
            "ville": ad.get("ville")}


def lire_sci(a):
    """Annonce brute -> (SIREN, adresse ou None, signal ou None) pour une SCI, sinon None."""
    personnes = objet(a.get("listepersonnes")).get("personne") or []
    for p in personnes if isinstance(personnes, list) else [personnes]:
        if not SCI.search(str(p.get("formeJuridique") or "")):
            continue
        num = p.get("numeroImmatriculation") or {}
        siren = re.sub(r"\D", "", str(num.get("numeroIdentification") or "")
                       if isinstance(num, dict) else "")
        # le texte libre peut contenir des noms : on n'en tire que des indicateurs
        texte = " ".join(json.dumps(objet(a.get(k)), ensure_ascii=False) for k in
                         ("acte", "modificationsgenerales", "jugement")).lower()
        famille, signal = a.get("familleavis"), None
        if famille == "radiation":
            signal = "radiation"
        elif famille == "vente":
            signal = "cession"
        elif "dissolution" in texte or "liquidation" in texte:
            signal = "dissolution"
        return siren, adresse_bodacc(p), signal
    return None


def siege_par_siren(siren):
    """Adresse du siège (API publique Recherche d'entreprises). Aucun nom conservé."""
    time.sleep(0.8)  # 5 fils : environ 5 requêtes/s, sous la limite de 7
    for r in requete(C.RECHERCHE, params={"q": siren}).json().get("results", []):
        s = r.get("siege") or {}
        if r.get("siren") == siren and s.get("code_postal") and \
                s.get("statut_diffusion_etablissement", "O") == "O":
            return {"numero": s.get("numero_voie"), "type_voie": s.get("type_voie"),
                    "voie": s.get("libelle_voie"), "code_postal": s["code_postal"],
                    "ville": s.get("libelle_commune"), "id_ban": s.get("geo_id")}
    return None


def bodacc():
    """SCI dissoutes, radiées ou cédées. Beaucoup d'avis de dissolution n'ont pas
    d'adresse : on la retrouve par le SIREN, gardé en mémoire et jamais écrit."""
    familles = "'radiation','modification','vente','collective','dpc','creation','immatriculation'"
    annees = range(C.ANNEE_CIBLE - 3, date.today().year + 1)

    def une_annee(an):
        where = (f"numerodepartement='38' and familleavis in ({familles}) and "
                 f"dateparution>=date'{an}-01-01' and dateparution<=date'{an}-12-31'")
        r = requete(C.BODACC, params={"where": where, "select":
                    "id,dateparution,familleavis,listepersonnes,acte,modificationsgenerales,jugement"},
                    timeout=600)
        res = []
        for brut in r.content.decode("utf-8").splitlines():
            if brut.strip():
                a = json.loads(brut)
                x = lire_sci(a)
                if x:
                    res.append((a["id"], a["dateparution"], *x))
        return res

    with ThreadPoolExecutor(3) as ex:
        annonces = [x for l in ex.map(une_annee, annees) for x in l]
    connues = {s: ad for _, _, s, ad, _ in annonces if s and ad}
    signaux = [x for x in annonces if x[4]]
    a_chercher = sorted({s for _, _, s, ad, _ in signaux if not ad and len(s) == 9 and s not in connues})
    print(f"    {len(signaux)} signaux de SCI en Isère, {len(a_chercher)} adresses à rechercher")
    with ThreadPoolExecutor(5) as ex:
        connues.update(zip(a_chercher, ex.map(siege_par_siren, a_chercher)))
    lignes, sans = [], 0
    for id_, jour, siren, ad, signal in signaux:
        ad = ad or connues.get(siren)
        if not ad:
            sans += 1
        elif ad["code_postal"] in C.CODES_POSTAUX:
            lignes.append({"id": id_, "date": jour, "signal": signal, **ad})
    print(f"    {sans} signaux sans adresse retrouvée")
    return {"lignes": ecrire_jsonl(lignes, C.RAW / "bodacc.jsonl"), "sans_adresse": sans,
            "url": C.BODACC}


# nom demandé -> variantes selon les millésimes du registre
RNIC_COLONNES = {
    "numero_immatriculation": ["numero_d_immatriculation"],
    "type_syndic": ["type_de_syndic_benevole_professionnel_non_connu"],
    "mandat_en_cours": ["mandat_en_cours_dans_la_copropriete"],
    "date_fin_dernier_mandat": ["date_de_fin_du_dernier_mandat"],
    "numero_voie_adresse": ["numero_et_voie_adresse_de_reference"],
    "code_postal_adresse": ["code_postal_adresse_de_reference"],
    "commune": [],
    "longitude": ["long"], "latitude": ["lat"],
    "nombre_lots_habitation": ["nombre_de_lots_a_usage_d_habitation"],
    "periode_construction": ["periode_de_construction"],
    "copro_aidee": [],
}


def rnic():
    """Photo du jour (pour scorer) et photo de fin d'année N-2 (pour apprendre)."""
    res = ressources(C.RNIC_DATASET)
    veille = C.ANNEE_CIBLE - 1
    avant = [r for r in res if re.search(rf"t4[-_ ]?{veille}", r["title"], re.I)]
    jour = [r for r in res if r["id"] == C.RNIC_QUOTIDIEN]
    if not avant or not jour:
        raise RuntimeError(f"registre T4 {veille} ou photo du jour introuvable")
    info = {}
    for nom, r in (("avant", avant[0]), ("actuel", jour[0])):
        brut = telecharger(r["url"], C.RAW / f"rnic-{nom}.brut.csv")
        with ouvrir(brut) as f:
            entete = f.readline()
            sep = max(",;\t|", key=entete.count)
            champs = next(csv.reader([entete], delimiter=sep))
        # rapproche les intitulés quelle que soit la version (accents, espaces, casse)
        norme = {normaliser(c): c for c in champs}
        reel = {}
        for cible, variantes in RNIC_COLONNES.items():
            c = next((norme[v] for v in [cible, *variantes] if v in norme), None)
            if c is None:
                raise RuntimeError(f"registre {nom} : colonne {cible} absente ; vues : {champs}")
            reel[cible] = c
        dest = C.RAW / f"rnic-{nom}.csv"
        tmp = dest.with_name(dest.name + ".tmp")
        n = 0
        with ouvrir(brut) as f, open(tmp, "w", newline="", encoding="utf-8") as g:
            w = csv.DictWriter(g, list(reel))
            w.writeheader()
            for l in csv.DictReader(f, delimiter=sep):
                if l[reel["commune"]] in C.COMMUNES:
                    w.writerow({k: l[v] for k, v in reel.items()})
                    n += 1
        if not n:
            raise RuntimeError(f"registre {nom} : aucune copropriété du secteur")
        tmp.replace(dest)
        brut.unlink()
        print(f"    {nom} ({r['title']}) : {n} copropriétés")
        info[nom] = {"lignes": n, "url": r["url"]}
    return {"lignes": sum(i["lignes"] for i in info.values()), **info}


def normaliser(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s.replace("’", "'")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:62]


def ecrire_json(objet_, dest):
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_text(json.dumps(objet_, ensure_ascii=False), encoding="utf-8")
    tmp.replace(dest)


def nombre(v):
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)", str(v or ""))
    return float(m[1].replace(",", ".")) if m else None


def overpass(q):
    j = requete(C.OVERPASS, "POST", essais=2, data={"data": q}, timeout=400).json()
    if j.get("remark"):  # Overpass répond 200 même quand il abandonne
        raise RuntimeError(f"Overpass : {j['remark']}")
    if not j["elements"]:
        raise RuntimeError("Overpass : réponse vide")
    return j["elements"]


def batiment_overpass(e):
    """Élément Overpass (out geom) -> Feature GeoJSON, ou None si géométrie inutilisable."""
    t = e.get("tags", {})
    if e["type"] == "way":
        voies = [e.get("geometry") or []]
    else:
        voies = [m.get("geometry") or [] for m in e.get("members", []) if m.get("role") == "outer"]
    anneaux = [[[p["lon"], p["lat"]] for p in v] for v in voies]
    anneaux = [a for a in anneaux if len(a) >= 4 and a[0] == a[-1]]
    if not anneaux:
        return None
    return feature(e["type"][0] + str(e["id"]), t.get("building"), None,
                   nombre(t.get("height")), nombre(t.get("building:levels")),
                   {"type": "MultiPolygon", "coordinates": [[a] for a in anneaux]})


def feature(osm_id, classe, sous_type, hauteur, etages, geom):
    return {"type": "Feature", "geometry": geom, "properties": {
        "osm": osm_id, "classe": classe, "sous_type": sous_type,
        "hauteur": hauteur, "etages": etages}}


def osm_par_overpass():
    o, s, e, n = C.EMPRISE
    bb = f"({s},{o},{n},{e})"
    bat = overpass(f'[out:json][timeout:300];(way["building"]{bb};relation["building"]{bb};);out geom;')
    time.sleep(3)
    lieux = overpass(f'[out:json][timeout:120];node["place"~"^(suburb|quarter|neighbourhood|hamlet)$"]{bb};out;')
    return ([f for f in map(batiment_overpass, bat) if f],
            [{"nom": l["tags"]["name"], "type": l["tags"]["place"], "lon": l["lon"], "lat": l["lat"]}
             for l in lieux if l.get("tags", {}).get("name")], C.OVERPASS)


def osm_par_overture():
    import shapely
    import overture as O
    v = O.derniere_version(requete)
    bat = []
    for l in O.lire(requete, v, "theme=buildings/type=building",
                    ["geometry", "height", "num_floors", "class", "subtype", "sources"]):
        src = [x for x in l["sources"] if not x["property"]]
        if not src or src[0]["dataset"] != "OpenStreetMap":
            continue  # contours déduits par IA (Microsoft) : écartés
        # une hauteur venant d'un autre jeu qu'OSM est une estimation : écartée aussi
        autre = any(x["property"] == "/properties/height" and x["dataset"] != "OpenStreetMap"
                    for x in l["sources"])
        bat.append(feature(src[0]["record_id"].split("@")[0], l["class"], l["subtype"],
                           None if autre else l["height"], l["num_floors"],
                           json.loads(shapely.to_geojson(shapely.from_wkb(l["geometry"])))))
    lieux = []
    for l in O.lire(requete, v, "theme=divisions/type=division",
                    ["geometry", "names", "subtype", "class"]):
        if l["subtype"] in ("macrohood", "neighborhood") or l["class"] == "hamlet":
            p = shapely.from_wkb(l["geometry"])
            lieux.append({"nom": l["names"]["primary"], "type": l["class"] or l["subtype"],
                          "lon": p.x, "lat": p.y})
    return bat, lieux, f"{C.OVERTURE}release/{v}/ (redistribution d'OpenStreetMap)"


def osm():
    """Bâtiments et noms de quartiers : Overpass, sinon Overture Maps."""
    try:
        bat, lieux, url = osm_par_overpass()
    except Exception as e:
        print(f"    Overpass indisponible ({str(e)[:90]}) : secours Overture Maps")
        bat, lieux, url = osm_par_overture()
    if len(bat) < 1000 or not lieux:
        raise RuntimeError(f"réponse trop maigre : {len(bat)} bâtiments, {len(lieux)} lieux")
    ecrire_json({"type": "FeatureCollection", "features": bat}, C.RAW / "batiments.geojson")
    ecrire_json(lieux, C.RAW / "quartiers.json")
    return {"lignes": len(bat), "quartiers": len(lieux), "url": url}


def fond():
    """Rivières et rues d'OSM (via Overture), pour se repérer sur la carte."""
    import shapely
    import overture as O
    v = O.derniere_version(requete)
    f = []
    for l in O.lire(requete, v, "theme=base/type=water", ["geometry", "subtype"]):
        g = shapely.from_wkb(l["geometry"])
        if l["subtype"] in ("river", "lake", "canal", "pond") and "Polygon" in g.geom_type:
            f.append(("eau", None, g))
    for l in O.lire(requete, v, "theme=transportation/type=segment", ["geometry", "class", "names", "subtype"]):
        rang = {"motorway": 1, "trunk": 1, "primary": 2, "secondary": 2, "tertiary": 3,
                "unclassified": 4, "residential": 4, "living_street": 4, "pedestrian": 4}.get(l["class"])
        if l["subtype"] == "road" and rang:
            f.append((f"rue{rang}", (l["names"] or {}).get("primary"), shapely.from_wkb(l["geometry"])))
    o, s, e, n = C.EMPRISE
    cadre = shapely.box(o, s, e, n)
    f = [(t, nom, shapely.intersection(shapely.make_valid(g), cadre)) for t, nom, g in f]
    ecrire_json({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"t": t, **({"n": nom} if nom else {})},
         "geometry": json.loads(shapely.to_geojson(shapely.set_precision(shapely.simplify(g, 2e-5), 1e-5)))}
        for t, nom, g in f if not g.is_empty]}, C.RAW / "fond.geojson")
    return {"lignes": len(f), "url": f"{C.OVERTURE}release/{v}/ (redistribution d'OpenStreetMap)"}


SOURCES = {"ban": ban, "dvf": dvf, "dpe": dpe, "audit": audit,
           "bodacc": bodacc, "rnic": rnic, "osm": osm, "fond": fond}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--only", choices=SOURCES, action="append")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    C.RAW.mkdir(parents=True, exist_ok=True)
    m = json.loads(MANIFESTE.read_text()) if MANIFESTE.exists() else {}
    for nom in a.only or SOURCES:
        if m.get(nom, {}).get("statut") == "ok" and not a.force:
            print(f"[{nom}] déjà fait le {m[nom]['date'][:10]}, {m[nom]['lignes']} lignes")
            continue
        print(f"[{nom}] téléchargement")
        maintenant = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            m[nom] = {"statut": "ok", "date": maintenant, **SOURCES[nom]()}
            print(f"[{nom}] ok, {m[nom]['lignes']} lignes")
        except Exception as e:  # une source en panne ne bloque pas les suivantes
            m[nom] = {"statut": "échec", "date": maintenant, "erreur": str(e)[:1500]}
            print(f"[{nom}] ÉCHEC : {str(e)[:1500]}", file=sys.stderr)
        MANIFESTE.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    rates = [n for n in SOURCES if m.get(n, {}).get("statut") != "ok"]
    if rates:
        print("À reprendre : " + ", ".join(rates) + ". Relancez python3 fetch.py", file=sys.stderr)
    return 1 if rates else 0


if __name__ == "__main__":
    sys.exit(main())
