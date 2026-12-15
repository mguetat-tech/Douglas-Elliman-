'use strict';
/* « Ma compta » — interface. Tout passe par le petit serveur local (aucun service extérieur). */

const etat = {
  d: null,
  onglet: (location.hash || '#tresorerie').slice(1),
  filtreFactures: 'non_payees',
  filtreBanque: 'toutes',
  recherche: '',
  noteEnCours: null, // ligne de banque dont on modifie la note dans l'onglet Banque
  confirmer: null, // bouton en attente de confirmation (2 clics pour les actions risquées)
};

const LIBELLES_ETAT = { a_pointer: 'À pointer', a_verifier: 'À vérifier', pointee: 'Pointée', sans_facture: 'Sans facture' };

// ---------- Outils ----------

const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmtEuros = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });
const euros = (c) => fmtEuros.format((c || 0) / 100);
const dateFr = (iso) => (iso ? iso.split('-').reverse().join('/') : '');
const signe = (c) => (c < 0 ? 'negatif' : 'positif');
const joursDepuis = (iso) => Math.round((Date.parse(etat.d.infos.aujourdhui) - Date.parse(iso)) / 86400000);

async function api(chemin, corps) {
  const options = corps === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps) };
  const r = await fetch(chemin, options);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.erreur || 'Une erreur est survenue.');
  return j;
}

function message(texte, erreur = false) {
  const m = document.getElementById('message');
  m.textContent = texte;
  m.className = 'message' + (erreur ? ' erreur' : '');
  m.hidden = false;
  clearTimeout(message.t);
  message.t = setTimeout(() => { m.hidden = true; }, erreur ? 12000 : 8000);
}

async function recharger() {
  etat.d = await api('/api/etat');
  rendre();
}

async function agir(chemin, corps, texteOk) {
  try {
    const r = await api(chemin, corps);
    await recharger();
    if (texteOk) message(typeof texteOk === 'function' ? texteOk(r) : texteOk);
    return r;
  } catch (e) {
    message(e.message, true);
    return null;
  }
}

async function lireFichier(fichier) {
  const octets = await fichier.arrayBuffer();
  try { return new TextDecoder('utf-8', { fatal: true }).decode(octets); } catch (e) {
    return new TextDecoder('windows-1252').decode(octets); // beaucoup de banques exportent dans ce format
  }
}

const facture = (id) => etat.d.factures.find((f) => f.id === id);
const descFacture = (f) => `${f.numero ? f.numero + ' – ' : ''}${f.nom}`;

// ---------- Rendu général ----------

function rendre() {
  const d = etat.d;
  document.getElementById('nom-entreprise').textContent = d.reglages.nomEntreprise || '';
  const nb = d.banque.filter((l) => l.statut === 'a_pointer').length;
  document.getElementById('nb-a-pointer').textContent = nb || '';
  const aExemples = d.banque.some((l) => l.exemple) || d.factures.some((f) => f.exemple);
  document.getElementById('bandeau-exemple').hidden = !aExemples;

  if (!VUES[etat.onglet]) etat.onglet = 'tresorerie';
  document.querySelectorAll('#onglets button').forEach((b) => {
    if (b.dataset.onglet === etat.onglet) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
  });
  document.title = `Ma compta – ${document.querySelector(`#onglets [data-onglet="${etat.onglet}"]`).firstChild.textContent.trim()}`;
  document.getElementById('contenu').innerHTML = VUES[etat.onglet]();
  if (etat.onglet === 'tresorerie') activerCourbe();
}

// ---------- Trésorerie ----------

function serieSolde() {
  const d = etat.d;
  const lignes = [...d.banque].sort((a, b) => (a.date < b.date ? -1 : 1));
  if (!lignes.length) return [];
  const parJour = new Map();
  lignes.forEach((l) => parJour.set(l.date, (parJour.get(l.date) || 0) + l.montant));
  const debut = new Date(lignes[0].date + 'T00:00:00Z');
  debut.setUTCDate(debut.getUTCDate() - 1);
  const derniere = lignes[lignes.length - 1].date;
  const fin = derniere > d.infos.aujourdhui ? derniere : d.infos.aujourdhui;
  const serie = [];
  let solde = d.reglages.soldeInitial || 0;
  for (const j = new Date(debut); j.toISOString().slice(0, 10) <= fin; j.setUTCDate(j.getUTCDate() + 1)) {
    const iso = j.toISOString().slice(0, 10);
    solde += parJour.get(iso) || 0;
    serie.push({ date: iso, solde });
  }
  return serie;
}

