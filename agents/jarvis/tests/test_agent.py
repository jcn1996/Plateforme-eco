"""Tests de Jarvis : dossier temporaire, aucune lecture de config/ ni data/, aucun réseau."""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from agents.jarvis import agent as A
from agents.jarvis import briefing as B

MAINTENANT = datetime(2027, 1, 4, 8, 0, tzinfo=timezone.utc)
CFG = A.CONFIG


def env(donnees, quand="2027-01-04T07:20:00Z"):
    return {"meta": {"genere_le": quand}, "donnees": donnees}


def ligne(cle, conviction="forte", score=90, **k):
    return {"cle": cle, "ticker": cle, "nom": f"Société {cle}", "categorie": "entreprises", "conviction": conviction, "score_selection": score, "devise": "USD",
            "alerte_sortie": None, "backtest": [{"combinaison": "Règle A", "ecart_indice_pct": None}],
            "fiche": {"pour": ["Le cash-flow représente 10,5 % de la valeur."], "contre": ["Z-score de 1,44 : zone de détresse."]}, **k}


def point(statut, jour="2026-12-31", ecart=-15.4):
    return {"statut": statut, "raison": "raison de test", "mesures": {"date": jour, "cours": 10.5, "ecart_mm200_pct": ecart}}


def chef(*lignes, quand="2027-01-04T07:20:00Z"):
    return env({"date": "2027-01-04", "liste": {"lignes": list(lignes)}}, quand)


def antic(**points):
    return env({"points_entree": {"entreprises": points}})


def evenement(titre, gravite=4, categorie="conflit", pays=("IR",), dernier="2027-01-04T02:00:00Z", **k):
    return {"titre": titre, "gravite": gravite, "score_selection": 1, "categorie": categorie, "pays": list(pays), "dernier": dernier, "confiance": "élevée",
            "resume": [{"texte": "Résumé."}], "contre": [{"texte": "Contraire."}], "sources_independantes": 3,
            "sources": [{"titre": "S", "url": "https://exemple.org/a"}, {"titre": "X", "url": "javascript:alert(1)"}], **k}


RISQUE = env({"mondial": {"score": 64, "palier": "Vigilance", "date_donnees": "2026-12-31", "principaux": [{"cle": "hy_us", "nom": "HY", "percentile": 93}], "contre": ["Volatilité contenue."]},
              "indicateurs": [{"cle": "hy_us", "historique_annees": 3.0}]})


class TestNasdaq(unittest.TestCase):
    def test_baisse_depuis_le_sommet(self):
        b = B.baisse_depuis_sommet([("2026-01-02", 100.0), ("2026-10-06", 200.0), ("2026-12-31", 175.0)])
        self.assertEqual((b["baisse_pct"], b["date_sommet"], b["date"]), (-12.5, "2026-10-06", "2026-12-31"))

    def test_textes(self):
        c = B.carte_nasdaq([("2026-10-06", 31224.47), ("2026-12-31", 27264.36)], True)
        self.assertEqual(c["voix"], ["Le Nasdaq 100 est 12,7 % sous son sommet historique du 6 octobre."])
        self.assertIn("plus haut sur un an", B.carte_nasdaq([("2026-10-06", 200.0), ("2026-12-31", 175.0)], False)["voix"][0])
        self.assertIn("a clôturé à son sommet", B.carte_nasdaq([("2026-10-06", 100.0), ("2026-12-31", 175.0)], True)["voix"][0])
        vide = B.carte_nasdaq([], False)
        self.assertFalse(vide["disponible"])
        self.assertIn("indisponible", vide["voix"][0])

    def test_seance_en_cours_exclue(self):
        pts = [("2026-12-31", 1.0), ("2027-01-04", 9.0)]
        self.assertEqual(A.clotures_finies(pts, datetime(2027, 1, 4, 18, 0, tzinfo=timezone.utc)), pts[:1])
        self.assertEqual(A.clotures_finies(pts, datetime(2027, 1, 4, 22, 0, tzinfo=timezone.utc)), pts)


class TestSignaux(unittest.TestCase):
    def cartes(self, c, a):
        return B.cartes_signaux(c, a, MAINTENANT, CFG["signaux"])

    def test_choix_et_ordre(self):
        c = chef(ligne("A", score=99), ligne("B"), ligne("C", "faible"), ligne("D"), ligne("E", alerte_sortie="sortie"), ligne("F"))
        a = antic(A=point("Délaissé à surveiller"), B=point("Début de retournement"), C=point("Début de retournement"), D=point("Étiré"), E=point("Début de retournement"), F=point(None))
        r = self.cartes(c, a)
        self.assertEqual([x["id"] for x in r], ["signal-B", "signal-A"])
        self.assertIn("15 % sous sa moyenne", r[1]["voix"][0])
        self.assertTrue(r[0]["voix"][2].startswith("Contre : Z-score"))
        self.assertIn("n'est pas disponible", r[0]["voix"][-1])
        self.assertEqual(r[0]["faits"][-1]["texte"], "résultat non disponible pour cette règle")

    def test_trois_au_plus(self):
        cles = "ABCDE"
        self.assertEqual(len(self.cartes(chef(*map(ligne, cles)), antic(**{k: point("Début de retournement") for k in cles}))), 3)

    def test_rien_a_faire(self):
        r = self.cartes(chef(ligne("A")), antic(A=point("Étiré")))
        self.assertEqual(r[0]["voix"], ["Aucun signal solide : rien à faire aujourd'hui."])
        self.assertTrue(r[0]["disponible"])

    def test_donnees_manquantes_ou_perimees(self):
        ok = antic(A=point("Début de retournement"))
        for c, a in ((None, ok), (chef(ligne("A"), quand="2027-01-01T07:00:00Z"), ok), (chef(ligne("A")), None), (chef(ligne("A")), antic(A=point("Début de retournement", "2026-12-01")))):
            r = self.cartes(c, a)
            self.assertEqual((len(r), r[0]["disponible"], r[0]["type"]), (1, False, "rien"))

    def test_resultat_du_backtest_affiche(self):
        li = ligne("A", backtest=[{"combinaison": "Règle A", "ecart_indice_pct": 6.0}])
        r = self.cartes(chef(li), antic(A=point("Début de retournement")))
        self.assertIn("+6,0 pt", r[0]["faits"][-1]["texte"])
        self.assertEqual(len(r[0]["voix"]), 3)


