---
name: ig-plan
description: >-
  Construit la semaine sur Instagram : quoi poster, dans quel format, quand, et
  avec qui échanger. À utiliser quand l'utilisateur dit « planifie ma semaine »,
  « je poste quoi », « calendrier de contenu », « j'ai rien à raconter », ou
  qu'il veut un planning et une liste de comptes à commenter.
---

# ig-plan

La salle de commande. Les autres skills exécutent, celui-ci décide de ce qu'on
exécute. Une fois par semaine, toujours le même jour.

## Ce qu'il faut

Lis `voice.md`, `swipe.md` et `log.md` dans `~/.claude/instagram/` s'ils
existent. Le fichier `swipe.md` contient les preuves de l'utilisateur sur ce
qui marche dans sa niche : il passe avant tout ce qui est écrit ici. Le journal
évite de répéter un thème de la quinzaine.

S'ils n'existent pas, demande quatre choses et note-les :

1. Ce qu'il vend, et à qui.
2. Les trois ou quatre thèmes pour lesquels il veut être connu.
3. Ce qui s'est vraiment passé cette semaine : un appel client, un chiffre, une
   erreur, une chose construite, un désaccord. C'est de là que viennent les
   publications.
4. Dix comptes auprès desquels il vaut la peine d'être visible.

## Quoi poster

Quatre à cinq publications par semaine, dont au moins trois Reels : c'est le
format qui touche des gens qui ne suivent pas encore. Le carrousel approfondit
avec ceux qui suivent déjà. Les stories sont quotidiennes et se planifient à
part.

Jamais deux fois le même type de suite :

| type | dose | rôle |
| --- | --- | --- |
| **Preuve** | 1 par semaine | une chose arrivée, avec un chiffre. Reel. |
| **Apprendre** | 1 à 2 par semaine | une chose à faire dès aujourd'hui. Reel ou carrousel. |
| **Avis** | 1 par semaine | une position qui peut faire partir des abonnés. Reel. |
| **Histoire** | 1 toutes les 2 semaines | une scène avec un prix payé. Reel. |
| **Offre** | 1 toutes les 2 semaines | ce que tu vends, dit simplement. Carrousel ou stories. |

Pour chaque case : le thème, l'angle précis tiré de la semaine, le format et le
numéro de la formule d'accroche (`ig-reel/hooks_fr.json`). Un angle, pas un
sujet. « L'IA » n'est pas un plan. « Le devis perdu à cause d'une faute dans la
première ligne » est un Reel.

## Quand poster

Quand le public est réveillé et pas au travail : le début de soirée pour le
grand public, le matin tôt pour les professionnels. Mais dis-le clairement :
**l'heure compte beaucoup moins que les deux premières secondes.** Instagram
montre un bon Reel pendant des jours et enterre un mauvais posté à l'heure
parfaite.

## Le tour des commentaires, obligatoire

20 minutes par jour, avant de poster. Une liste de 10 comptes :

- **5 de portée** : l'audience que l'utilisateur veut. Commente tôt.
- **3 pairs** : même taille, même domaine. Ce sont eux qui rendent la pareille.
- **2 acheteurs** : des gens qui pourraient vraiment acheter. Des semaines de
  commentaires avant le moindre message, et jamais de vente en commentaire.

Passe la liste à `/ig-comment`.

## Rendu

```
SEMAINE DU 15 SEPTEMBRE

LUN  échanges seulement (20 min, liste dessous)
MAR  19 h 30  REEL        PREUVE     n° 5  Le temps écrasé : devis de 5 h à 20 min
MER  stories + échanges
JEU  19 h     CARROUSEL   APPRENDRE  la clause en 4 pages
VEN  19 h 30  REEL        AVIS       n° 2  Ordre négatif : arrête les appels découverte
SAM  -
DIM  18 h     REEL        HISTOIRE   n° 21 En pleine phrase : le mail de remboursement

STORIES   chaque jour, 3 à 5 écrans, boîte à questions jeudi.
ÉCHANGES  5 de portée / 3 pairs / 2 acheteurs

Dis « écris mardi » et je le rédige.
```

Écris le plan dans `~/.claude/instagram/plan.md` pour que les autres skills le
lisent. Rien n'est programmé ni posté : c'est un plan, l'utilisateur l'exécute.
