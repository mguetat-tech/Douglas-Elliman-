import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import match from '../../off-market-match.js';
import { BANDS } from '../lib/offmarket-core.mjs';

const B = '3 – 6 M€';
const m = (name, o = {}) => ({ id: name, name, status: 'approved', token: 'jeton', profile: 'buy', budget: B, timing: '', lang: 'fr', ...o });
const names = (l) => l.map((x) => x.name);

test('bons acheteurs, les plus pressés d’abord ; budget inconnu à part', () => {
  const r = match.match({ band: B }, [
    m('sans date'), m('plus tard', { timing: 'later' }), m('maintenant', { timing: 'now' }), m('six mois', { timing: '6m', profile: 'both' }),
    m('vendeur', { profile: 'sell' }), m('coupé', { status: 'refused' }), m('à valider', { status: 'pending' }),
    m('autre budget', { budget: '10 M€ +' }), m('inconnu', { budget: '' }), m('ancien', { budget: undefined, profile: undefined, timing: 'now' })
  ]);
  assert.deepEqual(names(r.matched), ['maintenant', 'six mois', 'plus tard', 'sans date']);
  assert.deepEqual(names(r.unknown), ['ancien', 'inconnu']);
});

test('numéros WhatsApp : mobiles français et internationaux, rien si ambigu', () => {
  for (const p of ['06 12 34 56 78', '06.12.34.56.78', '+33 6 12 34 56 78', '+33 (0)6 12 34 56 78', '0033612345678', '33612345678']) assert.equal(match.whatsapp(p), '33612345678', p);
  assert.equal(match.whatsapp('+44 7700 900123'), '447700900123');
  for (const p of ['', undefined, '04 50 21 00 00', '+33 4 50 21 00 00', '612345678', '7700 900123', 'appelez-moi', '06 12 34 56 78 ou 79']) assert.equal(match.whatsapp(p), null, String(p));
});

test('message dans la langue du client, avec son lien et sans détail du bien', () => {
  const fr = match.message(m('Anne'), 'https://x.test'), en = match.message(m('John', { lang: 'en', nda: {} }), 'https://x.test');
  assert.match(fr, /^Bonjour Anne,/); assert.match(fr, /https:\/\/x\.test\/off-market\.html#t=jeton/); assert.match(fr, /engagement/);
  assert.match(en, /^Hello John,/); assert.doesNotMatch(en, /undertaking/);
});

test('mêmes tranches dans le formulaire, le serveur et l’administration', async () => {
  const html = await readFile(new URL('../../off-market.html', import.meta.url), 'utf8');
  const form = [...html.match(/<select id="budget">(.*?)<\/select>/s)[1].matchAll(/<option>(.*?)<\/option>/g)].map((x) => x[1]);
  assert.deepEqual(form, match.BANDS);
  assert.deepEqual(BANDS, match.BANDS);
});