function vueTresorerie() {
  const d = etat.d;
  const serie = serieSolde();
  const solde = serie.length ? serie[serie.length - 1].solde : (d.reglages.soldeInitial || 0);
  const aEncaisser = d.factures.filter((f) => f.type === 'client' && !f.payee).sort((a, b) => (a.date < b.date ? -1 : 1));
  const aPayer = d.factures.filter((f) => f.type === 'fournisseur' && !f.payee).sort((a, b) => (a.date < b.date ? -1 : 1));
  const total = (l) => l.reduce((t, f) => t + f.montant, 0);
  const nbPointer = d.banque.filter((l) => l.statut === 'a_pointer').length;
  const nbVerifier = d.banque.filter((l) => l.statut === 'a_verifier').length;

  const tableau = (liste, vide) => (liste.length ? `
    <table>
      <thead><tr><th>Facture</th><th>Date</th><th>Ancienneté</th><th class="montant">Montant</th></tr></thead>
      <tbody>${liste.map((f) => {
        const j = joursDepuis(f.date);
        return `<tr><td>${esc(descFacture(f))}</td><td>${dateFr(f.date)}</td>
          <td><span class="etat ${j > 30 ? 'etat-retard' : 'etat-impayee'}">${j} j</span></td>
          <td class="montant">${euros(f.montant)}</td></tr>`;
      }).join('')}</tbody>
    </table>` : `<p class="vide">${vide}</p>`);

  return `
    <h2>Trésorerie</h2>
    <div class="grille grille-4">
      <div class="tuile"><div class="etiquette">Solde du compte</div><div class="valeur ${signe(solde)}">${euros(solde)}</div>
        <div class="detail">${serie.length ? 'au ' + dateFr(serie[serie.length - 1].date) : 'aucun relevé importé'}</div></div>
      <div class="tuile"><div class="etiquette">Clients : à encaisser</div><div class="valeur positif">${euros(total(aEncaisser))}</div>
        <div class="detail">${aEncaisser.length} facture(s) non payée(s)</div></div>
      <div class="tuile"><div class="etiquette">Fournisseurs : ce que je dois</div><div class="valeur negatif">${euros(total(aPayer))}</div>
        <div class="detail">${aPayer.length} facture(s) à payer</div></div>
      <div class="tuile"><div class="etiquette">Solde prévu</div><div class="valeur ${signe(solde + total(aEncaisser) - total(aPayer))}">${euros(solde + total(aEncaisser) - total(aPayer))}</div>
        <div class="detail">si tout est encaissé et payé</div></div>
    </div>

    ${nbPointer || nbVerifier ? `<div class="carte" style="margin-top:20px;display:flex;align-items:center;gap:12px;flex-wrap:wrap">
      <span>${nbPointer} ligne(s) de banque à pointer${nbVerifier ? `, ${nbVerifier} à vérifier` : ''}.</span>
      <button type="button" class="principal" data-aller="pointer">Aller pointer</button></div>` : ''}

    <div class="carte" style="margin-top:20px">
      <h3>Mon solde jour après jour</h3>
      ${serie.length > 1 ? `<div class="courbe-zone" id="courbe-zone">${dessinerCourbe(serie)}<div class="bulle" id="bulle" hidden></div></div>
        <p class="aide">Passez la souris sur la courbe pour voir le solde d'un jour. Le point de départ se règle dans « Sauvegarde et réglages ».</p>`
        : '<p class="vide">Importez un relevé de banque pour voir la courbe.</p>'}
    </div>

    <div class="grille grille-2">
      <div class="carte"><h3>Factures clients pas encore payées</h3>${tableau(aEncaisser, 'Tous vos clients ont payé.')}</div>
      <div class="carte"><h3>Ce que je dois (factures fournisseurs)</h3>${tableau(aPayer, 'Vous ne devez rien.')}</div>
    </div>`;
}

function dessinerCourbe(serie) {
  const L = 1000; const H = 300; const g = 78; const dr = 16; const h = 16; const b = 34;
  const valeurs = serie.map((p) => p.solde);
  let min = Math.min(0, ...valeurs); let max = Math.max(0, ...valeurs);
  if (max === min) max = min + 100;
  const marge = (max - min) * 0.08; max += marge; if (min < 0) min -= marge;
  const x = (i) => g + (i * (L - g - dr)) / Math.max(1, serie.length - 1);
  const y = (v) => h + ((max - v) * (H - h - b)) / (max - min);
  const pas = Math.pow(10, Math.floor(Math.log10((max - min) / 4)));
  const unite = [1, 2, 2.5, 5, 10].map((k) => k * pas).find((k) => (max - min) / k <= 5) || pas * 10;
  const graduations = [];
  for (let v = Math.ceil(min / unite) * unite; v <= max; v += unite) graduations.push(v);
  const court = (c) => new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 }).format(c / 100) + ' €';
  const n = serie.length;
  const reperes = [...new Set([0, Math.round(n * 0.25), Math.round(n * 0.5), Math.round(n * 0.75), n - 1])].filter((i) => i < n);
  const trace = serie.map((p, i) => `${x(i).toFixed(1)},${y(p.solde).toFixed(1)}`).join(' ');
  const aire = `${x(0)},${y(0)} ${trace} ${x(n - 1)},${y(0)}`;
  const dernier = serie[n - 1];
  return `<svg viewBox="0 0 ${L} ${H}" role="img" aria-label="Courbe du solde du ${dateFr(serie[0].date)} au ${dateFr(dernier.date)} : de ${euros(serie[0].solde)} à ${euros(dernier.solde)}">
    ${graduations.map((v) => `<line x1="${g}" x2="${L - dr}" y1="${y(v)}" y2="${y(v)}" stroke="${v === 0 ? '#9aa0ad' : '#ece9e1'}" stroke-width="1"/>
      <text x="${g - 8}" y="${y(v) + 4}" text-anchor="end" font-size="12" fill="#6b7180">${court(v)}</text>`).join('')}
    ${reperes.map((i) => `<text x="${x(i)}" y="${H - 10}" text-anchor="${i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle'}" font-size="12" fill="#6b7180">${dateFr(serie[i].date)}</text>`).join('')}
    <polygon points="${aire}" fill="#1f2a44" opacity="0.06"/>
    <polyline points="${trace}" fill="none" stroke="#1f2a44" stroke-width="2.2" stroke-linejoin="round"/>
    <circle cx="${x(n - 1)}" cy="${y(dernier.solde)}" r="4.5" fill="#b08d57"/>
    <line id="curseur" x1="0" x2="0" y1="${h}" y2="${H - b}" stroke="#b08d57" stroke-width="1" visibility="hidden"/>
    <circle id="point" r="5" fill="#b08d57" stroke="#fff" stroke-width="2" visibility="hidden"/>
    <rect id="survol" x="${g}" y="0" width="${L - g - dr}" height="${H}" fill="transparent"/>
  </svg>`;
}

function activerCourbe() {
  const zone = document.getElementById('courbe-zone');
  if (!zone) return;
  const serie = serieSolde();
  const svg = zone.querySelector('svg');
  const bulle = document.getElementById('bulle');
  const curseur = svg.getElementById('curseur');
  const point = svg.getElementById('point');
  const surface = svg.getElementById('survol');
  const L = 1000; const g = 78; const dr = 16;
  surface.addEventListener('mousemove', (e) => {
    const r = svg.getBoundingClientRect();
    const vx = ((e.clientX - r.left) / r.width) * L;
    const i = Math.max(0, Math.min(serie.length - 1, Math.round(((vx - g) / (L - g - dr)) * (serie.length - 1))));
    const p = serie[i];
    const px = g + (i * (L - g - dr)) / Math.max(1, serie.length - 1);
    // Recalcule la position verticale à partir du tracé déjà dessiné.
    const pts = svg.querySelector('polyline').getAttribute('points').split(' ');
    const py = parseFloat(pts[i].split(',')[1]);
    curseur.setAttribute('x1', px); curseur.setAttribute('x2', px); curseur.setAttribute('visibility', 'visible');
    point.setAttribute('cx', px); point.setAttribute('cy', py); point.setAttribute('visibility', 'visible');
    bulle.hidden = false;
    bulle.textContent = `${dateFr(p.date)} : ${euros(p.solde)}`;
    bulle.style.left = (px / L) * r.width + 'px';
    bulle.style.top = (py / 300) * r.height + 'px';
  });
  surface.addEventListener('mouseleave', () => {
    bulle.hidden = true; curseur.setAttribute('visibility', 'hidden'); point.setAttribute('visibility', 'hidden');
  });
}

// ---------- À pointer ----------

function classeConfiance(c) {
  return c === 'Très probable' ? 'confiance-tres' : c === 'Probable' ? 'confiance-prob' : 'confiance-poss';
}

function formNote(l) {
  return `<form class="form-note" data-ligne="${l.id}">
    <label for="note-${l.id}" class="discret">Note :</label>
    <input type="text" id="note-${l.id}" name="note" maxlength="500" value="${esc(l.note || '')}"
      placeholder="ex. remboursement compte courant" aria-label="Note pour la ligne « ${esc(l.libelle)} »">
    <button type="submit" class="petit" aria-label="Enregistrer la note de la ligne « ${esc(l.libelle)} »">Enregistrer la note</button>
  </form>`;
}

function carteLigne(l) {
  const sugg = etat.d.suggestions[l.id] || [];
  const type = l.montant > 0 ? 'client' : 'fournisseur';
  const autres = etat.d.factures.filter((f) => f.type === type && !f.payee && !f.ligneBanqueId)
    .sort((a, b) => (a.date < b.date ? 1 : -1));
  const nomLigne = `${dateFr(l.date)} ${l.libelle} ${euros(l.montant)}`;
  return `
  <article class="ligne-a-pointer" data-ligne="${l.id}" aria-label="Ligne de banque : ${esc(nomLigne)}">
    <div class="tete">
      <span class="date">${dateFr(l.date)}</span>
      <span class="lib">${esc(l.libelle)}</span>
      <span class="montant ${signe(l.montant)}">${euros(l.montant)}</span>
    </div>
    <div class="corps">
      ${sugg.length ? sugg.map((s) => {
        const f = facture(s.factureId);
        return `<div class="suggestion">
          <div class="infos">
            <strong>${esc(descFacture(f))}</strong> · ${dateFr(f.date)} · ${euros(f.montant)}
            <span class="confiance ${classeConfiance(s.confiance)}">${s.confiance}</span>
            <div class="raisons">${esc(s.raisons.join(' · '))}</div>
          </div>
          <button type="button" class="succes" data-action="pointer" data-ligne="${l.id}" data-facture="${f.id}"
            aria-label="Pointer la ligne « ${esc(l.libelle)} » avec la facture ${esc(descFacture(f))}">Pointer</button>
        </div>`;
      }).join('') : `<p class="vide">Aucune facture ${type === 'client' ? 'client' : 'fournisseur'} non payée ne correspond.</p>`}
      ${autres.length ? `<div class="autre">
        <label for="choix-${l.id}" class="discret">Autre facture :</label>
        <select id="choix-${l.id}" aria-label="Choisir une autre facture pour la ligne « ${esc(l.libelle)} »">
          <option value="">— choisir —</option>
          ${autres.map((f) => `<option value="${f.id}">${esc(descFacture(f))} · ${dateFr(f.date)} · ${euros(f.montant)}</option>`).join('')}
        </select>
        <button type="button" class="petit" data-action="pointer-choix" data-ligne="${l.id}"
          aria-label="Pointer la ligne « ${esc(l.libelle)} » avec la facture choisie">Pointer avec la facture choisie</button>
      </div>` : ''}
      <div class="autre decisions">
        ${l.statut === 'a_verifier'
          ? `<button type="button" data-action="statut" data-statut="a_pointer" data-ligne="${l.id}" aria-label="Remettre à pointer la ligne « ${esc(l.libelle)} »">Remettre à pointer</button>`
          : `<button type="button" class="attention" data-action="statut" data-statut="a_verifier" data-ligne="${l.id}" aria-label="Marquer à vérifier la ligne « ${esc(l.libelle)} »">À vérifier</button>`}
        <button type="button" data-action="statut" data-statut="sans_facture" data-ligne="${l.id}"
          aria-label="Marquer sans facture la ligne « ${esc(l.libelle)} »">Sans facture (frais, chèque…)</button>
      </div>
      ${formNote(l)}
    </div>
  </article>`;
}

function vuePointer() {
  const tri = (a, b) => (a.date < b.date ? 1 : -1);
  const aPointer = etat.d.banque.filter((l) => l.statut === 'a_pointer').sort(tri);
  const aVerifier = etat.d.banque.filter((l) => l.statut === 'a_verifier').sort(tri);
  return `
    <h2>À pointer <span class="discret">(${aPointer.length})</span></h2>
    <p class="aide" style="margin:-6px 0 16px">Pour chaque ligne de banque, cliquez sur <strong>Pointer</strong> à côté de la bonne facture :
      la ligne est reliée et la facture passe en « payée ». Dans le doute, cliquez sur <strong>À vérifier</strong>.</p>
    ${aPointer.length ? aPointer.map(carteLigne).join('') : '<div class="carte"><p class="vide">Bravo, tout est pointé.</p></div>'}
    <h2 style="margin-top:28px">À vérifier <span class="discret">(${aVerifier.length})</span></h2>
    ${aVerifier.length ? aVerifier.map(carteLigne).join('') : '<div class="carte"><p class="vide">Aucune ligne à vérifier.</p></div>'}`;
}

// ---------- Banque ----------

function vueBanque() {
  const d = etat.d;
  const q = etat.recherche.toLowerCase();
  let lignes = [...d.banque].sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
  if (etat.filtreBanque !== 'toutes') lignes = lignes.filter((l) => l.statut === etat.filtreBanque);
  if (q) lignes = lignes.filter((l) => (l.libelle + ' ' + (l.note || '')).toLowerCase().includes(q));
  const dernier = d.imports[0];
  const filtre = (v, t) => `<button type="button" class="petit" data-action="filtre-banque" data-valeur="${v}" aria-pressed="${etat.filtreBanque === v}">${t}</button>`;
  return `
    <h2>Banque</h2>
    <div class="carte">
      <div class="barre">
        <label class="bouton principal" for="fichier-releve">Importer mon relevé</label>
        <input type="file" id="fichier-releve" accept=".csv,.txt,text/csv" aria-label="Importer mon relevé (fichier CSV de la banque)">
        <span class="discret">Fichier CSV exporté depuis votre banque. Vous pouvez réimporter le même fichier : aucune ligne ne sera créée deux fois.</span>
      </div>
      ${dernier ? `<p class="discret" style="margin:0">Dernier import : ${esc(dernier.fichier)} le ${new Date(dernier.date).toLocaleString('fr-FR')} —
        ${dernier.ajoutees} nouvelle(s), ${dernier.dejaPresentes} déjà présente(s).
        Colonnes lues : date = « ${esc(dernier.colonnes.date)} », libellé = « ${esc(dernier.colonnes.libelle)} », montant = « ${esc(dernier.colonnes.montant)} ».</p>` : ''}
    </div>
    <div class="carte">
      <div class="barre filtres">
        ${filtre('toutes', 'Toutes')}${filtre('a_pointer', 'À pointer')}${filtre('a_verifier', 'À vérifier')}${filtre('pointee', 'Pointées')}${filtre('sans_facture', 'Sans facture')}
        <span class="espace"></span>
        <input type="text" id="recherche-banque" placeholder="Rechercher un libellé ou une note" value="${esc(etat.recherche)}" aria-label="Rechercher un libellé ou une note">
        <a class="bouton" href="/api/export/banque.csv" download>Exporter (CSV)</a>
      </div>
      ${lignes.length ? `<table>
        <thead><tr><th>Date</th><th>Libellé</th><th class="montant">Montant</th><th>État</th><th>Facture liée</th><th>Note</th><th></th></tr></thead>
        <tbody>${lignes.map((l) => {
          const f = facture(l.factureId);
          return `<tr>
            <td>${dateFr(l.date)}</td><td>${esc(l.libelle)}</td>
            <td class="montant ${signe(l.montant)}">${euros(l.montant)}</td>
            <td><span class="etat etat-${l.statut}">${LIBELLES_ETAT[l.statut]}</span></td>
            <td>${f ? esc(descFacture(f)) : ''}</td>
            <td class="note">${etat.noteEnCours === l.id ? formNote(l)
              : `${esc(l.note || '')} <button type="button" class="petit" data-action="modifier-note" data-ligne="${l.id}"
                aria-label="${l.note ? 'Modifier' : 'Ajouter'} la note de la ligne « ${esc(l.libelle)} »">${l.note ? 'Modifier la note' : 'Ajouter une note'}</button>`}</td>
            <td class="actions">${l.statut === 'pointee'
              ? `<button type="button" class="petit" data-action="depointer" data-ligne="${l.id}" aria-label="Dépointer la ligne « ${esc(l.libelle)} »">Dépointer</button>`
              : l.statut !== 'a_pointer' ? `<button type="button" class="petit" data-action="statut" data-statut="a_pointer" data-ligne="${l.id}" aria-label="Remettre à pointer la ligne « ${esc(l.libelle)} »">Remettre à pointer</button>` : ''}</td>
          </tr>`;
        }).join('')}</tbody></table>` : '<p class="vide">Aucune ligne.</p>'}
    </div>`;
}

// ---------- Factures ----------

function vueFactures() {
  const d = etat.d;
  let liste = [...d.factures].sort((a, b) => (a.date < b.date ? 1 : -1));
  const f = etat.filtreFactures;
  if (f === 'client' || f === 'fournisseur') liste = liste.filter((x) => x.type === f);
  if (f === 'non_payees') liste = liste.filter((x) => !x.payee);
  if (f === 'payees') liste = liste.filter((x) => x.payee);
  const filtre = (v, t) => `<button type="button" class="petit" data-action="filtre-factures" data-valeur="${v}" aria-pressed="${f === v}">${t}</button>`;
  return `
    <h2>Factures</h2>
    <div class="carte">
      <h3>Ajouter une facture</h3>
      <form class="formulaire" id="form-facture" aria-label="Ajouter une facture">
        <label class="champ">Type
          <select name="type" aria-label="Type de facture"><option value="client">Client (je suis payé)</option><option value="fournisseur">Fournisseur (je paie)</option></select></label>
        <label class="champ">Numéro<input type="text" name="numero" placeholder="F2026-001" aria-label="Numéro de facture"></label>
        <label class="champ">Nom<input type="text" name="nom" required placeholder="Client A" aria-label="Nom du client ou du fournisseur"></label>
        <label class="champ">Date<input type="date" name="date" required value="${d.infos.aujourdhui}" aria-label="Date de la facture"></label>
        <label class="champ">Montant TTC (€)<input type="text" name="montant" required inputmode="decimal" placeholder="1 250,00" aria-label="Montant de la facture en euros"></label>
        <label class="case"><input type="checkbox" name="payee" aria-label="Facture déjà payée"> Déjà payée</label>
        <button type="submit" class="principal">Ajouter la facture</button>
      </form>
      <div class="barre" style="margin:16px 0 0;padding-top:14px;border-top:1px solid var(--trait)">
        <label class="bouton" for="fichier-factures">Importer des factures (CSV)</label>
        <input type="file" id="fichier-factures" accept=".csv,.txt,text/csv" aria-label="Importer des factures (fichier CSV)">
        <label class="discret" for="type-import">Si le fichier n'a pas de colonne « type », ce sont des factures :</label>
        <select id="type-import" aria-label="Type des factures importées"><option value="client">clients</option><option value="fournisseur">fournisseurs</option></select>
      </div>
      <p class="aide">Colonnes reconnues : Type (client / fournisseur), Numéro, Nom, Date, Montant, Payée (oui / non).</p>
    </div>
    <div class="carte">
      <div class="barre filtres">
        ${filtre('non_payees', 'Non payées')}${filtre('payees', 'Payées')}${filtre('client', 'Clients')}${filtre('fournisseur', 'Fournisseurs')}${filtre('toutes', 'Toutes')}
        <span class="espace"></span>
        <a class="bouton" href="/api/export/factures.csv" download>Exporter (CSV)</a>
      </div>
      ${liste.length ? `<table>
        <thead><tr><th>Type</th><th>Numéro</th><th>Nom</th><th>Date</th><th class="montant">Montant</th><th>Payée</th><th></th></tr></thead>
        <tbody>${liste.map((x) => {
          const desc = descFacture(x);
          const conf = etat.confirmer === 'suppr-' + x.id;
          return `<tr>
            <td>${x.type === 'client' ? 'Client' : 'Fournisseur'}</td><td>${esc(x.numero)}</td><td>${esc(x.nom)}</td><td>${dateFr(x.date)}</td>
            <td class="montant">${euros(x.montant)}</td>
            <td>${x.payee ? `<span class="etat etat-payee">Payée${x.datePaiement ? ' le ' + dateFr(x.datePaiement) : ''}</span>` : '<span class="etat etat-impayee">Non payée</span>'}</td>
            <td class="actions">
              ${x.payee
                ? `<button type="button" class="petit" data-action="payee" data-valeur="non" data-facture="${x.id}" aria-label="Marquer non payée la facture ${esc(desc)}">Marquer non payée</button>`
                : `<button type="button" class="petit" data-action="payee" data-valeur="oui" data-facture="${x.id}" aria-label="Marquer payée la facture ${esc(desc)}">Marquer payée</button>`}
              <button type="button" class="petit ${conf ? 'danger-plein' : 'danger'}" data-action="supprimer-facture" data-facture="${x.id}"
                aria-label="${conf ? 'Confirmer la suppression de' : 'Supprimer'} la facture ${esc(desc)}">${conf ? 'Confirmer la suppression' : 'Supprimer'}</button>
            </td></tr>`;
        }).join('')}</tbody></table>` : '<p class="vide">Aucune facture dans cette liste.</p>'}
    </div>`;
}

// ---------- Sauvegarde et réglages ----------

function vueReglages() {
  const d = etat.d;
  const i = d.infos;
  const conf = etat.confirmer === 'tout-effacer';
  return `
    <h2>Sauvegarde et réglages</h2>
    <div class="grille grille-2">
      <div class="carte">
        <h3>Pour mon expert-comptable</h3>
        <p class="discret">Deux fichiers CSV qui s'ouvrent dans Excel : les opérations de banque (avec la facture reliée) et la liste des factures.</p>
        <div class="barre">
          <a class="bouton principal" href="/api/export/banque.csv" download>Exporter la banque (CSV)</a>
          <a class="bouton principal" href="/api/export/factures.csv" download>Exporter les factures (CSV)</a>
        </div>
      </div>
      <div class="carte">
        <h3>Copies de sauvegarde</h3>
        <p class="discret">Une copie est faite automatiquement à chaque démarrage, toutes les 15 minutes d'utilisation et à l'arrêt.
          Les ${60} dernières sont gardées (${i.nbSauvegardes} actuellement).</p>
        <div class="barre"><button type="button" data-action="sauvegarder">Sauvegarder maintenant</button></div>
        <p class="discret" style="margin:0">Dossier : <code>${esc(i.dossierSauvegardes)}</code></p>
        ${i.sauvegardes.length ? `<p class="discret" style="margin:6px 0 0">Dernière : ${esc(i.sauvegardes[0])}</p>` : ''}
      </div>
    </div>
    <div class="grille grille-2">
      <div class="carte">
        <h3>Mon entreprise</h3>
        <form class="formulaire" id="form-nom" aria-label="Nom de l'entreprise">
          <label class="champ">Nom affiché en haut<input type="text" name="nomEntreprise" value="${esc(d.reglages.nomEntreprise)}" aria-label="Nom de l'entreprise"></label>
          <button type="submit">Enregistrer le nom</button>
        </form>
      </div>
      <div class="carte">
        <h3>Solde de départ de la courbe</h3>
        <p class="discret">Solde actuel calculé : <strong>${euros(serieSolde().slice(-1)[0]?.solde ?? d.reglages.soldeInitial)}</strong>.
          S'il ne correspond pas à votre banque, tapez le vrai solde affiché par votre banque à la date de la dernière ligne importée.</p>
        <form class="formulaire" id="form-solde" aria-label="Recaler le solde">
          <label class="champ">Solde réel selon ma banque (€)<input type="text" name="soldeActuel" inputmode="decimal" placeholder="12 500,00" aria-label="Solde réel selon ma banque"></label>
          <button type="submit">Recaler le solde</button>
        </form>
      </div>
    </div>
    <div class="carte">
      <h3>Données d'exemple</h3>
      <p class="discret">Des clients et fournisseurs inventés (Client A, Client B, Papeterie X…) pour essayer l'appli sans risque.
        Deux fichiers de test sont aussi créés dans <code>${esc(i.dossierExemples)}</code> : un relevé de banque et une liste de factures.</p>
      <div class="barre">
        <button type="button" data-action="charger-exemples">Charger les données d'exemple</button>
        <button type="button" class="danger" data-action="effacer-exemples">Effacer les données d'exemple</button>
      </div>
    </div>
    <div class="carte">
      <h3>Où sont mes données ?</h3>
      <p class="discret" style="margin:0">Dans un seul fichier sur cet ordinateur : <code>${esc(i.fichierDonnees)}</code></p>
      <div class="barre" style="margin:14px 0 0">
        <button type="button" class="${conf ? 'danger-plein' : 'danger'}" data-action="tout-effacer">${conf ? 'Confirmer : tout effacer' : 'Tout effacer et repartir de zéro'}</button>
        ${conf ? '<button type="button" data-action="annuler">Annuler</button><span class="discret">Une copie de sauvegarde sera faite juste avant.</span>' : ''}
      </div>
    </div>`;
}

const VUES = { tresorerie: vueTresorerie, pointer: vuePointer, banque: vueBanque, factures: vueFactures, reglages: vueReglages };

// ---------- Événements ----------

document.addEventListener('click', async (e) => {
  const onglet = e.target.closest('[data-onglet],[data-aller]');
  if (onglet) {
    etat.onglet = onglet.dataset.onglet || onglet.dataset.aller;
    etat.confirmer = null;
    history.replaceState(null, '', '#' + etat.onglet);
    rendre();
    document.getElementById('contenu').focus();
    window.scrollTo(0, 0);
    return;
  }
  const b = e.target.closest('[data-action]');
  if (!b) return;
  const a = b.dataset.action;
  const ancienneConfirmation = etat.confirmer;
  etat.confirmer = null;

  if (a === 'pointer') {
    const f = facture(b.dataset.facture);
    await agir('/api/pointer', { ligneId: b.dataset.ligne, factureId: b.dataset.facture }, `Pointé : facture ${descFacture(f)} marquée payée.`);
  } else if (a === 'pointer-choix') {
    const id = document.getElementById('choix-' + b.dataset.ligne).value;
    if (!id) { message('Choisissez d\'abord une facture dans la liste.', true); return; }
    const f = facture(id);
    await agir('/api/pointer', { ligneId: b.dataset.ligne, factureId: id }, `Pointé : facture ${descFacture(f)} marquée payée.`);
  } else if (a === 'statut') {
    const textes = { a_verifier: 'Ligne mise de côté « À vérifier ».', a_pointer: 'Ligne remise « À pointer ».', sans_facture: 'Ligne marquée « Sans facture ».' };
    await agir('/api/banque/statut', { ligneId: b.dataset.ligne, statut: b.dataset.statut }, textes[b.dataset.statut]);
  } else if (a === 'depointer') {
    await agir('/api/depointer', { ligneId: b.dataset.ligne }, 'Ligne dépointée : la facture repasse en « non payée ».');
  } else if (a === 'payee') {
    await agir('/api/factures/payee', { factureId: b.dataset.facture, payee: b.dataset.valeur === 'oui' }, b.dataset.valeur === 'oui' ? 'Facture marquée payée.' : 'Facture marquée non payée.');
  } else if (a === 'supprimer-facture') {
    const cle = 'suppr-' + b.dataset.facture;
    if (ancienneConfirmation === cle) {
      await agir('/api/factures/supprimer', { factureId: b.dataset.facture }, 'Facture supprimée.');
    } else { etat.confirmer = cle; rendre(); }
  } else if (a === 'filtre-factures') {
    etat.filtreFactures = b.dataset.valeur; rendre();
  } else if (a === 'filtre-banque') {
    etat.filtreBanque = b.dataset.valeur; rendre();
  } else if (a === 'sauvegarder') {
    await agir('/api/sauvegarder', {}, (r) => `Copie de sauvegarde faite : ${r.nom}`);
  } else if (a === 'charger-exemples') {
    await agir('/api/exemples/charger', {}, 'Données d\'exemple chargées.');
  } else if (a === 'effacer-exemples') {
    await agir('/api/exemples/effacer', {}, 'Données d\'exemple effacées. Vos vraies données sont intactes.');
  } else if (a === 'tout-effacer') {
    if (ancienneConfirmation === 'tout-effacer') {
      await agir('/api/tout-effacer', {}, 'Tout a été effacé (une copie de sauvegarde a été faite juste avant).');
    } else { etat.confirmer = 'tout-effacer'; rendre(); }
  } else if (a === 'modifier-note') {
    etat.noteEnCours = b.dataset.ligne; rendre();
    const champ = document.getElementById('note-' + b.dataset.ligne);
    if (champ) champ.focus();
  } else if (a === 'annuler') {
    rendre();
  }
});

document.addEventListener('change', async (e) => {
  const t = e.target;
  if (t.id === 'fichier-releve' && t.files[0]) {
    const fichier = t.files[0];
    const contenu = await lireFichier(fichier);
    await agir('/api/banque/importer', { fichier: fichier.name, contenu },
      (r) => `Relevé importé : ${r.ajoutees} nouvelle(s) ligne(s), ${r.dejaPresentes} déjà présente(s) (pas recréées)${r.ignorees ? `, ${r.ignorees} ligne(s) ignorée(s) (titres, totaux…)` : ''}. Colonnes lues : date = « ${r.colonnes.date} », libellé = « ${r.colonnes.libelle} », montant = « ${r.colonnes.montant} ».`);
  }
  if (t.id === 'fichier-factures' && t.files[0]) {
    const contenu = await lireFichier(t.files[0]);
    const typeParDefaut = document.getElementById('type-import').value;
    await agir('/api/factures/importer', { contenu, typeParDefaut },
      (r) => `Factures importées : ${r.ajoutees} nouvelle(s), ${r.dejaPresentes} déjà présente(s)${r.ignorees ? `, ${r.ignorees} ligne(s) illisible(s) ignorée(s)` : ''}.`);
  }
});

document.addEventListener('input', (e) => {
  if (e.target.id === 'recherche-banque') {
    etat.recherche = e.target.value;
    const pos = e.target.selectionStart;
    rendre();
    const champ = document.getElementById('recherche-banque');
    champ.focus(); champ.setSelectionRange(pos, pos);
  }
});

document.addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = e.target;
  const v = Object.fromEntries(new FormData(f));
  if (f.id === 'form-facture') {
    const r = await agir('/api/factures/ajouter', { ...v, payee: !!v.payee }, `Facture ${v.numero || ''} ${v.nom} ajoutée.`);
    if (r) { etat.filtreFactures = 'toutes'; rendre(); }
  } else if (f.id === 'form-nom') {
    await agir('/api/reglages', { nomEntreprise: v.nomEntreprise }, 'Nom enregistré.');
  } else if (f.classList.contains('form-note')) {
    const r = await agir('/api/banque/note', { ligneId: f.dataset.ligne, note: v.note }, v.note.trim() ? 'Note enregistrée.' : 'Note effacée.');
    if (r) { etat.noteEnCours = null; rendre(); }
  } else if (f.id === 'form-solde') {
    await agir('/api/reglages', { soldeActuel: v.soldeActuel }, 'Solde recalé.');
  }
});

window.addEventListener('hashchange', () => {
  const o = location.hash.slice(1);
  if (VUES[o] && o !== etat.onglet) { etat.onglet = o; rendre(); }
});

recharger().catch(() => message('Impossible de joindre Ma compta. Vérifiez que la fenêtre de démarrage est toujours ouverte.', true));
