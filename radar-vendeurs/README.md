# Radar vendeurs

Estime, pour chaque adresse d'habitation de Grenoble (38000), Meylan, Corenc, La Tronche et Saint-Ismier,
la chance qu'au moins un logement s'y vende dans les 12 mois, et dit pourquoi.

```
pip install -r requirements.txt
python3 radar.py                                  # tout, chaque semaine
python3 -m http.server --directory web 8000       # puis ouvrir http://localhost:8000
python3 -m unittest discover -s tests
```

| Étape | Fichier | Produit |
|---|---|---|
| 1. Téléchargement avec reprise | `fetch.py` (`overture.py` en secours d'Overpass) | `data/raw/` |
| 2. Rattachement à l'adresse BAN | `rattacher.py` | `data/immeubles.csv`, `data/evenements.csv` |
| 3. Signaux à une date donnée | `signaux.py` | |
| 4. Test puis score | `score.py` | `data/validation.json`, `data/scores.csv` |
| 5. Page web | `export_web.py`, `web/index.html` | `web/data/` |
| 6. Équipe et listes | `equipe.py`, `equipe.json` | `listes/` |

Secteur, quartiers, taille des listes et semaines de repos : `config.py`.
Négociateurs : `equipe.json`, créé au premier lancement et ignoré par Git (il contient des noms).
Supprimer la clé `quartiers` pour répartir à nouveau.

## Règles à ne pas casser

- **Pas de fuite du futur.** Les signaux sont ceux connus au 1er janvier de l'année cible ;
  DVF est coupé 6 mois plus tôt, son délai de parution ; le registre des copropriétés est
  celui de fin d'année précédente. `tests/test_radar.py` le vérifie.
- **Barre de qualité.** Sous AUC 0,70 ou x2 pour le top 10 %, aucun score n'est écrit.
- **Aucun nom conservé.** Les noms (dirigeants, SCI, syndics) sont retirés au téléchargement ; le
  fichier brut du registre des copropriétés, qui en contient, est effacé dès qu'il est filtré.
- **Rien de tout cela sur le site public.** `data/`, `listes/`, `web/data/` et `equipe.json` sont
  ignorés par Git, et le dossier est retiré de la publication Netlify. Ce dépôt est public.
- **Garder `data/historique_listes.csv`** d'une semaine à l'autre : sans lui, pas de rotation.

## Limites connues

- L'ADEME retire les DPE remplacés : les signaux DPE du passé sont un peu sous-estimés.
- L'adresse d'une SCI est celle de son siège, pas forcément celle de son bien.
- Le BODACC ne publie pas les cessions de parts de SCI : « cédée » ne couvre que les ventes publiées.
- Nombre de logements et hauteur sont estimés quand registre et OSM ne les donnent pas.
- 5 DPE ou plus le même jour à la même adresse sont tenus pour une campagne de bailleur et ignorés.
- La conversion des réponses Overpass n'est testée que sur un exemple fictif : le serveur
  refusait la connexion lors de la mise au point, les bâtiments viennent d'Overture Maps.

Sources : BAN, DVF (DGFiP, Etalab), Anah, DILA, Recherche d'entreprises (Licence Ouverte),
ADEME, OpenStreetMap et Overture Maps (ODbL). DVF interdit l'indexation par les moteurs de recherche.
