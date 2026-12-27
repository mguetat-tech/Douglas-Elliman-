/* Alerte e-mail à l'agence (service Resend). Ne contient jamais les coordonnées du client. */
export class AlertError extends Error {}

const MESSAGES = {
  request: ['Nouvelle demande d’accès · Off-market Megève', 'Une nouvelle demande d’accès attend votre validation. Vous avez promis une réponse sous 48 h.'],
  visit: ['Demande de visite · Off-market Megève', 'Un membre du cercle souhaite visiter un bien. Son nom et le bien sont dans l’administration.'],
  test: ['Test : alerte Off-market Megève', 'Ceci est un test : vos alertes fonctionnent.']
};

export function createAlert({ apiKey, to, siteUrl, fetch = globalThis.fetch }) {
  if (!apiKey || !to) return null;
  const link = siteUrl ? `\n\nOuvrir l'administration :\n${siteUrl}/off-market-admin.html` : '';
  return async (kind) => {
    const [subject, message] = MESSAGES[kind];
    let res;
    try {
      res = await fetch('https://api.resend.com/emails', {
        method: 'POST',
        headers: { Authorization: `Bearer ${apiKey}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          from: 'Off-market Megève <onboarding@resend.dev>',
          to: [to],
          subject,
          text: message + link
        }),
        signal: AbortSignal.timeout(5000)
      });
    } catch {
      throw new AlertError('Service d’envoi injoignable');
    }
    if (res.ok) return;
    if (res.status === 401) throw new AlertError('Clé RESEND_API_KEY refusée');
    if (res.status === 403) throw new AlertError('Envoi refusé : OFFMARKET_ALERT_EMAIL doit être l’adresse de votre compte Resend, et la clé doit être valide');
    if (res.status === 429) throw new AlertError('Limite d’envoi atteinte, réessayez plus tard');
    throw new AlertError(`Envoi refusé (erreur ${res.status})`);
  };
}
