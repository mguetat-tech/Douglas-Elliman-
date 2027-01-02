# « Qui prévenir ? » : plan

**But :** savoir qui prévenir d'un nouveau bien et lui écrire en deux gestes.
**Conception :** `docs/superpowers/specs/2027-01-02-qui-prevenir-design.md`
**Contraintes :** aucune dépendance ajoutée, aucun détail du bien dans le message, tranche jamais transmise aux clients.

- [x] **1. Règles de tri et messages** : `off-market-match.js` (navigateur et Node), test `netlify/tests/match.test.mjs`.
  `BANDS`, `match(listing, members) -> {matched, unknown}`, `whatsapp(phone) -> string|null`, `message(member, origin) -> string`.
- [x] **2. Serveur** : `netlify/lib/offmarket-core.mjs`, test `offmarket.test.mjs`.
  Champ `band` validé et retiré de la réponse client ; action `admin-notified {id, listing, on}` qui tient `member.notified: [{id, at}]`.
- [x] **3. Administration** : `off-market-admin.html`, vérifiée dans un vrai navigateur.
- [x] **4. Publication** : retirer `docs` du site publié (`netlify.toml`).

**Cas à surveiller :** client ou bien antérieur à cette version ; accès coupé ; numéro ambigu ; double clic ; tranches différentes entre formulaire, serveur et administration.
