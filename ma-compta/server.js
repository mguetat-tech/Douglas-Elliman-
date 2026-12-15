'use strict';
// « Ma compta » — petit serveur local. Aucune dépendance, aucune connexion extérieure.
// Démarrage :  node server.js   puis ouvrir http://localhost:3210 dans Chrome.

const http = require('http');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { spawn } = require('child_process');
const O = require('./lib/outils');
const { suggestions } = require('./lib/rapprochement');
const { genererExemples } = require('./lib/exemples');

const PORT = Number(process.env.PORT) || 3210;
const HOTE = '127.0.0.1'; // uniquement cet ordinateur : rien n'est visible depuis le réseau
const ADRESSE = `http://localhost:${PORT}`;
const RACINE = __dirname;
const DOSSIER_DONNEES = path.join(RACINE, 'donnees');
const FICHIER_DONNEES = path.join(DOSSIER_DONNEES, 'ma-compta.json');
const DOSSIER_SAUVEGARDES = path.join(RACINE, 'sauvegardes');
const DOSSIER_EXEMPLES = path.join(RACINE, 'exemples');
const DOSSIER_PUBLIC = path.join(RACINE, 'public');
const NB_SAUVEGARDES_GARDEES = 60;
const INTERVALLE_SAUVEGARDE_MS = 15 * 60 * 1000;

const nouvelId = () => crypto.randomUUID();

// ---------------- Données ----------------

function donneesVides() {
  return {
    version: 1,
    reglages: { nomEntreprise: '', soldeInitial: 0 },
    banque: [],
    factures: [],
    imports: [],
  };
}

let donnees;
let derniereSauvegarde = 0;

function charger() {
  if (!fs.existsSync(FICHIER_DONNEES)) return null;
  const d = JSON.parse(fs.readFileSync(FICHIER_DONNEES, 'utf8'));
  const base = donneesVides();
  return { ...base, ...d, reglages: { ...base.reglages, ...(d.reglages || {}) } };
}

function enregistrer() {
  fs.mkdirSync(DOSSIER_DONNEES, { recursive: true });
  const tmp = FICHIER_DONNEES + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(donnees, null, 2));
  fs.renameSync(tmp, FICHIER_DONNEES); // écriture « tout ou rien » : le fichier n'est jamais à moitié écrit
  if (Date.now() - derniereSauvegarde > INTERVALLE_SAUVEGARDE_MS) sauvegarder();
}

