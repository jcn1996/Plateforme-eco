"""Tests du labo maths : cours inventés, sans réseau ; n'écrit que dans un dossier temporaire."""
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from agents.commun.sortie import ecrire_json, lire_json
from agents.labo import agent as A
from agents.labo import calculs as C

T = datetime(2026, 12, 31, 23, 0, tzinfo=timezone.utc)


def cours(n=2500, vol=0.015, graine=1, pente=0.0):
    r = np.random.default_rng(graine).standard_t(4, n) * vol / np.sqrt(2) + pente
    return pd.Series(100 * np.exp(np.cumsum(r)), index=pd.bdate_range(end="2026-12-31", periods=n))


class Calculs(unittest.TestCase):
    def test_fourchette_bien_calibree(self):
        """Sur des cours sans tendance ni changement de régime, les zones 50 et 90 % tiennent à peu près leur promesse."""
        f = [C.mesurer(cours(graine=g))["fourchette"] for g in range(30)]
        self.assertAlmostEqual(np.mean([x["reussite_90_pct"] for x in f]), 90, delta=3)
        self.assertAlmostEqual(np.mean([x["reussite_50_pct"] for x in f]), 50, delta=4)
        self.assertTrue(all(x["essais"] == 95 and x["fiable"] for x in f))

    def test_essais_passes_sans_donnee_future(self):
        """Changer la fin des cours ne change pas les fourchettes calculées avant."""
        r = np.diff(np.log(cours().to_numpy()))
        autre = r.copy()
        autre[1500:] *= 9
        fins = np.array([600, 1000, 1500])
        np.testing.assert_array_equal(C.fourchettes(r, fins), C.fourchettes(autre, fins))

    def test_fourchette_sans_sens_impose(self):
        """Une forte hausse passée ne déplace pas la fourchette vers le haut."""
        a, b = C.mesurer(cours())["fourchette"], C.mesurer(cours(pente=0.003))["fourchette"]
        for x, y in zip(a["zone_90_pct"] + a["zone_50_pct"], b["zone_90_pct"] + b["zone_50_pct"]):
            self.assertAlmostEqual(x, y, delta=0.11)
        self.assertLess(a["zone_90_pct"][0], a["zone_50_pct"][0])
        self.assertLess(a["zone_50_pct"][1], a["zone_90_pct"][1])

    def test_tendance_et_exces(self):
        s = pd.Series(np.linspace(100, 200, 1000), index=pd.bdate_range(end="2026-12-31", periods=1000))
        s.iloc[-1] = 160
        m = C.mesurer(s)
        self.assertAlmostEqual(m["exces"]["baisse_pct"], (160 / s.iloc[-2] - 1) * 100, delta=0.1)
        self.assertEqual(m["exces"]["baisse_rang_pct"], 100)
        d = s[:s.index[-1] - pd.DateOffset(months=12)].iloc[-1]
        self.assertAlmostEqual(m["tendance"]["12"]["gain_pct"], (160 / d - 1) * 100, delta=0.1)

    def test_historique_court_ou_irregulier(self):
        with self.assertRaises(C.CoursInutilisables):
            C.mesurer(cours(200))
        s = cours()
        s.iloc[1000:] *= 10
        with self.assertRaises(C.CoursInutilisables):
            C.mesurer(s)
        self.assertIsNone(C.mesurer(cours(400))["fourchette"], "pas de fourchette sans 2 ans de cours")

    def test_prix_negatif(self):
        s = cours()
        s.iloc[700] = -37
        self.assertEqual(C.mesurer(s)["exces"]["depuis"], s.index[701].date().isoformat())


class Execution(unittest.TestCase):
    def prepare(self, tmp):
        d = Path(tmp)
        ecrire_json(d / "pays.json", {"donnees": [{"code": "US", "etf": "SPY"}, {"code": "XX", "etf": None}]})
        ecrire_json(d / "matieres_premieres.json", {"donnees": {"matieres": [{"cle": "or", "symbole": "GC=F"}]}})
        ecrire_json(d / "entreprises.json", {"donnees": [{"ticker": t} for t in ("AAPL", "MC.PA", "7203.T", "MSFT")]})
        ecrire_json(d / "portefeuille.json", {"donnees": {"positions": [{"ticker": "MSFT"}, {"ticker": "INCONNU"}]}})
        return d

    def panier(self, sans=(), appels=None):
        def f(s):
            if appels is not None:
                appels.extend(s)
            return pd.DataFrame({x: cours(700, graine=i) for i, x in enumerate(s) if x not in sans})
        return f

    def test_complet_puis_quotidien(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.prepare(tmp)
            A.executer(d, d / "config", T, True, self.panier())
            self.assertEqual(sorted(p.name for p in (d / "labo").iterdir()), ["7.json", "A.json", "M.json", "marches.json"])
            self.assertEqual(set(lire_json(d / "labo" / "marches.json")["donnees"]), {"SPY", "GC=F"})
            appels = []
            A.executer(d, d / "config", T, False, self.panier(appels=appels))
            self.assertEqual(set(appels), {"SPY", "GC=F", "MSFT"})
            self.assertEqual(set(lire_json(d / "labo" / "M.json")["donnees"]), {"MC.PA", "MSFT"}, "le quotidien garde les autres")
            self.assertEqual(lire_json(d / "journal" / "agent-labo.json")["meta"]["sante"]["degrade"], False)

    def test_source_en_panne(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.prepare(tmp)
            A.executer(d, d / "config", T, True, self.panier(sans=("AAPL",)))
            self.assertEqual(lire_json(d / "labo" / "A.json")["donnees"]["AAPL"], {"absent": "cours indisponibles"})
            avant = lire_json(d / "labo" / "M.json")["donnees"]
            A.executer(d, d / "config", T, True, self.panier(sans=("MC.PA",)))
            self.assertEqual(lire_json(d / "labo" / "M.json")["donnees"]["MC.PA"], avant["MC.PA"], "l'ancienne mesure, datée, est gardée")
            A.executer(d, d / "config", T, True, lambda s: self.panier()(s).assign(**{"MC.PA": cours(1).reindex(cours(700).index)}))
            self.assertEqual(lire_json(d / "labo" / "M.json")["donnees"]["MC.PA"], avant["MC.PA"], "un historique réduit à une séance aussi")
            with self.assertRaises(RuntimeError):
                A.executer(d, d / "config", T, True, self.panier(sans=("AAPL", "MC.PA", "7203.T", "MSFT", "SPY", "GC=F")))


if __name__ == "__main__":
    unittest.main()
