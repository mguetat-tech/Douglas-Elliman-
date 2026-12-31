# Napkin Runbook

## Curation Rules
- Re-prioritize on every read.
- Keep recurring, high-value notes only.
- Max 10 items per category.
- Each item includes date + "Do instead".

## Execution & Validation (Highest Priority)
1. **[2026-12-04] Cloud sessions are ephemeral: `~/.claude` is wiped**
   Do instead: install skills inside the repo (`.agents/skills/<name>` + symlink in `.claude/skills/`) and commit them.

## Skills Instagram (ig-*)
1. **[2026-12-17] Le profil de voix est dans le dépôt, pas dans ~/.claude**
   Do instead: en début de session, `mkdir -p ~/.claude/instagram && cp .claude/instagram/*.md ~/.claude/instagram/` avant d'utiliser un skill `ig-*` ; ne jamais y mettre téléphone, noms de clients ou adresses (dépôt public).
2. **[2026-12-17] Carrousels : même style que les reels (choix de Mathias)**
   Do instead: générer avec `node .claude/instagram/carousel/build.js slides.json <photos> <sortie>` : photo plein cadre, bandeau gris transparent centré, capitales espacées, titre serif blanc centré, signature Douglas Elliman en bas. Plus de panneau noir ni d'accent doré. Textes courts (titre ≤ 2 lignes, sous-titre ≤ 1 ligne). Police exacte des reels et logo officiel à confirmer par Mathias.
3. **[2026-12-17] Reels uniquement : pas de logo ajouté, seulement la phrase d'accroche (choix de Mathias)**
   Do instead: ses vidéos sont déjà montées ; n'y ajouter que le titre d'accroche (bandeau gris, capitales espacées + serif blanc). Jamais de logo ou de signature Douglas Elliman en bas : « trop chargé ». Le logo déjà incrusté par son monteur ne peut pas être retiré d'ici. Les carrousels, eux, gardent la signature Douglas Elliman en bas (confirmé par Mathias).

4. **[2026-12-31] Skills `ig-*` en version française (damyx.ai), scripts réglés sur le français par défaut**
   Do instead: pour un script ou une légende en anglais, mettre `IG_LANG=en` devant `hookscore.py`, `beats.py`, `humanize.py` et `detect.py` ; débit de Mathias : `--wpm 175`.

## Publication Swiply
1. **[2026-12-17] `publish_now` avec `ig_user_id` a aussi publié sur LinkedIn (miroir du compte LinkedIn), sans demande**
   Do instead: pour Instagram seul, passer `project_id` + `networks: ["instagram"]` ; annoncer chaque réseau visé avant de publier et vérifier `list_publications` juste après.

## Studio Instagram (studio.html)
1. **[2026-12-05] Visuels : composés dans le navigateur, photo jamais envoyée au serveur**
   Do instead: garder le rendu en canvas local (export PNG 1080 px, partage iOS) ; seule la légende passe par `/.netlify/functions/claude`.
2. **[2026-12-05] Prix sur un visuel = publicité immobilière**
   Do instead: la légende doit porter prix honoraires inclus, DPE/GES et Géorisques (repères `[à compléter]`) ; off-market = ni adresse ni prix.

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
5. **[2026-12-17] Douglas Elliman : mots de valeur permis, accrochés à un fait (remplace la règle « superlatifs bannis » du skill `annonce-immobiliere`)**
   Do instead: « exceptionnel / d'exception », « rare », « privilège », « quiétude absolue », « raffiné » sont permis, 1 ou 2 par texte, chacun lié à un fait concret (« vue exceptionnelle sur le Mont d'Arbois », « propriété d'exception » après la piscine intérieure) ; toujours bannis : coup de cœur, pépite, à saisir, affaire, incroyable, de rêve, urgence artificielle. Même règle que `.claude/instagram/voice.md`.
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

## Avis de valeur
1. **[2026-12-04] Chaque chiffre doit être sourcé, rien d'inventé**
   Do instead: citer les sources (DVF, annonces, baromètres notaires) ; laisser `[à compléter]` pour toute surface ou caractéristique inconnue ; demander les infos manquantes en une seule fois.
2. **[2026-12-04] Ce n'est pas une expertise**
   Do instead: toujours mettre en pied « Avis de valeur établi à titre indicatif, ne constituant pas une expertise », avec date et signature de la bonne marque (détails dans le skill `avis-de-valeur`).
3. **[2026-12-04] Calculs vérifiables, faits avec un outil**
   Do instead: méthode par comparaison (4 à 8 comparables DVF des 24 derniers mois) avec pondérations explicites en % (étage, vue, état, exposition, extérieur, DPE, parking), présentée en tableau ; ne jamais calculer de tête.