function horodatage() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}_${p(d.getHours())}h${p(d.getMinutes())}m${p(d.getSeconds())}s`;
}

function sauvegarder() {
  if (!fs.existsSync(FICHIER_DONNEES)) return null;
  fs.mkdirSync(DOSSIER_SAUVEGARDES, { recursive: true });
  let nom = `ma-compta_${horodatage()}.json`;
  if (fs.existsSync(path.join(DOSSIER_SAUVEGARDES, nom))) nom = nom.replace('.json', `_${Date.now() % 1000}.json`);
  fs.copyFileSync(FICHIER_DONNEES, path.join(DOSSIER_SAUVEGARDES, nom));
  derniereSauvegarde = Date.now();
  listeSauvegardes().slice(NB_SAUVEGARDES_GARDEES).forEach((f) => {
    try { fs.unlinkSync(path.join(DOSSIER_SAUVEGARDES, f)); } catch (e) { /* rien */ }
  });
  return nom;
}

function listeSauvegardes() {
  if (!fs.existsSync(DOSSIER_SAUVEGARDES)) return [];
  return fs.readdirSync(DOSSIER_SAUVEGARDES).filter((f) => /^ma-compta_.*\.json$/.test(f)).sort().reverse();
}

// ---------------- Exemples ----------------

function chargerExemples() {
  effacerExemples(false);
  const ex = genererExemples(nouvelId);
  ex.banque.forEach((l) => {
    donnees.banque.push({
      id: nouvelId(), ...l, cle: O.cleLigne(l), statut: 'a_pointer', factureId: null,
      importeLe: new Date().toISOString(), exemple: true,
    });
  });
  donnees.factures.push(...ex.factures);
  for (const [numero, libelle] of ex.dejaPointees) {
    const f = donnees.factures.find((x) => x.exemple && x.numero === numero);
    const l = donnees.banque.find((x) => x.exemple && x.libelle === libelle);
    if (f && l) lier(l, f);
  }
  if (!donnees.reglages.soldeInitial) {
    donnees.reglages.soldeInitial = ex.soldeInitial;
    donnees.reglages.soldeInitialExemple = true;
  }
  fs.mkdirSync(DOSSIER_EXEMPLES, { recursive: true });
  fs.writeFileSync(path.join(DOSSIER_EXEMPLES, 'exemple-releve-banque.csv'), ex.releveCSV);
  fs.writeFileSync(path.join(DOSSIER_EXEMPLES, 'exemple-factures.csv'), ex.facturesCSV);
}

function effacerExemples(avecFichiers = true) {
  donnees.banque = donnees.banque.filter((l) => !l.exemple);
  donnees.factures = donnees.factures.filter((f) => !f.exemple);
  // Nettoie les liens vers des éléments disparus.
  const idsFactures = new Set(donnees.factures.map((f) => f.id));
  const idsLignes = new Set(donnees.banque.map((l) => l.id));
  donnees.banque.forEach((l) => {
    if (l.factureId && !idsFactures.has(l.factureId)) { l.factureId = null; l.statut = 'a_pointer'; }
  });
  donnees.factures.forEach((f) => {
    if (f.ligneBanqueId && !idsLignes.has(f.ligneBanqueId)) { f.ligneBanqueId = null; f.payee = false; f.datePaiement = null; }
  });
  if (donnees.reglages.soldeInitialExemple) {
    donnees.reglages.soldeInitial = 0;
    delete donnees.reglages.soldeInitialExemple;
  }
  if (avecFichiers) {
    for (const f of ['exemple-releve-banque.csv', 'exemple-factures.csv']) {
      try { fs.unlinkSync(path.join(DOSSIER_EXEMPLES, f)); } catch (e) { /* rien */ }
    }
  }
}

// ---------------- Règles métier ----------------

function lier(ligne, facture) {
  ligne.factureId = facture.id;
  ligne.statut = 'pointee';
  facture.ligneBanqueId = ligne.id;
  facture.payee = true;
  facture.datePaiement = ligne.date;
}

function delier(ligne) {
  const f = donnees.factures.find((x) => x.id === ligne.factureId);
  if (f) { f.ligneBanqueId = null; f.payee = false; f.datePaiement = null; }
  ligne.factureId = null;
  ligne.statut = 'a_pointer';
}

function importerReleve(nomFichier, contenu) {
  const analyse = O.analyserReleve(contenu);
  const dejaLa = new Map();
  donnees.banque.forEach((l) => dejaLa.set(l.cle, (dejaLa.get(l.cle) || 0) + 1));
  const vues = new Map();
  let ajoutees = 0;
  let dejaPresentes = 0;
  const maintenant = new Date().toISOString();
  for (const l of analyse.lignes) {
    const cle = O.cleLigne(l);
    const n = (vues.get(cle) || 0) + 1;
    vues.set(cle, n);
    // Si le fichier contient 2 fois la même opération (ex. 2 cafés identiques le même jour),
    // on garde les 2 ; mais un 2e import du même fichier n'ajoute rien.
    if (n <= (dejaLa.get(cle) || 0)) { dejaPresentes++; continue; }
    donnees.banque.push({
      id: nouvelId(), date: l.date, libelle: l.libelle, montant: l.montant, cle,
      statut: 'a_pointer', factureId: null, importeLe: maintenant, exemple: false,
    });
    ajoutees++;
  }
  const bilan = {
    date: maintenant, fichier: String(nomFichier || '').slice(0, 200), ajoutees, dejaPresentes,
    ignorees: analyse.ignorees, colonnes: analyse.colonnes,
  };
  donnees.imports.unshift(bilan);
  donnees.imports = donnees.imports.slice(0, 30);
  return bilan;
}

function creerFacture(e) {
  const type = e.type === 'fournisseur' ? 'fournisseur' : (e.type === 'client' ? 'client' : null);
  const date = O.lireDate(e.date);
  const montant = O.lireMontant(e.montant);
  const nom = O.nettoyerTexte(e.nom);
  if (!type) throw new Error('Choisissez « Client » ou « Fournisseur ».');
  if (!nom) throw new Error('Le nom est obligatoire.');
  if (!date) throw new Error('La date est invalide (format attendu : 31/12/2026).');
  if (montant === null || montant === 0) throw new Error('Le montant est invalide (exemple : 1250,00).');
  return {
    id: nouvelId(), type, numero: O.nettoyerTexte(e.numero), nom, date, montant: Math.abs(montant),
    payee: !!e.payee, datePaiement: e.payee ? date : null, ligneBanqueId: null, exemple: false,
  };
}

function etatComplet() {
  return {
    ...donnees,
    suggestions: suggestions(donnees),
    infos: {
      adresse: ADRESSE,
      fichierDonnees: FICHIER_DONNEES,
      dossierSauvegardes: DOSSIER_SAUVEGARDES,
      dossierExemples: DOSSIER_EXEMPLES,
      sauvegardes: listeSauvegardes().slice(0, 10),
      nbSauvegardes: listeSauvegardes().length,
      aujourdhui: new Date().toISOString().slice(0, 10),
    },
  };
}

// ---------------- Exports CSV ----------------

function exportBanque() {
  const parId = new Map(donnees.factures.map((f) => [f.id, f]));
  const statuts = { a_pointer: 'À pointer', a_verifier: 'À vérifier', pointee: 'Pointée', sans_facture: 'Sans facture' };
  const lignes = [...donnees.banque].sort((a, b) => (a.date < b.date ? -1 : 1)).map((l) => {
    const f = parId.get(l.factureId);
    return [O.dateFr(l.date), l.libelle, O.centimesFr(l.montant), statuts[l.statut] || l.statut,
      f ? (f.type === 'client' ? 'Client' : 'Fournisseur') : '', f ? f.numero : '', f ? f.nom : '', l.note || ''];
  });
  return O.versCSV(['Date', 'Libellé', 'Montant', 'État', 'Type facture', 'N° facture', 'Tiers', 'Note'], lignes);
}

function exportFactures() {
  const parId = new Map(donnees.banque.map((l) => [l.id, l]));
  const lignes = [...donnees.factures].sort((a, b) => (a.date < b.date ? -1 : 1)).map((f) => {
    const l = parId.get(f.ligneBanqueId);
    return [f.type === 'client' ? 'Client' : 'Fournisseur', f.numero, f.nom, O.dateFr(f.date), O.centimesFr(f.montant),
      f.payee ? 'Oui' : 'Non', O.dateFr(f.datePaiement), l ? `${O.dateFr(l.date)} ${l.libelle}` : ''];
  });
  return O.versCSV(['Type', 'N° facture', 'Nom', 'Date', 'Montant', 'Payée', 'Date de paiement', 'Ligne de banque'], lignes);
}

// ---------------- Serveur HTTP ----------------

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml' };

function repondre(res, code, objet) {
  res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(JSON.stringify(objet));
}

function lireCorps(req) {
  return new Promise((ok, ko) => {
    const morceaux = [];
    let taille = 0;
    req.on('data', (c) => {
      taille += c.length;
      if (taille > 30 * 1024 * 1024) { ko(new Error('Fichier trop gros (30 Mo maximum).')); req.destroy(); return; }
      morceaux.push(c);
    });
    req.on('end', () => {
      const t = Buffer.concat(morceaux).toString('utf8');
      try { ok(t ? JSON.parse(t) : {}); } catch (e) { ko(new Error('Requête illisible.')); }
    });
    req.on('error', ko);
  });
}

function trouver(liste, id, quoi) {
  const x = liste.find((e) => e.id === id);
  if (!x) throw new Error(`${quoi} introuvable (la page n'est peut-être plus à jour : rechargez-la).`);
  return x;
}

