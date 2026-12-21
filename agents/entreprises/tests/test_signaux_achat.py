"""Signaux d'achat supplémentaires (surprise, plus haut sur 52 semaines, vente à découvert) : poids 0, jamais inventés."""
import json
import unittest
from datetime import date
from pathlib import Path

from agents.entreprises import dynamique as D
from agents.entreprises import signaux_achat as SA

CFG = json.loads((Path(__file__).resolve().parents[1] / "config.json").read_text(encoding="utf-8"))["signaux_achat"]
JOUR = date(2026, 12, 20)


def brut_yahoo(part=0.0114, avec_dates=True):
    """Réponse quoteSummary minimale (format {raw, fmt} de Yahoo)."""
    hist = [{"epsActual": {"raw": a}, "epsEstimate": {"raw": e}, "surprisePercent": {"raw": (a - e) / e},
             "quarter": {"raw": q, "fmt": f}} for a, e, q, f in ((2.84, 2.67, 1767139200, "2025-12-31"), (2.01, 1.94, 1774915200, "2026-03-31"),
                                                                 (2.02, 1.89, 1782777600, "2026-06-30"), (2.20, 1.98, 1790726400, "2026-09-30"))]
    chart = [{"periodEndDate": 1790726400, "reportedDate": 1793655000}, {"periodEndDate": 1782777600, "reportedDate": 1785443428}]
    ks = {"floatShares": {"raw": 14_500_000_000}, "sharesShort": {"raw": 164_838_306}, "shortRatio": {"raw": 3.23},
          "dateShortInterest": {"raw": 1795996800}}
    if part is not None:
        ks["shortPercentOfFloat"] = {"raw": part}
    return {"earningsHistory": {"history": hist}, "earnings": {"earningsChart": {"quarterly": chart if avec_dates else []}},
            "defaultKeyStatistics": ks}


class TestLecture(unittest.TestCase):
    def test_date_de_publication_et_vente_a_decouvert(self):
        a = D.lire_analystes(brut_yahoo())
        self.assertEqual(a["surprises"][-1]["publie_le"], "2026-11-02")
        self.assertIsNone(a["surprises"][0]["publie_le"])  # trimestre sans date publiée : jamais devinée
        vd = a["vente_decouvert"]
        self.assertEqual(vd["part_flottant_pct"], 1.14)
        self.assertEqual(vd["jours_couverture"], 3.23)
        self.assertEqual(vd["date"], "2026-11-30")
        self.assertEqual(vd["source"], "Yahoo Finance")

    def test_part_calculee_depuis_les_actions_et_flottant_seul(self):
        vd = D.lire_analystes(brut_yahoo(part=None))["vente_decouvert"]
        self.assertAlmostEqual(vd["part_flottant_pct"], 1.14, places=2)
        sans = D.vente_decouvert({"floatShares": {"raw": 1000}})
        self.assertIsNone(sans["part_flottant_pct"])
        self.assertIsNone(sans["source"])
        self.assertEqual(sans["flottant"], 1000)


