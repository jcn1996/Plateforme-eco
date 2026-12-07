"""Devises ancrées au dollar : une cotation Yahoo impossible ne doit pas créer une fausse dévaluation.

Cas réel (07/12/2026) : SAR=X coté vers 3,86 (parité 3,75) → « −3,0 % sur 3 mois » pour le riyal
dans le récapitulatif pays et une volatilité à 1 mois de 16,9 % dans l'agent risque.
"""
import unittest

from agents.commun.series import filtrer_ancrage

SAR = {"symbole": "SAR=X", "inverse": True, "libelle": "SAR", "ancrage": {"parite": 3.75, "tolerance_pct": 2}}


class TestAncrage(unittest.TestCase):
    def test_point_aberrant_retire(self):
        serie = [("2026-09-07", 3.7505), ("2026-12-04", 3.7502), ("2026-12-07", 3.865)]
        garde, retires = filtrer_ancrage(serie, SAR)
        self.assertEqual(retires, 1)
        self.assertEqual(garde[-1], ("2026-12-04", 3.7502))

    def test_sans_ancrage_inchange(self):
        serie = [("2026-09-07", 18.0), ("2026-12-07", 20.6)]
        garde, retires = filtrer_ancrage(serie, {"symbole": "MXN=X", "inverse": True})
        self.assertEqual((garde, retires), (serie, 0))

    def test_serie_absente(self):
        self.assertEqual(filtrer_ancrage(None, SAR), (None, 0))


if __name__ == "__main__":
    unittest.main()
