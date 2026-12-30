"""Réglages du radar vendeurs : secteur, sources, dates."""
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent
RAW = RACINE / "data" / "raw"

# Secteur : code INSEE -> (nom, codes postaux retenus ; None = toute la commune).
# Meylan est en 38240 ; 38700 couvre Corenc et La Tronche.
# Pour ajouter le sud de Grenoble : {"38000", "38100"}.
COMMUNES = {
    "38185": ("Grenoble", {"38000"}),
    "38229": ("Meylan", None),
    "38126": ("Corenc", None),
    "38516": ("La Tronche", None),
    "38397": ("Saint-Ismier", None),
}

# Codes postaux du secteur, pour les sources sans code INSEE (BODACC).
CODES_POSTAUX = {"38000", "38240", "38700", "38330"}


def dans_secteur(insee, code_postal):
    c = COMMUNES.get(str(insee))
    return bool(c) and (c[1] is None or str(code_postal)[:5] in c[1])


# Année cible de l'apprentissage : l'année civile précédente.
ANNEE_CIBLE = date.today().year - 1

BAN_URL = "https://adresse.data.gouv.fr/data/ban/adresses/latest/csv/adresses-38.csv.gz"
DATAGOUV_API = "https://www.data.gouv.fr/api/1/datasets/{}/"
DVF_DATASET = "5cc1b94a634f4165e96436c1"
RNIC_DATASET = "62da71c068871f4c54258c7c"
RNIC_QUOTIDIEN = "3ea8e2c3-0038-464a-b17e-cd5c91f65ce2"
ADEME = "https://data.ademe.fr/data-fair/api/v1/datasets"
DPE_DATASET = "dpe03existant"
AUDIT_DATASET = "audit-opendata"
BODACC = ("https://bodacc-datadila.opendatasoft.com/api/explore/v2.1/catalog/"
          "datasets/annonces-commerciales/exports/jsonl")
OVERPASS = "https://overpass-api.de/api/interpreter"
RECHERCHE = "https://recherche-entreprises.api.gouv.fr/search"
# Secours si Overpass ne répond pas : Overture Maps redistribue OSM (ODbL).
OVERTURE = "https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/"
EMPRISE = (5.67, 45.14, 5.90, 45.30)  # ouest, sud, est, nord

# Quartiers de prospection : (commune, nom, lieux OSM qui le composent), d'ouest en est.
QUARTIERS = [
    ("38185", "Europole - Esplanade - Presqu'île", ["Arago", "Le Clos des Fleurs", "Martyrs", "Polygone Scientifique"]),
    ("38185", "Bouchayer-Viallet - Vallier", ["Bouchayer-Viallet", "Résidence Porte de l'Ouest"]),
    ("38185", "Berriat - Saint-Bruno", ["Berriat Saint-Bruno"]),
    ("38185", "Estacade - Gares", ["L'Estacade"]),
    ("38185", "L'Aigle - Jaurès", ["L'Aigle", "Eaux-Claires"]),
    ("38185", "Championnet - Gambetta", ["Championnet"]),
    ("38185", "Préfecture - Albert 1er", ["Préfecture"]),
    ("38185", "Hypercentre - Saint-Laurent", ["Secteur 2", "Notre-Dame", "Saint-Jean"]),
    ("38185", "Île Verte - Mutualité", ["Petite Tronche", "Mutualité"]),
    ("38516", "La Tronche plaine", ["Petite Tronche", "Le Péage", "Grande Tronche", "Les Taillées", "L'Île d'Amour"]),
    ("38516", "La Tronche coteau", ["Noyarey", "Le Gorget", "Maubec", "Parc de la Croix-de-Montfleury", "Chantemerle"]),
    ("38126", "Corenc Montfleury", ["Parc de la Croix-de-Montfleury", "Les Ayguinards", "La Revirée"]),
    ("38126", "Corenc village", ["Bouqueron", "Les Batonnières", "Les Jaux", "Le Mollard", "Clos Saint-Germain", "Le Bachais", "Bâtonnière"]),
    ("38229", "Meylan bas - Plaine Fleurie", ["L'Île d'Amour", "Les Ayguinards", "La Revirée", "Grand Pré"]),
    ("38229", "Meylan haut", ["Le Bachais", "Billerey", "Le Mollard", "Clos Saint-Germain"]),
    ("38229", "Meylan Béalières - Charlaix", ["Les Béalières", "Charlaix", "Bas Charlaix", "Champ Carré", "Lotissement les 3 Massifs"]),
    ("38397", "Saint-Ismier centre - plaine", ["Le Fangeat", "La Bâtie", "Les Semaises - Le Bas"]),
    ("38397", "Saint-Ismier haut - Manival", ["Les Massons", "Les Chevalières"]),
]

ADRESSES_PAR_LISTE = 25
# Places garanties par commune : sans elles, les tours de Grenoble prendraient tout.
PLACES = {"38185": 15, "38229": 3, "38397": 3, "38126": 2, "38516": 2}
SEMAINES_DE_REPOS = 8
