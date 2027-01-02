"""Pertinence : note commune, choix stable, informations par agent (données de test, sans réseau)."""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from agents.jarvis import matin as M
from agents.jarvis import pertinence as P

JOUR = "2027-01-04"
QUAND = datetime(2027, 1, 4, 8, 0, tzinfo=timezone.utc)


def j(n):
    return (date.fromisoformat(JOUR) - timedelta(days=n)).isoformat()


def cand(id_, note, mesurables=4, **k):
    return {"id": id_, "note": note, "mesurables": mesurables, **k}


class TestNote(unittest.TestCase):
    def test_tout_mesurable(self):
        n = P.noter({"depuis": JOUR, "rarete": 0.8, "sens": 1, "autres": {"macro": 1, "risque": -1, "pays": 0}, "fait_du_mouvement": 0.5}, JOUR)
        self.assertEqual({k: c["points"] for k, c in n["criteres"].items()}, {"nouveaute": 30, "rarete": 20, "confirmation": 12, "exploitable": 10})
        self.assertEqual((n["note"], n["mesurables"], sum(P.POIDS.values())), (72, 4, 100))

    def test_critere_non_mesurable_exclu_et_reparti(self):
        n = P.noter({"depuis": JOUR, "rarete": 1, "date": JOUR, "validite": 10}, JOUR)
        self.assertEqual((n["note"], n["mesurables"], n["criteres"]["confirmation"]["points"]), (100, 3, None))
        self.assertIsNone(P.noter({}, JOUR)["note"])

    def test_nouveaute_decroit_et_date_future_ignoree(self):
        points = [P.noter({"depuis": j(a)}, JOUR)["criteres"]["nouveaute"]["points"] for a in (0, 1, 7, 14, 40)]
        self.assertEqual(points, [30, 30, 16, 0, 0])
        self.assertIsNone(P.noter({"depuis": "2027-11-25"}, JOUR)["criteres"]["nouveaute"]["points"])

    def test_historique_trop_court(self):
        self.assertIsNone(P.part_moins_marquee(5, [1] * 19))
        self.assertEqual(P.part_moins_marquee(-5, [1, -9] * 10), 0.5)


class TestChoix(unittest.TestCase):
    def test_dix_points_pour_changer(self):
        self.assertEqual(P.choisir([cand("a", 60), cand("b", 69)], "a")["id"], "a")
        self.assertEqual(P.choisir([cand("a", 60), cand("b", 70)], "a")["id"], "b")
        self.assertEqual(P.choisir([cand("b", 55)], "a")["id"], "b", "l'ancienne n'est plus candidate")

    def test_rien_de_notable(self):
        self.assertIsNone(P.choisir([cand("a", 50), cand("b", 99, 2)], "a"), "50 ne suffit pas ; 2 critères non plus")
        self.assertIsNone(P.choisir([], None))

    def test_ecart_avec_l_officiel_d_abord(self):
        self.assertEqual(P.choisir([cand("monde", 90), cand("pays", 60, prioritaire=True)], None)["id"], "pays")
        self.assertEqual(P.choisir([cand("monde", 90), cand("pays", 40, prioritaire=True)], None)["id"], "monde")


