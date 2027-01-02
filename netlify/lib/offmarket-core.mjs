/* Logique du cercle privé off-market, indépendante de Netlify pour pouvoir être testée. */
import { createHash, randomBytes, randomUUID, timingSafeEqual } from 'node:crypto';
import { AlertError } from './alert.mjs';
import { NDA } from './nda.mjs';

/* Mêmes tranches que le formulaire client et off-market-match.js (vérifié par un test) */
export const BANDS = ['1,5 – 3 M€', '3 – 6 M€', '6 – 10 M€', '10 M€ +'];

const MIN_PASSWORD = 12;
const MAX_PHOTO = 3_000_000;
const MAX_PHOTOS = 12;
const HOUR = 3_600_000;
const MAX_ALERTS = 10; // par heure, pour ne pas inonder la boîte de l'agence
const ID = /^[0-9a-f-]{36}$/;

class HttpError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

const json = (data, status = 200) => new Response(JSON.stringify(data), {
  status, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }
});
const sha = (s) => createHash('sha256').update(String(s)).digest();
const oneOf = (v, list) => (list.includes(v) ? v : '');
const text = (v, max) => (typeof v === 'string' ? v.trim().slice(0, max) : '');
const bearer = (req) => (req.headers.get('authorization') || '').replace(/^Bearer /, '');
const checkId = (id) => { if (!ID.test(id || '')) throw new HttpError(400, 'Identifiant invalide'); return id; };

