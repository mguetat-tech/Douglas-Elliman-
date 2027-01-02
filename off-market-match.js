/* « Qui prévenir ? » : qui contacter pour un bien off-market, et avec quel message.
   Chargé par l'administration et par les tests. */
(function (root) {
  const BANDS = ['1,5 – 3 M€', '3 – 6 M€', '6 – 10 M€', '10 M€ +'];
  const RANK = { now: 0, '6m': 1, later: 2 };
  const rank = (m) => RANK[m.timing] ?? 3;

  function match(listing, members) {
    const buyers = members
      .filter((m) => m.status === 'approved' && m.token && m.profile !== 'sell')
      .sort((a, b) => rank(a) - rank(b));
    return { matched: buyers.filter((m) => m.budget && m.budget === listing.band), unknown: buyers.filter((m) => !m.budget) };
  }

  /* Numéro au format wa.me, ou null s'il est ambigu ou n'est pas un mobile français */
  function whatsapp(phone) {
    let n = String(phone || '').replace(/\(0\)/g, '').replace(/[\s.\-()\u00a0]/g, '');
    if (/^0[67]\d{8}$/.test(n)) return '33' + n.slice(1);
    if (/^33[67]\d{8}$/.test(n)) return n;
    n = n.replace(/^00/, '+');
    if (!/^\+[1-9]\d{7,14}$/.test(n)) return null;
    n = n.slice(1).replace(/^330/, '33');
    return n.startsWith('33') && !/^33[67]\d{8}$/.test(n) ? null : n;
  }

  /* Ne cite jamais le bien : il se découvre uniquement derrière le lien personnel */
  function message(m, origin) {
    const link = origin + '/off-market.html#t=' + m.token;
    return m.lang === 'en'
      ? `Hello ${m.name},\n\nA new property has just joined our off-market selection in Megève, and I thought of you.\n\nYou can view it through your personal access:\n${link}\n\n${m.nda ? '' : 'On your first visit, you will be asked to sign a short confidentiality undertaking. '}This link is personal, please do not share it.\n\nMathias Guetat\nDouglas Elliman Megève`
      : `Bonjour ${m.name},\n\nUn nouveau bien vient de rejoindre notre sélection off-market à Megève, et j’ai pensé à vous.\n\nVous pouvez le découvrir avec votre accès personnel :\n${link}\n\n${m.nda ? '' : 'À votre première visite, vous signerez un court engagement de confidentialité. '}Ce lien est personnel, merci de ne pas le partager.\n\nMathias Guetat\nDouglas Elliman Megève`;
  }

  const api = { BANDS, match, whatsapp, message };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.OffMarketMatch = api;
})(globalThis);
