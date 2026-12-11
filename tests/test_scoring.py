# -*- coding: utf-8 -*-
"""python -m unittest discover -s tests"""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from radar import collecte, scoring  # noqa: E402
from radar.__main__ import main  # noqa: E402

AUJ = date(2026, 12, 11)


def ent(**k):
    base = {"nom": "Test", "date_creation": "2020-01-01", "tranche_effectif": "NN",
            "dirigeant_identifie": True, "offres_actives": 0}
    return dict(base, **k)


class TestScoring(unittest.TestCase):
    def test_entreprise_sans_signal(self):
        s, sig = scoring.scorer(ent(), AUJ)
        self.assertEqual(s, 0)

    def test_offres_paliers(self):
        self.assertEqual(scoring.scorer(ent(offres_actives=1, tranche_effectif="03"), AUJ)[0], 4)
        self.assertEqual(scoring.scorer(ent(offres_actives=3, tranche_effectif="03"), AUJ)[0], 5)
        self.assertEqual(scoring.scorer(ent(offres_actives=12, tranche_effectif="03"), AUJ)[0], 6)

    def test_jeunesse(self):
        self.assertEqual(scoring.scorer(ent(date_creation="2026-06-01"), AUJ)[0], 3)
        self.assertEqual(scoring.scorer(ent(date_creation="2025-06-01"), AUJ)[0], 2)

    def test_dirigeant_absent_penalise(self):
        self.assertEqual(scoring.scorer(ent(dirigeant_identifie=False), AUJ)[0], -1)

    def test_recrute_sans_rh(self):
        s, sig = scoring.scorer(ent(offres_actives=2, tranche_effectif="01"), AUJ)
        self.assertIn("recrute sans service RH probable", sig)
        self.assertEqual(s, 4)

    def test_date_invalide_ne_plante_pas(self):
        s, sig = scoring.scorer(ent(date_creation="inconnue"), AUJ)
        self.assertIn("date de création inconnue", sig)

    def test_chaque_point_est_explique(self):
        s, sig = scoring.scorer(ent(offres_actives=4, date_creation="2026-01-15", tranche_effectif="11"), AUJ)
        self.assertGreaterEqual(len(sig), 3)

    def test_classement_trie(self):
        c = scoring.classer([ent(nom="A"), ent(nom="B", offres_actives=5)], aujourd_hui=AUJ)
        self.assertEqual(c[0]["nom"], "B")


class TestCollecte(unittest.TestCase):
    def test_normaliser_ne_garde_pas_le_nom_du_dirigeant(self):
        brut = {"siren": "1", "nom_complet": "X", "siege": {"libelle_commune": "Marseille", "departement": "13"},
                "dirigeants": [{"nom": "Dupont", "prenoms": "Jean"}]}
        e = collecte.normaliser(brut)
        self.assertTrue(e["dirigeant_identifie"])
        self.assertNotIn("Dupont", str(e))

    def test_sans_identifiants_pas_d_appel_france_travail(self):
        self.assertEqual(collecte.offres_actives("123", None), 0)


class TestDemo(unittest.TestCase):
    def test_demo_bout_en_bout(self):
        with tempfile.TemporaryDirectory() as d:
            cibles = main(["--demo", "--sortie", d])
            self.assertTrue((Path(d) / "cibles.csv").exists())
            self.assertTrue((Path(d) / "rapport.md").exists())
            self.assertTrue(all(c["siren"].startswith("FICTIF") for c in cibles))


if __name__ == "__main__":
    unittest.main()