async function api(req, res, url) {
  const m = req.method;
  const p = url.pathname;

  if (m === 'GET' && p === '/api/etat') return repondre(res, 200, etatComplet());

  if (m === 'GET' && (p === '/api/export/banque.csv' || p === '/api/export/factures.csv')) {
    const banque = p.includes('banque');
    const nom = `ma-compta_${banque ? 'banque' : 'factures'}_${new Date().toISOString().slice(0, 10)}.csv`;
    res.writeHead(200, {
      'Content-Type': 'text/csv; charset=utf-8',
      'Content-Disposition': `attachment; filename="${nom}"`,
      'Cache-Control': 'no-store',
    });
    return res.end(banque ? exportBanque() : exportFactures());
  }

  if (m !== 'POST') return repondre(res, 404, { erreur: 'Page inconnue.' });
  // Protection : seules les pages de l'appli elle-même peuvent modifier les données.
  if (!String(req.headers['content-type'] || '').startsWith('application/json')) {
    return repondre(res, 415, { erreur: 'Requête refusée.' });
  }
  const c = await lireCorps(req);
  let resultat = { ok: true };

  switch (p) {
    case '/api/banque/importer':
      if (!c.contenu) throw new Error('Fichier vide.');
      resultat = importerReleve(c.fichier, c.contenu);
      break;
    case '/api/banque/statut': {
      const l = trouver(donnees.banque, c.ligneId, 'Ligne de banque');
      if (!['a_pointer', 'a_verifier', 'sans_facture'].includes(c.statut)) throw new Error('État inconnu.');
      if (l.statut === 'pointee') delier(l);
      l.statut = c.statut;
      break;
    }
    case '/api/banque/note': {
      const l = trouver(donnees.banque, c.ligneId, 'Ligne de banque');
      const note = String(c.note == null ? '' : c.note).replace(/\s+/g, ' ').trim();
      if (note.length > 500) throw new Error('Note trop longue (500 caractères maximum).');
      if (note) l.note = note; else delete l.note;
      break;
    }
    case '/api/pointer': {
      const l = trouver(donnees.banque, c.ligneId, 'Ligne de banque');
      const f = trouver(donnees.factures, c.factureId, 'Facture');
      if (l.statut === 'pointee') delier(l);
      if (f.ligneBanqueId) {
        const ancienne = donnees.banque.find((x) => x.id === f.ligneBanqueId);
        if (ancienne) delier(ancienne);
      }
      lier(l, f);
      break;
    }
    case '/api/depointer':
      delier(trouver(donnees.banque, c.ligneId, 'Ligne de banque'));
      break;
    case '/api/factures/ajouter':
      donnees.factures.push(creerFacture(c));
      break;
    case '/api/factures/importer': {
      if (!c.contenu) throw new Error('Fichier vide.');
      const typeDefaut = ['client', 'fournisseur'].includes(c.typeParDefaut) ? c.typeParDefaut : null;
      const a = O.analyserFactures(c.contenu, typeDefaut);
      const existe = new Set(donnees.factures.filter((f) => f.numero).map((f) => `${f.type}|${O.normaliser(f.numero)}|${O.normaliser(f.nom)}`));
      let ajoutees = 0; let dejaPresentes = 0;
      for (const f of a.factures) {
        const k = `${f.type}|${O.normaliser(f.numero)}|${O.normaliser(f.nom)}`;
        if (f.numero && existe.has(k)) { dejaPresentes++; continue; }
        existe.add(k);
        donnees.factures.push({ id: nouvelId(), ...f, datePaiement: f.payee ? f.date : null, ligneBanqueId: null, exemple: false });
        ajoutees++;
      }
      resultat = { ajoutees, dejaPresentes, ignorees: a.ignorees };
      break;
    }
    case '/api/factures/payee': {
      const f = trouver(donnees.factures, c.factureId, 'Facture');
      if (c.payee) { f.payee = true; f.datePaiement = f.datePaiement || new Date().toISOString().slice(0, 10); } else {
        const l = donnees.banque.find((x) => x.id === f.ligneBanqueId);
        if (l) delier(l); else { f.payee = false; f.datePaiement = null; }
      }
      break;
    }
    case '/api/factures/supprimer': {
      const f = trouver(donnees.factures, c.factureId, 'Facture');
      const l = donnees.banque.find((x) => x.id === f.ligneBanqueId);
      if (l) delier(l);
      donnees.factures = donnees.factures.filter((x) => x.id !== f.id);
      break;
    }
    case '/api/reglages': {
      if (c.nomEntreprise !== undefined) donnees.reglages.nomEntreprise = O.nettoyerTexte(c.nomEntreprise).slice(0, 100);
      if (c.soldeInitial !== undefined) {
        const s = O.lireMontant(c.soldeInitial);
        if (s === null) throw new Error('Solde invalide (exemple : 12 500,00).');
        donnees.reglages.soldeInitial = s;
        delete donnees.reglages.soldeInitialExemple;
      }
      if (c.soldeActuel !== undefined) {
        const s = O.lireMontant(c.soldeActuel);
        if (s === null) throw new Error('Solde invalide (exemple : 12 500,00).');
        const total = donnees.banque.reduce((t, l) => t + l.montant, 0);
        donnees.reglages.soldeInitial = s - total;
        delete donnees.reglages.soldeInitialExemple;
      }
      break;
    }
    case '/api/exemples/charger':
      sauvegarder();
      chargerExemples();
      break;
    case '/api/exemples/effacer':
      sauvegarder();
      effacerExemples();
      break;
    case '/api/tout-effacer':
      sauvegarder();
      donnees = donneesVides();
      break;
    case '/api/sauvegarder':
      enregistrer();
      resultat = { nom: sauvegarder() };
      return repondre(res, 200, resultat);
    default:
      return repondre(res, 404, { erreur: 'Action inconnue.' });
  }
  enregistrer();
  return repondre(res, 200, resultat);
}

