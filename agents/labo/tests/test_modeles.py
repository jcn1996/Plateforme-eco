"""Modèles avancés : cours inventés, sans réseau."""
import unittest

import numpy as np
import pandas as pd

from agents.labo import modeles as M

JOURS = pd.bdate_range(end="2026-12-31", periods=1600)


def rendements(garch=True, graine=1, n=1599):
    h, v, r = np.random.default_rng(graine), 1e-4, np.empty(n)
    for i in range(n):
        r[i] = np.sqrt(v) * h.standard_normal()
        v = 2e-6 + 0.12 * r[i] ** 2 + 0.86 * v if garch else 1e-4
    return r


def cours(**k):
    return pd.Series(100 * np.exp(np.concatenate([[0], np.cumsum(rendements(**k))])), index=JOURS)


class Previsions(unittest.TestCase):
    def test_aucune_donnee_future(self):
        """Changer la suite des cours ne change aucune prévision déjà faite."""
        r = rendements()
        autre = r.copy()
        autre[1100:] *= 5
        for f in (M.garch, M.regimes, lambda x: (M.variance_simple(x),), M.pertes_extremes):
            for a, b in zip(f(r), f(autre)):
                np.testing.assert_allclose(a[:1101], b[:1101], rtol=1e-9)

    def test_regimes_reconnus(self):
        h = np.random.default_rng(3)
        agite = (np.arange(1599) // 200) % 2 == 1
        proba = M.regimes(h.normal(0, np.where(agite, 0.025, 0.006)))[0][1:]
        k = np.arange(1599) % 200 > 20  # après quelques séances dans le nouvel état
        ok = k & np.isfinite(proba)
        self.assertGreater(((proba > 0.5) == agite)[ok].mean(), 0.9)

    def test_hasard_pur_masque(self):
        """Volatilité constante : rien à prévoir, les modèles de volatilité sont masqués."""
        d = M.composer({s: cours(garch=False, graine=g) for g, s in enumerate(("^GSPC", "^NDX"))}, None, lambda f: 1 / 0, [("^GSPC", "S&P 500"), ("^NDX", "Nasdaq 100")], None, "2026-12-31")
        self.assertFalse(d["essais"]["garch"]["garde"] or d["essais"]["regimes"]["garde"])
        self.assertNotIn("agite_pct", d["actifs"][0])
        self.assertEqual(d["actifs"][0]["methode"], "simple")
        self.assertIsNone(d["actifs"][0]["option"])
        self.assertIn("masqué", d["phrase"])

    def test_juger(self):
        h = np.random.default_rng(1)
        self.assertTrue(M.juger(pd.Series(h.normal(0.5, 1, 80)))["garde"])
        self.assertFalse(M.juger(pd.Series(h.normal(-0.5, 1, 80)))["garde"])
        self.assertFalse(M.juger(pd.Series(np.ones(10)))["garde"], "trop peu d'essais")


class Options(unittest.TestCase):
    def test_black_scholes(self):
        """Valeur de référence (Hull) : 42, exercice 40, 10 %, 20 %, 6 mois → 4,76 et 0,81."""
        terme = 42 * np.exp(0.05)
        self.assertAlmostEqual(M.black_scholes(terme, 40, 0.5, 0.1, 0.2), 4.76, places=2)
        self.assertAlmostEqual(M.black_scholes(terme, 40, 0.5, 0.1, 0.2, achat=False), 0.81, places=2)
        self.assertAlmostEqual(M.volatilite_implicite(4.7594, terme, 40, 0.5, 0.1), 0.2, places=3)
        self.assertIsNone(M.volatilite_implicite(0.01, terme, 40, 0.5, 0.1), "prix impossible : rien d'inventé")

    def chaine(self, vol=0.25, bid=True, jour="2026-12-31"):
        k = np.arange(90.0, 111.0)
        def cote(achat):
            p = np.array([M.black_scholes(100.3, x, 31 / 365, 0.04, vol, achat) for x in k])
            return pd.DataFrame({"strike": k, "bid": p * 0.99 if bid else 0.0, "ask": p * 1.01 if bid else 0.0, "lastPrice": p, "lastTradeDate": pd.Timestamp(jour + " 20:59", tz="UTC")})
        return {"echeance": "2027-01-31", "calls": cote(True), "puts": cote(False)}

    def test_option_du_marche(self):
        for bid in (True, False):
            o = M.option(self.chaine(bid=bid), 0.04)
            self.assertAlmostEqual(o["volatilite"], 0.25, places=3)
            self.assertAlmostEqual(o["terme"], 100.3, places=2)
            self.assertEqual(o["exercice"], 100)


class Tailles(unittest.TestCase):
    def test_kelly_borne(self):
        self.assertEqual(M.part_kelly(np.full(500, 0.01), 1e-4, 0.03), 1)
        self.assertEqual(M.part_kelly(np.full(500, -0.01), 1e-4, 0.03), 0)

    def test_sharpe_degonfle(self):
        """Plus on essaie de méthodes, moins la meilleure est crédible."""
        h = np.random.default_rng(1)
        peu, beaucoup = M.sharpe_degonfle([0.6, *h.normal(0, 0.2, 5)], [120] * 6), M.sharpe_degonfle([0.6, *h.normal(0, 0.2, 200)], [120] * 201)
        self.assertGreater(peu["probabilite_pct"], beaucoup["probabilite_pct"])
        self.assertEqual(peu["rang"], 0)
        self.assertIsNone(M.sharpe_du_backtest(None))


if __name__ == "__main__":
    unittest.main()
