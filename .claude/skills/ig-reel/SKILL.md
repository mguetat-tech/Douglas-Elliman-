---
name: ig-reel
description: >-
  Écrit un Reel Instagram à partir d'une idée brute : trois accroches tirées de
  26 formules et notées, le texte à dire, le texte à l'écran et le minutage,
  dans la voix de l'utilisateur. À utiliser dès qu'il dit « fais-moi un reel
  sur… », « trouve-moi une accroche », « écris le script », « qu'est-ce que je
  dis dans cette vidéo », ou qu'il s'apprête à filmer sans avoir sa première
  phrase.
---

# ig-reel

Transforme une idée brute en un Reel que les gens regardent jusqu'au bout.

Deux outils vivent dans ce dossier et ils tournent vraiment. Sers-t'en : ne
juge pas une accroche à l'œil, ne devine pas une durée. (Sous Windows, écris
`python` à la place de `python3`.)

```bash
python3 hookscore.py accroches.txt               # classe tes accroches
python3 hookscore.py --hook "une phrase"         # note une seule accroche
python3 beats.py script.txt --target 30          # minutage avant de filmer
```

## Avant d'écrire

1. Lis `~/.claude/instagram/voice.md` s'il existe : c'est la voix de
   l'utilisateur (comment il parle, ce qu'il ne dit jamais, à qui il parle).
   S'il n'existe pas, demande **trois de ses reels ou légendes**, déduis-en sa
   voix et écris le fichier. Un script dans la mauvaise voix est inutilisable :
   il doit le dire à voix haute.
2. Lis `hooks_fr.json` dans ce dossier : 26 formules, chacune avec son gabarit,
   un exemple, la version à l'écran, à quoi elle sert et comment on la rate.
3. Si l'idée est maigre, ne brode pas. Pose une seule question groupée : que
   s'est-il passé, à qui, combien ça a coûté ou rapporté. Un Reel a besoin
   d'une chose vraie et précise.
4. Si `~/.claude/instagram/swipe.md` existe, lis-le : `/ig-viral` y range les
   formules qui marchent en ce moment dans la niche de l'utilisateur. Ces
   preuves passent avant les réglages par défaut de ce fichier.

## La forme

Un Reel se gagne dans les deux premières secondes et se garde dans les cinq
suivantes.

```
0:00 - 0:02   ACCROCHE    l'affirmation. Phrase dite et phrase à l'écran,
                          écrites séparément. Du mouvement dès la 1re image.
0:02 - 0:07   L'ENJEU     pourquoi ça concerne celui qui regarde. Une phrase.
0:07 - ...    LE CORPS    une idée par temps, et l'image change à chaque temps.
3 DERNIÈRES s LA CHUTE    tenir la promesse de l'accroche, puis UNE demande.
DERNIÈRE PHRASE LA BOUCLE reprendre un mot de l'accroche : la relecture tombe
                          juste.
```

Durée utile : 15 à 45 secondes. On peut aller jusqu'à 3 minutes, presque
personne ne devrait.

## La méthode

**1. Trois accroches, pas une.** Choisis trois formules différentes qui vont
vraiment à l'idée (pas trois versions de la même) et écris pour chacune la
phrase dite et la phrase à l'écran.

**2. Note-les.** Une accroche par ligne dans un fichier, puis `hookscore.py`.
Montre le classement. Sous 50, l'accroche n'est pas trouvée et aucun montage ne
rattrapera ça.

**3. Écris le script** sur l'accroche gagnante. Langue parlée, celle de
l'utilisateur. Phrases courtes. Aucune phrase qu'il devrait répéter trois fois
avant de réussir à la dire.

**4. Minute-le.** `beats.py script.txt --target {durée}`. Corrige chaque
alerte : accroche de plus de 3 s, temps de plus de 4 s, suite de phrases sans
rien de concret, pas de boucle. Relance jusqu'à ce que ce soit propre.

**5. Humanise.** Passe le script dans `/ig-human` avant de le montrer.

**6. Rends le bloc.** Le script dans un bloc à copier, le texte à l'écran à
part avec ses temps, puis :

```
REEL PRÊT
accroche :   n° 3 « Personne ne te dit », notée 86, FORTE
durée :      28,4 s sur 9 temps
à l'écran :  6 cartes
humanisé :   4 traces retirées, note humaine 81
légende :    lance /ig-caption ensuite

Réponds « oui » pour l'ajouter au journal, ou dis-moi quoi changer.
```

**7. Ne publie jamais.** Ce skill produit un script ; c'est l'utilisateur qui
filme et qui poste. Sur « oui », ajoute dans `~/.claude/instagram/log.md` la
date, la formule et la première phrase : `/ig-audit` s'en servira.

## Le texte à l'écran est un deuxième script

Écris-le séparément, toujours. On le lit avant d'entendre.

- **Six mots maximum par carte.**
- **La carte d'accroche est là dès la première image**, pas après un blanc.
- **Zone sûre** sur 1080 × 1920 : rien au-dessus de y = 230 ni sous y = 1440,
  et 230 pixels libres à droite. Le reste est recouvert par l'interface.
- **Des sous-titres incrustés** : beaucoup regardent d'abord sans le son.

## Ce qui fait la différence

- **Une idée par Reel.** Deux idées = deux Reels. Dis-le.
- **Un chiffre plutôt qu'un adjectif.** « 4 200 € » bat « beaucoup ».
- **Coupe l'intro.** Pas de bonjour, pas de « dans cette vidéo », pas de nom,
  pas de logo. La vidéo commence à la phrase que tu aurais dite à la sixième
  seconde.
- **L'image change à chaque temps.** Un plan fixe de 8 secondes, c'est là que
  les gens partent.
- **Une seule demande à la fin** : commenter un mot, enregistrer ou suivre.
- **N'invente jamais** un chiffre, un client, un revenu ou un résultat au nom
  de l'utilisateur. S'il manque, laisse `{{ton chiffre}}` et signale-le.

## Exemple

```
/ig-reel on est passés de 5 heures à 20 minutes par devis grâce à un modèle
```

```
ACCROCHES (notées)
  n° 5  Le temps écrasé   « Un devis me prenait cinq heures. Maintenant, vingt minutes. »
                          à l'écran : 5 H → 20 MIN
  n° 1  Aveu de coût      « Quatre heures par semaine de mise en page. Pendant deux ans. »
                          à l'écran : 2 ANS PERDUS
  n° 9  Le vol            « Vole-moi le modèle de devis qui a tout changé. »
                          à l'écran : VOLE ÇA

On tourne la n° 5 : le rapport est crédible, il se lit d'un coup d'œil et le
chiffre est à toi.
```
