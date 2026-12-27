import test from 'node:test';
import assert from 'node:assert/strict';
import { createAlert, AlertError } from '../lib/alert.mjs';

const base = { apiKey: 'cle', to: 'agence@example.com', siteUrl: 'https://x.test' };

test('sans clé ou sans destinataire, pas d’alerte', () => {
  assert.equal(createAlert({ ...base, apiKey: undefined }), null);
  assert.equal(createAlert({ ...base, to: '' }), null);
});

test('envoie au seul destinataire configuré, avec le lien d’administration', async () => {
  let sent;
  await createAlert({ ...base, fetch: async (url, o) => { sent = { url, ...o, body: JSON.parse(o.body) }; return new Response('{}'); } })('request');
  assert.equal(sent.url, 'https://api.resend.com/emails');
  assert.equal(sent.headers.Authorization, 'Bearer cle');
  assert.deepEqual(sent.body.to, ['agence@example.com']);
  assert.match(sent.body.text, /https:\/\/x\.test\/off-market-admin\.html/);
});

test('les refus deviennent des messages clairs', async () => {
  for (const status of [401, 403, 429, 500]) {
    await assert.rejects(createAlert({ ...base, fetch: async () => new Response('', { status }) })('test'), AlertError);
  }
  await assert.rejects(createAlert({ ...base, fetch: async () => { throw new Error('réseau'); } })('visit'), /injoignable/);
});
