'use strict';
// Outils de lecture : CSV, dates, montants, textes.
// Les montants sont toujours stockés en centimes (nombres entiers) pour éviter les erreurs d'arrondi.

function sansAccents(s) {
  return String(s == null ? '' : s).normalize('NFD').replace(/[̀-ͯ]/g, '');
}

function normaliser(s) {
  return sansAccents(s).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
}

// Lecture CSV complète (gère les guillemets et les retours à la ligne entre guillemets).
function parserCSV(texte, sep) {
  const lignes = [];
  let ligne = [];
  let champ = '';
  let entreGuillemets = false;
  for (let i = 0; i < texte.length; i++) {
    const c = texte[i];
    if (entreGuillemets) {
      if (c === '"') {
        if (texte[i + 1] === '"') { champ += '"'; i++; } else { entreGuillemets = false; }
      } else {
        champ += c;
      }
    } else if (c === '"' && champ.trim() === '') {
      champ = '';
      entreGuillemets = true;
    } else if (c === sep) {
      ligne.push(champ); champ = '';
    } else if (c === '\n' || c === '\r') {
      if (c === '\r' && texte[i + 1] === '\n') i++;
      ligne.push(champ); champ = '';
      lignes.push(ligne); ligne = [];
    } else {
      champ += c;
    }
  }
  if (champ !== '' || ligne.length) { ligne.push(champ); lignes.push(ligne); }
  return lignes.map((l) => l.map((x) => x.trim())).filter((l) => l.some((x) => x !== ''));
}

function detecterSeparateur(texte) {
  const premieres = texte.split(/\r?\n/).filter((l) => l.trim()).slice(0, 20).join('\n');
  let meilleur = ';';
  let meilleurScore = -1;
  for (const sep of [';', '\t', ',', '|']) {
    const nb = parserCSV(premieres, sep).map((l) => l.length).filter((n) => n > 1);
    if (!nb.length) continue;
    const freq = {};
    nb.forEach((n) => { freq[n] = (freq[n] || 0) + 1; });
    let mode = 0; let modeNb = 0;
    for (const k of Object.keys(freq)) {
      if (freq[k] > modeNb || (freq[k] === modeNb && +k > mode)) { modeNb = freq[k]; mode = +k; }
    }
    const score = modeNb * 100 + mode;
    if (score > meilleurScore) { meilleurScore = score; meilleur = sep; }
  }
  return meilleur;
}

function faireDate(a, m, j) {
  if (m < 1 || m > 12 || j < 1 || j > 31 || a < 1900 || a > 2200) return null;
  const d = new Date(Date.UTC(a, m - 1, j));
  if (d.getUTCMonth() !== m - 1) return null;
  return d.toISOString().slice(0, 10);
}

// Accepte 31/12/2026, 31-12-26, 31.12.2026, 2026-12-31… Renvoie "2026-12-31" ou null.
function lireDate(v) {
  const s = String(v == null ? '' : v).trim();
  let m = s.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)/);
  if (m) return faireDate(+m[1], +m[2], +m[3]);
  m = s.match(/^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})(?!\d)/);
  if (m) {
    let a = +m[3];
    if (m[3].length === 2) a += 2000;
    return faireDate(a, +m[2], +m[1]);
  }
  return null;
}