function fichierStatique(res, chemin) {
  const nom = chemin === '/' ? '/index.html' : decodeURIComponent(chemin);
  const complet = path.normalize(path.join(DOSSIER_PUBLIC, nom));
  if (!complet.startsWith(DOSSIER_PUBLIC + path.sep) || !fs.existsSync(complet) || !fs.statSync(complet).isFile()) {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    return res.end('Page introuvable');
  }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(complet)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(complet).pipe(res);
}

const serveur = http.createServer(async (req, res) => {
  // Refuse les accès qui ne viennent pas de cet ordinateur sous le bon nom.
  const hote = String(req.headers.host || '').replace(/:\d+$/, '');
  if (!['localhost', '127.0.0.1'].includes(hote)) {
    res.writeHead(403); return res.end('Accès refusé');
  }
  const url = new URL(req.url, ADRESSE);
  try {
    if (url.pathname.startsWith('/api/')) return await api(req, res, url);
    return fichierStatique(res, url.pathname);
  } catch (e) {
    return repondre(res, 400, { erreur: e.message || 'Erreur inattendue.' });
  }
});

function ouvrirChrome() {
  if (process.env.SANS_NAVIGATEUR) return;
  const cmd = process.platform === 'darwin' ? ['open', [ADRESSE]]
    : process.platform === 'win32' ? ['cmd', ['/c', 'start', '', ADRESSE]]
      : ['xdg-open', [ADRESSE]];
  try {
    const p = spawn(cmd[0], cmd[1], { stdio: 'ignore', detached: true });
    p.on('error', () => {});
    p.unref();
  } catch (e) { /* pas grave : l'adresse est affichée */ }
}

