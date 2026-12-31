---
name: ig-caption
description: >-
  Écrit la légende Instagram : la ligne qui survit au « … plus », le corps, une
  seule demande, les mots de recherche et cinq hashtags maximum, puis la
  contrôle avant publication. À utiliser quand l'utilisateur dit « écris la
  légende », « je mets quoi en description », qu'il a un reel ou un carrousel
  prêt, ou qu'il pose une question sur les hashtags.
---

# ig-caption

Un outil vit dans ce dossier :

```bash
python3 caption.py legende.txt
python3 caption.py legende.txt --keywords "devis client,tarif agence"
```

Il affiche la légende comme le fil l'affiche : les 125 premiers caractères dans
un cadre, le reste derrière le « plus ». Lis ce cadre avant tout le reste.

## D'abord, choisir le rôle de la légende

**Rôle A : la vidéo a déjà accroché.** Un Reel porte son accroche dans ses deux
premières secondes. La légende n'est pas une deuxième accroche. Son rôle : la
demande, le contexte qui lui donne du sens, et les mots que les gens cherchent.

**Rôle B : la légende est le contenu.** Une photo, une image seule, une
couverture de carrousel. Là, la ligne 1 est l'accroche : concrète, courte,
coupée au bord du vide et pas au milieu d'un mot.

Dis lequel tu écris, et pourquoi.

## La forme

```
Ligne 1     125 caractères visibles. Rôle A : la demande, clairement.
            Rôle B : l'accroche. Jamais un bonjour, un hashtag ou un emoji en
            premier caractère.
Corps       deux à six paragraphes courts, une ligne vide entre chacun. C'est
            ici que vivent les mots de recherche.
La demande  une seule : commenter un mot, enregistrer, ou écrire en DM.
Hashtags    cinq au maximum, sur leur ligne, tout en bas. Ou aucun.
```

La limite est de 2 200 caractères. Une légende de 600 caractères qui tient sa
promesse bat une légende de 1 800.

## Les hashtags, honnêtement

Ce n'est plus un levier de portée. **Instagram a limité les hashtags à cinq par
publication le 18 décembre 2025** (trente avant). Cinq au maximum, précis,
comme des étiquettes de sujet. `#viral`, `#fyp`, `#pourtoi`, `#explore` ne
décrivent rien : à couper.

## Les mots de recherche comptent plus

La recherche d'Instagram lit le texte de la légende. L'expression pour laquelle
l'utilisateur veut être trouvé va donc dans une phrase normale : « devis
client » à la troisième ligne, pas `#devisclient` dans un bloc. Demande deux ou
trois expressions et passe-les au contrôle avec `--keywords`.

## Règles

- **Pas de lien dans la légende** : il n'est pas cliquable. Bio ou DM.
- **Une seule demande.** Deux demandes, c'est zéro demande.
- **Le mot-clé se tape facilement** : un mot, sans espace ni emoji, dit aussi à
  voix haute dans la vidéo. « Commente DEVIS » marche. « Commente "le guide des
  devis" » ne marche pas.
- **L'emoji ponctue, il ne décore pas.**
- **Le texte alternatif vaut ses 20 secondes** sur les photos et carrousels.

## La méthode

1. Choisis le rôle A ou B et dis-le.
2. Rédige.
3. Passe `/ig-human` dessus : dans un texte court, le jargon se voit encore plus.
4. Lance `caption.py` avec les mots de recherche. Corrige chaque RATÉ et décide
   à voix haute de chaque À VOIR.
5. Rends le bloc à copier, puis le reçu :

```
LÉGENDE PRÊTE
rôle :        A, le reel porte l'accroche
visible :     118 caractères sur 125 avant la coupe
demande :     une, commente DEVIS
hashtags :    3
recherche :   « devis client » ligne 3, « tarif agence » ligne 5
contrôle :    BON
```

Rien n'est publié. L'utilisateur colle.
