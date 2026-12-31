---
name: ig-viral
description: >-
  Va chercher les Reels qui marchent vraiment en ce moment dans la niche de
  l'utilisateur, les classe selon l'écart avec la moyenne de leur propre compte,
  nomme la formule d'accroche de chacun et en fait un fichier d'inspiration prêt
  à tourner. À utiliser quand il dit « trouve les vidéos virales de ma niche »,
  « qu'est-ce qui marche en ce moment », « décortique ce compte », « pourquoi ce
  reel cartonne », ou qu'il demande quoi faire ensuite sans rien pour décider.
---

# ig-viral

Le skill de recherche. Tous les autres écrivent ; celui-ci va voir. Une fois
par mois suffit, une formule dure une saison.

Un outil vit dans ce dossier :

```bash
python3 swipe.py releve.tsv --out ~/.claude/instagram/swipe.md
```

## L'idée qui change tout

**Les vues brutes ne prouvent rien.** Un compte de deux millions d'abonnés qui
fait 400 000 vues a passé un mardi tranquille. Un compte de quatre mille
abonnés qui fait 400 000 vues a trouvé quelque chose, et ça se copie.

Tout est donc classé par **multiple** : les vues divisées par la médiane
récente du compte. Au-dessus de 3×, c'est un signal. Sous 1,5×, c'est une
journée normale, même si le chiffre a l'air énorme.

Prends des comptes à **moins de 10 fois la taille** de celui de l'utilisateur :
une formule qui marche à deux millions d'abonnés marche souvent parce qu'il y a
deux millions d'abonnés.

## Étape 1 : choisir les comptes

Demande 6 à 12 comptes, ou propose-les et fais-les valider :

- **4 directs** : même niche, même offre, un peu devant.
- **4 voisins** : autre niche, même public. C'est là qu'on emprunte des formats
  avant tout le monde.
- **2 à 4 géants** : pour le format seulement, jamais pour le rythme ou le ton.

Demande-lui aussi d'ouvrir ses **enregistrements** Instagram : c'est la
meilleure matière, déjà triée par son goût.

## Étape 2 : aller voir

Sers-toi de l'outil de navigation de la session (navigateur intégré, extension
branchée au Chrome de l'utilisateur), ou demande-lui de coller les données.

**Règles non négociables :**

- **Ne te connecte jamais à Instagram à sa place et ne demande jamais un mot de
  passe.** Si une page demande une connexion, c'est lui qui est connecté.
- **On lit, on n'aspire pas.** Dix comptes, une douzaine de Reels chacun, à
  vitesse humaine. La collecte automatique en masse est contraire aux règles
  d'Instagram et fait bloquer des comptes.
- **On copie la formule, jamais la vidéo.** La forme de l'accroche, la
  structure, la durée, le rythme. Pas leur texte, pas leur voix, pas leur
  montage. Chaque ligne du fichier dit de quel compte elle vient.

**À relever pour chaque Reel :**

| champ | note |
| --- | --- |
| account | le pseudo |
| followers | sur le profil |
| median | regarde les 12 derniers Reels et prends la valeur du milieu |
| views | ce Reel |
| hook | la première phrase, dite ou écrite, mot pour mot |
| à l'écran | la première carte, si elle est différente |
| durée | en secondes |
| demande | ce qu'il demande à la fin |

La médiane est la colonne qui compte. Sans elle, on classe des tailles de
comptes.

**Si Instagram n'en montre pas assez** : les mêmes accroches tournent sur
YouTube Shorts, où les vues sont publiques et sans connexion. C'est une
deuxième source valable.

## Étape 3 : classer

Un fichier séparé par des tabulations, avec cette ligne d'en-tête :

```
account	followers	median	views	hook
@quelquun	48000	11000	412000	personne ne te dit que tes 30 premiers reels vont faire un flop
```

```bash
python3 swipe.py releve.tsv --out ~/.claude/instagram/swipe.md
```

Le script calcule le multiple, nomme la formule (les mêmes 26 que `/ig-reel`),
note chaque accroche et montre ce qui sépare le premier tiers du dernier.

## Étape 4 : dire ce que ça veut dire, prudemment

Trois choses, pas plus :

1. **Les formules surreprésentées** dans le premier tiers, avec leur nombre.
   Deux formules quatre fois chacune sur six comptes : c'est un résultat. Une
   formule deux fois : non.
2. **Ce que le premier tiers a en commun** et que le dernier n'a pas : longueur
   de l'accroche, résultat visible ou non, mouvement dès la première image,
   place de la demande.
3. **Les lignes non classées.** Soit du bruit, soit une formule nouvelle.
   Lis-les une par une, c'est souvent la colonne la plus utile.

Donne la taille de l'échantillon et ta confiance en mots simples. Quarante
Reels sur six comptes permettent une conclusion. Douze, non.

## Étape 5 : en faire quelque chose à tourner

Pour les trois meilleures formules, écris **la version de l'utilisateur** : son
histoire, son chiffre, dans la forme qui marche. Passe chacune à `/ig-reel`
avec la formule déjà choisie. Ne rends jamais « fais un reel comme celui-là » :
rends une phrase qu'il peut dire demain.

## Rendu

```
INSPIRATION · 38 reels · 7 comptes · base : médiane de chaque compte

AU-DESSUS DE 3×
  38,4×  n° 3  Personne ne te dit   @compte_a   412 000  (médiane 10 700)
  11,2×  n° 9  Le vol               @compte_c   180 000  (médiane 16 100)

CE QUI REVIENT
  n° 3 Personne ne te dit : 5 fois dans le premier tiers, 0 dans le dernier
  accroche médiane : 8 mots en haut, 19 en bas

NON CLASSÉS (6)
  Deux ont la même forme : ils s'ouvrent sur un commentaire lu à voix haute.

TA VERSION
  n° 3  « Personne ne te dit que tes 20 premiers devis servent à rater. »
```

Écris le résultat dans `~/.claude/instagram/swipe.md` : `/ig-reel` et
`/ig-plan` le lisent. Après un passage, tout le reste travaille sur les preuves
de l'utilisateur, plus sur des réglages par défaut.

Ce skill ne poste, ne suit, n'aime et n'écrit à personne. Il lit.