// ---------------- Démarrage ----------------

function demarrer() {
  try {
    donnees = charger();
  } catch (e) {
    console.error(`\n  ⚠  Le fichier ${FICHIER_DONNEES} est abîmé : ${e.message}`);
    console.error(`  Restaurez la dernière copie du dossier « sauvegardes » (voir LISEZ-MOI).\n`);
    process.exit(1);
  }
  if (!donnees) {
    donnees = donneesVides();
    chargerExemples(); // premier lancement : données d'exemple pour tester
    enregistrer();
  } else {
    sauvegarder(); // copie de sécurité à chaque démarrage
  }

  serveur.on('error', (e) => {
    if (e.code === 'EADDRINUSE') {
      console.log(`\n  Ma compta est déjà ouverte : ${ADRESSE}\n`);
      ouvrirChrome();
      process.exit(0);
    }
    throw e;
  });

  serveur.listen(PORT, HOTE, () => {
    console.log('\n  ================================================');
    console.log('   Ma compta est lancée.');
    console.log(`   Ouvrez Chrome à l'adresse :  ${ADRESSE}`);
    console.log(`   Vos données :  ${FICHIER_DONNEES}`);
    console.log('   Pour arrêter : fermez cette fenêtre (ou Ctrl + C).');
    console.log('  ================================================\n');
    ouvrirChrome();
  });

  const arreter = () => {
    try { sauvegarder(); } catch (e) { /* rien */ }
    process.exit(0);
  };
  process.on('SIGINT', arreter);
  process.on('SIGTERM', arreter);
}

if (require.main === module) demarrer();

module.exports = { importerReleve, _test: { set: (d) => { donnees = d; }, get: () => donnees, chargerExemples, effacerExemples } };
