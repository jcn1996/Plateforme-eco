"""Briefing du matin : choix des sujets, vérification des textes de Claude, une seule rédaction par jour (sans réseau)."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agents.jarvis import matin as M
from agents.jarvis.tests.test_agent import env, evenement

LUNDI = datetime(2027, 1, 4, 4, 40, tzinfo=timezone.utc)
PAYS = {"FR": "France", "JP": "Japon", "US": "États-Unis", "CH": "Suisse", "IN": "Inde", "ZA": "Afrique du Sud"}
COTES = {"donnees": [{"symbole": s, "variation": v, "heure": "2026-12-31T21:30:00Z"} for s, v in (("^GSPC", -0.9), ("CL=F", 5.61), ("GC=F", 1.56))]}


def conseil(id_, action="Achat envisageable", confiance="moyenne", **k):
    return {"id": id_, "nom": id_, "action": action, "confiance": confiance, "entree": "Cours 5 % au-dessus de sa moyenne", "date_cours": "2026-12-31",
            "avis": [{"nom": "Valorisation", "sens": 1}, {"nom": "Géopolitique", "sens": -1}], **k}


def chef(verdict="Alléger"):
    return env({"date": "2027-01-04", "pays": [{"cle": k, "nom": n, "verdict": "Neutre"} for k, n in PAYS.items()] + [
        {"cle": "BR", "nom": "Brésil", "verdict": verdict, "conviction": "moyenne", "score": 40, "familles": {"flux": {"libelle": "Flux d'investissement", "note": 20, "texte": "sorties"}}}]})


class TestMatin(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.data = Path(t.name)
        societes = [{"ticker": f"{p}{i}", "nom": f"Société {p}{i} SA", "pays": p, "secteur_gics": s, "secteur_nom": s, "note": 70, "capitalisation_md": 5, "confiance": {"niveau": "moyen"}}
                    for p in PAYS for i, s in enumerate(("Energy", "Health Care", "Financials", "Industrials"))]
        (self.data / "entreprises.json").write_text(json.dumps({"donnees": societes}), encoding="utf-8")
        self.fiche = lambda t: {"industrie": "Banks", "alertes": [], "indicateurs": {"croissance_ca": {"valeur": 12.4}, "momentum_12m": {"valeur": -8.0}}, "recommandation": {"si_non_detenu": "Acheter", "date_cours": "2026-12-31", "valeur": {}}}
        legers = [evenement(f"Nouvelle {i}", 1, "commerce", (p,), id=f"e{i}", ia=True, resume=[{"texte": f"Fait léger numéro {i}."}], sources=[{"titre": "T", "url": f"https://x.test/{i}"}]) for i, p in enumerate(("IN", "SG", "FR"))]
        self.lus = {"marches": COTES, "chef": chef(), "risque": env({"mondial": {"palier": "Vigilance", "date_donnees": "2027-01-03"}}), "geopolitique": env({"evenements": [evenement("Blocus du détroit", 5, id="g", resume=[{"texte": "Un détroit est fermé."}], sources=[{"titre": "T", "url": "https://x.test/g"}]), *legers]})}
        self.conseils = {"actions": [], "indices": [conseil("Inde"), conseil("Pologne", "Attendre un redressement", "faible")], "themes": [conseil("Énergie — États-Unis")]}

    def faire(self, quand=LUNDI, textes=None, **k):
        recus = []

        def demander(jour, liste):
            recus.append(liste)
            return {"textes": textes(liste) if callable(textes) else textes, "modele": "m", "cout": 0.01} if textes else {}
        d = M.executer(self.data, self.lus, self.conseils, self.fiche, quand, demander, **k)
        if d:
            (self.data / "jarvis_matin.json").write_text(json.dumps({"donnees": d}), encoding="utf-8")
        return d, recus

    def test_contenu_sans_ia(self):
        d, _ = self.faire()
        types = [c["type"] for c in d["cartes"]]
        self.assertEqual((types[0], types[-1], d["redaction"]), ("matin", "risque", "règles"))
        self.assertTrue(2 <= types.count("piste") <= 4)
        self.assertEqual((types.count("entreprise"), types.count("anecdote")), (3, 2))
        self.assertLessEqual(d["secondes_estimees"], 83)
        for c in d["cartes"]:
            texte = " ".join(c["voix"])
            self.assertIsNone(M.JARGON.search(texte), texte)
            self.assertTrue(c["date_donnee"], c["id"])
        self.assertTrue(all(c["liens"][0]["url"].startswith("https://") for c in d["cartes"] if c["type"] == "anecdote"))

    def test_une_fois_par_jour_de_semaine(self):
        self.assertIsNone(self.faire(datetime(2027, 1, 2, 5, 0, tzinfo=timezone.utc))[0], "samedi")
        self.assertIsNone(self.faire(datetime(2027, 1, 4, 23, 30, tzinfo=timezone.utc))[0], "mardi, minuit et demi à Paris")
        self.assertTrue(self.faire()[0])
        d, recus = self.faire(LUNDI + timedelta(hours=5))
        self.assertEqual((d, recus), (None, []), "déjà fait : ni réécrit, ni redemandé")
        self.assertTrue(self.faire(LUNDI + timedelta(days=1))[0])
        self.assertTrue(self.faire(datetime(2027, 1, 9, 9, 0, tzinfo=timezone.utc), forcer=True)[0], "essai à la main")

    def test_entreprises_variees_et_jamais_repetees(self):
        vues = []
        for i in range(5):
            s = M.s_entreprises(json.loads((self.data / "entreprises.json").read_text()), PAYS, self.fiche, vues, f"2027-01-0{i + 1}")
            self.assertEqual(len({x["titre"].split("· ")[1] for x in s}), 3, "trois pays")
            self.assertEqual(len({f for x in s for f in x["faits"] if f.startswith("Secteur")}), 3, "trois secteurs")
            self.assertFalse({x["carte"]["cle"] for x in s} & set(vues))
            vues += [x["carte"]["cle"] for x in s]

    def test_rien_de_solide(self):
        self.conseils = {"actions": [conseil("X", "Piste à étudier", "faible")], "indices": [], "themes": []}
        self.lus["chef"] = chef("Neutre")
        d, recus = self.faire(textes={"risque": "x"})
        self.assertIn("Rien à faire aujourd'hui.", [c["voix"][0] for c in d["cartes"]])
        self.assertFalse(any(c["type"] == "piste" for c in d["cartes"]))

    def test_sans_donnees(self):
        d = M.executer(self.data / "vide", {}, {}, lambda t: None, LUNDI, lambda *a: {})
        self.assertEqual([c["type"] for c in d["cartes"]], ["matin", "rien", "risque"])
        self.assertIn("ne sont pas disponibles", d["cartes"][0]["voix"][0])

    def test_textes_de_claude_verifies(self):
        bon = "Le 31 décembre, la Bourse américaine a perdu 0,9 % et le pétrole a gagné 5,6 %. Un détroit reste bloqué."
        d, _ = self.faire(textes={"matin": bon, "risque": "Le score de risque est élevé."})
        self.assertEqual(" ".join(d["cartes"][0]["voix"]), bon)
        self.assertEqual((d["redaction"], d["textes_refuses"]), ("claude", 1))
        self.assertIn("Le risque du jour", d["cartes"][-1]["voix"][0], "texte refusé : celui des règles")

    def test_refus(self):
        s = M.s_matin(COTES, [], LUNDI)
        e = M.sujet("entreprise-1", "entreprise", "", ["Nom : Schindler", "Point fort : son bénéfice a progressé de 7 % en un an", "Vigilance : ses ventes ont reculé de 3 % en un an"], "")
        p = M.sujet("piste-1", "piste", "", ["Geste : alléger", "Nom : Brésil", "Raison : les investisseurs s'en vont"], "")
        for texte, x in (("La Bourse américaine a perdu 1,9 %.", s), ("La Bourse américaine a gagné 0,9 %.", s), ("L'or a gagné 5,6 %.", s), ("Le pétrole a pris cinq pour cent.", s), ("", s), ("mot " * 60, s),
                         ("Schindler : ses ventes ont progressé de 3 %.", e), ("Schindler : ses ventes ont progressé de 7 %.", e), ("Son bénéfice a progressé de 7 %.", e), ("Schindler a un PER bas.", e), ("Achetez Schindler.", e),
                         ("Regardez le Brésil.", p), ("Allégez, les investisseurs s'en vont.", p)):
            self.assertIsNotNone(M.refus(texte, x), texte)
        for texte, x in (("Jeudi 31 décembre, la Bourse américaine a cédé 0,9 %, tandis que le pétrole bondissait de 5,6 % et que l'or prenait 1,6 %.", s),
                         ("Schindler fabrique des ascenseurs. Son bénéfice a progressé de 7 %, mais ses ventes ont reculé de 3 %.", e), ("Brésil : vous pouvez alléger, les investisseurs s'en vont.", p)):
            self.assertIsNone(M.refus(texte, x), texte)

    def test_trop_long_raccourci(self):
        d, _ = self.faire(textes=lambda liste: {s["id"]: f"{next((f[6:] for f in s['faits'] if f.startswith('Nom : ')), '')} à regarder, à patienter ou à alléger, " + "extraordinairement " * 9 for s in liste})
        self.assertLessEqual(sum(len(" ".join(c["voix"])) for c in d["cartes"]), M.SIGNES_MAX)

    def test_demande_au_relais(self):
        recus = []

        class Rep:
            def __init__(s, x): s.x = x
            def read(s): return json.dumps(s.x).encode()
            def __enter__(s): return s
            def __exit__(s, *a): return False

        def ouvrir(r, timeout):
            recus.append(r)
            return Rep({"textes": {"matin": "ok"}})
        liste = [M.s_matin(COTES, [], LUNDI), M.sujet("rien", "rien", "", [], "")]
        self.assertEqual(M.demander("2027-01-04", liste, "code é", ouvrir, "https://r.test")["textes"], {"matin": "ok"})
        corps = json.loads(recus[0].data)
        self.assertEqual([s["id"] for s in corps["sujets"]], ["matin"])
        self.assertEqual(recus[0].get_header("X-jarvis-code"), "code%20%C3%A9")
        self.assertEqual(M.demander("2027-01-04", liste, "", ouvrir, "https://r.test"), {}, "sans code : aucun appel")

        def panne(r, timeout):
            raise OSError("x")
        self.assertEqual(M.demander("2027-01-04", liste, "c", panne, "https://r.test"), {})


if __name__ == "__main__":
    unittest.main()
