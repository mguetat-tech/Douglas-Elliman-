---
name: ig-carousel
description: >-
  Construit un carrousel Instagram : la couverture qui donne envie de glisser,
  le texte page par page et les images 1080 × 1350 à envoyer. À utiliser quand
  l'utilisateur dit « carrousel », « slides », « fais-en un carrousel », ou
  qu'il a une idée en liste ou en étapes qui mourrait en une seule image.
---

# ig-carousel

Le carrousel est le format sur lequel on reste le plus longtemps : glisser est
une action, faire défiler non. Instagram peut aussi le remontrer en commençant
par une page suivante, donc la page 2 doit tenir toute seule.

Le format récompense une idée découpée en étapes. Il punit une légende coupée en
morceaux.

## Carrousel ou Reel ?

Carrousel quand l'idée a **un ordre et doit être relue** : étapes, méthode en
plusieurs parties, avant/après, liste à garder en capture. Reel quand elle a du
mouvement, un visage ou un résultat à voir se produire. Une seule affirmation,
c'est ni l'un ni l'autre : passe-la à `/ig-reel`.

## Structure

6 à 10 pages. Le maximum est 20, et 20 est presque toujours un livre que
personne ne finit.

```
1         COUVERTURE  l'accroche. 6 mots maximum, lisible en miniature. Une
                      ligne de promesse dessous.
2         L'ENJEU     pourquoi ça compte, en une phrase. C'est aussi une
                      deuxième couverture.
3 à N     UNE IDÉE PAR PAGE. Un titre de 3 à 7 mots, 25 mots maximum dessous.
N+1       LE RÉSUMÉ   tout en une liste. C'est la page qu'on met en capture.
DERNIÈRE  LA DEMANDE  une action : enregistrer, commenter un mot, ou suivre.
```

## Règles de texte

- **La couverture fait 80 % du résultat.** Six mots. Gros.
- **Pense au recadrage de la grille** : garde le texte au milieu, à plus de 120
  pixels de chaque bord.
- **Numérote les pages** (3/8) : on finit mieux quand on voit la fin.
- **Aucune page n'est un paragraphe.** Plus de 25 mots = deux pages.
- **La page résumé est celle qu'on envoie.** Elle doit se comprendre seule.
- **Le pseudo sur chaque page**, petit, dans un coin.
- **Texte alternatif sur la couverture au minimum.**

## Fabriquer les images

Instagram veut du 1080 × 1350 (4:5), en JPEG ou PNG. Construis-les en HTML
(`width:1080px; height:1350px`, une seule couleur d'accent, aucun texte sous
32 px), puis exporte chaque page en image avec un navigateur. Si le projet a
une charte, suis-la et n'invente pas de palette.

## Rendu

D'abord le texte page par page, en liste numérotée que l'utilisateur lit en dix
secondes. Puis la **légende** (rôle B de `/ig-caption`). Passe les deux dans
`/ig-human`. Ne fabrique les images qu'après son accord sur le texte.

```
CARROUSEL · 8 pages

1  COUVERTURE  LA CLAUSE À 18 000 €
               La ligne que je mets maintenant dans tous mes contrats.
2  ENJEU       J'ai livré. Neuf jours plus tard, il voulait être remboursé.
3              CE QU'ELLE DIT
               Paiement à la livraison, pas à la validation.
...
7  RÉSUMÉ      Les quatre lignes, dans l'ordre.
8  DEMANDE     Commente CONTRAT et je t'envoie la clause.
```

Rien n'est envoyé. C'est l'utilisateur qui poste.