class TestAgents(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.data = Path(t.name)

    def ecrire(self, nom, donnees):
        f = self.data / nom
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"meta": {}, "donnees": donnees}), encoding="utf-8")

    def calculer(self, jour=JOUR):
        r = P.calculer(self.data, QUAND, jour)
        self.assertEqual(r["erreurs"], [])
        return r

    def matieres(self, date_=JOUR):
        for n in range(30):
            self.ecrire(f"historique/matieres_premieres/{j(n)}.json", {"notes": {"cuivre": {"verdict": "Surpondérer" if n < 2 else "Neutre", "cours": 6.0}, "platine": {"verdict": "Neutre", "cours": 1000.0}}})
        self.ecrire("matieres_premieres.json", {"date": date_, "matieres": [
            {"cle": "cuivre", "nom": "Cuivre", "verdict": "Surpondérer", "cours": 6.0, "date_cours": date_, "variation_1m": 1.0, "unite": "$/livre", "serie": [[j(7), 5.9], [JOUR, 6.0]], "sous_notes": {}},
            {"cle": "platine", "nom": "Platine", "verdict": "Neutre", "cours": 1000.0, "date_cours": date_, "variation_1m": 40.0, "sous_notes": {}}]})
        self.ecrire("chef.json", {"date": JOUR, "matieres": [{"cle": "cuivre", "suivi_tendance": {"vol_mensuelle": 8}, "familles": {"cycle": {"agent": "macro", "note": 80}, "tendance": {"agent": "matieres_premieres", "note": 10}}}]})

    def test_matieres_verdict_modifie_et_pas_la_plus_forte_hausse(self):
        self.matieres()
        f = self.calculer()["panneaux"]["matieres"]
        self.assertEqual(f["id"], f"matieres:cuivre:verdict:{j(1)}")
        self.assertEqual((f["carte"]["chiffre"], len(f["carte"]["serie"])), ("6,00", 2), "chiffre et courbe de cette matière")
        self.assertEqual(f["criteres"]["confirmation"]["points"], 25, "l'agent matières ne se confirme pas lui-même")

    def test_donnee_perimee_jamais_mise_en_avant(self):
        self.matieres(j(9))
        r = self.calculer()
        self.assertIsNone(r["panneaux"]["matieres"])
        self.assertFalse([x for x in r["faits"] if x["agent"] == "matieres"])

    def test_sans_donnee_future(self):
        self.matieres()
        self.assertEqual(self.calculer(j(5))["faits"], [], "le changement de verdict n'était pas encore connu")

    def test_inities_meilleur_score_et_pas_le_plus_gros_montant(self):
        s = lambda cle, score, montant, d: {"cle": cle, "ticker": cle, "nom": f"{cle} Inc.", "score": score, "montant_total": montant, "dernier_achat": d, "acheteurs_30j": 3}
        self.ecrire("inities.json", {"date": JOUR, "societes": {}, "dirigeants": {"societes": [s("GROS", 60, 9e9, JOUR), s("BON", 95, 1e5, j(1)), s("FUTUR", 99, 1e5, "2027-11-25")]}})
        for n in range(3):
            self.ecrire(f"historique/inities/{j(n)}.json", {"achats": {str(i): 50 for i in range(10)}})
        self.assertEqual(self.calculer()["panneaux"]["inities"]["id"], f"inities:BON:{j(1)}")

    def test_alternatives_tous_pays_et_ecart_officiel(self):
        i = lambda cle, pays, note: {"cle": cle, "nom": cle, "pays": pays, "note": note, "date": j(1), "percentile_12m": 99, "variation_12m": 30.0, "frequence": "quotidienne"}
        self.ecrire("donnees_alternatives.json", {"date": JOUR, "pays": [{"code": "KR", "nom": "Corée du Sud", "officiel": {"note": 50}}, {"code": "US", "nom": "États-Unis", "officiel": {"note": 92}}],
                                                  "indicateurs": [i("exportations_kr", "KR", 95), i("electricite_us", "US", 95), {**i("vieux", "KR", 99), "perimee": True}]})
        r = self.calculer()
        self.assertIn("Corée du Sud", r["panneaux"]["alternatives"]["texte"])
        self.assertIn("officiels", r["panneaux"]["alternatives"]["texte"])
        self.assertEqual(len([x for x in r["faits"] if x["agent"] == "alternatives"]), 1, "ni l'indicateur périmé, ni celui qui dit comme l'officiel")

    def test_revision_base_trop_faible_ecartee(self):
        x = lambda s, v: {"type": "revision_analystes", "symbole": s, "date_signal": JOUR, "texte": f"relevé de +{v} % en 30 jours"}
        self.ecrire("entreprises.json", [{"ticker": t, "nom": t, "capitalisation_md": 5} for t in ("A", "B")])
        self.ecrire("observation.json", {"signaux": [x("A", "1 250,0"), x("B", "12,5"), *[x("?", "2,0")] * 30]})
        self.assertEqual(self.calculer()["panneaux"]["entreprises"]["id"], f"entreprises:revision:B:{JOUR}")

    def test_aucune_donnee(self):
        r = self.calculer()
        self.assertEqual((set(r["panneaux"]), r["faits"]), (set(P.AGENTS), []))
        self.assertTrue(all(v is None for v in r["panneaux"].values()))

    def test_fichier_illisible_ne_prive_pas_les_autres(self):
        self.matieres()
        self.ecrire("risque.json", {"indicateurs": [{"percentile": 99, "date": JOUR}]})
        r = P.calculer(self.data, QUAND, JOUR)
        self.assertEqual([e["agent"] for e in r["erreurs"]], ["risque"])
        self.assertNotIn("risque", r["panneaux"])
        self.assertTrue(r["panneaux"]["matieres"])

    def test_briefing_cite_la_mieux_notee(self):
        self.matieres()
        p = self.calculer()
        s = M.s_essentiel(p, JOUR)
        self.assertIn("Cuivre", s[0]["secours"])
        self.assertEqual(s[0]["faits"], [], "aucun appel à l'IA")
        self.assertEqual(M.s_essentiel(p, j(-1)), [], "notes d'un autre jour")


if __name__ == "__main__":
    unittest.main()
