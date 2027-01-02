import test from 'node:test';
import assert from 'node:assert/strict';
import { createHandler } from '../lib/offmarket-core.mjs';
import { AlertError } from '../lib/alert.mjs';
import { NDA } from '../lib/nda.mjs';
import { memoryStore } from './memory-store.mjs';

const PW = 'mot-de-passe-de-test';
function app(opts = {}) {
  const store = memoryStore();
  let t = Date.parse('2026-12-27T10:00:00Z');
  const h = createHandler({ store, adminPassword: PW, now: () => t, ...opts });
  const call = async (action, { body, auth, method, query = '', raw, ip = '1.1.1.1' } = {}) => {
    const has = body !== undefined || raw !== undefined;
    const r = await h(new Request(`https://x.test/api/offmarket?action=${action}${query}`, {
      method: method || (has ? 'POST' : 'GET'), body: raw ?? (body && JSON.stringify(body)),
      headers: auth ? { Authorization: `Bearer ${auth}` } : {}
    }), { ip });
    return { status: r.status, data: r.headers.get('content-type').includes('json') ? await r.json() : await r.arrayBuffer() };
  };
  return { store, call, skip: (ms) => { t += ms; } };
}
const person = { name: 'Client Test', email: 'client@example.com', instagram: '@client', consent: true };
const jpeg = new Uint8Array([0xff, 0xd8, 0xff, 1]);
const signature = { version: NDA.version, name: 'Client Test', accept: true, lang: 'fr' };
async function join(a, sign = true) {
  await a.call('request', { body: person });
  const { members } = (await a.call('admin-data', { auth: PW })).data;
  const m = (await a.call('admin-member', { auth: PW, body: { id: members[0].id, op: 'approve' } })).data.member;
  if (sign) assert.equal((await a.call('sign', { auth: m.token, body: signature })).status, 200);
  return m;
}

test('parcours complet : demande, validation, biens, intérêt', async () => {
  const a = app();
  const m = await join(a);
  assert.equal(m.instagram, 'client');
  const up = await a.call('admin-upload', { auth: PW, raw: jpeg });
  const l = (await a.call('admin-listing', { auth: PW, body: { titleFr: 'Chalet', published: true, photos: [up.data.id] } })).data.listing;
  await a.call('admin-listing', { auth: PW, body: { titleFr: 'Brouillon', published: false } });
  const seen = (await a.call('listings', { auth: m.token })).data;
  assert.deepEqual(seen.listings.map((x) => x.titleFr), ['Chalet']);
  assert.equal((await a.call('photo', { auth: m.token, query: `&id=${up.data.id}` })).status, 200);
  assert.equal((await a.call('interest', { auth: m.token, body: { id: l.id } })).status, 200);
  assert.deepEqual((await a.call('admin-data', { auth: PW })).data.members[0].interests, [l.id]);
});

test('sans engagement signé, ni bien ni photo ; la preuve est conservée', async () => {
  const a = app();
  const m = await join(a, false);
  const id = (await a.call('admin-upload', { auth: PW, raw: jpeg })).data.id;
  const l = (await a.call('admin-listing', { auth: PW, body: { titleFr: 'Secret', published: true, photos: [id] } })).data.listing;
  const locked = async () => [
    (await a.call('listings', { auth: m.token })).status,
    (await a.call('photo', { auth: m.token, query: `&id=${id}` })).status,
    (await a.call('interest', { auth: m.token, body: { id: l.id } })).status
  ];
  assert.deepEqual(await locked(), [403, 403, 403]);
  assert.equal((await a.call('nda', { auth: m.token })).data.signed, false);
  assert.equal((await a.call('nda')).status, 401);
  assert.equal((await a.call('sign', { auth: m.token, body: { ...signature, accept: false } })).status, 400);
  assert.equal((await a.call('sign', { auth: m.token, body: { ...signature, name: ' ' } })).status, 400);
  assert.equal((await a.call('sign', { auth: m.token, body: { ...signature, version: 'ancienne' } })).status, 409);
  assert.deepEqual(await locked(), [403, 403, 403]);
  await a.call('sign', { auth: m.token, body: signature });
  assert.deepEqual(await locked(), [200, 200, 200]);
  await a.call('sign', { auth: m.token, body: { ...signature, name: 'Autre Nom' } });
  const kept = (await a.call('admin-data', { auth: PW })).data.members[0];
  assert.equal(kept.nda.name, 'Client Test');
  assert.equal(kept.nda.text, NDA.fr);
  a.store.map.set(`member/${m.id}`, JSON.stringify({ ...kept, nda: { ...kept.nda, version: 'ancienne' } }));
  assert.deepEqual(await locked(), [403, 403, 403]);
});

