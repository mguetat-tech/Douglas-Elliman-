/* API du cercle privé off-market (données dans Netlify Blobs, jamais dans le dépôt public) */
import { getStore } from '@netlify/blobs';
import { createHandler } from '../lib/offmarket-core.mjs';

export default (req, context) =>
  createHandler({
    store: getStore({ name: 'offmarket', consistency: 'strong' }),
    adminPassword: process.env.OFFMARKET_ADMIN_PASSWORD,
    contact: process.env.OFFMARKET_CONTACT
  })(req, context);

export const config = { path: '/api/offmarket' };
