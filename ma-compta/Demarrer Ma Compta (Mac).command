#!/bin/bash
# Double-cliquez sur ce fichier pour lancer Ma compta (Mac).
cd "$(dirname "$0")" || exit 1
if ! command -v node >/dev/null 2>&1; then
  echo "Node.js n'est pas installé. Voir le fichier LISEZ-MOI.md (étape 1)."
  read -r -p "Appuyez sur Entrée pour fermer."
  exit 1
fi
node server.js
