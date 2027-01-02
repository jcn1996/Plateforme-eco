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
from agents.labo import synthese as S

T = datetime(2026, 12, 31, 23, 0, tzinfo=timezone.utc)

GRANDS = [s for s, _ in S.PRINCIPAUX]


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
            self.assertEqual(sorted(p.name for p in (d / "labo").iterdir()), ["7.json", "A.json", "M.json", "index.json", "marches.json", "synthese.json"])
            self.assertEqual(set(lire_json(d / "labo" / "marches.json")["donnees"]), {"SPY", *GRANDS})
            appels = []
            A.executer(d, d / "config", T, False, self.panier(appels=appels))
            self.assertEqual(set(appels), {"SPY", "MSFT", A.TAUX, *GRANDS})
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
                A.executer(d, d / "config", T, True, self.panier(sans=("AAPL", "MC.PA", "7203.T", "MSFT", "SPY", *GRANDS)))


def mesure(rang_vol=50.0, rang_ecart=50.0, force=0.2, ecart_force=0.5, jour="2026-12-31", fiable=True):
    return {"date": jour, "tendance": {"6": {"gain_pct": 1.0, "force": force}}, "volatilite": {"rang_pct": rang_vol},
            "exces": {"ecart_mm200_pct": ecart_force * 20, "ecart_rang_pct": rang_ecart, "ecart_force": ecart_force}, "fourchette": {"fiable": fiable}}


class Synthese(unittest.TestCase):
    def phrase(self, *m):
        return S.phrase([{"nom": n, "mesure": x, "etats": S.etats(x) if x else None} for (_, n), x in zip(S.PRINCIPAUX, m)])

    def test_phrase(self):
        self.assertEqual(self.phrase(*[mesure(10)] * 5), ("calme", "Marchés calmes : aucun des 5 grands actifs n'est tendu."))
        self.assertEqual(self.phrase(*[mesure()] * 4, mesure(91))[0], "normal")
        self.assertEqual(self.phrase(*[mesure()] * 4, mesure(91))[1], "Marchés normaux : 1 actif tendu sur 5, Bitcoin (plus agité que 91 % du temps).")
        etat, texte = self.phrase(mesure(91), mesure(91), mesure(50, 99), mesure(10), None)
        self.assertEqual(etat, "tendu")
        self.assertIn("3 actifs tendus sur 4", texte)
        self.assertIn("et 1 autre", texte)
        self.assertIsNone(self.phrase(mesure(), mesure(), None, None, None)[0], "trop peu de mesures : rien d'inventé")

    def test_une_tendance_forte_seule_n_est_pas_une_tension(self):
        self.assertEqual(S.etats(mesure(force=2.5))["tendance"], "tendu")
        self.assertEqual(self.phrase(*[mesure(50, force=2.5)] * 5)[0], "normal")

    def test_tendus_frais_fiables_sans_doublon(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            x = {"A": mesure(50, 99, ecart_force=1.0), "B": mesure(50, 97, ecart_force=2.0), "B2": mesure(50, 97, ecart_force=1.9), "C": mesure(50, 90, ecart_force=9), "D": mesure(50, 99, ecart_force=9, jour="2026-12-01"),
                 "E": mesure(50, 99, ecart_force=9, fiable=False), "F": mesure(50, 2, ecart_force=-1.0), "G": {"absent": "cours indisponibles"}, "ORPHELIN": mesure(50, 99, ecart_force=9)}
            ecrire_json(d / "labo" / "A.json", {"donnees": x})
            ecrire_json(d / "entreprises.json", {"donnees": [{"ticker": t, "nom": "B SA" if t == "B2" else f"{t} SA"} for t in x if t != "ORPHELIN"]})
            s, index = S.composer(d, "2027-01-02")
            self.assertEqual(([y["symbole"] for y in s["hausse"]], [y["symbole"] for y in s["baisse"]]), (["B", "A"], ["F"]))
            self.assertEqual(index[0], ["A", "A SA", "entreprise", "A"])
            self.assertTrue(all(g["mesure"] is None for g in s["grands"]))

    def test_bitcoin_en_jours_de_semaine(self):
        tous = pd.date_range(end="2026-12-31", periods=3000)
        b = pd.Series(100 * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.03, 3000))), index=tous)
        m, _ = A.calculer(lambda s: pd.DataFrame({"BTC-USD": b}), ["BTC-USD"])
        self.assertEqual(m["BTC-USD"], C.mesurer(b[b.index.day_of_week < 5]))


if __name__ == "__main__":
    unittest.main()