class TestSignaux(unittest.TestCase):
    def test_surprise_positive_recente(self):
        s = SA.surprise(D.lire_analystes(brut_yahoo()), CFG["surprise"], JOUR)
        self.assertEqual(s["derniere_pct"], 11.1)
        self.assertEqual(s["age_jours"], 48)
        self.assertEqual(s["sens"], 1)
        self.assertEqual(len(s["trimestres"]), 4)

    def test_surprise_echue_ou_faible_ou_sans_date(self):
        an = D.lire_analystes(brut_yahoo())
        self.assertEqual(SA.surprise(an, CFG["surprise"], date(2027, 1, 2))["sens"], 0)  # 61 jours
        an["surprises"][-1]["surprise_pct"] = 5.0  # « dépasse +5 % » : strictement
        self.assertEqual(SA.surprise(an, CFG["surprise"], JOUR)["sens"], 0)
        sans = SA.surprise(D.lire_analystes(brut_yahoo(avec_dates=False)), CFG["surprise"], JOUR)
        self.assertEqual(sans["sens"], 0)
        self.assertIn("date de publication inconnue", sans["texte"])
        self.assertFalse(SA.surprise(None, CFG["surprise"], JOUR)["disponible"])

    def test_plus_haut_52_semaines(self):
        cours = [("2025-12-01", 200.0, 0), ("2025-12-22", 150.0, 0), ("2026-06-01", 100.0, 0), ("2026-12-18", 95.0, 0)]
        h = SA.plus_haut_52s(cours)
        self.assertEqual((h["cours"], h["date"]), (150.0, "2025-12-22"))  # 200 : plus d'un an avant le dernier cours
        p = SA.proximite(h, None, CFG["plus_haut_52s"])
        self.assertEqual((p["ratio_pct"], p["sens"]), (63.3, 0))
        p = SA.proximite(SA.plus_haut_52s([("2026-01-05", 100.0, 0), ("2026-12-18", 91.0, 0)]), None, CFG["plus_haut_52s"])
        self.assertEqual(p["sens"], 1)
        # Secours : clôtures hebdomadaires de la fiche, approximation signalée
        p = SA.proximite(None, [["2026-01-02", 100.0], ["2026-12-18", 95.0]], CFG["plus_haut_52s"])
        self.assertEqual(p["sens"], 1)
        self.assertIn("hebdomadaires", p["source"])
        self.assertFalse(SA.proximite(None, None, CFG["plus_haut_52s"])["disponible"])

    def test_vente_a_decouvert(self):
        an = {"vente_decouvert": {"part_flottant_pct": 12.5, "jours_couverture": 6.1, "date": "2026-11-28", "source": "Yahoo Finance"}}
        v = SA.vente_decouvert(an, "US", CFG["vente_decouvert"], JOUR)
        self.assertEqual(v["sens"], -1)
        an["vente_decouvert"]["part_flottant_pct"] = 10.0  # « au-dessus de 10 % » : strictement
        self.assertEqual(SA.vente_decouvert(an, "US", CFG["vente_decouvert"], JOUR)["sens"], 0)
        an["vente_decouvert"]["date"] = "2026-09-30"  # relevé trop ancien
        self.assertFalse(SA.vente_decouvert(an, "US", CFG["vente_decouvert"], JOUR)["disponible"])
        hors = SA.vente_decouvert({}, "FR", CFG["vente_decouvert"], JOUR)
        self.assertFalse(hors["disponible"])
        self.assertIn("hors États-Unis", hors["texte"])

    def test_bloc_poids_nul(self):
        dyn = {"analystes": D.lire_analystes(brut_yahoo(part=0.15))}
        b = SA.bloc(dyn, {"pays": "US", "plus_haut_52s": SA.plus_haut_52s([("2026-01-05", 100.0, 0), ("2026-12-18", 99.0, 0)])}, CFG, JOUR)
        self.assertEqual(b["poids_note"], 0)
        self.assertEqual(sorted(b["positifs"]), ["plus_haut_52s", "surprise"])
        self.assertEqual(b["negatifs"], ["vente_decouvert"])


class FinraFactice:
    def __init__(self, reponses):
        self.reponses, self.appels = reponses, []

    def derniere(self, symbole, jour):
        self.appels.append(symbole)
        r = self.reponses.get(symbole)
        if isinstance(r, Exception):
            raise r
        return r


class TestFinra(unittest.TestCase):
    def test_secours_rapporte_au_flottant(self):
        soc = {"AAA": {"analystes": {"vente_decouvert": {"part_flottant_pct": None, "flottant": 1_000_000}}},
               "BBB": {"analystes": {"vente_decouvert": {"part_flottant_pct": 2.0, "flottant": 10, "source": "Yahoo Finance"}}},
               "CCC.PA": {"analystes": {"vente_decouvert": {"part_flottant_pct": None, "flottant": 10}}},
               "DDD": {"analystes": {"vente_decouvert": {"part_flottant_pct": None, "flottant": 10}}}}
        pays = {"AAA": "US", "BBB": "US", "CCC.PA": "FR", "DDD": "US"}
        f = FinraFactice({"AAA": {"actions": 150_000, "jours_couverture": 4.2, "date": "2026-11-28"}, "DDD": RuntimeError("panne")})
        r = SA.completer_finra(soc, pays, f, CFG["vente_decouvert"], JOUR)
        self.assertEqual(sorted(f.appels), ["AAA", "DDD"])  # ni Yahoo déjà renseigné, ni hors États-Unis
        vd = soc["AAA"]["analystes"]["vente_decouvert"]
        self.assertEqual((vd["part_flottant_pct"], vd["source"], vd["date"]), (15.0, "FINRA", "2026-11-28"))
        self.assertEqual((r["ok"], r["echecs"]), (1, 1))
        # Revu au plus une fois par semaine
        f2 = FinraFactice({})
        SA.completer_finra(soc, pays, f2, CFG["vente_decouvert"], JOUR)
        self.assertEqual(f2.appels, ["DDD"])

    def test_releve_finra_garde_quand_yahoo_se_tait(self):
        class Y:
            def analystes(self, t):
                return brut_yahoo(part=None) | {"defaultKeyStatistics": {"floatShares": {"raw": 2_000_000}}}
        soc = {"AAA": {"analystes": {"vente_decouvert": {"part_flottant_pct": 15.0, "source": "FINRA", "date": "2026-11-28",
                                                         "flottant": 1_000_000, "verifie_le": "2026-12-19"}, "maj": "2026-12-01"}}}
        D.collecter_analystes(Y(), ["AAA"], soc, {"yahoo": {"societes_max_par_execution": 10, "pause_secondes": 0, "conservation_jours": 7}}, JOUR)
        vd = soc["AAA"]["analystes"]["vente_decouvert"]
        self.assertEqual((vd["source"], vd["part_flottant_pct"], vd["flottant"]), ("FINRA", 15.0, 2_000_000))


if __name__ == "__main__":
    unittest.main()
