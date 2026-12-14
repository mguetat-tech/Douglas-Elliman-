'use strict';
// Données d'exemple inventées (Client A, Client B…) pour tester l'appli.
// Les dates sont calculées par rapport à aujourd'hui pour que la courbe soit toujours parlante.
const { versCSV, centimesFr, dateFr } = require('./outils');

function ilYa(n, aujourdhui) {
  const d = new Date(aujourdhui);
  d.setUTCDate(d.getUTCDate() - n);
  return d.toISOString().slice(0, 10);
}

function genererExemples(nouvelId, aujourdhui = new Date()) {
  const j = (n) => ilYa(n, aujourdhui);
  const f = (type, numero, nom, jour, euros, payee = false) => ({
    id: nouvelId(), type, numero, nom, date: j(jour), montant: Math.round(euros * 100),
    payee, datePaiement: null, ligneBanqueId: null, exemple: true,
  });
  const b = (jour, libelle, euros) => ({
    date: j(jour), libelle, montant: Math.round(euros * 100),
  });

  const factures = [
    f('client', 'F2026-100', 'Client B', 85, 1200),
    f('client', 'F2026-101', 'Client A', 70, 2400),
    f('client', 'F2026-102', 'Client B', 60, 1800),
    f('client', 'F2026-103', 'Client C', 45, 3600),
    f('client', 'F2026-104', 'Client A', 25, 950),
    f('client', 'F2026-105', 'Client D', 10, 5200),
    f('fournisseur', 'A-551', 'Papeterie X', 50, 64.9),
    f('fournisseur', 'A-552', 'Agence Web Y', 35, 1500),
    f('fournisseur', 'A-553', 'Assurance Z', 15, 180),
    f('fournisseur', 'A-554', 'Agence Web Y', 8, 750),
    f('fournisseur', 'A-555', 'SCI W (loyer bureau)', 5, 1100),
  ];

  // Lignes déjà dans l'appli.
  const banque = [
    b(80, 'VIR SEPA RECU /DE CLIENT B /REF F2026-100', 1200),
    b(75, 'PRLV SEPA SCI W LOYER', -1100),
    b(65, 'REMISE CHEQUE 4521873', 300),
    b(60, 'FRAIS TENUE DE COMPTE', -12),
    b(55, 'VIR SEPA RECU /DE CLIENT A /REF F2026-101', 2400),
    b(48, 'CB PAPETERIE X', -64.9),
    b(40, 'VIR SEPA RECU /DE CLIENT B SARL', 1800),
    b(33, 'PRLV SEPA SCI W LOYER', -1100),
    b(30, 'VIR SEPA EMIS /A AGENCE WEB Y', -1500),
    b(28, 'FRAIS TENUE DE COMPTE', -12),
    b(20, 'VIR SEPA RECU /DE M. DURAND', 3600),
    b(12, 'PRLV SEPA ASSURANCE Z', -180),
    b(3, 'PRLV SEPA SCI W LOYER', -1100),
  ];

  // Le relevé d'exemple à importer contient ces mêmes lignes + 2 nouvelles :
  // en l'important, seules les 2 nouvelles doivent être ajoutées.
  const nouvelles = [
    b(2, 'VIR SEPA RECU /DE CLIENT D /REF F2026-105', 5200),
    b(1, 'CB STATION SERVICE', -78.4),
  ];
  const toutes = banque.concat(nouvelles).sort((x, y) => (x.date < y.date ? 1 : -1));
  const releveCSV = '﻿' + [
    'Compte courant;FR76 0000 0000 0000 0000 0000 000 (exemple)',
    `Date de l'export;${dateFr(j(0))}`,
    '',
    'Date opération;Date valeur;Libellé;Débit;Crédit',
    ...toutes.map((l) => [
      dateFr(l.date), dateFr(l.date), l.libelle,
      l.montant < 0 ? centimesFr(-l.montant) : '',
      l.montant > 0 ? centimesFr(l.montant) : '',
    ].join(';')),
  ].join('\r\n') + '\r\n';

  const facturesCSV = versCSV(
    ['Type', 'Numéro', 'Nom', 'Date', 'Montant', 'Payée'],
    [
      ['client', 'F2026-106', 'Client E', dateFr(j(4)), '2 750,00', 'non'],
      ['fournisseur', 'A-556', 'Imprimerie V', dateFr(j(6)), '320,40', 'non'],
    ],
  );

  return {
    factures,
    banque,
    soldeInitial: 800000, // 8 000,00 €
    releveCSV,
    facturesCSV,
    // F2026-100 est déjà pointée avec la première ligne, pour montrer le résultat.
    dejaPointees: [['F2026-100', 'VIR SEPA RECU /DE CLIENT B /REF F2026-100']],
  };
}

module.exports = { genererExemples };
