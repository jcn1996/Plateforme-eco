"""Registre des sociétés proposées à l'achat (données de test, sans réseau)."""
import unittest
from datetime import date, timedelta

from agents.jarvis import registre as G


def conseils(*symboles, action="Piste à étudier", devise="USD"):
    return {"actions": [{"symbole": s, "nom": f"{s} Inc.", "action": action, "confiance": "faible", "devise": devise, "pour": ["raison"]} for s in symboles]}


def serie(*points):
    return [(j, c) for j, c in points]


PLATE = [((date(2026, 11, 1) + timedelta(days=i)).isoformat(), 1.0) for i in range(120)]
FICHE = lambda t: {"devise_cours": "USD"}


class TestRegistre(unittest.TestCase):
    def jour(self, j, c, precedent=None, ecran=None, series=None):
        r, self.erreur = G.executer(precedent or {}, c, ecran or {"date": j, "lignes": []}, FICHE, j, (lambda s: series) if series else None)
        return r

    def test_seules_les_propositions_d_achat(self):
        ecran = {"date": "2026-12-01", "lignes": [{"type": "entreprise", "symbole": "B", "nom": "B", "verdict": "v"}, {"type": "matiere", "symbole": "GC=F", "nom": "Or"}]}
        r = self.jour("2026-12-01", {"actions": conseils("A")["actions"] + conseils("C", action="Attendre un repli")["actions"]}, ecran=ecran)
        self.assertEqual({(l["symbole"], *l["origines"]) for l in r["lignes"]}, {("A", "jarvis"), ("B", "signaux-forts")})

    def test_retiree_jamais_effacee_puis_reprise(self):
        r = self.jour("2026-12-01", conseils("A"))
        r = self.jour("2026-12-02", conseils(), r)
        self.assertEqual([(l["symbole"], l["retrait"]) for l in r["lignes"]], [("A", "2026-12-02")])
        repris = self.jour("2026-12-10", conseils("A"), r)["lignes"]
        self.assertEqual([(l["detection"], l["retrait"], l["retours"]) for l in repris], [("2026-12-01", None, 1)], "même ligne, même date de départ")
        self.assertEqual(len(self.jour("2027-02-01", conseils("A"), r)["lignes"]), 2, "longtemps après : nouvelle ligne")

    def test_origine_illisible_ou_ancienne_ne_retire_personne(self):
        ecran = {"date": "2026-12-01", "lignes": [{"type": "entreprise", "symbole": "B", "nom": "B"}]}
        r = self.jour("2026-12-01", conseils("A"), ecran=ecran)
        r = self.jour("2026-12-09", {}, r, ecran={"date": "2026-12-01", "lignes": []})
        self.assertTrue(all(l["retrait"] is None for l in r["lignes"]))

    def test_depart_apres_la_detection_en_euros_face_au_sp500(self):
        series = {"A": serie(("2026-11-30", 50), ("2026-12-01", 90), ("2026-12-02", 100), ("2026-12-03", 130), ("2026-12-04", 999)), "EURUSD=X": serie(("2026-12-02", 1.0), ("2026-12-03", 1.3)),
                  "SPY": serie(("2026-12-02", 100), ("2026-12-03", 117))}
        m = self.jour("2026-12-04", conseils("A"), self.jour("2026-12-01", conseils("A")), series=series)["lignes"][0]["mesure"]
        self.assertEqual((m["depart"], m["cours_depart"], m["date"]), ("2026-12-02", 100, "2026-12-03"), "ni le cours du jour de détection, ni la séance en cours")
        self.assertEqual((m["perf_locale"], m["perf_eur"], m["sp500"], m["ecart"]), (30.0, 0.0, -10.0, 10.0))

    def test_londres_cote_en_pence(self):
        series = {"S.L": serie(("2026-11-30", 3800), ("2026-12-02", 3900), ("2026-12-03", 4095)), "EURGBP=X": PLATE, "EURUSD=X": PLATE, "SPY": PLATE}
        m = self.jour("2026-12-04", conseils("S.L", devise="GBP"), self.jour("2026-12-01", conseils("S.L", devise="GBP")), series=series)["lignes"][0]["mesure"]
        self.assertEqual((m["cours_depart"], m["cours"], m["perf_eur"]), (39, 40.95, 5.0))

    def test_au_retrait_fige_et_suivi_continue(self):
        r = self.jour("2026-12-01", conseils("A"))
        r = self.jour("2026-12-03", conseils(), r)
        series = {"A": serie(("2026-11-30", 100), ("2026-12-02", 100), ("2026-12-04", 120), ("2026-12-07", 60)), "EURUSD=X": PLATE, "SPY": PLATE}
        r = self.jour("2026-12-08", conseils(), r, series=series)
        l = r["lignes"][0]
        self.assertEqual((l["au_retrait"]["perf_eur"], l["mesure"]["perf_eur"]), (20.0, -40.0))
        self.assertEqual((r["bilan"]["perf_moyenne"], r["bilan"]["gagnantes"]), (-40.0, 0), "retirée comprise dans le bilan")

    def test_cours_absents_derniere_mesure_gardee(self):
        complet = {"A": serie(("2026-11-30", 100), ("2026-12-02", 100), ("2026-12-03", 110)), "EURUSD=X": PLATE, "SPY": PLATE}
        r = self.jour("2026-12-04", conseils("A"), self.jour("2026-12-01", conseils("A")), series=complet)
        r2 = self.jour("2026-12-05", conseils("A"), r, series={"A": []})
        self.assertEqual(r2["lignes"][0]["mesure"], r["lignes"][0]["mesure"])
        self.assertEqual(self.erreur, "aucun cours reçu")
        tronque = {**complet, "A": complet["A"][2:]}
        self.assertIsNone(self.jour("2026-12-04", conseils("A"), self.jour("2026-12-01", conseils("A")), series=tronque)["lignes"][0]["mesure"], "historique trop court : pas de faux départ")

    def test_trop_tot_pour_juger(self):
        ligne = lambda depart: {"retrait": None, "mesure": {"depart": depart, "date": "2026-12-31", "perf_eur": 1.0, "sp500": 2.0, "ecart": -1.0}}
        self.assertTrue(G.bilan([ligne("2026-12-20")] * 30, "2027-01-01")["trop_tot"])
        self.assertTrue(G.bilan([ligne("2026-06-01")] * 19, "2027-01-01")["trop_tot"])
        self.assertFalse(G.bilan([ligne("2026-06-01")] * 20, "2027-01-01")["trop_tot"])
        self.assertTrue(G.bilan([], "2027-01-01")["trop_tot"])


if __name__ == "__main__":
    unittest.main()
