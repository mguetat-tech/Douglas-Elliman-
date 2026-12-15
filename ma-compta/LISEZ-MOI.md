# Ma compta — LISEZ-MOI

Une petite appli de comptabilité pour **une seule entreprise : la vôtre**.
Elle tourne **sur votre ordinateur** et s'ouvre dans **Chrome**.
Aucun compte en ligne, aucun service extérieur, aucune connexion à votre banque.

---

## 1. Installer (une seule fois)

Il faut **Node.js**, un logiciel gratuit qui fait tourner l'appli.

1. Allez sur **https://nodejs.org** et téléchargez la version marquée **« LTS »**.
2. Ouvrez le fichier téléchargé et cliquez sur « Suivant » / « Continuer » jusqu'au bout.
3. C'est tout. Rien d'autre à installer.

Pour vérifier : ouvrez le **Terminal** (Mac) ou l'**Invite de commandes** (Windows), tapez `node --version` puis Entrée.
Un numéro du genre `v22.x.x` doit s'afficher.

## 2. Démarrer l'appli

**Le plus simple : double-cliquez sur le fichier de démarrage** dans le dossier `ma-compta`.

- Sur Mac : `Demarrer Ma Compta (Mac).command`
  (la toute première fois, faites clic droit → « Ouvrir » → « Ouvrir » si le Mac affiche un avertissement).
- Sur Windows : `Demarrer Ma Compta (Windows).bat`

**Ou bien avec une seule commande**, tapée dans le Terminal depuis le dossier `ma-compta` :

```
node server.js
```

Chrome s'ouvre tout seul. Sinon, ouvrez Chrome à l'adresse :

> **http://localhost:3210**

Laissez la petite fenêtre noire ouverte pendant que vous travaillez. Pour arrêter : fermez-la.

## 3. Les onglets

| Onglet | À quoi il sert |
|---|---|
| **Trésorerie** | Votre solde, la courbe jour après jour, les factures clients pas encore payées et ce que vous devez. |
| **À pointer** | Les lignes de banque pas encore reliées à une facture, avec les factures proposées. |
| **Banque** | Le bouton **« Importer mon relevé »** et la liste de toutes vos opérations. |
| **Factures** | Ajouter une facture à la main, importer un fichier CSV, marquer payée / non payée. |
| **Sauvegarde et réglages** | Exports pour l'expert-comptable, sauvegardes, solde de départ, données d'exemple. |

### Importer le relevé de la banque
Dans l'espace en ligne de votre banque, exportez vos opérations au format **CSV** (parfois appelé « Excel » ou « tableur »).
Dans l'onglet **Banque**, cliquez sur **« Importer mon relevé »** et choisissez le fichier.
L'appli trouve toute seule les colonnes date, libellé et montant (ou débit / crédit), et vous dit lesquelles elle a lues.
**Vous pouvez réimporter le même fichier (ou un fichier qui chevauche le précédent) : aucune ligne n'est jamais créée deux fois.**

### Pointer
Dans **À pointer**, chaque ligne de banque affiche les factures qui collent (même montant, nom dans le libellé, date proche),
avec une indication : *Très probable*, *Probable* ou *Possible*.

- **Pointer** : relie la ligne à la facture, et la facture passe en « payée ».
- **À vérifier** : met la ligne de côté quand vous avez un doute.
- **Sans facture (frais, chèque…)** : pour les frais bancaires, etc.
- **Note** : sous chaque ligne, écrivez une précision (ex. « remboursement compte courant ») puis **Enregistrer la note**.
  Dans l'onglet **Banque**, bouton **Ajouter une note** / **Modifier la note**. La recherche trouve aussi les notes,
  et l'export de la banque pour l'expert-comptable contient une colonne « Note ». Vider le champ efface la note.
- Une erreur ? Onglet **Banque** → bouton **Dépointer**.

### Importer des factures (CSV)
Colonnes reconnues : `Type` (client / fournisseur), `Numéro`, `Nom`, `Date`, `Montant`, `Payée` (oui / non).
Un exemple est fourni : `exemples/exemple-factures.csv`.

## 4. Vos données et vos sauvegardes

- **Toutes vos données sont dans un seul fichier** : `ma-compta/donnees/ma-compta.json`.
- **Copie de sauvegarde automatique** dans `ma-compta/sauvegardes/` : à chaque démarrage, toutes les 15 minutes
  d'utilisation et à l'arrêt. Les 60 dernières copies sont gardées.
- Conseil : copiez de temps en temps le dossier `sauvegardes` sur une clé USB.

**Restaurer une sauvegarde** : arrêtez l'appli, copiez le fichier voulu de `sauvegardes/` dans `donnees/`,
renommez-le `ma-compta.json` (en remplaçant l'ancien), puis redémarrez.

**Pour l'expert-comptable** : onglet *Sauvegarde et réglages* → **Exporter la banque (CSV)** et **Exporter les factures (CSV)**.
Les fichiers s'ouvrent directement dans Excel.

## 5. Données d'exemple

Au premier démarrage, l'appli contient des **données inventées** (Client A, Client B, Papeterie X…) pour essayer sans risque.
Un relevé de test est aussi créé : `exemples/exemple-releve-banque.csv`. Importez-le deux fois : la deuxième fois,
aucune ligne n'est ajoutée.

Quand vous êtes prêt : bouton **« Effacer les données d'exemple »** (bandeau jaune en haut, ou onglet *Sauvegarde et réglages*).
Vos vraies données ne sont pas touchées.

Pensez ensuite à régler le **solde de départ** (onglet *Sauvegarde et réglages* → « Recaler le solde »)
pour que la courbe corresponde à votre vrai compte.

## 6. En cas de souci

| Problème | Solution |
|---|---|
| « node n'est pas reconnu » | Node.js n'est pas installé : voir l'étape 1. |
| Chrome affiche « Ce site est inaccessible » | La fenêtre noire a été fermée : relancez l'appli. |
| « Ma compta est déjà ouverte » | Elle tourne déjà : ouvrez simplement http://localhost:3210 |
| Une colonne de la banque est mal lue | Envoyez un extrait du fichier (sans données sensibles) pour adapter l'appli. |

## 7. Avec Claude dans Chrome

Tous les boutons portent un nom clair (« Importer mon relevé », « Pointer », « À vérifier », « Exporter la banque (CSV) »…),
et chaque bouton « Pointer » indique la ligne et la facture concernées. Claude dans Chrome peut donc s'en servir pour vous.
