---
name: ig-human
description: >-
  Retire les traces de machine d'un texte (tirets longs, mots passe-partout de
  l'IA, caractères invisibles) et le note sur cinq contrôles avant qu'il parte.
  À utiliser dès qu'un texte doit sonner humain, quand l'utilisateur dit
  « humanise », « ça fait IA », « enlève les tirets », « on dirait ChatGPT »,
  et avant de lui montrer une légende, un script, un commentaire, une réponse
  ou un message.
---

# ig-human

Deux outils vivent dans ce dossier et ils tournent vraiment :

```bash
python3 humanize.py brouillon.txt --report     # nettoie et montre les changements
python3 detect.py brouillon.txt                 # note, cinq contrôles
python3 detect.py avant.txt apres.txt           # montre l'écart
```

Ils lisent `slop_fr.json` : les mots et formules passe-partout du français, avec
leur remplacement simple, les caractères invisibles et les tournures suspectes.
Ce fichier est fait pour être modifié : si l'utilisateur emploie vraiment un mot
que la liste retire, enlève-le de la liste. Pour un texte en anglais, mets
`IG_LANG=en` devant la commande : ils liront `slop.json`.

## Pourquoi ça compte encore plus sur Instagram

Une légende est courte et un script se dit à voix haute. Une phrase artificielle
prend beaucoup de place dans 600 caractères, et une phrase que personne ne
dirait s'entend dès la première prise. Le risque n'est pas un détecteur : c'est
quelqu'un qui passe son chemin parce que ça sonne comme une marque.

## Ce qui est corrigé tout seul

1. **Les caractères invisibles** : espaces de largeur nulle, traits d'union
   conditionnels, marques d'ordre, étiquettes Unicode. Un clavier n'en produit
   pas.
2. **La typographie** : tiret long en virgule, guillemets courbes, points de
   suspension, puces, puis la ponctuation orpheline que ça laisse.
3. **Le vocabulaire passe-partout** : « dans un monde en constante évolution »,
   « véritable levier », « n'hésite pas à », « plongeons dans », et le bloc
   Instagram : « arrête de scroller », « dans cette vidéo », « abonne-toi pour
   plus ».

## Ce qui est signalé, pas corrigé

Changer la forme d'une phrase demande du jugement :

- « Ce n'est pas seulement X, c'est Y »
- les énumérations par trois
- la question d'un mot : « Le résultat ? »
- le préambule : « dans cette vidéo je vais te montrer »
- les listes à emojis, trois mots criés de suite, les murs de hashtags

Cette liste est pour toi : réécris chaque ligne à la main en gardant le sens,
puis relance `detect.py`. C'est ce qui fait passer la note.

## Les cinq contrôles

| contrôle | ce qu'il mesure | une machine donne |
| --- | --- | --- |
| RYTHME | la variété des longueurs de phrases | des phrases toutes pareilles |
| CONCRET | chiffres, noms, concret pour 100 mots | des idées abstraites |
| MOTS FAITS | mots passe-partout pour 100 mots | du vocabulaire tout fait |
| TYPOGRAPHIE | invisibles, tirets longs, guillemets courbes | une typographie parfaite |
| VOIX | mots parlés, personnes, tournures | aucun mot parlé |

La note finale mélange la moyenne (60 %) et **le contrôle le plus faible**
(40 %). BON demande 70 au total et aucun contrôle sous 55.

## À dire honnêtement

Ce sont cinq calculs locaux, inspirés de ce que regardent les détecteurs
publics. Tout reste sur l'ordinateur. Ils **ne sont pas** GPTZero ni un autre
service et ne promettent pas leur verdict. Ne dis jamais à l'utilisateur que
son texte est indétectable.

## L'ordre

1. `humanize.py brouillon.txt -o propre.txt --report`
2. Lis les signalements, réécris ces lignes.
3. `detect.py brouillon.txt propre.txt` pour l'avant et l'après.
4. Si ce n'est pas BON, corrige le contrôle le plus faible et recommence. Deux
   passages, c'est normal. Cinq, c'est que le brouillon est à refaire.
5. Montre le texte nettoyé **et** la note. Jamais la note seule.
