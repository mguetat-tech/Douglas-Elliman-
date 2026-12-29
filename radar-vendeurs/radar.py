#!/usr/bin/env python3
"""Mise à jour hebdomadaire complète : télécharge, rattache, valide, score, répartit, exporte.

  python3 radar.py              # données fraîches
  python3 radar.py --sans-fetch # recalcule sur les données déjà téléchargées
"""
import sys

import equipe
import export_web
import fetch
import rattacher
import score

if __name__ == "__main__":
    if "--sans-fetch" not in sys.argv:
        if fetch.main(["--force"]):
            sys.exit("Une source manque : relancez python3 fetch.py, puis radar.py --sans-fetch.")
    rattacher.main()
    if score.main():
        sys.exit("Le modèle ne passe pas la barre : listes et carte non mises à jour.")
    equipe.main()
    export_web.main()
