"""Tests des précédents historiques : séries inventées, sans réseau ; n'écrit que dans un dossier temporaire."""
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from agents.commun.sortie import lire_json
from agents.precedents import agent as A
from agents.precedents import calculs as C
from agents.precedents import largeur as L
from agents.precedents.situations import SITUATIONS, Contexte, chute, debut_mois, annee_mandat, episodes, premiere_baisse_taux, rebond, record, serie_mois


def serie(valeurs, debut="2000-01-03"):
    return pd.Series(np.asarray(valeurs, dtype=float), index=pd.bdate_range(debut, periods=len(valeurs)))


def marche(n=9000, debut="1985-01-01", graine=3, vol=0.012):
    r = np.random.default_rng(graine).standard_t(4, n) * vol / 1.4 + 0.0003
    return serie(100 * np.exp(np.cumsum(r)), debut)


def contexte(fin=None):
    c = marche()
    mois = pd.date_range("1985-01-01", c.index[-1], freq="MS")
    h = np.random.default_rng(5)
    ctx = Contexte(
        cours=c, vix=pd.Series(np.clip(19 + np.cumsum(h.normal(0, 1.5, len(c))) % 30, 9, 80), index=c.index),
        largeur=pd.Series(h.uniform(0, 100, len(c)), index=c.index), taux=pd.Series(np.round(4 + 2 * np.sin(np.arange(len(c)) / 300), 1), index=c.index),
        courbe=pd.Series(1.2 * np.sin(np.arange(len(mois)) / 9) + 0.6, index=mois), chomage=pd.Series(5 + 1.5 * np.sin(np.arange(len(mois)) / 12), index=mois),
        petrole=pd.Series(40 + 25 * np.sin(np.arange(len(mois)) / 8), index=mois))
    if fin is None:
        return ctx
    coupe = lambda s: s[s.index <= fin]
    # Séries mensuelles : la valeur du mois M n'existe pas avant le mois M+1 (ni, pour le chômage, avant le 10)
    dispo = lambda s, j=1: s[s.index + pd.DateOffset(months=1) + pd.Timedelta(days=j - 1) <= fin]
    return Contexte(coupe(ctx.cours), coupe(ctx.vix), coupe(ctx.largeur), coupe(ctx.taux), dispo(ctx.courbe), dispo(ctx.chomage, 10), dispo(ctx.petrole))


class Regles(unittest.TestCase):
    def test_aucune_donnee_future(self):
        """Couper les données à une date ne change aucun déclenchement antérieur."""
        complet = contexte()
        vus = {s.cle: s.declenche(complet) for s in SITUATIONS}
        for fin in (pd.Timestamp("1998-03-17"), pd.Timestamp("2007-06-29"), pd.Timestamp("2011-01-07"), pd.Timestamp("2015-10-01")):
            coupe = contexte(fin)
            for s in SITUATIONS:
                self.assertEqual(s.declenche(coupe), [d for d in vus[s.cle] if d <= fin], f"{s.cle} au {fin.date()}")
        self.assertEqual([c for c, v in vus.items() if not v], [], "chaque situation est exercée par le test")

    def test_liste(self):
        cles = [s.cle for s in SITUATIONS]
        self.assertEqual(len(cles), 32)
        self.assertEqual(len(set(cles)), 32)

    def test_chute_et_rebond(self):
        c = serie([100, 95, 90, 85, 92, 89, 80, 79, 90, 95, 101, 90])
        self.assertEqual(chute(Contexte(c), 10), [c.index[2], c.index[11]], "une fois par chute, réarmée par un nouveau plus haut")
        self.assertEqual(chute(Contexte(c), 20), [c.index[6]])
        self.assertEqual(rebond(Contexte(c), 10), [c.index[8]], "85 → 92 ne fait que 8 %")

    def test_serie_de_mois_et_record(self):
        c = serie(np.linspace(100, 200, 260))
        self.assertEqual([d.date().isoformat() for d in serie_mois(Contexte(c), 5, True)], ["2000-07-03"], "février à juin ; connu en juillet")
        c = serie([100, 120] + [90] * 300 + [121, 122])
        self.assertEqual(record(Contexte(c)), [c.index[302]])

    def test_calendrier(self):
        c = marche(3000, "2000-06-01")
        self.assertEqual({d.year % 4 for d in annee_mandat(Contexte(c), 1)}, {1})
        self.assertEqual({d.year % 4 for d in annee_mandat(Contexte(c), 4)}, {0})
        self.assertTrue(all(d.month == 9 and d.day <= 3 for d in debut_mois(Contexte(c), 9)))

    def test_premiere_baisse(self):
        c = serie(np.full(1200, 100.0))
        t = pd.Series(5.0, index=c.index)
        t.iloc[300:] = 4.75
        t.iloc[330:] = 4.5
        t.iloc[700:] = 4.25
        self.assertEqual(premiere_baisse_taux(Contexte(c, taux=t)), [c.index[300], c.index[700]])

    def test_un_episode_ne_compte_qu_une_fois(self):
        d = [pd.Timestamp(x) for x in ("2001-01-10", "2001-06-01", "2002-01-09", "2002-01-10", "2003-05-02")]
        self.assertEqual([x.date().isoformat() for x in episodes(d)], ["2001-01-10", "2002-01-10", "2003-05-02"])


