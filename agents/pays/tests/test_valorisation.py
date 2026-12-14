"""Valorisation relative : un PER mal coté ne doit pas produire un écart extrême ni une note maximale.

Cas réel (14/12/2026) : Yahoo publie un PER (trailing) de 0,23 pour EWZ (Brésil) → « −98,2 % »
par rapport à la médiane des pays suivis (13,0) et une note de valorisation de 100.
"""
import json
import unittest
from datetime import date
from pathlib import Path

from agents.pays import croisement
from agents.pays.agent import completer_valorisation, preparer

CONFIG = json.loads((Path(__file__).resolve().parents[1] / "config.json").read_text(encoding="utf-8"))
BORNES = CONFIG["bornes_aberrantes"]
JOUR = date(2026, 12, 14)


def _pays(per, etf):
    return {"valorisation": {"_per": per, "_etf": etf, "_sources": []}}


class TestValorisation(unittest.TestCase):
    def test_per_mal_cote_rejete(self):
        cand = {"source": "yahoo_per", "nom": "Yahoo", "niveau": "marche", "valeur": 0.23, "date": JOUR.isoformat()}
        self.assertIn("aberrante", croisement.controler(cand, BORNES["per"], JOUR))
        cand["valeur"] = 8.4
        self.assertIsNone(croisement.controler(cand, BORNES["per"], JOUR))

    def test_ecart_extreme_non_publie(self):
        # PER plausible pour la borne, mais écart à la médiane hors de l'intervalle : non publié
        par_pays = {"BR": _pays(3.1, "EWZ"), **{f"P{i}": _pays(per, f"E{i}") for i, per in enumerate([13, 14, 15, 16, 17])}}
        completer_valorisation(par_pays, JOUR, [-75, 250])
        self.assertIsNone(par_pays["BR"]["valorisation"]["valeur"])
        self.assertIn("écart aberrant", par_pays["BR"]["valorisation"]["raison"])
        self.assertEqual(par_pays["P0"]["valorisation"]["valeur"], round((13 / 14.5 - 1) * 100, 2))  # médiane des 6 PER

    def test_ancienne_valeur_aberrante_non_reprise(self):
        ancien = {"libelle": "Valorisation relative", "valeur": -98.22, "note": 100, "source": "Yahoo", "date": "2026-12-13",
                  "frequence": "quotidienne"}
        nouveau = {"libelle": "Valorisation relative", "valeur": None, "note": None, "raison": "écart aberrant"}
        ind = preparer("valorisation", nouveau, ancien, JOUR, CONFIG)
        self.assertIsNone(ind["valeur"])
        self.assertIsNone(ind["note"])
        self.assertNotIn("precedent", ind)

    def test_ancienne_valeur_plausible_reprise(self):
        ancien = {"libelle": "Valorisation relative", "valeur": -30.0, "note": 90, "source": "Yahoo", "date": "2026-12-13",
                  "frequence": "quotidienne"}
        nouveau = {"libelle": "Valorisation relative", "valeur": None, "note": None, "raison": "source indisponible"}
        ind = preparer("valorisation", nouveau, ancien, JOUR, CONFIG)
        self.assertEqual(ind["valeur"], -30.0)
        self.assertTrue(ind["ancienne"])


if __name__ == "__main__":
    unittest.main()
