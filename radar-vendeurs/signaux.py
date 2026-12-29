"""Étape 3 : signaux par immeuble, tels qu'on les connaissait à une date donnée.

DVF paraît avec environ 6 mois de retard : à la date T, seules les ventes signées
jusqu'à T - 6 mois sont connues. Toutes les fenêtres ont une longueur fixe, pour que
les signaux d'apprentissage et ceux d'aujourd'hui soient comparables.
"""
import numpy as np
import pandas as pd

import config as C

DATA = C.RACINE / "data"
RETARD_DVF = pd.DateOffset(months=6)
# Un bailleur qui diagnostique tout son immeuble n'annonce pas une vente : à partir de
# ce nombre de DPE le même jour à la même adresse, ils ne comptent plus comme signal.
DPE_GROUPES = 5

LIBELLES = {
    "taille": "Grand immeuble",
    "copro": "Copropriété immatriculée",
    "ventes_12m": "Ventes récentes",
    "ventes_36m": "Ventes sur 3 ans",
    "reventes": "Bien revendu en moins de 3 ans",
    "encheres": "Vente aux enchères",
    "dpe_3m": "DPE de moins de 3 mois",
    "dpe_36m": "DPE sur 3 ans",
    "passoires": "Passoire F ou G",
    "audits": "Audit énergétique récent",
    "sci": "SCI dissoute, radiée ou cédée",
    "sans_syndic": "Copropriété sans syndic déclaré",
    "aidee": "Copropriété aidée",
    "maison": "Maison individuelle",
}


def charger():
    im = pd.read_csv(DATA / "immeubles.csv", dtype={"id": str, "code_postal": str, "code_insee": str})
    ev = pd.read_csv(DATA / "evenements.csv", dtype=str)
    ev["date"] = pd.to_datetime(ev.date)
    # un immeuble d'habitation = une adresse reliée à un bâtiment non professionnel
    im = im[im.osm.notna()].reset_index(drop=True)
    d = ev[ev.type == "dpe"]
    ev["groupe"] = False
    ev.loc[d.index, "groupe"] = d.groupby(["id", "date"]).ref.transform("size") >= DPE_GROUPES
    return im, ev


def signaux(im, ev, t, photo):
    """Tableau de signaux à la date t ; photo du registre : 'avant' ou 'actuel'."""
    t = pd.Timestamp(t)
    connu = t - RETARD_DVF

    def compte(e):
        return im.id.map(e.groupby("id").size()).fillna(0).values

    def entre(e, debut, fin):
        return e[(e.date > debut) & (e.date <= fin)]

    mois = lambda n: pd.DateOffset(months=n)
    v = ev[ev.source == "dvf"]
    v36 = entre(v, connu - mois(36), connu)
    d = ev[(ev.type == "dpe") & ~ev.groupe]
    d36 = entre(d, t - mois(36), t)
    r = ev[ev.source == f"rnic_{photo}"].copy()
    r["lots"] = pd.to_numeric(r.lots).fillna(0)
    lots = im.id.map(r.groupby("id").lots.sum()).fillna(0)

    # deux ventes du même bien (parcelle + lots + surface) à des dates différentes
    revendus = (v36[v36.bien.notna()].drop_duplicates(["id", "bien", "date"])
                .groupby(["id", "bien"]).size())
    revendus = revendus[revendus > 1].reset_index()

    # taille : lots d'habitation du registre, sinon estimation au sol x étages / 70 m²
    maison = im.classe.isin(["house", "detached", "semidetached_house", "terrace"])
    etages = im.etages.fillna(pd.Series(np.where(maison, 2, 3), index=im.index))
    estime = (im.emprise.astype(float) * etages * .8 / 70 / im.adresses_bat).clip(1, 200)
    estime = estime.where(~maison, 1)
    # jamais moins que le nombre de biens différents déjà vus en vente
    vus = im.id.map(v36.groupby("id").bien.nunique()).fillna(1)
    logements = np.maximum(lots.where(lots > 0, estime), vus)

    x = pd.DataFrame({
        "taille": np.log1p(logements),
        "maison": (maison & (lots == 0)).astype(float),
        "copro": (lots > 0).astype(float),
        "ventes_12m": np.log1p(compte(entre(v, connu - mois(12), connu))),
        "ventes_36m": np.log1p(compte(v36)),
        "reventes": np.log1p(compte(revendus)),
        "encheres": np.log1p(compte(v36[v36.type == "enchere"])),
        "dpe_3m": np.log1p(compte(entre(d, t - mois(3), t))),
        "dpe_36m": np.log1p(compte(d36)),
        "passoires": np.log1p(compte(d36[d36.classe.isin(["F", "G"])])),
        "audits": np.log1p(compte(entre(ev[ev.type == "audits"], t - mois(12), t))),
        "sci": np.log1p(compte(entre(ev[ev.source == "bodacc"], t - mois(24), t))),
        "sans_syndic": compte(r[r.mandat.fillna("").str.contains("Pas de mandat|sans successeur")]).clip(0, 1),
        "aidee": compte(r[r.aidee.fillna("").str.lower() == "oui"]).clip(0, 1),
    }).set_index(pd.Index(im.id))
    return x, logements.round().astype(int).values


def vendus(im, ev, debut, fin):
    v = ev[(ev.source == "dvf") & (ev.date >= debut) & (ev.date <= fin)]
    return im.id.isin(set(v.id)).astype(int).values
