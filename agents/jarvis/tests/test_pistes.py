"""Pistes du brief (stabilité, invalidation) et chiffres économiques (dates de publication), sans réseau."""
import unittest
from datetime import date, datetime, timedelta, timezone

from agents.jarvis import economie as E
from agents.jarvis import pistes as L
from agents.jarvis.tests.test_matin import choisi, serie


def chef(*symboles, **k):
    return {"liste": {"lignes": [choisi(s, **k) for s in symboles]}}


CONSEILS = {"disponible": True, "actions": [], "indices": [], "themes": []}
COURS = {s: serie("2027-02-26", 400) for s in ("A", "B", "C", "D", "E", "F", "G", "SPY", "EURUSD=X")}


def jour(n):
    return (date(2027, 1, 5) + timedelta(days=n)).isoformat()


class TestPistes(unittest.TestCase):
    def suite(self, etat, c, n, signaux=(), cours=COURS, conseils=CONSEILS):
        return L.suivre(etat, c, conseils, set(signaux), cours, jour(n))

    actives = staticmethod(lambda d: [p["symbole"] for p in d["lignes"] if not p["retrait"]])

    def test_premiere_liste_puis_stable(self):
        a = self.suite({}, chef("A", "B", "C", "D", "E", "F"), 0)
        self.assertEqual((self.actives(a), {p["statut"] for p in a["lignes"]}), (["A", "B", "C", "D", "E"], {"nouvelle"}))
        b = self.suite(a, chef("F", "E", "D", "C", "B", "A"), 1)
        self.assertEqual((self.actives(b), {p["statut"] for p in b["lignes"]}), (self.actives(a), {"maintenue"}))
        self.assertEqual([p["invalidation"] for p in b["lignes"]], [p["invalidation"] for p in a["lignes"]], "niveau jamais déplacé")

    def test_deux_changements_par_jour(self):
        a = self.suite({}, chef("A", "B", "C", "D", "E"), 0)
        b = self.suite(a, chef("F", "G"), 1)
        change = [p for p in b["lignes"] if p["statut_le"] == jour(1) and p["statut"] != "maintenue"]
        self.assertEqual([p["statut"] for p in change], ["retirée", "retirée"])
        self.assertTrue(all(p["motif"] for p in change))
        self.assertEqual(len(b["lignes"]), 5, "retirées conservées")

    def test_source_illisible_ne_retire_rien(self):
        a = self.suite({}, chef("A", "B", "C", "D", "E"), 0)
        self.assertEqual(len(self.actives(self.suite(a, {}, 1))), 5)

    def test_invalidation_hors_quota(self):
        a = self.suite({}, chef("A", "B", "C", "D", "E"), 0)
        chute = {s: [x if x[0] <= jour(-1) else [x[0], x[1] / 2] for x in p] for s, p in COURS.items()}
        b = self.suite(a, chef("A", "B", "C", "D", "E"), 3, cours=chute)
        self.assertEqual(self.actives(b), [])
        self.assertTrue(all(p["motif"].startswith("invalidation atteinte") for p in b["lignes"]))

    def test_division_d_actions(self):
        a = self.suite({}, chef("A", "B", "C", "D", "E"), 0)
        divise = {s: [[x[0], x[1] / 10] for x in p] for s, p in COURS.items()}
        self.assertEqual(len(self.actives(self.suite(a, chef("A", "B", "C", "D", "E"), 1, cours=divise))), 5)

    def test_signal_fort_et_renforcee(self):
        a = self.suite({}, chef("A", "B", "C", "D", "E"), 0)
        self.assertNotIn("A", self.actives(self.suite({}, chef("A", "B"), 0, signaux=["A"])))
        b = self.suite(a, chef("A", "B", "C", "D", "E"), 1, signaux=["A"])
        self.assertEqual(next(p for p in b["lignes"] if p["symbole"] == "A")["motif"], "passée en signal d'achat fort")
        c = self.suite(a, chef("A", "B", "C", "D", "E", conviction="forte"), 1)
        self.assertEqual(sum(p["statut"] == "renforcée" for p in c["lignes"]), 2)

    def test_performance_sans_donnee_future(self):
        a = self.suite({}, chef("A", "B", "C", "D", "E"), 0)
        b = self.suite(a, chef("A", "B", "C", "D", "E"), 10)
        m = b["lignes"][0]["mesure"]
        self.assertTrue(m["depart"] > jour(0) or m["depart"] == jour(0))
        self.assertLess(m["date"], jour(10))


class TestEconomie(unittest.TestCase):
    def lire(self, chemin, p):
        if chemin == "release/dates":
            return {"release_dates": [{"date": "2027-01-08" if p["release_id"] == 50 else "2027-01-20"}]}
        if p["series_id"] != "UNRATE":
            raise OSError("x")
        o = lambda d, v, a, b: {"date": d, "value": v, "realtime_start": a, "realtime_end": b}
        return {"observations": [o("2026-10-01", "4.2", "2026-12-29", "2027-01-08"), o("2026-11-01", "4.3", "2026-12-29", "2027-01-08"), o("2026-12-01", "4.4", self.paru, "2027-01-08")]}

    def test_date_de_publication(self):
        quand = datetime(2027, 1, 8, 14, 0, tzinfo=timezone.utc)
        self.paru = "2027-01-07"
        r = E.relever("2027-01-08", quand, self.lire)
        self.assertEqual([(x["serie"], x["reel"], x["precedent"], x["date"]) for x in r["publies"]], [("UNRATE", 4.4, 4.3, "2027-01-07")])
        self.assertEqual([(x["nom"], x["heure"]) for x in r["prevus"]], [("le chômage américain", "14 h 30")])
        self.paru = "2026-12-29"  # début de la fenêtre : date exacte inconnue
        self.assertEqual(E.relever("2027-01-08", quand, self.lire)["publies"], [])

    def test_panne(self):
        def panne(*a):
            raise OSError("x")
        self.assertIsNone(E.relever("2027-01-08", datetime(2027, 1, 8, tzinfo=timezone.utc), panne))

    def test_calculs(self):
        p = [(f"2025-{m:02d}-01", 100.0 + m) for m in range(1, 13)] + [("2026-01-01", 103.02)]
        self.assertAlmostEqual(E.valeur(p, -1, "an"), 2.0)
        self.assertAlmostEqual(E.valeur(p, -2, "ecart"), 1.0)
        self.assertEqual(E.heure_paris("2027-07-01", (8, 30)), "14 h 30")
        self.assertEqual(E.heure_paris("2027-03-20", (8, 30)), "13 h 30", "heures d'été décalées")


if __name__ == "__main__":
    unittest.main()
