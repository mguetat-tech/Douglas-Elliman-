'use strict';
// Propose, pour chaque ligne de banque pas encore pointée, les factures qui collent.
const { normaliser } = require('./outils');

const MOTS_GENERIQUES = new Set([
  'sarl', 'sas', 'sasu', 'eurl', 'sa', 'sci', 'snc', 'scp', 'selarl', 'ste', 'societe', 'ets',
  'client', 'fournisseur', 'the', 'les', 'des', 'and', 'et', 'cie', 'groupe', 'france', 'monsieur',
  'madame', 'mme', 'mr', 'facture', 'agence', 'cabinet',
]);

function jours(a, b) {
  return Math.round((Date.parse(a) - Date.parse(b)) / 86400000);
}

function motsDuNom(nom) {
  return normaliser(nom).split(' ').filter((m) => m.length >= 3 && !MOTS_GENERIQUES.has(m));
}

function contientMot(texte, mot) {
  return (' ' + texte + ' ').includes(' ' + mot + ' ');
}

function evaluer(ligne, facture) {
  const libelle = normaliser(ligne.libelle);
  const libelleColle = libelle.replace(/ /g, '');
  let score = 0;
  const raisons = [];

  if (Math.abs(ligne.montant) === facture.montant) {
    score += 60; raisons.push('même montant');
  }

  const mots = motsDuNom(facture.nom);
  const trouves = mots.filter((m) => contientMot(libelle, m));
  // Noms courts du type « Client A » : on cherche aussi le nom complet.
  const nomComplet = normaliser(facture.nom);
  if (trouves.length || (nomComplet.length >= 3 && contientMot(libelle, nomComplet))) {
    score += 30; raisons.push('nom dans le libellé');
  }

  const num = normaliser(facture.numero).replace(/ /g, '');
  if (num.length >= 3 && libelleColle.includes(num)) {
    score += 30; raisons.push('numéro de facture dans le libellé');
  }

  const ecart = jours(ligne.date, facture.date);
  if (ecart >= -7 && ecart <= 15) { score += 15; raisons.push(`date proche (${Math.abs(ecart)} j)`); }
  else if (ecart >= -7 && ecart <= 45) { score += 8; raisons.push(`date assez proche (${ecart} j)`); }
  else if (ecart >= -7 && ecart <= 90) { score += 3; }
  else if (ecart < -7) { score -= 40; raisons.push('payé avant la date de la facture'); }

  return { score, raisons };
}

function confiance(score) {
  if (score >= 90) return 'Très probable';
  if (score >= 60) return 'Probable';
  return 'Possible';
}

function suggestions(donnees, max = 3) {
  const libres = donnees.factures.filter((f) => !f.payee && !f.ligneBanqueId);
  const res = {};
  for (const l of donnees.banque) {
    if (l.statut !== 'a_pointer' && l.statut !== 'a_verifier') continue;
    const type = l.montant > 0 ? 'client' : 'fournisseur';
    res[l.id] = libres
      .filter((f) => f.type === type)
      .map((f) => ({ factureId: f.id, ...evaluer(l, f) }))
      .filter((s) => s.score >= 50) // un nom seul ne suffit pas : il faut aussi le montant ou le numéro
      .sort((a, b) => b.score - a.score)
      .slice(0, max)
      .map((s) => ({ ...s, confiance: confiance(s.score) }));
  }
  return res;
}

module.exports = { suggestions, evaluer };
