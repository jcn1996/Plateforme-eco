"""Valorisation historique : PER et VE/EBITDA moyens sur 5 exercices (3 au minimum), sans donnée inventée.

    python -m unittest agents.entreprises.tests.test_valorisation_historique
"""
import json
import unittest
from datetime import date
from pathlib import Path

from agents.entreprises import valorisation_historique as VH

CFG = json.loads((Path(__file__).resolve().parents[1] / "config.json").read_text(encoding="utf-8"))["valorisation_historique"]
JOUR = date(2026, 12, 18)


def ex(fin, rn=100.0, eb=200.0, actions=10.0, dette=300.0, treso=100.0):
    return {"fin": fin, "resultat_net": rn, "ebitda": eb, "actions": actions, "dette_totale": dette, "tresorerie": treso}


def societe(annuel, prix, **k):
    return {"annuel": annuel, "actions": 10.0, "devise_cours": "USD", "devise_comptes": "USD", "centimes": 1.0,
            "valorisation_historique": {"prix": prix}, **k}


class TestValorisationHistorique(unittest.TestCase):
    def test_mois_de_cloture(self):
        self.assertEqual(VH.mois_cloture("2026-03-31"), "2026-03")
        self.assertEqual(VH.mois_cloture("2025-10-04"), "2025-09")  # exercice de 52-53 semaines

    def test_moyennes_et_ecarts(self):
        an = [ex("2025-12-31"), ex("2024-12-31"), ex("2023-12-31"), ex("2022-12-31")]
        prix = {"2025-12-31": 200.0, "2024-12-31": 150.0, "2023-12-31": 100.0, "2022-12-31": 150.0}
        r = VH.calculer(societe(an, prix), per_actuel=30.0, ev_actuel=20.0, financier=None, cfg=CFG, aujourdhui=JOUR)
        # PER : 20, 15, 10, 15 → 15 ; VE/EBITDA : (2000+200)/200 = 11 ; 8,5 ; 6 ; 8,5 → 8,5
        self.assertEqual(r["per_moyen"], 15.0)
        self.assertEqual(r["n_per"], 4)
        self.assertEqual(r["ev_ebitda_moyen"], 8.5)
        self.assertEqual(r["ecart_per_pct"], 100.0)
        self.assertAlmostEqual(r["ecart_ev_ebitda_pct"], 135.3, places=1)
        self.assertAlmostEqual(r["ecart_pct"], 117.7, places=1)
        self.assertEqual(r["periode"], "2022–2025")
        self.assertEqual(r["poids_note"], 0)

    def test_trois_exercices_au_minimum_jamais_inventes(self):
        an = [ex("2025-12-31"), ex("2024-12-31", rn=-5.0), ex("2023-12-31"), ex("2022-12-31")]
        prix = {"2025-12-31": 200.0, "2024-12-31": 150.0, "2023-12-31": 100.0}  # 2022 : cours absent
        r = VH.calculer(societe(an, prix), 30.0, None, None, CFG, JOUR)
        self.assertIsNone(r["per_moyen"])  # 2 PER exploitables seulement (perte en 2024, cours absent en 2022)
        self.assertEqual(r["n_per"], 2)
        self.assertTrue(any(e["raison"] == "cours ou change de clôture absent" for e in r["ecartes"]))
        r = VH.calculer({"annuel": an, "actions": 10.0}, 30.0, 20.0, None, CFG, JOUR)
        self.assertFalse(r["disponible"])
        self.assertIn("pas encore relevés", r["texte"])

    def test_actions_incoherentes_et_financieres(self):
        an = [ex("2025-12-31"), ex("2024-12-31", actions=100.0), ex("2023-12-31"), ex("2022-12-31")]
        prix = {f: 100.0 for f in ("2025-12-31", "2024-12-31", "2023-12-31", "2022-12-31")}
        r = VH.calculer(societe(an, prix), 12.0, 9.0, "banque", CFG, JOUR)
        self.assertEqual(r["n_per"], 3)
        self.assertIsNone(r["ev_ebitda_moyen"])  # banques et assurances : VE/EBITDA ignoré
        self.assertIsNone(r["ecart_ev_ebitda_pct"])
        self.assertEqual(r["ecart_pct"], 20.0)

    def test_prix_dans_la_devise_des_comptes(self):
        r = {"annuel": [ex("2025-12-31"), ex("2024-06-30")], "devise_cours": "GBP", "devise_comptes": "USD", "centimes": 100.0}
        prix = VH.prix_exercices(r, {"2025-12": 1000.0, "2024-06": 800.0}, {"GBP": {"2025-12": 1.3}}, JOUR, CFG)
        self.assertEqual(prix, {"2025-12-31": 13.0})  # 1 000 pence = 10 £ × 1,3 ; change de juin 2024 absent : écarté

    def test_collecte(self):
        class Y:
            def __init__(self):
                self.demandes = []

            def cours_mensuels(self, tickers, periode):
                self.demandes += tickers
                return {"AAA": {"2025-12": 50.0, "2024-12": 40.0}}

            def change_mensuel(self, devises, periode):
                return {}

        class F:
            yahoo = Y()
        base = {"AAA": {"annuel": [ex("2025-12-31"), ex("2024-12-31")], "devise_cours": "USD", "devise_comptes": "USD"},
                "BBB": {"annuel": [ex("2025-12-31")], "devise_cours": "USD", "devise_comptes": "USD"}}
        r = VH.collecter(F, base, CFG, JOUR)
        self.assertEqual(r["collectes"], 1)
        self.assertEqual(base["AAA"]["valorisation_historique"]["prix"], {"2025-12-31": 50.0, "2024-12-31": 40.0})
        self.assertNotIn("valorisation_historique", base["BBB"])
        F.yahoo.demandes.clear()
        self.assertEqual(VH.collecter(F, base, CFG, JOUR)["demandes"], 1)  # AAA à jour : seule BBB redemandée
        self.assertEqual(F.yahoo.demandes, ["BBB"])


if __name__ == "__main__":
    unittest.main()
