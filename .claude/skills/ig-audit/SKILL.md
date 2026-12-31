---
name: ig-audit
description: >-
  Fait le bilan de ce que l'utilisateur a déjà posté : quels reels ont vraiment
  marché, pourquoi, et quoi arrêter. À utiliser quand il colle ses statistiques
  ou ses publications et demande « qu'est-ce qui marche », « pourquoi celui-là a
  fait un flop », « lis mes stats », « analyse mon contenu ».
---

# ig-audit

La seule source honnête sur ce qui marche pour un compte, c'est ce compte.
Toutes les règles de tous les guides, celles-ci comprises, sont des hypothèses.
Ses 30 dernières publications sont la preuve.

## Ce qu'il faut

Demande ce que l'utilisateur a sous la main :

- les statistiques par publication : vues, portée, interactions, temps de
  visionnage, enregistrements, partages, abonnements, part de non-abonnés ;
- ou la courbe de rétention de son meilleur et de son pire Reel récents : cette
  capture vaut plus que tout le reste ;
- ou juste les publications et leurs vues, ce qui suffit pour commencer.

Lis aussi `~/.claude/instagram/log.md` : il dit quelle formule a servi.

## Ce qu'il faut vraiment mesurer

Les vues brutes sont le chiffre le moins utile : elles suivent surtout la taille
du compte. Calcule plutôt, en montrant le calcul :

| mesure | calcul | ce que ça dit |
| --- | --- | --- |
| **Multiple** | vues / médiane du compte | un vrai succès ou une journée normale |
| **Portée hors abonnés** | % de la portée | est-ce que ça a voyagé |
| **Tenue à 3 s** | encore là à 3 s / ont commencé | la note de l'accroche |
| **Temps moyen** | dans les statistiques | la note du milieu |
| **Partages / portée** | partages / portée | le signal le plus fort |
| **Abonnements / portée** | abonnements / portée | le profil a-t-il converti |

Classe par multiple et par partages, pas par vues. Un Reel à 4 000 vues et 90
partages bat celui à 60 000 vues et 11 partages.

## Trouver le motif

Les cinq meilleurs et les cinq pires côte à côte :

- **Tenue à 3 s.** Si l'écart est là, c'est l'accroche, et rien d'autre.
- **Formule d'accroche** : quels numéros sont dans les cinq meilleurs ?
- **Format, durée, thème.**
- **A-t-il répondu aux commentaires dans la première heure ?**
- **Jour et heure en dernier**, et seulement si le reste ne montre rien.

Donne la conclusion comme une affirmation, avec sa preuve et ton degré de
certitude. Avec 30 publications, on voit un motif. Avec 6, non.

## La distinction qui fait gagner des mois

**Un Reel avec des vues et sans abonnés n'est pas un Reel raté : c'est un
problème de profil.** Un Reel sans vues est un problème d'accroche. Sépare les
deux avant de conseiller quoi que ce soit. Beaucoup de portée hors abonnés et
peu d'abonnements : laisse les accroches et va voir `/ig-profile`.

## Rendu

```
BILAN · 31 publications · 12 juin - 5 septembre · médiane 4 100 vues

LES 5 MEILLEURES
  18,2×  n° 3  Personne ne te dit   74 600 vues  62 % hors abonnés  71 % à 3 s  128 partages
   6,4×  n° 1  Aveu de coût         26 300 vues  48 % hors abonnés  64 % à 3 s   71 partages

LES 5 PIRES
   0,3×  n° 11 La liste              1 200 vues   9 % hors abonnés  31 % à 3 s    2 partages

CE QUE DISENT LES CHIFFRES
1. Tout se joue à 3 secondes : 66 % en haut, 33 % en bas.
2. Celles où tu avoues une erreur font 8,1× contre 0,9× pour le reste (5 cas).
3. Les listes d'outils font des vues et rien d'autre.
4. Le jour ne montre rien. Arrête d'y penser.

ARRÊTE : les listes.
REFAIS : celles qui ont un prix payé et un chiffre.
```

Passe ensuite les conclusions à `/ig-plan`, puis à `/ig-viral` pour garder les
formules qui marchent sur ce compte précis.