// Accepte "1 234,56", "-12,50 €", "1234.56", "(45,00)", "12,00-"… Renvoie des centimes ou null.
function lireMontant(v) {
  if (typeof v === 'number') return Number.isFinite(v) ? Math.round(v * 100) : null;
  let s = String(v == null ? '' : v).trim();
  if (!s) return null;
  let negatif = false;
  if (/^\(.*\)$/.test(s)) { negatif = true; s = s.slice(1, -1); }
  s = s.replace(/[\s  ']/g, '').replace(/€|eur(os?)?/gi, '');
  if (s.endsWith('-')) { negatif = !negatif; s = s.slice(0, -1); }
  if (s.startsWith('-') || s.startsWith('−')) { negatif = !negatif; s = s.slice(1); } else if (s.startsWith('+')) { s = s.slice(1); }
  const v1 = s.lastIndexOf(',');
  const p1 = s.lastIndexOf('.');
  if (v1 > -1 && p1 > -1) {
    s = v1 > p1 ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, '');
  } else if (v1 > -1) {
    s = (s.match(/,/g).length > 1) ? s.replace(/,/g, '') : s.replace(',', '.');
  } else if (p1 > -1 && /^\d{1,3}(\.\d{3})+$/.test(s) && s.match(/\./g).length > 1) {
    s = s.replace(/\./g, '');
  }
  if (!/^\d+(\.\d+)?$|^\.\d+$/.test(s)) return null;
  const c = Math.round(parseFloat(s) * 100);
  return negatif ? -c : c;
}

function nettoyerTexte(s) {
  return String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
}

function enleverBOM(t) {
  return String(t || '').replace(/^﻿/, '');
}

// ---------- Relevé bancaire ----------

function trouverColonnesBanque(entete) {
  const h = entete.map(normaliser);
  const idx = (test, exclure = []) => h.findIndex((x, i) => x && test(x) && !exclure.includes(i));
  let date = idx((x) => x.includes('date') && !x.includes('valeur'));
  if (date < 0) date = idx((x) => x.includes('date'));
  if (date < 0) return null;
  const montant = idx((x) => /^montant/.test(x) || x === 'somme' || x === 'amount');
  const debit = idx((x) => x.includes('debit'));
  const credit = idx((x) => x.includes('credit'));
  if (montant < 0 && debit < 0 && credit < 0) return null;
  const prises = [date, montant, debit, credit].filter((i) => i >= 0);
  const libelle = idx((x) => /libelle|label|description|intitule|operation|detail|nature|motif|memo|wording/.test(x), prises);
  if (libelle < 0) return null;
  const complement = idx((x) => /information|complement/.test(x), prises.concat([libelle]));
  return { date, libelle, complement, montant, debit, credit, noms: entete };
}

function devinerColonnesSansEntete(lignes) {
  const echantillon = lignes.slice(0, 10);
  const nbCol = Math.max(...echantillon.map((l) => l.length));
  const part = (f, c) => echantillon.filter((l) => f(l[c])).length / echantillon.length;
  let date = -1;
  for (let c = 0; c < nbCol; c++) if (part(lireDate, c) > 0.7) { date = c; break; }
  if (date < 0) return null;
  let montant = -1;
  for (let c = nbCol - 1; c >= 0; c--) {
    if (c !== date && part((x) => lireMontant(x) !== null && !lireDate(x), c) > 0.7) { montant = c; break; }
  }
  if (montant < 0) return null;
  let libelle = -1; let longueur = -1;
  for (let c = 0; c < nbCol; c++) {
    if (c === date || c === montant) continue;
    const moy = echantillon.reduce((s, l) => s + String(l[c] || '').length, 0);
    if (moy > longueur) { longueur = moy; libelle = c; }
  }
  if (libelle < 0) return null;
  return { date, libelle, complement: -1, montant, debit: -1, credit: -1, noms: null };
}

function analyserReleve(texteBrut) {
  const texte = enleverBOM(texteBrut);
  const sep = detecterSeparateur(texte);
  const lignes = parserCSV(texte, sep);
  if (!lignes.length) throw new Error('Le fichier est vide.');
  let debut = 0;
  let col = null;
  for (let i = 0; i < Math.min(lignes.length, 40); i++) {
    col = trouverColonnesBanque(lignes[i]);
    if (col) { debut = i + 1; break; }
  }
  if (!col) { col = devinerColonnesSansEntete(lignes); debut = 0; }
  if (!col) throw new Error("Je n'arrive pas à trouver les colonnes date, libellé et montant dans ce fichier.");

  const resultat = [];
  let ignorees = 0;
  for (const l of lignes.slice(debut)) {
    const date = lireDate(l[col.date]);
    let montant = null;
    if (col.montant >= 0) {
      montant = lireMontant(l[col.montant]);
    } else {
      const d = col.debit >= 0 ? lireMontant(l[col.debit]) : null;
      const c = col.credit >= 0 ? lireMontant(l[col.credit]) : null;
      if (d !== null || c !== null) montant = (c ? Math.abs(c) : 0) - (d ? Math.abs(d) : 0);
    }
    let libelle = nettoyerTexte(l[col.libelle]);
    if (col.complement >= 0 && nettoyerTexte(l[col.complement])) libelle += ' - ' + nettoyerTexte(l[col.complement]);
    if (!date || montant === null || montant === 0 || !libelle) { ignorees++; continue; }
    resultat.push({ date, libelle, montant });
  }
  const nom = (i) => (i >= 0 ? (col.noms ? col.noms[i] : `colonne ${i + 1}`) : null);
  return {
    lignes: resultat,
    ignorees,
    separateur: sep,
    colonnes: {
      date: nom(col.date),
      libelle: nom(col.libelle) + (col.complement >= 0 ? ' + ' + nom(col.complement) : ''),
      montant: col.montant >= 0 ? nom(col.montant) : [nom(col.debit), nom(col.credit)].filter(Boolean).join(' / '),
    },
  };
}

// Clé qui identifie une ligne de banque : même date + même montant + même libellé = même ligne.
function cleLigne(l) {
  return `${l.date}|${l.montant}|${normaliser(l.libelle)}`;
}

// ---------- Factures ----------

function lireType(v) {
  const s = normaliser(v);
  if (!s) return null;
  if (/^(c|client|clients|vente|ventes|recette|recettes|emise|emises)$/.test(s) || s.startsWith('client') || s.startsWith('vente')) return 'client';
  if (/^(f|fournisseur|fournisseurs|achat|achats|depense|depenses|recue|recues)$/.test(s) || s.startsWith('fournisseur') || s.startsWith('achat')) return 'fournisseur';
  return null;
}

function lirePayee(v) {
  const s = normaliser(v);
  return /^(oui|o|yes|y|1|x|vrai|true|payee|paye|payes|payees|reglee|regle|reglees|ok)$/.test(s);
}

function analyserFactures(texteBrut, typeParDefaut) {
  const texte = enleverBOM(texteBrut);
  const sep = detecterSeparateur(texte);
  const lignes = parserCSV(texte, sep);
  if (lignes.length < 2) throw new Error('Le fichier ne contient pas de factures.');
  const h = lignes[0].map(normaliser);
  const idx = (re, exclure = []) => h.findIndex((x, i) => re.test(x) && !exclure.includes(i));
  const date = idx(/date/);
  const montant = idx(/montant|ttc|total|amount|somme/);
  const type = idx(/^type|sens|categorie|nature/);
  const numero = idx(/numero|^n |^no$|^num|facture|reference|^ref/, [date, montant, type]);
  const payee = idx(/paye|regle|statut|etat|paid/, [date, montant, type, numero]);
  const nom = idx(/nom|client|fournisseur|tiers|raison sociale|societe|entreprise/, [date, montant, type, numero, payee]);
  if (date < 0 || montant < 0 || nom < 0) {
    throw new Error('Il faut au moins les colonnes : nom (ou client / fournisseur), date et montant.');
  }
  let typeColonne = null;
  if (type < 0) {
    if (h[nom].startsWith('client')) typeColonne = 'client';
    if (h[nom].startsWith('fournisseur')) typeColonne = 'fournisseur';
  }
  const factures = [];
  let ignorees = 0;
  for (const l of lignes.slice(1)) {
    const d = lireDate(l[date]);
    const m = lireMontant(l[montant]);
    const n = nettoyerTexte(l[nom]);
    const t = (type >= 0 ? lireType(l[type]) : null) || typeColonne || typeParDefaut;
    if (!d || m === null || !n || !t) { ignorees++; continue; }
    factures.push({
      type: t,
      numero: numero >= 0 ? nettoyerTexte(l[numero]) : '',
      nom: n,
      date: d,
      montant: Math.abs(m),
      payee: payee >= 0 ? lirePayee(l[payee]) : false,
    });
  }
  return { factures, ignorees };
}

// ---------- Export ----------

function csvChamp(v) {
  const s = String(v == null ? '' : v);
  return /[";\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}

function versCSV(entetes, lignes) {
  return '﻿' + [entetes, ...lignes].map((l) => l.map(csvChamp).join(';')).join('\r\n') + '\r\n';
}

function centimesFr(c) {
  const neg = c < 0;
  const a = Math.abs(c);
  return (neg ? '-' : '') + Math.floor(a / 100) + ',' + String(a % 100).padStart(2, '0');
}

function dateFr(iso) {
  if (!iso) return '';
  const [a, m, j] = iso.split('-');
  return `${j}/${m}/${a}`;
}

module.exports = {
  sansAccents, normaliser, parserCSV, detecterSeparateur, lireDate, lireMontant,
  analyserReleve, analyserFactures, cleLigne, versCSV, centimesFr, dateFr, nettoyerTexte,
};