4. **[2026-12-04] Luxe alpin : DVF souvent pauvre ou trompeur**
   Do instead: le signaler, s'appuyer davantage sur les annonces comparables prestige et demander à Mathias ses références de ventes récentes.
5. **[2026-12-04] Synthèse lisible en 30 secondes, en tête de document**
   Do instead: fourchette de valeur + prix de présentation conseillé (honoraires inclus) + prix net vendeur correspondant.
6. **[2026-12-04] Registre selon la marque**
   Do instead: Excellia = clair, pédagogique, rassurant ; Douglas Elliman = éditorial, discret, version EN si le vendeur n'est pas francophone.
7. **[2026-12-04] Structure du document**
   Do instead: Synthèse — Le bien — Le marché — Comparables — Calcul — Stratégie de commercialisation (dont intérêt du mandat exclusif) — Honoraires — Pied légal — Sources.
8. **[2026-12-04] Signaler les points fragiles à Mathias, à part**
   Do instead: lister séparément du document vendeur les hypothèses fragiles et les `[à compléter]`.

## Prospection vendeurs particuliers Meylan
1. **[2026-12-04] Données personnelles : seulement ce qui est publié dans l'annonce (RGPD)**
   Do instead: relever prénom/téléphone uniquement s'ils figurent dans l'annonce, pour ce bien ; ne jamais chercher le vendeur ailleurs (annuaires, réseaux sociaux, enrichissement) ; supprimer les coordonnées des lignes Refus/Vendu après 3 mois.
2. **[2026-12-04] Ne jamais agir à la place de Mathias ni contourner un site**
   Do instead: ne jamais appeler, écrire, se connecter à un compte ou envoyer de message depuis une plateforme ; si une page bloque, passer par le navigateur en lecture seule, jamais curl/miroir/cache.
3. **[2026-12-04] Démarchage téléphonique : cadre durci en 2026**
   Do instead: rappeler le respect de Bloctel et des règles de consentement, à faire valider par le juriste ou la fédération.
4. **[2026-12-04] Paramètres par défaut (marque Excellia)**
   Do instead: Meylan 38240, appartements uniquement, 150–350 k€, particuliers uniquement, 10 contacts/semaine + 3 réserves ; modifiables si Mathias le précise.
5. **[2026-12-04] Écarter les faux particuliers et dédoublonner**
   Do instead: exclure SIREN/RSAC/carte T, honoraires/mandat, logos et mandataires (IAD, Safti, Capifrance, Optimhome, BSK, Megagence…), même numéro sur plusieurs biens, neuf, viager, parkings/caves seuls, hors 38240 ; un bien sur plusieurs sites = une ligne avec toutes les URLs.
6. **[2026-12-04] Tracker : ne pas rappeler les mêmes**
   Do instead: lire le tracker « Prospection Meylan » avant de sélectionner ; exclure appelés < 90 jours et statuts Refus, Vendu, Mandat signé ; exception « relance – baisse de prix » si le prix a baissé depuis.
7. **[2026-12-04] Score de priorité sur 100**
   Do instead: ancienneté (25/18/10/4), baisse de prix (20, ou 10 si une seule < 3 %), prix/m² vs DVF Meylan (15/8/5), téléphone publié 15 (messagerie 5), DPE F/G 10, annonce faible 10, « agences s'abstenir » −15 (garder et signaler) ; à égalité, prix le plus élevé d'abord.
8. **[2026-12-04] Sources dans l'ordre**
   Do instead: PAP, Leboncoin (filtre Particulier), SeLoger / Logic-Immo / Bien'ici (filtre particulier), Figaro Immobilier particuliers, ParuVendu.
9. **[2026-12-04] Livrable hebdomadaire**
   Do instead: section « Semaine du JJ/MM » dans le tracker (10 lignes triées + 3 réserves, colonnes définies dans le skill `prospection-particuliers-meylan`) ; dans le chat, 2–3 lignes seulement (annonces trouvées, faux particuliers écartés, top 3).
10. **[2026-12-04] Angle d'appel factuel, objectif RDV d'estimation**
   Do instead: une phrase par bien (ex. « en ligne depuis 75 j, prix ~12 % au-dessus du marché → avis de valeur gratuit ») ; un refus = statut Refus, pas de rappel ; après un appel positif, enchaîner avec `avis-de-valeur` (Excellia) et `emails-clients-immo`.

## User Directives
1. **[2026-12-04] User is a luxury real-estate agency president & lifestyle consultant; communicates in French**
   Do instead: reply in French, with a professional, premium tone.
