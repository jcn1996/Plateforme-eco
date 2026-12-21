"""Nouveaux signaux d'achat au backtest : données connues à la date, poids 0 (jamais candidats aux combinaisons)."""
import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from agents.backtest import signaux_achat as SA
from agents.backtest import valorisation as VA

RACINE = Path(__file__).resolve().parents[3]


class TestPanneaux(unittest.TestCase):
    def test_plus_haut_sur_365_jours(self):
        jours = pd.bdate_range("2020-01-01", "2021-06-30")
        q = pd.DataFrame({"A": np.linspace(100, 50, len(jours))}, index=jours)
        q.loc["2020-03-02", "A"] = 300.0  # pic isolé
        mois = pd.DatetimeIndex(["2020-12-31", "2021-06-30"])
        p = SA.panneau_plus_haut(q, mois)
        self.assertLess(p.at[mois[0], "A"], 30)          # le pic est encore dans la fenêtre
        self.assertAlmostEqual(p.at[mois[1], "A"], 100 * q["A"].iloc[-1] / q.loc["2020-07-01":, "A"].max(), places=6)

    def test_surprise_connue_le_lendemain_et_echue_apres_60_jours(self):
        mois = pd.DatetimeIndex(["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30"])
        pub = {"A": [("2024-01-31", 12.0), ("2024-03-15", 80.0)]}
        p = SA.panneau_surprise(pub, mois, ["A", "B"], 60)
        self.assertTrue(np.isnan(p.at[mois[0], "A"]))    # publiée le 31 : lue le lendemain seulement
        self.assertEqual(p.at[mois[1], "A"], 12.0)
        self.assertEqual(p.at[mois[2], "A"], 50.0)       # bornée à +50 %
        self.assertEqual(p.at[mois[3], "A"], 50.0)       # 46 jours
        self.assertTrue(p["B"].isna().all())             # sans historique : jamais estimée
        p = SA.panneau_surprise({"A": [("2024-01-02", 9.0)]}, pd.DatetimeIndex(["2024-03-31"]), ["A"], 60)
        self.assertTrue(np.isnan(p.iat[0, 0]))           # 89 jours : échue


class TestValorisation(unittest.TestCase):
    def test_moyenne_des_mois_precedents(self):
        mois = pd.date_range("2015-01-31", periods=60, freq="ME")
        per = pd.DataFrame({"A": [10.0] * 40 + [20.0] * 20, "B": [np.nan] * 30 + [10.0] * 30}, index=mois)
        e = VA.ecart_historique(per, 60, 36)
        self.assertTrue(e["A"].iloc[:36].isna().all())             # moins de 36 mois connus : pas de moyenne
        self.assertAlmostEqual(e.at[mois[40], "A"], 100.0)         # le mois courant n'entre pas dans sa propre moyenne
        self.assertTrue(e["B"].isna().all())                       # 30 mois d'historique seulement : jamais estimée

    def test_moyenne_des_panneaux(self):
        a = pd.DataFrame({"X": [10.0, np.nan, np.nan]})
        b = pd.DataFrame({"X": [30.0, 5.0, np.nan]})
        self.assertEqual(VA._moyenne(a, b)["X"].tolist()[:2], [20.0, 5.0])
        self.assertTrue(np.isnan(VA._moyenne(a, b)["X"].iloc[2]))


class TestLot(unittest.TestCase):
    """Lot entreprises sur données synthétiques : les nouveaux signaux sont mesurés à part."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        from agents.backtest import agent as AG
        cls.dossier = Path(tempfile.mkdtemp())
        AG.main(["--test", "--lot", "entreprises", "--sortie", str(cls.dossier)])
        cls.lot = json.loads((cls.dossier / "lots" / "entreprises.json").read_text(encoding="utf-8"))["resultat"]["entreprises"]

    def test_signaux_et_regles(self):
        ns = self.lot["nouveaux_signaux"]
        self.assertEqual(set(ns["signaux"]), {"plus_haut_52s", "surprise_resultats"})
        libelles = [r["libelle"] for r in ns["regles"]]
        self.assertEqual(len(libelles), 5)  # deux seuls, deux avec le momentum, les trois ensemble
        self.assertTrue(any("Momentum" in x and "Surprise" in x and "Plus haut" in x for x in libelles))

    def test_valorisation_historique(self):
        vh = self.lot["nouveaux_signaux"]["valorisation_historique"]
        self.assertEqual(set(vh["signaux"]), {"valorisation_historique"})
        self.assertEqual(len(vh["regles"]), 5)  # sous la moyenne, attractive, chacune avec le momentum, filtre + momentum
        self.assertEqual(sum(1 for r in vh["regles"] if "Momentum" in r["libelle"]), 3)
        self.assertNotIn("valorisation_historique", {c["cle"] for c in self.lot["combinaisons"]["candidats"]})

    def test_poids_nul_hors_combinaisons(self):
        candidats = {c["cle"] for c in self.lot["combinaisons"]["candidats"]}
        self.assertFalse(candidats & {"plus_haut_52s", "surprise_resultats"})
        self.assertFalse(set(self.lot["signaux"]) & {"plus_haut_52s", "surprise_resultats"})

    def test_vente_a_decouvert_non_testable(self):
        cfg = json.loads((RACINE / "agents/backtest/config.json").read_text(encoding="utf-8"))
        self.assertTrue(any(x["signal"].startswith("Vente à découvert") for x in cfg["non_testables"]))


if __name__ == "__main__":
    unittest.main()