export function createHandler({ store, adminPassword, contact, alert = null, now = Date.now }) {
  const read = (key) => store.get(key, { type: 'json' });
  const all = async (prefix) => {
    const { blobs } = await store.list({ prefix });
    return (await Promise.all(blobs.map((b) => read(b.key)))).filter(Boolean);
  };

  /* Compteur par adresse IP (hachée) et par fenêtre de temps */
  const limitKey = (kind, ip) => `limit/${kind}/${sha(ip).toString('hex').slice(0, 24)}`;
  const count = async (kind, ip) => {
    const c = await read(limitKey(kind, ip));
    return c && c.until > now() ? c : { n: 0, until: now() + HOUR };
  };
  const bump = async (kind, ip) => {
    const c = await count(kind, ip);
    await store.setJSON(limitKey(kind, ip), { ...c, n: c.n + 1 });
  };

  const requireAdmin = async (req, ip) => {
    if (!adminPassword || adminPassword.length < MIN_PASSWORD) {
      throw new HttpError(503, `Configurez OFFMARKET_ADMIN_PASSWORD (${MIN_PASSWORD} caractères minimum) dans Netlify`);
    }
    if ((await count('login', ip)).n >= 10) throw new HttpError(429, 'Trop de tentatives, réessayez dans une heure');
    if (!timingSafeEqual(sha(bearer(req)), sha(adminPassword))) {
      await bump('login', ip);
      throw new HttpError(401, 'Mot de passe incorrect');
    }
  };

  const requireMember = async (req) => {
    const token = bearer(req);
    if (!/^[\w-]{43}$/.test(token)) throw new HttpError(401, 'Lien invalide');
    const link = await read(`token/${token}`);
    const member = link && await read(`member/${link.id}`);
    if (!member || member.status !== 'approved' || member.token !== token) throw new HttpError(401, 'Lien invalide ou expiré');
    return member;
  };

  const photo = async (id) => {
    const data = await store.get(`photo/${checkId(id)}`, { type: 'arrayBuffer' });
    if (!data) throw new HttpError(404, 'Photo introuvable');
    return new Response(data, { headers: { 'Content-Type': 'image/jpeg', 'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff' } });
  };

  /* L'action du client est déjà enregistrée : un échec de l'alerte ne doit jamais la bloquer */
  const notify = async (kind) => {
    if (!alert) return;
    try {
      if ((await count('alert', kind)).n >= MAX_ALERTS) return;
      await bump('alert', kind);
      await alert(kind);
    } catch (err) { console.error('Alerte non envoyée :', err.message); }
  };

  const publicActions = {
    config: async () => json({ contact: contact || '' }),

    request: async ({ body, ip }) => {
      if (body.website) return json({ ok: true }); // champ piège : robot
      if ((await count('request', ip)).n >= 5) throw new HttpError(429, 'Trop de demandes, réessayez plus tard');
      const member = {
        id: randomUUID(), status: 'pending', createdAt: new Date(now()).toISOString(),
        name: text(body.name, 100), instagram: text(body.instagram, 60).replace(/^@+/, ''),
        email: text(body.email, 200).toLowerCase(), phone: text(body.phone, 40),
        budget: text(body.budget, 60), project: text(body.project, 1000),
        profile: oneOf(body.profile, ['buy', 'sell', 'both']) || 'buy', timing: oneOf(body.timing, ['now', '6m', 'later']),
        referral: text(body.referral, 100), source: oneOf(body.source, ['bio', 'story', 'message', 'page']),
        lang: body.lang === 'en' ? 'en' : 'fr', interests: [], visits: []
      };
      if (!member.name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(member.email)) throw new HttpError(400, 'Nom et e-mail valides obligatoires');
      if (body.consent !== true) throw new HttpError(400, 'Le consentement est obligatoire');
      member.consentAt = member.createdAt;
      await bump('request', ip);
      await store.setJSON(`member/${member.id}`, member);
      await notify('request');
      return json({ ok: true });
    }
  };

  const signed = (member) => member.nda?.version === NDA.version;

  const memberActions = {
    nda: async ({ member }) => json({ name: member.name, lang: member.lang, signed: signed(member), version: NDA.version, fr: NDA.fr, en: NDA.en }),
    sign: async ({ member, body }) => {
      if (signed(member)) return json({ ok: true });
      const name = text(body.name, 100);
      if (body.version !== NDA.version) throw new HttpError(409, 'Le texte a changé, rechargez la page');
      if (name.length < 3 || body.accept !== true) throw new HttpError(400, 'Nom complet et acceptation obligatoires');
      const lang = body.lang === 'en' ? 'en' : 'fr';
      const nda = { version: NDA.version, name, lang, signedAt: new Date(now()).toISOString(), text: NDA[lang] };
      await store.setJSON(`member/${member.id}`, { ...member, nda });
      return json({ ok: true });
    },
    listings: async ({ member }) => {
      await store.setJSON(`member/${member.id}`, { ...member, lastVisit: new Date(now()).toISOString() });
      const items = (await all('listing/')).filter((l) => l.published).sort((a, b) => b.createdAt.localeCompare(a.createdAt))
        .map(({ band, ...l }) => l); // la tranche de budget reste interne à l'agence
      return json({ name: member.name, lang: member.lang, interests: member.interests, visits: (member.visits || []).map((v) => v.id), listings: items });
    },
    photo: async ({ url }) => {
      const id = checkId(url.searchParams.get('id'));
      const visible = (await all('listing/')).some((l) => l.published && l.photos.includes(id));
      if (!visible) throw new HttpError(404, 'Photo introuvable');
      return photo(id);
    },
    interest: async ({ member, body }) => {
      const listing = await read(`listing/${checkId(body.id)}`);
      if (!listing || !listing.published) throw new HttpError(404, 'Bien introuvable');
      if (!member.interests.includes(listing.id)) {
        await store.setJSON(`member/${member.id}`, { ...member, interests: [...member.interests, listing.id] });
      }
      return json({ ok: true });
    },
    visit: async ({ member, body }) => {
      const listing = await read(`listing/${checkId(body.id)}`);
      if (!listing || !listing.published) throw new HttpError(404, 'Bien introuvable');
      const visits = member.visits || [];
      if (!visits.some((v) => v.id === listing.id)) {
        await store.setJSON(`member/${member.id}`, { ...member, visits: [...visits, { id: listing.id, at: new Date(now()).toISOString() }] });
        await notify('visit');
      }
      return json({ ok: true });
    }
  };

  const getMember = async (id) => {
    const m = await read(`member/${checkId(id)}`);
    if (!m) throw new HttpError(404, 'Demande introuvable');
    return m;
  };

  const adminActions = {
    'admin-test-alert': async () => {
      if (!alert) throw new HttpError(503, 'Alertes non configurées : ajoutez RESEND_API_KEY et OFFMARKET_ALERT_EMAIL dans Netlify, puis redéployez');
      try { await alert('test'); } catch (err) {
        if (err instanceof AlertError) throw new HttpError(502, err.message);
        throw err;
      }
      return json({ ok: true });
    },
    'admin-data': async () => json({ members: await all('member/'), listings: await all('listing/') }),
    'admin-photo': async ({ url }) => photo(url.searchParams.get('id')),

    'admin-member': async ({ body }) => {
      const m = await getMember(body.id);
      if (m.token) await store.delete(`token/${m.token}`);
      if (body.op === 'delete') { await store.delete(`member/${m.id}`); return json({ ok: true }); }
      if (body.op === 'approve') {
        const token = randomBytes(32).toString('base64url');
        const next = { ...m, status: 'approved', token };
        await store.setJSON(`token/${token}`, { id: m.id });
        await store.setJSON(`member/${m.id}`, next);
        return json({ member: next });
      }
      if (body.op === 'refuse') {
        const next = { ...m, status: 'refused' };
        delete next.token;
        await store.setJSON(`member/${m.id}`, next);
        return json({ member: next });
      }
      throw new HttpError(400, 'Action inconnue');
    },

    'admin-notified': async ({ body }) => {
      const m = await getMember(body.id);
      const listing = checkId(body.listing);
      let notified = m.notified || [];
      if (body.on === true) {
        const l = await read(`listing/${listing}`);
        if (!l || !l.published) throw new HttpError(404, 'Bien introuvable ou non publié');
        if (m.status !== 'approved') throw new HttpError(409, 'L’accès de ce client n’est plus ouvert');
        if (!notified.some((n) => n.id === listing)) notified = [...notified, { id: listing, at: new Date(now()).toISOString() }];
      } else notified = notified.filter((n) => n.id !== listing);
      await store.setJSON(`member/${m.id}`, { ...m, notified });
      return json({ ok: true });
    },

    'admin-listing': async ({ body }) => {
      const old = body.id ? await read(`listing/${checkId(body.id)}`) : null;
      if (body.id && !old) throw new HttpError(404, 'Bien introuvable');
      const l = {
        id: old ? old.id : randomUUID(), createdAt: old ? old.createdAt : new Date(now()).toISOString(),
        titleFr: text(body.titleFr, 120), titleEn: text(body.titleEn, 120), sector: text(body.sector, 80),
        surface: text(body.surface, 20), bedrooms: text(body.bedrooms, 10),
        textFr: text(body.textFr, 4000), textEn: text(body.textEn, 4000),
        price: text(body.price, 60), band: oneOf(body.band, BANDS), legal: text(body.legal, 1500), published: body.published === true,
        photos: (Array.isArray(body.photos) ? body.photos : []).slice(0, MAX_PHOTOS).map(checkId)
      };
      if (!l.titleFr) throw new HttpError(400, 'Le titre français est obligatoire');
      if (l.price && !l.legal) throw new HttpError(400, 'Un prix affiché exige les mentions légales (honoraires, DPE/GES, Géorisques)');
      await store.setJSON(`listing/${l.id}`, l);
      for (const p of old ? old.photos : []) if (!l.photos.includes(p)) await store.delete(`photo/${p}`);
      return json({ listing: l });
    },

    'admin-listing-delete': async ({ body }) => {
      const l = await read(`listing/${checkId(body.id)}`);
      if (!l) throw new HttpError(404, 'Bien introuvable');
      await store.delete(`listing/${l.id}`);
      for (const p of l.photos) await store.delete(`photo/${p}`);
      return json({ ok: true });
    },

    'admin-upload': async ({ req }) => {
      const data = new Uint8Array(await req.arrayBuffer());
      if (data.length > MAX_PHOTO) throw new HttpError(413, 'Photo trop lourde');
      if (data[0] !== 0xff || data[1] !== 0xd8) throw new HttpError(400, 'Format JPEG attendu');
      const id = randomUUID();
      await store.set(`photo/${id}`, data.buffer);
      return json({ id });
    }
  };

  const GET = new Set(['config', 'nda', 'listings', 'photo', 'admin-data', 'admin-photo']);

  return async (req, context = {}) => {
    try {
      const url = new URL(req.url);
      const action = url.searchParams.get('action') || '';
      const ip = context.ip || 'inconnue';
      const group = [publicActions, memberActions, adminActions].find((g) => Object.hasOwn(g, action));
      if (!group) throw new HttpError(404, 'Action inconnue');
      if (req.method !== (GET.has(action) ? 'GET' : 'POST')) throw new HttpError(405, 'Méthode non autorisée');
      if (group === adminActions) await requireAdmin(req, ip);
      const member = group === memberActions ? await requireMember(req) : null;
      if (member && action !== 'nda' && action !== 'sign' && !signed(member)) throw new HttpError(403, 'Engagement de confidentialité à signer');
      let body = {};
      if (req.method === 'POST' && action !== 'admin-upload') {
        const raw = await req.text();
        if (raw.length > 50_000) throw new HttpError(413, 'Requête trop longue');
        try { body = JSON.parse(raw); } catch { throw new HttpError(400, 'Requête invalide'); }
        if (!body || typeof body !== 'object') throw new HttpError(400, 'Requête invalide');
      }
      return await group[action]({ req, url, body, ip, member });
    } catch (err) {
      if (err instanceof HttpError) return json({ error: err.message }, err.status);
      console.error(err);
      return json({ error: 'Erreur interne' }, 500);
    }
  };
}