test('sans lien valide, rien n’est visible', async () => {
  const a = app();
  for (const auth of [undefined, 'x', 'a'.repeat(43), PW]) assert.equal((await a.call('listings', { auth })).status, 401);
  assert.equal((await a.call('photo', { query: '&id=x' })).status, 401);
});

test('refuser, supprimer ou revalider coupe l’ancien lien', async () => {
  for (const op of ['refuse', 'delete', 'approve']) {
    const a = app();
    const m = await join(a);
    await a.call('admin-member', { auth: PW, body: { id: m.id, op } });
    assert.equal((await a.call('listings', { auth: m.token })).status, 401, op);
  }
});

test('photo d’un brouillon invisible pour un membre, effacée avec le bien', async () => {
  const a = app();
  const m = await join(a);
  const id = (await a.call('admin-upload', { auth: PW, raw: jpeg })).data.id;
  const l = (await a.call('admin-listing', { auth: PW, body: { titleFr: 'B', photos: [id] } })).data.listing;
  assert.equal((await a.call('photo', { auth: m.token, query: `&id=${id}` })).status, 404);
  await a.call('admin-listing-delete', { auth: PW, body: { id: l.id } });
  assert.equal(a.store.map.has(`photo/${id}`), false);
});

test('administration protégée et bloquée après 10 essais', async () => {
  const a = app();
  for (let i = 0; i < 10; i++) assert.equal((await a.call('admin-data', { auth: 'faux' })).status, 401);
  assert.equal((await a.call('admin-data', { auth: PW })).status, 429);
  assert.equal((await a.call('admin-data', { auth: PW, ip: '2.2.2.2' })).status, 200);
  a.skip(3_600_001);
  assert.equal((await a.call('admin-data', { auth: PW })).status, 200);
  assert.equal((await app({ adminPassword: undefined }).call('admin-data', { auth: '' })).status, 503);
  assert.equal((await app({ adminPassword: 'court' }).call('admin-data', { auth: 'court' })).status, 503);
});

test('demande : consentement, e-mail, robots et limite', async () => {
  const a = app();
  assert.equal((await a.call('request', { body: { ...person, consent: false } })).status, 400);
  assert.equal((await a.call('request', { body: { ...person, email: 'non' } })).status, 400);
  await a.call('request', { body: { ...person, website: 'spam' } });
  assert.equal((await a.call('admin-data', { auth: PW })).data.members.length, 0);
  for (let i = 0; i < 5; i++) await a.call('request', { body: person });
  assert.equal((await a.call('request', { body: person })).status, 429);
});

test('alerte : une par demande, plafonnée, sans jamais bloquer la demande', async () => {
  let calls = [];
  const a = app({ alert: async (...args) => { calls.push(args); throw new Error('panne'); } });
  for (let i = 0; i < 12; i++) assert.equal((await a.call('request', { body: person, ip: `3.3.3.${i}` })).status, 200);
  assert.equal((await a.call('admin-data', { auth: PW })).data.members.length, 12);
  assert.equal(calls.length, 10);
  assert.ok(calls.every((c) => c.length === 1 && c[0] === 'request'), 'aucune donnée client transmise');
  await a.call('request', { body: { ...person, website: 'spam' }, ip: '4.4.4.4' });
  a.skip(3_600_001);
  await a.call('request', { body: person, ip: '4.4.4.4' });
  assert.equal(calls.length, 11);
});

test('profil, provenance et recommandation ; valeurs inconnues ignorées', async () => {
  const a = app();
  await a.call('request', { body: { ...person, profile: 'sell', timing: '6m', referral: 'Un ami', source: 'bio' } });
  await a.call('request', { body: { ...person, name: 'Autre', profile: 'x', timing: 'x', source: '<x>' } });
  const list = (await a.call('admin-data', { auth: PW })).data.members;
  const pick = (n) => { const { profile, timing, referral, source } = list.find((m) => m.name === n); return [profile, timing, referral, source]; };
  assert.deepEqual(pick('Client Test'), ['sell', '6m', 'Un ami', 'bio']);
  assert.deepEqual(pick('Autre'), ['buy', '', '', '']);
});

