"""Détecteur d'écarts : séries inventées, sans réseau."""
import json
import unittest

import numpy as np
import pandas as pd

from agents.labo import ecarts as E

JOUR = "2026-12-31"
J = pd.bdate_range(end=JOUR, periods=5000)


def monde(graine=1):
    h = np.random.default_rng(graine)
    p = lambda r: pd.Series(100 * np.exp(np.cumsum(r)), J)
    m, d, t = h.normal(0.0003, 0.01, 5000), h.normal(0, 0.004, 5000), h.normal(0, 0.03, 5000)
    sp = p(m)
    return {"^GSPC": sp, "^NDX": p(1.2 * m + h.normal(0, 0.004, 5000)), "^VIX": pd.Series(18 + h.normal(0, 2, 5000), J), "^VXN": pd.Series(22 + h.normal(0, 2, 5000), J), "SPY": sp,
            "RSP": p(m + h.normal(0, 0.003, 5000)), "HYG": p(0.4 * m + h.normal(0, 0.002, 5000)), "IEF": p(h.normal(0, 0.002, 5000)), "GC=F": p(-0.8 * d - 0.08 * t + h.normal(0, 0.006, 5000)),
            "DX-Y.NYB": p(d), E.TAUX_REEL: pd.Series(np.cumsum(t) + 1, J), E.BENEFICES: pd.Series(1000 * 1.015 ** np.arange(80) * np.exp(h.normal(0, 0.03, 80)), pd.date_range("2006-10-01", periods=80, freq="QS"))}


def carte(cours, cle, **k):
    return next(c for c in E.composer(cours, JOUR, False, k.get("resultats"))["cartes"] if c["cle"] == cle)


class Ecarts(unittest.TestCase):
    def test_toutes_les_cartes(self):
        d = E.composer(monde(), JOUR, False, {})
        self.assertEqual([c["etat"] for c in d["cartes"] if c["etat"] == "non fiable"], [])
        self.assertLessEqual(sum(bool(c.get("alerte")) for c in d["cartes"]), 2)
        self.assertNotRegex(json.dumps(d, ensure_ascii=False).lower(), r"achet(er|ez)|vend(re|ez)|nan")

    def test_options_cheres_et_bon_marche(self):
        for vix, prix, rang in ((60, "chères", 100), (5, "bon marché", 0), (18, "normales", None)):
            c = monde()
            c["^VIX"].iloc[-1] = vix
            x = carte(c, "options_sp500")
            self.assertEqual(x["prix"], prix)
            if rang is not None:
                self.assertEqual((x["etat"], x["rang_pct"]), ("inhabituel", rang))
                self.assertIn("suite", x)

    def test_or_anormal(self):
        c = monde()
        c["GC=F"].iloc[-30:] *= 1.4
        x = carte(c, "or")
        self.assertEqual((x["etat"], x["sens"]), ("inhabituel", "haut"))
        self.assertGreaterEqual(x["suite"]["cas"], 5)

    def test_deux_alertes_au_plus(self):
        c = monde()
        c["^VIX"].iloc[-1] = c["^VXN"].iloc[-1] = 90
        c["GC=F"].iloc[-30:] *= 1.4
        c["SPY"] = c["SPY"].copy()
        c["SPY"].iloc[-30:] *= 1.3
        d = E.composer(c, JOUR, False, {})
        self.assertEqual(sum(bool(x.get("alerte")) for x in d["cartes"]), 2)
        self.assertGreater(sum(x["etat"] == "inhabituel" for x in d["cartes"]), 2)

    def test_non_fiable(self):
        c = monde()
        del c["HYG"]
        c["DX-Y.NYB"] = c["DX-Y.NYB"].iloc[:-20]
        c["RSP"] = c["RSP"].iloc[-800:]
        self.assertIn("absente", carte(c, "credit")["raison"])
        self.assertIn("anciennes", carte(c, "or")["raison"])
        self.assertIn("court", carte(c, "largeur")["raison"])
        r = {"AAPL": "2027-01-04", "MSFT": "2027-01-05", "NVDA": "2027-02-20"}
        self.assertIn("imminents (AAPL, MSFT)", carte(c, "options_sp500", resultats=r)["raison"])
        self.assertEqual(carte(c, "options_sp500", resultats={"AAPL": "2027-01-04"})["etat"] == "non fiable", False, "une seule société ne suffit pas")

    def test_sans_donnee_future(self):
        """Les écarts et les rangs d'une date ne changent pas quand la suite change."""
        a, b = monde(), monde()
        for s in b:
            if s != E.BENEFICES:
                b[s].iloc[4000:] *= 1 + 0.3 * np.random.default_rng(9).random(1000)
        k = {"jour": JOUR, "garch": False, "resultats": None}
        for x in E.DETECTEURS:
            u, v = (x["calcul"](c, k)["ecart"][:J[3999]] for c in (a, b))
            pd.testing.assert_series_equal(E.rangs(u), E.rangs(v))

    def test_trop_peu_de_cas(self):
        r = pd.Series(50.0, J)
        r.iloc[[1500, 1501, 1502]] = 99
        s = E.suite(r, pd.Series(1.0, J), True, "x")
        self.assertEqual(s["cas"], 1)
        self.assertNotIn("part_pct", s)


if __name__ == "__main__":
    unittest.main()
