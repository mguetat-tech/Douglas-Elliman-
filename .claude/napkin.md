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

## User Directives
1. **[2026-12-04] User is a luxury real-estate agency president & lifestyle consultant; communicates in French**
   Do instead: reply in French, with a professional, premium tone.