class Calendrier(unittest.TestCase):
    def test_un_cas_par_an(self):
        c = marche(9000, "1985-01-01")
        f = next(x for x in A.etudier_tout({"sp500": c}) if x["cle"] == "janvier")
        self.assertEqual([d[:4] for d in f["indices"]["sp500"]["dates"]], [str(a) for a in range(1985 + 1, c.index[-1].year + 1)])


class Mesures(unittest.TestCase):
    def test_rendements(self):
        c = serie(np.arange(100, 400))
        r = C.rendements(c, [c.index[0], c.index[-5]], 1)
        self.assertAlmostEqual(r[0], (c[:c.index[0] + pd.DateOffset(months=1)].iloc[-1] / 100 - 1) * 100)
        self.assertTrue(np.isnan(r[1]), "échéance pas encore passée : rien")

    def test_mesures_et_fiabilite(self):
        c = marche()
        m = C.mesurer(c, list(c.index[:4000:300]), c.index[0])["12"]
        self.assertEqual((m["cas"], m["fiable"]), (14, False))
        self.assertAlmostEqual(m["ecart_mediane_pt"], m["mediane_pct"] - m["quelconque"]["mediane_pct"], delta=0.11)
        self.assertLessEqual(m["pire_pct"], m["mediane_pct"])
        self.assertEqual(C.mesurer(c, [], c.index[0])["1"]["cas"], 0)

    def test_hasard(self):
        c = marche()
        self.assertIsNone(C.part_du_hasard(c, list(c.index[:1000:100]), c.index[0]), "trop peu de cas")
        r = pd.Series(C.rendements(c, c.index, 12), index=c.index)
        self.assertLess(C.part_du_hasard(c, list(r.nlargest(20).index), c.index[0]), 1)
        self.assertGreater(C.part_du_hasard(c, list(c.index[:8000:267]), c.index[0]), 10)

    def test_trajectoire(self):
        c = marche()
        t = C.trajectoire(c, list(c.index[:6000:400]))
        self.assertEqual(len(t["mediane"]), 53)
        self.assertEqual(t["mediane"][0], 0)
        self.assertTrue(all(b <= m <= h for b, m, h in zip(t["bas"], t["mediane"], t["haut"])))
        self.assertIsNone(C.trajectoire(c, [c.index[-3], c.index[-2]]))

    def test_choix_sans_regarder_le_resultat(self):
        f = lambda cle, fam, d, a=True: {"cle": cle, "famille": fam, "indices": {"sp500": {"active": a, "derniere": d}}}
        self.assertEqual(C.choisir_actives([f("a", "calendrier", "2027-01-04"), f("b", "chutes", "2026-11-20"), f("c", "peur", "2026-12-01"), f("d", "elans", "2026-10-20"),
                                            f("e", "chutes", "2026-12-30", False)]), ["c", "b", "d"])