class TestActualitesEtRisque(unittest.TestCase):
    def test_choix(self):
        g = env({"evenements": [evenement("A", 5), evenement("Même pays", 5, "sanctions"), evenement("Ancien", 5, "commerce", ("CN",), "2026-12-30T00:00:00Z"),
                                evenement("B", 4, "commerce", ("CN",)), evenement("C", 4, "energie", ("RU",))]})
        r = B.cartes_actualites(g, MAINTENANT, CFG["actualites"])
        self.assertEqual([c["titre"] for c in r], ["A", "B"])
        self.assertEqual([x["url"] for x in r[0]["liens"]], ["https://exemple.org/a"])
        self.assertFalse(B.cartes_actualites(None, MAINTENANT, CFG["actualites"])[0]["disponible"])

    def test_risque(self):
        c = B.carte_risque(RISQUE, MAINTENANT, CFG["risque"])
        self.assertEqual(c["voix"][0], "Risque du jour : palier Vigilance, stress financier à 64 sur 100.")
        self.assertIn("93 % du temps sur 3 ans", c["voix"][1])
        self.assertFalse(B.carte_risque(env(RISQUE["donnees"], "2026-12-20T00:00:00Z"), MAINTENANT, CFG["risque"])["disponible"])


class TestExecution(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name)
        for nom, o in {"chef.json": chef(*[ligne(k) for k in "ABC"]), "anticipation.json": antic(**{k: point("Début de retournement") for k in "ABC"}), "risque.json": RISQUE,
                       "geopolitique.json": env({"evenements": [evenement("A"), evenement("B", 3, "commerce", ("CN",))]}),
                       "cours/marches.json": env({"^NDX": [["2026-10-06", 200.0], ["2026-12-31", 175.0]]}),
                       "portefeuille.json": env({"secret": "NE-PAS-LIRE"})}.items():
            f = self.data / nom
            f.parent.mkdir(exist_ok=True)
            f.write_text(json.dumps(o), encoding="utf-8")

    def longue(self):
        fin = date(2026, 12, 31)
        return [((fin - timedelta(days=3000 - i)).isoformat(), 100.0 + i % 7) for i in range(3001)]

    def test_ordre_fichier_et_duree(self):
        avant = {f: f.read_bytes() for f in self.data.rglob("*.json")}
        d = A.executer(self.data, MAINTENANT, lire=self.longue)
        types = [c["type"] for c in d["cartes"]]
        self.assertEqual(list(dict.fromkeys(types)), ["nasdaq", "signal", "precedent", "actualite", "risque"])
        self.assertLessEqual(d["mots"], CFG["duree"]["mots_max"])
        self.assertTrue(all(c["date_donnee"] for c in d["cartes"] if c["disponible"]), "chaque donnée est datée")
        for f, contenu in avant.items():
            self.assertEqual(f.read_bytes(), contenu, f"{f.name} ne doit pas être modifié")
        self.assertEqual({f.name for f in self.data.rglob("*.json")} - {f.name for f in avant}, {"jarvis.json", "agent-jarvis.json", "index.json"})
        self.assertNotIn("NE-PAS-LIRE", (self.data / "jarvis.json").read_text(encoding="utf-8"))

    def test_panne_du_reseau(self):
        def panne():
            raise OSError("pas de réseau")
        for lire in (panne, lambda: [("2026-12-31", 1.0)], lambda: self.longue()[:-10]):  # en panne, tronqué, en retard
            d = A.executer(self.data, MAINTENANT, lire=lire)
            self.assertIn("plus haut sur un an", d["cartes"][0]["voix"][0])

    def test_sans_aucune_donnee(self):
        with tempfile.TemporaryDirectory() as t:
            d = A.executer(Path(t), MAINTENANT, lire=lambda: [])
        self.assertFalse(any(c["disponible"] for c in d["cartes"]))

    def test_trop_long(self):
        long = dict(CFG, duree={"mots_max": 60})
        d = A.executer(self.data, MAINTENANT, config=long, lire=self.longue)
        self.assertEqual(sum(c["type"] == "signal" for c in d["cartes"]), 1)
        self.assertEqual(d["retires"], ["B", "Société C", "Société B"])


if __name__ == "__main__":
    unittest.main()
