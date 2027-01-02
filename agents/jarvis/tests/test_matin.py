"""Brief du matin : contenu de chaque partie, vérification des textes de Claude, une seule rédaction par jour (sans réseau)."""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from agents.jarvis import matin as M
from agents.jarvis.tests.test_agent import env, evenement

MARDI = datetime(2027, 1, 5, 4, 5, tzinfo=timezone.utc)
SAMEDI = datetime(2027, 1, 9, 7, 58, tzinfo=timezone.utc)


def serie(fin="2027-01-08", n=300, base=100.0, pas=0.1):
    d = [date.fromisoformat(fin) - timedelta(days=i) for i in range(n * 2)]
    d = sorted(x for x in d if x.weekday() < 5)[-n:]
    return [[x.isoformat(), base + i * pas] for i, x in enumerate(d)]


def fort(s, **k):
    return {"ticker": s, "symbole": s, "nom": f"Société {s} Inc.", "moteurs": ["momentum", "revisions"], "confirmations": ["rachats"], "nombre_signaux": 3, "manquants": [], "valorisation": {"statut": "ok"}, **k}


def choisi(s, conviction="moyenne", entree="2026-12-01"):
    return {"id": s, "categorie": "entreprises", "nom": f"Piste {s}", "symbole": s, "cle": s, "devise": "USD", "conviction": conviction, "date_entree": entree, "fiche": {"pour": ["Cash abondant."], "contre": ["Dette en hausse."]}}


def eco(jour, maintenant):
    x = {"unite": "%", "decimales": 1, "periode": "2026-12-01", "source": "FRED", "url": "https://fred.stlouisfed.org/series/X"}
    return {"erreurs": 0, "publies": [{**x, "serie": "CPIAUCSL", "nom": "l'inflation américaine sur un an", "reel": 2.9, "precedent": 2.7, "date": "2027-01-04", "haut": M.E.TAUX_HAUT, "bas": M.E.TAUX_BAS}],
            "prevus": [{**x, "serie": "UNRATE", "nom": "le chômage américain", "reel": 4.4, "precedent": 4.3, "date": jour, "heure": "14 h 30", "haut": M.E.FAIBLE, "bas": M.E.SOLIDE}]}


