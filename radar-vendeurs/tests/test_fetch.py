"""Reprise, isolement des pannes, anonymisation. Serveur local, données fictives."""
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C
import fetch

CORPS = bytes(range(256)) * 8000


class Coupeur(BaseHTTPRequestHandler):
    """Coupe la connexion à mi-chemin la première fois, puis sert la suite."""
    plages = []

    def do_GET(self):
        plage = self.headers.get("Range")
        Coupeur.plages.append(plage)
        debut = int(plage[6:-1]) if plage else 0
        self.send_response(206 if plage else 200)
        self.send_header("Content-Length", str(len(CORPS) - debut))
        self.end_headers()
        self.wfile.write(CORPS[debut:] if plage else CORPS[: len(CORPS) // 2])

    def log_message(self, *a):
        pass


class Tests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def test_reprise_apres_coupure(self):
        s = HTTPServer(("127.0.0.1", 0), Coupeur)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        with mock.patch.object(fetch.time, "sleep"):
            f = fetch.telecharger(f"http://127.0.0.1:{s.server_port}/x", self.d / "x")
        s.shutdown()
        s.server_close()
        self.assertEqual(f.read_bytes(), CORPS)
        self.assertIsNone(Coupeur.plages[0])
        self.assertTrue(Coupeur.plages[1].startswith("bytes="))

    def test_panne_isolee_puis_reprise(self):
        appels = []

        def bon():
            appels.append("bon")
            return {"lignes": 1}

        def mauvais():
            appels.append("mauvais")
            raise RuntimeError("panne")
        with mock.patch.object(C, "RAW", self.d), \
                mock.patch.object(fetch, "MANIFESTE", self.d / "m.json"):
            with mock.patch.object(fetch, "SOURCES", {"a": mauvais, "b": bon}):
                self.assertEqual(fetch.main([]), 1)
            with mock.patch.object(fetch, "SOURCES", {"a": bon, "b": bon}):
                self.assertEqual(fetch.main([]), 0)
        self.assertEqual(appels, ["mauvais", "bon", "bon"])

    def test_bodacc_sans_nom(self):
        a = {"id": "A1", "dateparution": "2024-05-01", "familleavis": "radiation",
             "commercant": "SCI DUPONT",
             "listepersonnes": json.dumps({"personne": {
                 "formeJuridique": "Société civile immobilière", "denomination": "SCI DUPONT",
                 "administration": "Gérant : DUPONT Jean",
                 "adresseSiegeSocial": {"numeroVoie": "3", "typeVoie": "rue",
                                        "nomVoie": "Test", "codePostal": "38000",
                                        "ville": "Grenoble"}}})}
        siren, ad, signal = fetch.lire_sci(a)
        self.assertEqual((ad["numero"], signal), ("3", "radiation"))
        self.assertNotIn("DUPONT", json.dumps([siren, ad, signal]).upper())
        a["listepersonnes"] = a["listepersonnes"].replace("civile immobili", "anonyme x")
        self.assertIsNone(fetch.lire_sci(a))

    def test_dissolution_sans_adresse(self):
        a = {"familleavis": "modification",
             "modificationsgenerales": json.dumps({"descriptif": "Dissolution de la société."}),
             "listepersonnes": json.dumps({"personne": {
                 "formeJuridique": "Société Civile Immobilière",
                 "numeroImmatriculation": {"numeroIdentification": "123 456 789"}}})}
        self.assertEqual(fetch.lire_sci(a), ("123456789", None, "dissolution"))

    def test_batiment_overpass(self):
        carre = [{"lon": x, "lat": y} for x, y in ((0, 0), (0, 1), (1, 1), (0, 0))]
        f = fetch.batiment_overpass({"type": "way", "id": 7, "geometry": carre,
                                     "tags": {"building": "apartments", "building:levels": "5"}})
        self.assertEqual((f["properties"]["osm"], f["properties"]["etages"]), ("w7", 5.0))
        self.assertIsNone(fetch.batiment_overpass({"type": "way", "id": 8, "geometry": []}))

    def test_secteur(self):
        self.assertTrue(C.dans_secteur("38185", "38000"))
        self.assertFalse(C.dans_secteur("38185", "38100"))
        self.assertTrue(C.dans_secteur("38229", "38240"))


if __name__ == "__main__":
    unittest.main()