test('visite : une seule fois par bien, avec alerte, après signature', async () => {
  const kinds = [];
  const a = app({ alert: async (k) => { kinds.push(k); } });
  const m = await join(a, false);
  const mk = async (b) => (await a.call('admin-listing', { auth: PW, body: b })).data.listing;
  const l = await mk({ titleFr: 'A', published: true }), draft = await mk({ titleFr: 'B' });
  assert.equal((await a.call('visit', { auth: m.token, body: { id: l.id } })).status, 403);
  await a.call('sign', { auth: m.token, body: signature });
  assert.equal((await a.call('visit', { auth: m.token, body: { id: draft.id } })).status, 404);
  for (let i = 0; i < 2; i++) assert.equal((await a.call('visit', { auth: m.token, body: { id: l.id } })).status, 200);
  assert.deepEqual((await a.call('listings', { auth: m.token })).data.visits, [l.id]);
  assert.deepEqual(kinds, ['request', 'visit']);
  // Client inscrit avant cette version : pas de champ « visits »
  const old = JSON.parse(a.store.map.get(`member/${m.id}`)); delete old.visits;
  a.store.map.set(`member/${m.id}`, JSON.stringify(old));
  assert.deepEqual((await a.call('listings', { auth: m.token })).data.visits, []);
});

test('test d’alerte réservé à l’administration', async () => {
  assert.equal((await app().call('admin-test-alert', { body: {}, auth: PW })).status, 503);
  let ok = 0;
  const a = app({ alert: async (kind) => { if (kind === 'test') ok++; } });
  assert.equal((await a.call('admin-test-alert', { body: {} })).status, 401);
  assert.equal((await a.call('admin-test-alert', { body: {}, auth: PW })).status, 200);
  assert.equal(ok, 1);
  const ko = app({ alert: async () => { throw new AlertError('Clé refusée'); } });
  const r = await ko.call('admin-test-alert', { body: {}, auth: PW });
  assert.deepEqual([r.status, r.data.error], [502, 'Clé refusée']);
});

test('un prix exige les mentions légales ; seules les photos JPEG passent', async () => {
  const a = app();
  assert.equal((await a.call('admin-listing', { auth: PW, body: { titleFr: 'C', price: '5 M€' } })).status, 400);
  assert.equal((await a.call('admin-upload', { auth: PW, raw: '<svg>' })).status, 400);
  assert.equal((await a.call('request', { method: 'GET' })).status, 405);
  assert.equal((await a.call('constructor')).status, 404);
});

test('tranche de budget validée et jamais transmise au client', async () => {
  const a = app();
  const m = await join(a);
  const mk = async (band) => (await a.call('admin-listing', { auth: PW, body: { titleFr: 'C', published: true, band } })).data.listing;
  assert.equal((await mk('3 – 6 M€')).band, '3 – 6 M€');
  assert.equal((await mk('n’importe quoi')).band, '');
  const { listings } = (await a.call('listings', { auth: m.token })).data;
  assert.equal(listings.length, 2);
  for (const l of listings) assert.ok(!('band' in l));
});

test('client prévenu : noté une fois, annulable, réservé à l’administration', async () => {
  const a = app();
  const m = await join(a);
  const mk = async (b) => (await a.call('admin-listing', { auth: PW, body: b })).data.listing;
  const l = await mk({ titleFr: 'A', published: true }), draft = await mk({ titleFr: 'B' });
  const note = (listing, on, auth = PW) => a.call('admin-notified', { auth, body: { id: m.id, listing, on } });
  const notified = async () => (await a.call('admin-data', { auth: PW })).data.members[0].notified;
  assert.equal((await note(l.id, true, m.token)).status, 401);
  assert.equal((await note(draft.id, true)).status, 404);
  assert.equal((await note(l.id, true)).status, 200);
  a.skip(60_000);
  await note(l.id, true);
  assert.deepEqual(await notified(), [{ id: l.id, at: '2026-12-27T10:00:00.000Z' }]);
  assert.ok(!('notified' in (await a.call('listings', { auth: m.token })).data));
  await note(l.id, false);
  assert.deepEqual(await notified(), []);
  await a.call('admin-member', { auth: PW, body: { id: m.id, op: 'refuse' } });
  assert.equal((await note(l.id, true)).status, 409);
});