class TestBrief(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.data = Path(t.name) / "data"
        (self.data / "cours").mkdir(parents=True)
        self.ecrire("cours/marches.json", {s: serie() for s in ("^GSPC", "^FCHI", "GC=F")})
        self.ecrire("registre.json", {"lignes": [{"symbole": "AAA", "detection": "2026-12-20", "retrait": None}, {"symbole": "BBB", "detection": "2027-01-04", "retrait": None}], "bilan": {"mesurees": 4, "battent_indice": 3, "ecart_moyen": 1.2, "trop_tot": True}})
        self.lus = {"chef": env({"liste": {"lignes": [choisi(f"P{i}") for i in range(6)] + [choisi("AAA", "forte")]}}, "2027-01-05T03:50:00Z"), "signaux_forts": env({"date": "2027-01-05", "lignes": [fort("AAA"), fort("BBB")]}),
                    "risque": env({"mondial": {"palier": "Vigilance", "date_donnees": "2027-01-04"}}, "2027-01-05T03:00:00Z"), "macro": env({"banques_centrales": [{"cle": "bce", "nom": "BCE", "taux": 2.25, "date": "2027-01-04", "source": "BCE", "dernier_mouvement": {"date": "2027-01-04", "sens": "hausse", "avant": 2.0, "apres": 2.25}}]}),
                    "geopolitique": env({"evenements": [{**evenement("Blocus du détroit", 5, id="g", quand="2027-01-04T20:00:00Z") , "premier": "2027-01-04T08:00:00Z", "resume": [{"texte": "Un détroit est fermé."}]},
                                                        {**evenement("Accord commercial", 1, "commerce", ("IN",), "2027-01-04T20:00:00Z", id="l"), "ia": True, "resume": [{"texte": "Un accord léger.", "sources": ["https://x.test/accord"]}]}]}, "2027-01-05T03:00:00Z")}
        self.conseils = {"disponible": True, "actions": [], "indices": [], "themes": []}
        self.calendrier = {"banques": {"bce": {"nom": "Banque centrale européenne", "dates": ["2027-01-04"], "source": "https://bce.test"}, "fed": {"nom": "Réserve fédérale", "dates": ["2027-01-05"], "source": "https://fed.test"}}}

    def ecrire(self, nom, donnees):
        (self.data / nom).write_text(json.dumps({"donnees": donnees}), encoding="utf-8")

    def faire(self, quand=MARDI, textes=None, **k):
        recus = []

        def demander(jour, liste):
            recus.append(liste)
            return {"textes": textes(liste) if callable(textes) else textes, "modele": "m", "cout": 0.001} if textes else {}
        a = {"cours": lambda l: {s: serie() for s in l}, "economie": eco, "calendrier": self.calendrier, **k}
        d = M.executer(self.data, self.lus, self.conseils, lambda t: None, quand, demander, **a)
        if d:
            self.ecrire("jarvis_matin.json", d)
            self.ecrire("pistes.json", d["pistes"])
        return d, recus

    def partie(self, d, cle):
        return next(p for p in d["parties"] if p["id"] == cle)

    def test_toutes_les_parties(self):
        d, _ = self.faire()
        self.assertEqual([p["id"] for p in d["parties"]], ["verdict", "hier", "aujourdhui", "signaux", "pistes", "alertes", "precedents", "labo", "anecdotes"])
        self.assertEqual([c["type"] for c in d["cartes"]], ["verdict", "hier", "aujourdhui", "signaux", "pistes"])
        self.assertEqual((d["redaction"], d["textes_refuses"]), ("règles", 0))
        self.assertLessEqual(d["secondes_estimees"], 180)
        for c in d["cartes"]:
            for t in (" ".join(c["voix"]), *c["developpe"]):
                self.assertIsNone(M.JARGON.search(t), t)

    def test_hier_attendu_reel_reaction_consequence(self):
        l = self.partie(self.faire()[0], "hier")["lignes"]
        self.assertIn("taux relevé à 2,25 %, contre 2,00 % avant", l[0]["titre"])
        self.assertIn("2,9 %, en hausse, contre 2,7 % la fois d'avant", l[1]["titre"])
        self.assertIn("pas de prévision gratuite", l[1]["details"][0])
        self.assertRegex(l[1]["details"][1], r"Bourse américaine ce jour-là : \+")
        self.assertIn("taux pourraient rester élevés", l[1]["details"][2])
        self.assertTrue(any("Blocus" in x["titre"] for x in l))

    def test_aujourdhui(self):
        t = [f"{x['titre']} {x['texte']}" for x in self.partie(self.faire()[0], "aujourdhui")["lignes"]]
        self.assertTrue(any("14 h 30 · Le chômage américain" in x for x in t), t)
        self.assertTrue(any("20 h · Décision de taux : Réserve fédérale" in x for x in t), t)
        self.assertTrue(any("Si le chômage américain dépasse 4,4 %" in x for x in t), t)

    def test_signaux_et_pistes_sans_doublon(self):
        d, _ = self.faire()
        s, p = self.partie(d, "signaux"), self.partie(d, "pistes")
        self.assertEqual([x.get("symbole") for x in s["lignes"]], ["AAA", "BBB", None])
        self.assertIn("depuis 16 jours", s["lignes"][0]["texte"])
        self.assertIn("nouveau", s["lignes"][1]["texte"])
        self.assertIn("Nouveau signal : Société BBB", s["voix"])
        self.assertIn("Le plus solide : Société AAA", s["voix"])
        self.assertEqual(len(p["lignes"]), 5)
        self.assertNotIn("AAA", [x["symbole"] for x in p["lignes"]])
        self.assertTrue(all(any(t.startswith("Invalidation : sous") for t in x["details"]) for x in p["lignes"]))

    def test_verdict(self):
        geste = lambda: self.partie(self.faire(forcer=True)[0], "verdict")["lignes"][0]["titre"]
        self.assertEqual(geste(), "Agir")
        self.lus["risque"]["donnees"]["mondial"]["palier"] = "Tension"
        self.assertEqual(geste(), "Alléger")
        self.lus["risque"]["donnees"]["mondial"]["palier"] = "Calme"
        self.ecrire("registre.json", {"lignes": [{"symbole": s, "detection": "2026-12-01", "retrait": None} for s in ("AAA", "BBB")]})
        self.assertEqual(geste(), "Patienter")
        self.lus["risque"]["meta"]["genere_le"] = "2026-12-20T00:00:00Z"
        self.assertEqual(geste(), "Patienter", "donnée périmée : jamais d'élan")

    def test_horaires(self):
        self.assertIsNone(self.faire(datetime(2027, 1, 3, 9, 0, tzinfo=timezone.utc))[0], "dimanche")
        self.assertIsNone(self.faire(datetime(2027, 1, 9, 4, 0, tzinfo=timezone.utc))[0], "samedi, trop tôt")
        self.assertIsNone(self.faire(datetime(2027, 1, 4, 23, 30, tzinfo=timezone.utc))[0], "minuit et demi à Paris")
        self.assertTrue(self.faire()[0])
        self.assertEqual(self.faire(MARDI + timedelta(hours=5)), (None, []), "déjà fait : ni réécrit, ni redemandé")
        self.assertTrue(self.faire(MARDI + timedelta(days=1))[0])

    def test_samedi(self):
        self.faire()
        self.lus["signaux_forts"]["donnees"]["date"] = "2027-01-09"
        d, _ = self.faire(SAMEDI, economie=None)
        self.assertEqual([p["id"] for p in d["parties"]][:4], ["semaine", "performance", "signaux", "pistes"])
        self.assertEqual([c["type"] for c in d["cartes"]], ["semaine", "performance"])
        perf = self.partie(d, "performance")["lignes"]
        self.assertEqual(sum("S&P 500" in x["texte"] for x in perf), 5)
        self.assertTrue(any("3 sociétés proposées sur 4" in x["texte"] for x in perf))

    def test_sans_donnees(self):
        d = M.executer(self.data / "vide", {}, {}, lambda t: None, MARDI, lambda *a: {}, economie=lambda *a: None, calendrier={})
        t = M.markdown(d)
        for attendu in ("Patienter", "source non disponible", "Aucun signal d'achat fort", "Aucune piste solide", "Mesures non disponibles"):
            self.assertIn(attendu, t)

    def test_cours_en_panne(self):
        def panne(l):
            raise OSError("x")
        d, _ = self.faire(cours=panne)
        self.assertTrue(any("pas encore calculée" in t for x in self.partie(d, "pistes")["lignes"] for t in x["details"]))

    def test_textes_de_claude_verifies(self):
        bon = "Le geste du jour : agir, par petites lignes, car la prudence reste de mise."
        d, _ = self.faire(textes={"verdict": bon, "hier": "L'inflation américaine atteint 7,1 %."})
        self.assertEqual(" ".join(d["cartes"][0]["voix"]), bon)
        self.assertEqual((d["redaction"], d["textes_refuses"]), ("claude", 1))
        self.assertIn("2,9 %", " ".join(d["cartes"][1]["voix"]), "texte refusé : celui des règles")

    def test_refus(self):
        v = M.sujet("verdict", "verdict", "", ["Geste : alléger", "Raison : les marchés sont tendus"], "")
        h = M.sujet("hier", "hier", "", ["L'inflation américaine : 2,9 %, en hausse, contre 2,7 % la fois d'avant", "Bourse américaine : −0,9 % à la séance du 4 janvier"], "")
        for texte, x in (("Achetez maintenant.", v), ("Il faut patienter.", v), ("", v), ("mot " * 60, v), ("L'inflation atteint 3,4 %.", h), ("La Bourse américaine a gagné 0,9 %.", h), ("L'inflation atteint deux pour cent.", h), ("Le score de l'inflation : 2,9 %.", h)):
            self.assertIsNotNone(M.refus(texte, x), texte)
        for texte, x in (("Allégez un peu : les marchés sont tendus.", v), ("L'inflation américaine monte à 2,9 %, contre 2,7 % avant. La Bourse américaine a perdu 0,9 % le 4 janvier.", h)):
            self.assertIsNone(M.refus(texte, x), texte)

    def test_trop_long_raccourci(self):
        d, _ = self.faire(textes=lambda liste: {s["id"]: "Agir. " + "extraordinairement " * 30 for s in liste})
        self.assertLessEqual(sum(len(" ".join(c["voix"])) for c in d["cartes"]), M.SIGNES_MAX)

    def test_alertes_seulement_si_pertinentes(self):
        f = {"id": "m1", "agent": "matieres", "note": 72, "texte": "Le cuivre se retourne à la hausse", "source": "Agent matières", "date": "2027-01-04", "perime_le": "2027-01-06"}
        (self.data / "pertinence.json").write_text(json.dumps({"donnees": {"date": "2027-01-05", "faits": [f, {**f, "id": "r", "agent": "risque", "note": 40}]}}))
        d, _ = self.faire()
        self.assertEqual([x["titre"] for x in self.partie(d, "alertes")["lignes"]], ["Le cuivre se retourne à la hausse"])
        self.assertIn("alertes", [c["type"] for c in d["cartes"]])
        self.assertEqual(d["vus"]["alertes"], ["m1"])

    def test_precedent_et_labo_seulement_si_changement(self):
        s = {"cle": "x", "nom": "Forte baisse", "regle": "R", "indices": {"sp500": {"active": True, "horizons": {"3": {"cas": 12, "hausses_pct": 75, "quelconque": {"hausses_pct": 66}, "fiable": True}}}}}
        (self.data / "labo").mkdir()
        self.ecrire("precedents.json", {"date": "2027-01-04", "actives": [], "situations": [s]})
        self.ecrire("labo/synthese.json", {"date": "2027-01-04", "etat": "calme", "phrase": "Marchés calmes."})
        self.assertIn("État inchangé", self.partie(self.faire()[0], "labo")["lignes"][0]["titre"])
        self.ecrire("precedents.json", {"date": "2027-01-05", "actives": ["x"], "situations": [s]})
        self.ecrire("labo/synthese.json", {"date": "2027-01-05", "etat": "tendu", "phrase": "Marchés tendus."})
        d, _ = self.faire(MARDI + timedelta(days=1))
        self.assertIn("75 % des 12 cas", self.partie(d, "precedents")["lignes"][0]["texte"])
        self.assertEqual(self.partie(d, "labo")["lignes"][0]["titre"], "Marchés tendus.")

    def test_version_ecrite(self):
        d, _ = self.faire()
        M.publier(d, self.data.parent)
        a, b = (self.data.parent / "brief" / f for f in ("dernier.md", "2027-01-05.md"))
        t = a.read_text(encoding="utf-8")
        self.assertEqual(t, b.read_text(encoding="utf-8"))
        self.assertIn("(https://x.test/accord)", t, "anecdote sourcée")
        self.assertIn("données du 4 janvier 2027", t)
        self.assertNotRegex(t, r"(?i)conseil en investissement|avertissement")

    def test_demande_au_relais(self):
        recus = []

        class Rep:
            def __init__(s, x): s.x = x
            def read(s): return json.dumps(s.x).encode()
            def __enter__(s): return s
            def __exit__(s, *a): return False

        def ouvrir(r, timeout):
            recus.append(r)
            return Rep({"textes": {"verdict": "ok"}})
        liste = [M.sujet("verdict", "verdict", "", ["Geste : agir"], ""), M.sujet("signaux", "signaux", "", [], "")]
        self.assertEqual(M.demander("2027-01-04", liste, "code é", ouvrir, "https://r.test")["textes"], {"verdict": "ok"})
        self.assertEqual([s["id"] for s in json.loads(recus[0].data)["sujets"]], ["verdict"])
        self.assertEqual(recus[0].get_header("X-jarvis-code"), "code%20%C3%A9")
        self.assertEqual(M.demander("2027-01-04", liste, "", ouvrir, "https://r.test"), {}, "sans code : aucun appel")

        def panne(r, timeout):
            raise OSError("x")
        self.assertEqual(M.demander("2027-01-04", liste, "c", panne, "https://r.test"), {})


if __name__ == "__main__":
    unittest.main()