class Largeur(unittest.TestCase):
    def test_part_en_hausse(self):
        i = pd.bdate_range("2026-01-01", periods=3)
        t = pd.DataFrame({"A": [1, 2, 3], "B": [1, 2, 1], "C": [3, 2, 2], "D": [np.nan, np.nan, 5]}, index=i)
        self.assertEqual(list(L.part_en_hausse(t, 3)), [66.7, 33.3], "sans cours la veille, une action ne compte pas")

    def test_fusion(self):
        n = pd.Series([50.0], index=[pd.Timestamp("2026-01-05")])
        self.assertEqual(list(L.fusionner([["2026-01-02", 10], ["2026-01-05", 99]], n)), [10, 50])


class FauxFournisseur:
    def __init__(self, panne=()):
        self.panne, self.appels = panne, []

    def _ok(self, nom):
        self.appels.append(nom)
        if nom in self.panne:
            raise RuntimeError("source en panne")

    def indice(self, symbole, minimum):
        self._ok(symbole)
        c = marche(graine=len(symbole))
        return pd.Series(np.clip(20 + (c.pct_change().fillna(0) * 900), 9, 80), index=c.index) if symbole == "^VIX" else c

    def membres_sp500(self):
        self._ok("membres")
        return [f"T{i}" for i in range(420)]

    def panier(self, symboles, depuis, ajuste):
        self._ok(f"panier {len(symboles)} {depuis[:4]}")
        i = marche().index[-700:]
        return pd.DataFrame({s: 50 * np.exp(np.cumsum(np.random.default_rng(k).normal(0, 0.01, len(i)))) for k, s in enumerate(symboles)}, index=i)

    def fred(self, serie_):
        self._ok(serie_)
        jours = pd.date_range("1985-01-01", "2019-06-01", freq="D" if serie_.startswith("DFED") else "MS")
        s = pd.Series(5 + 2 * np.sin(np.arange(len(jours)) / 20).round(1), index=jours)
        return s[:"2008-12-15"] if serie_ == "DFEDTAR" else s["2008-12-16":] if serie_ == "DFEDTARU" else s


class Execution(unittest.TestCase):
    T = datetime(2019, 7, 1, 5, 0, tzinfo=timezone.utc)

    def test_complet_puis_leger(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, f = Path(tmp), FauxFournisseur()
            d = A.executer(data, self.T, f)
            self.assertEqual(sum(1 for x in d["situations"] if x.get("indisponible")), 0)
            self.assertLessEqual(len(d["actives"]), 3)
            self.assertEqual(len(d["largeur"]["secteurs"]), 11)
            self.assertIn("membres actuels", d["largeur"]["biais"])
            self.assertEqual(lire_json(data / "journal" / "agent-precedents.json")["meta"]["sante"]["degrade"], False)
            self.assertIn("panier 420 1990", f.appels)
            f2 = FauxFournisseur()
            A.executer(data, self.T, f2)
            self.assertNotIn("panier 420 1990", f2.appels, "l'historique entier n'est pas refait chaque jour")

    def test_sources_absentes(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = A.executer(Path(tmp), self.T, FauxFournisseur({"UNRATE", "membres", "^IXIC"}))
            absents = {x["cle"] for x in d["situations"] if x.get("indisponible")}
            self.assertEqual(absents, {"chomage", "largeur_90"})
            self.assertIsNone(d["largeur"])
            self.assertNotIn("nasdaq", d["indices"])
            self.assertTrue(lire_json(Path(tmp) / "journal" / "agent-precedents.json")["meta"]["sante"]["degrade"])

    def test_sans_sp500_rien_n_est_ecrit(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                A.executer(Path(tmp), self.T, FauxFournisseur({"^GSPC"}))
            self.assertFalse((Path(tmp) / "precedents.json").exists())


if __name__ == "__main__":
    unittest.main()
