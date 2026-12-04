# Napkin Runbook

## Curation Rules
- Re-prioritize on every read.
- Keep recurring, high-value notes only.
- Max 10 items per category.
- Each item includes date + "Do instead".

## Execution & Validation (Highest Priority)
1. **[2026-12-04] Cloud sessions are ephemeral: `~/.claude` is wiped**
   Do instead: install skills inside the repo (`.agents/skills/<name>` + symlink in `.claude/skills/`) and commit them.

## Shell & Command Reliability

## Domain Behavior Guardrails

## Rédaction d'annonces immobilières
1. **[2026-12-04] Choisir la marque avant d'écrire : Douglas Elliman (luxe Alpes) ou Excellia (Grenoble classique)**
   Do instead: DE = Megève, Combloux, Courchevel, Chamonix… biens de prestige (> ~1,5 M€) ; Excellia = Grenoble et agglo, marché classique. En cas de doute, poser la question en une ligne.
2. **[2026-12-04] Mentions légales obligatoires (risque DGCCRF)**
   Do instead: toujours inclure prix honoraires inclus (+ % TTC et prix hors honoraires si charge acquéreur), DPE + GES + estimation des dépenses annuelles d'énergie avec l'année de référence, copropriété (lots, charges, procédure), mention Géorisques, et « Logement à consommation énergétique excessive » si F/G.
3. **[2026-12-04] Ne jamais inventer une prestation, une vue, une distance ou un chiffre**
   Do instead: laisser un repère visible `[à compléter : …]` et lister les manques en fin d'annonce ; demander les infos manquantes en une seule question groupée.
4. **[2026-12-04] Douglas Elliman : toujours livrer FR + EN**
   Do instead: rédiger une vraie version anglaise (pas mot à mot) ; clientèle ~80 % genevoise/suisse, reste Golfe.
5. **[2026-12-04] Douglas Elliman : ton sobre, pas de superlatifs creux**
   Do instead: bannir « exceptionnel », « rare », « unique », « coup de cœur » sauf fait justificatif juste après ; préférer le concret (vue plein sud Mont-Blanc, ski-in/ski-out, vieux bois de 1850).
6. **[2026-12-04] Excellia : ton chaleureux, clair, factuel, français uniquement**
   Do instead: répondre aux questions pratiques (tram, écoles, commerces, état, cave/parking) ; titre = type + pièces + surface + quartier + atout.
7. **[2026-12-04] Notes dictées iPhone en vrac**
   Do instead: corriger les erreurs de reconnaissance vocale et remettre en ordre, sans rien ajouter.
8. **[2026-12-04] Format et longueur du livrable**
   Do instead: ordre Titre (≤ 70 car.) — Texte long — Version courte réseaux (~400 car.) — Mentions légales ; DE 1 200–2 000 car./langue, Excellia 800–1 500 car. ; signature de la bonne marque (détails dans le skill `annonce-immobiliere`).

## Emails et messages clients
1. **[2026-12-04] Ne rien ajouter que Mathias n'a pas dit**
   Do instead: remettre en ordre la dictée iPhone et corriger les erreurs, sans promesse de délai, de prix ou de visite non mentionnée.
2. **[2026-12-04] Confidentialité entre clients, aucune pression déplacée**
   Do instead: ne jamais révéler d'information sur un autre client (ex. offre d'un autre acquéreur).
3. **[2026-12-04] Ton selon la marque**
   Do instead: Excellia = chaleureux, simple, direct, vouvoiement ; Douglas Elliman = discret, élégant, concis, version anglaise si le destinataire n'est pas francophone.
4. **[2026-12-04] Une intention par message, une prochaine étape claire**
   Do instead: annoncer l'objet dès la 1re phrase ; finir en proposant deux créneaux plutôt que « n'hésitez pas ».
5. **[2026-12-04] Messages courts, sans jargon**
   Do instead: email 5–10 lignes, SMS/WhatsApp 2–4 lignes ; expliquer en quelques mots mandat exclusif, compromis, DPE pour un vendeur novice.
6. **[2026-12-04] Consignes à l'assistante**
   Do instead: liste numérotée — quoi, pour qui, avant quand, pièces jointes ; tutoiement si Mathias l'emploie.
7. **[2026-12-04] Contenu type par situation**
   Do instead: prospection = lien + avis de valeur gratuit + 2 créneaux ; relance vendeur = rappel + valeur concrète + question fermée ; compte rendu de visite = nombre, retours, objections, recommandation ; suivi d'offre = montant, conditions, avis, délai de réponse.
8. **[2026-12-04] Format de sortie**
   Do instead: email = objet, corps, signature de la bonne marque (détails dans le skill `emails-clients-immo`) ; SMS/WhatsApp signé « Mathias » ; deux variantes seulement si l'approche est réellement discutable.

## User Directives
1. **[2026-12-04] User is a luxury real-estate agency president & lifestyle consultant; communicates in French**
   Do instead: reply in French, with a professional, premium tone.
