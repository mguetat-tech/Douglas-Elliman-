"""Rattachement, absence de fuite du futur, rotation des listes. Données fictives."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C
import equipe
import rattacher as R
from signaux import signaux, vendus

COLS = ["id", "source", "type", "date", "bien", "classe", "lots", "mandat", "aidee", "groupe"]


def evenements(*l):
    e = pd.DataFrame(l, columns=COLS)
    e["date"] = pd.to_datetime(e.date)
    e["groupe"] = e.groupe.fillna(False).astype(bool)
    return e


def immeubles(n=2):
    return pd.DataFrame({"id": [f"a{i}" for i in range(n)], "classe": "apartments", "emprise": 200.0,
                         "etages": 4.0, "adresses_bat": 1, "osm": [f"w{i}" for i in range(n)]})


BASE = [("a0", "dvf", "vente", "2024-03-01", "b1", None, None, None, None, None),
        ("a0", "dpe", "dpe", "2024-12-01", None, "G", None, None, None, None)]


class Rattachement(unittest.TestCase):
    def test_adresses_equivalentes(self):
        self.assertEqual(R.cle("38185", "10", None, "bd marechal leclerc"),
                         R.cle("38185", "10", None, "Boulevard Maréchal Leclerc"))
        self.assertEqual(R.cle("38185", "3", "B", "R DE L ISERE"), R.cle("38185", "3", "bis", "Rue de l'Isère"))
        self.assertNotEqual(R.cle("38185", "3", None, "Rue A"), R.cle("38185", "3", "bis", "Rue A"))

    def test_decouper(self):
        self.assertEqual(R.decouper("10 bis rue Ampère"), ("10", "bis", "rue Ampère"))
        self.assertEqual(R.decouper("10-12 rue Ampère"), ("10", None, "rue Ampère"))
        self.assertEqual(R.decouper("5 Boulevard Foch"), ("5", None, "Boulevard Foch"))
        self.assertIsNone(R.decouper("Rue Ampère")[0])


class SansFuite(unittest.TestCase):
    def test_le_futur_ne_change_rien(self):
        im = immeubles()
        avant, _ = signaux(im, evenements(*BASE), "2025-01-01", "avant")
        futur = BASE + [
            # vente signée avant T mais pas encore publiée par DVF à cette date
            ("a1", "dvf", "vente", "2024-09-01", "b2", None, None, None, None, None),
            ("a1", "dvf", "vente", "2025-05-01", "b2", None, None, None, None, None),
            ("a1", "dpe", "dpe", "2025-01-15", None, "F", None, None, None, None),
            ("a1", "audits", "audits", "2025-02-01", None, None, None, None, None, None),
            ("a1", "bodacc", "sci_radiation", "2025-02-01", None, None, None, None, None, None),
            ("a1", "rnic_actuel", "copro", None, None, None, "50", "Pas de mandat en cours", "Oui", None)]
        apres, _ = signaux(im, evenements(*futur), "2025-01-01", "avant")
        pd.testing.assert_frame_equal(avant, apres)
        self.assertGreater(avant.at["a0", "ventes_12m"], 0)
        self.assertGreater(avant.at["a0", "dpe_3m"], 0)
        self.assertGreater(avant.at["a0", "passoires"], 0)

    def test_cible(self):
        self.assertEqual(vendus(immeubles(), evenements(*BASE), "2024-01-01", "2024-12-31").tolist(), [1, 0])

    def test_dpe_groupes_ignores(self):
        e = evenements(*[("a0", "dpe", "dpe", "2024-12-01", None, "G", None, None, None, True)] * 6)
        x, _ = signaux(immeubles(), e, "2025-01-01", "avant")
        self.assertEqual(x.at["a0", "dpe_3m"], 0)

    def test_revente(self):
        e = evenements(BASE[0], ("a0", "dvf", "vente", "2022-03-01", "b1", None, None, None, None, None))
        x, _ = signaux(immeubles(), e, "2025-01-01", "avant")
        self.assertGreater(x.at["a0", "reventes"], 0)


class Listes(unittest.TestCase):
    def test_rotation(self):
        n = 3 * C.ADRESSES_PAR_LISTE
        im = pd.DataFrame({"id": [str(i) for i in range(n)], "score": np.linspace(1, 0, n), "negociateur": "X",
                           "code_insee": ["38185"] * (n // 2) + ["38229"] * (n - n // 2)})
        vide = pd.DataFrame(columns=["semaine", "date", "id"])
        un = equipe.selection(im, vide, "2026-01-05", "2026-S02")
        h = pd.DataFrame({"semaine": "2026-S02", "date": "2026-01-05", "id": un.id})
        self.assertEqual(list(un.id), list(equipe.selection(im, h, "2026-01-06", "2026-S02").id))
        deux = equipe.selection(im, h, "2026-01-12", "2026-S03")
        self.assertFalse(set(un.id) & set(deux.id))
        self.assertEqual((un.code_insee == "38229").sum() >= C.PLACES["38229"], True)
        self.assertEqual(len(un), C.ADRESSES_PAR_LISTE)
        self.assertTrue(deux.score.is_monotonic_decreasing)
        self.assertEqual(list(un.id), list(equipe.selection(im, h, "2026-03-09", "2026-S11").id))


if __name__ == "__main__":
    unittest.main()
