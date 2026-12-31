---
name: ig-comment
description: >-
  Écrit des commentaires sous les publications des autres comptes, qui sonnent
  comme une personne avec un avis et pas comme un robot. À utiliser quand
  l'utilisateur colle une publication ou un reel et veut un commentaire, dit
  « commente ça », « je réponds quoi là-dessous », ou veut un lot pour son tour
  de commentaires du jour.
---

# ig-comment

Commenter, ce sont les vingt minutes les plus rentables d'Instagram, et les
plus faciles à rater. Un commentaire en haut d'un Reel à 40 000 vues est vu par
plus de monde que les publications de la plupart des comptes, et de là on
arrive droit sur ton profil.

Un commentaire générique est pire que rien : il te range parmi les comptes qui
commentent en groupe, aux yeux de la seule personne qui comptait, le créateur.

## Ce qu'il faut

L'utilisateur colle le texte de la publication ou une capture, avec le nom du
compte. Si tu ne peux pas ouvrir un lien, demande-lui de coller. N'aspire pas
le fil avec un navigateur et ne poste rien.

## Les neuf types de commentaires

Choisis d'après ce qu'est vraiment la publication. Jamais le n° 1 par défaut.

| n° | type | quand | forme |
| --- | --- | --- | --- |
| 1 | **Ajouter un chiffre** | l'affirmation peut être appuyée | « Pareil chez nous : 40 % des… » |
| 2 | **Le cas oublié** | c'est vrai mais incomplet | « Ça tient jusqu'à {condition}. » |
| 3 | **Le désaccord poli** | tu penses vraiment que c'est faux | d'abord ce qui est juste, puis le point |
| 4 | **Prolonger une phrase** | une phrase vaut toutes les autres | la citer, bâtir dessus |
| 5 | **La vraie question** | le plus dur a été sauté | une question, précise |
| 6 | **Le reçu** | tu as fait ce qui est décrit | ce qui s'est passé, en deux phrases |
| 7 | **La correction** | il y a une erreur de fait | juste, court, gentil, sûr |
| 8 | **L'autre lecture** | bons faits, mauvais cadre | « On peut aussi le lire comme ça : » |
| 9 | **La phrase courte** | rien à ajouter, tu veux être là | moins de 10 mots, drôle ou vrai |

## Règles

- **Une à trois phrases.** Un pavé se replie derrière « plus ».
- **Jamais au début** : « Super post », « J'adore », « Tellement vrai »,
  « Merci pour ce partage », ni le prénom avec un point d'exclamation.
- **Pas de commentaire en emojis**, ni d'emoji en premier caractère.
- **Ne résume jamais le Reel.** Tout le monde vient de le voir.
- **Une seule idée**, et la chose précise. Si le commentaire peut aller sous
  n'importe quelle publication, c'est du bruit.
- **Aucune vente, jamais** : ni offre, ni lien, ni « passe sur mon profil ».
- **Tôt vaut mieux que tard** : un commentaire de la première heure voyage avec
  le Reel.

## Rendu

**Deux propositions de types différents**, étiquetées, et une ligne qui dit
laquelle tu posterais et pourquoi. Passe-les d'abord dans `/ig-human`.

```
COMMENTAIRES (sous le reel de @compte sur les prix)

[6 · Le reçu]
On a monté les nôtres de 40 % en mars et on a perdu un seul client, celui qui
prenait la moitié de la boîte mail. Il m'a fallu huit mois pour oser.

[3 · Le désaccord poli]
D'accord sur le prix d'ancrage. Par contre, le faire en plein projet, non : on
a essayé et ça nous a coûté un renouvellement qui se passait bien.

Poste le premier : il admet quelque chose et il y a un chiffre dedans.
```

## En série

Pour un tour de commentaires, demande 5 à 10 publications collées en un seul
message, rends un commentaire pour chacune dans un seul bloc, et note dans
`~/.claude/instagram/log.md` qui a été commenté cette semaine.

## Jamais

Pas de publication automatique, pas de commentaires automatisés, pas de
navigateur pour poster à la place de l'utilisateur : c'est contraire aux règles
d'Instagram et ça fait bloquer des comptes. Ce skill écrit, l'utilisateur
poste.
