"""Tests de Jarvis : dossier temporaire, aucune lecture de config/ ni data/, aucun réseau."""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from agents.jarvis import agent as A
from agents.jarvis import rubriques as R
from agents.jarvis import briefing as B
from agents.jarvis import conseils as C
from agents.jarvis import ton as T

MAINTENANT = datetime(2027, 1, 4, 8, 0, tzinfo=timezone.utc)
CFG = A.CONFIG


def env(donnees, quand="2027-01-04T07:20:00Z"):
    return {"meta": {"genere_le": quand}, "donnees": donnees}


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


def fiche(t, secteur="Health Care", ecart=20, gap=5, **k):
    """Fiche d'une société saine ; `gap` : écart du dernier cours à sa moyenne (%)."""
    return {"ticker": t, "nom": f"Société {t} Inc.", "pays": "US", "region": "amerique_nord", "secteur_gics": secteur, "secteur_nom": secteur, "note": 75, "alertes": [],
            "verdict": "Solide ; points forts : marge : 20,0 % ; point faible : dette.", "contre_scenario": ["Objection de test."],
            "analyse_financiere": {"details": {"altman": {"z": 4.0, "zone": "sûre"}}}, "cours_hebdo": [["s", 100.0]] * 39 + [["f", 100.0 + gap]],
            "recommandation": {"si_non_detenu": "Acheter", "cours": 100.0 + gap, "devise": "USD", "date_cours": "2026-12-31", "valeur": {"ecart_pct": ecart, "fiable": True},
                               "conditions_invalidation": ["Note sous 65/100."]}, **k}


def soc(t, verdict="Renforcer", geo=50):
    return {"cle": t, "verdict": verdict, "score": 68.0, "familles": {"geopolitique": {"note": geo, "texte": "géo"}}}


def fonds(cle, symbole="XLE", score=65, secteur=None, cours=105.0, **k):
    return {"cle": cle, "nom": f"Fonds {cle}", "verdict": "Renforcer", "score": score, "conviction": "moyenne", "symbole": symbole, "secteur": secteur, "tendance_excessive": False,
            "familles": {"tendance": {"libelle": "Tendance", "note": 80, "texte": "en hausse", "agent": "marches"}, "cycle": {"libelle": "Cycle", "note": 20, "texte": "mauvaise phase", "agent": "macro"}},
            "pour": [{"cle": "tendance", "famille": "Tendance", "note": 80}], "contre": [{"cle": "cycle", "famille": "Cycle", "note": 20}], "donner_tort": ["Cycle (20/100) : répété", "Une récession."],
            "suivi_tendance": {"date": "2026-12-31", "cours": cours, "mm200": 100.0}, **k}


def fort(t):
    return {"type": "entreprise", "ticker": t, "nombre_signaux": 4, "verdict": f"{t} : momentum et surprise convergent, confirmés par x ; filtres passés.", "valorisation": {"statut": "attractive"}}


def lus(societes=(), forts=(), pays=(), secteurs=(), quand="2027-01-04T07:20:00Z", **k):
    return {"chef": env({"date": "2027-01-04", "entreprises": list(societes), "pays": list(pays), "secteurs": list(secteurs), "liste": {"lignes": []}, "regime": {"palier": "Vigilance"}}, quand),
            "signaux_forts": env({"lignes": list(forts), "taille": {"texte": "ligne réduite"}}), "anticipation": env({"points_entree": {"entreprises": {}}}), "inities": env({"societes": {}}), **k}


class TestConseils(unittest.TestCase):
    def conseils(self, l, fiches=(), precedent=None):
        f = {x["ticker"]: x for x in fiches}
        return C.conseiller(l, f.get, MAINTENANT, "2027-01-04", CFG["conseils"], precedent)

    def test_action_convergente(self):
        c = self.conseils(lus([soc("A")], [fort("A")], secteurs=[fonds("etats_unis:Health Care", secteur="Health Care")]), [fiche("A")])
        a = c["actions"][0]
        self.assertEqual((a["cle"], a["favorables"], a["defavorables"], a["confiance"], a["action"]), ("A", 5, 0, "faible", C.PISTE))
        self.assertEqual(a["pour"][0], "Momentum et surprise convergent.")
        self.assertIn("Même secteur", a["doublon"])
        self.assertTrue(any("moyenne à 200 jours" in t for t in a["changer_avis"]))
        self.assertIsNone(next(x for x in a["avis"] if x["nom"] == "Initiés")["sens"], "donnée absente signalée, pas comptée neutre")

    def test_confiance_moyenne_au_plus(self):
        us = {"cle": "US", "nom": "États-Unis", "verdict": "Renforcer", "score": 60}
        a = self.conseils(lus([soc("A", geo=80)], [fort("A")], pays=[us], secteurs=[fonds("etats_unis:Health Care", secteur="Health Care")]), [fiche("A")])["actions"][0]
        self.assertEqual((a["favorables"], a["confiance"], a["action"]), (7, "moyenne", C.ACHAT))

    def test_exclusions(self):
        detresse = {"details": {"altman": {"z": -1.03, "zone": "détresse"}}}
        eviter = dict(fiche("C")["recommandation"], si_non_detenu="Éviter")
        vieux = dict(fiche("E")["recommandation"], date_cours="2026-11-01")
        fiches = [fiche("A", analyse_financiere=detresse), fiche("B", alertes=[{"titre": "Dilution", "texte": "+8 %"}]), fiche("C", recommandation=eviter), fiche("D"), fiche("E", recommandation=vieux)]
        c = self.conseils(lus([soc("D", "Alléger")], [fort(t) for t in "ABCDE"]), fiches)
        self.assertEqual(c["actions"], [])
        r = {x["cle"]: x["raisons"][0] for x in c["ecartees"]}
        for t, mot in zip("ABCDE", ("détresse", "alerte comptable", "Éviter", "Alléger", "trop ancien")):
            self.assertIn(mot, r[t])
        actions, _ = C.cartes_conseils(c)
        self.assertEqual(actions[0]["voix"], ["Aucun signal solide : rien à faire aujourd'hui."])

    def test_point_d_entree(self):
        for gap, attendu in ((5, C.PISTE), (30, C.REPLI), (-10, C.REPRISE)):
            self.assertEqual(self.conseils(lus([soc("A")], [fort("A")]), [fiche("A", gap=gap)])["actions"][0]["action"], attendu)
        court = self.conseils(lus([soc("A")], [fort("A")]), [fiche("A", cours_hebdo=[["s", 1.0]] * 10)])["actions"][0]
        self.assertEqual(court["action"], C.REPRISE)

    def test_trois_au_plus_et_secteurs_differents(self):
        fiches = [fiche(t, secteur=s) for t, s in zip("ABCDE", ("Energy", "Energy", "Health Care", "Materials", "Financials"))]
        c = self.conseils(lus([soc(t) for t in "ABCDE"], [fort(t) for t in "ABCDE"]), fiches)
        self.assertEqual([x["cle"] for x in c["actions"]], ["A", "C", "D"])

    def test_fonds(self):
        c = self.conseils(lus(pays=[fonds("AE", "UAE", 60), fonds("PL", "EPOL", 70, cours=95.0), fonds("XX", None, 90), fonds("FR", "X", 80, verdict="Neutre")],
                              secteurs=[fonds("monde:Energy", "IXC", 60, "Energy"), fonds("europe:Energy", "EXH1.DE", 66, "Energy")]))
        self.assertEqual([(x["cle"], x["action"]) for x in c["indices"]], [("AE", C.ACHAT), ("PL", C.REPRISE)])
        self.assertEqual([x["cle"] for x in c["themes"]], ["europe:Energy"])
        self.assertIn("UCITS", c["indices"][0]["note_fonds"])
        self.assertIsNone(c["themes"][0]["note_fonds"])
        self.assertEqual(c["indices"][0]["changer_avis"][0], "Une récession.")

    def test_donnees_perimees(self):
        for l in (lus([soc("A")], [fort("A")], quand="2027-01-01T07:00:00Z"), {"chef": None}):
            c = self.conseils(l, [fiche("A")])
            self.assertEqual((c["disponible"], c["actions"]), (False, []))
            self.assertFalse(C.cartes_conseils(c)[0][0]["disponible"])

    def test_suivi_depuis_le_premier_conseil(self):
        l, f = lus([soc("A")], [fort("A")]), [fiche("A")]
        avant = {"actions": [{"id": "action-A", "action": C.ACHAT, "depuis": "2026-12-20", "cours_depuis": 90.0}]}
        a = self.conseils(l, f, avant)["actions"][0]
        self.assertEqual((a["depuis"], a["cours_depuis"]), ("2026-12-20", 90.0))
        avant["actions"][0]["action"] = C.REPLI
        self.assertEqual(self.conseils(l, f, avant)["actions"][0]["depuis"], "2027-01-04")

    def test_nom_dit(self):
        for n, d in (("Astellas Pharma Inc.", "Astellas Pharma"), ("Asahi Intecc Co., Ltd.", "Asahi Intecc"), ("Énergie — États-Unis", "Énergie, États-Unis"), ("SAP SE", "SAP"), ("Sanofi", "Sanofi")):
            self.assertEqual(C.nom_dit(n), d)


class TestTon(unittest.TestCase):
    def test_repliques_sans_chiffre_et_stables(self):
        for s, liste in T.REPLIQUES.items():
            self.assertFalse([r for r in liste if any(c.isdigit() for c in r)], s)
        self.assertEqual(T.replique("fin", "2027-01-04"), T.replique("fin", "2027-01-04"))
        self.assertNotEqual(T.replique("accroche", "2027-01-04"), T.replique("accroche", "2027-01-05"))

    def test_pas_d_ironie_en_crise_ni_sur_l_actualite(self):
        grave = [{"voix": ["Actualité."], "disponible": True}, {"voix": ["Palier Crise."], "humeur": "crise", "disponible": True}]
        self.assertEqual([c["voix"] for c in T.habiller(grave, "2027-01-04")], [["Actualité."], ["Palier Crise."]])
        calme = T.habiller([{"voix": ["Palier Calme."], "humeur": "calme", "disponible": True}], "2027-01-04")
        self.assertEqual((len(calme[0]["voix"]), "humeur" in calme[0]), (3, False))

    def test_situation(self):
        self.assertEqual([T.situation_baisse(x) for x in (0, -3, -7, -12.7, -25)], ["sommet", "egratignure", "repli", "correction", "baissier"])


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
        self.data = Path(self.tmp.name) / "data"
        self.data.mkdir()
        l = lus([soc(k) for k in "ABC"], [fort(k) for k in "ABC"], [fonds("AE")], [fonds("monde:Energy", secteur="Energy")])
        for nom, o in {"chef.json": l["chef"], "signaux_forts.json": l["signaux_forts"], "anticipation.json": l["anticipation"], "inities.json": l["inities"],
                       **{f"entreprises/fiches/{k}.json": fiche(k, s) for k, s in zip("ABC", ("Energy", "Materials", "Financials"))}, "risque.json": RISQUE,
                       "geopolitique.json": env({"evenements": [evenement("A"), evenement("B", 3, "commerce", ("CN",))]}),
                       "cours/marches.json": env({"^NDX": [["2026-10-06", 200.0], ["2026-12-31", 175.0]]}),
                       "portefeuille.json": env({"secret": "NE-PAS-LIRE"})}.items():
            f = self.data / nom
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(o), encoding="utf-8")

    def longue(self):
        fin = date(2026, 12, 31)
        return [((fin - timedelta(days=3000 - i)).isoformat(), 100.0 + i % 7) for i in range(3001)]

    def test_ordre_fichier_et_duree(self):
        avant = {f: f.read_bytes() for f in self.data.rglob("*.json")}
        d = A.executer(self.data, MAINTENANT, lire=self.longue)
        types = [c["type"] for c in d["cartes"]]
        self.assertEqual(list(dict.fromkeys(types)), ["nasdaq", "conseil", "precedent", "actualite", "risque"])
        self.assertLessEqual(d["mots"], CFG["duree"]["mots_max"] + 60, "répliques comprises")
        self.assertTrue(all(c["date_donnee"] for c in d["cartes"] if c["disponible"]), "chaque donnée est datée")
        for f, contenu in avant.items():
            self.assertEqual(f.read_bytes(), contenu, f"{f.name} ne doit pas être modifié")
        self.assertEqual({f.relative_to(self.data).as_posix() for f in set(self.data.rglob("*.json")) - set(avant)}, {"jarvis.json", "jarvis_matin.json", "pertinence.json", "registre.json", "pistes.json", "menu-index.json", "journal/agent-jarvis.json", "journal/index.json"} | {f"jarvis/{k}.json" for k, r in R.RUBRIQUES.items() if r["type"] == R.PUBLIC})
        for f in (self.data / "jarvis.json", self.data / "menu-index.json", *(self.data / "jarvis").glob("*.json")):
            self.assertNotIn("NE-PAS-LIRE", f.read_text(encoding="utf-8"), f.name)
        lu = lambda k: json.loads((self.data / "jarvis" / f"{k}.json").read_text(encoding="utf-8"))["donnees"]
        self.assertEqual(lu("conseils")["contenu"]["actions"][0]["nom"], "Société A Inc.")
        self.assertIn("donnée absente", lu("pepites")["contenu"])
        index = {x["id"]: x for x in json.loads((self.data / "menu-index.json").read_text(encoding="utf-8"))["donnees"]}
        self.assertEqual(set(index), set(R.RUBRIQUES))
        for x in index.values():
            self.assertEqual(x["resume"] is not None, x["type"] == "public", x["id"])

    def test_rubrique_non_classee_privee(self):
        """Sans classement explicite, ou mal classée : privée, sans fichier ni résumé."""
        for type_ in ({}, {"type": "Public"}, {"type": None}):
            r = {"nom": "Nouvelle", "synonymes": [], "description": "", "route": None, "action": None, "fichier": "data/risque.json", **type_}
            x = R.generer(self.data, {}, {"nouvelle": r})["nouvelle"]
            self.assertEqual((x["type"], x["fichier"], x["resume"]), ("privé", None, None))
        self.assertFalse((self.data / "jarvis" / "nouvelle.json").exists())
        self.assertEqual(R._r("x", "", [])["type"], R.PRIVE)

    def test_carte_precedent(self):
        h = {"cas": 28, "fiable": True, "hausses_pct": 82, "mediane_pct": 19.9, "pire_pct": -45.2, "quelconque": {"hausses_pct": 75, "mediane_pct": 15.0}}
        s = {"cle": "rebond_10", "nom": "Rebond de 10 %", "regle": "Règle.", "indices": {"sp500": {"active": False}, "nasdaq": {"active": True, "derniere": "2026-12-18", "horizons": {"12": h}}}}
        p = {"donnees": {"date": MAINTENANT.date().isoformat(), "actives": ["rebond_10"], "situations": [s]}}
        c = B.carte_precedent(p, MAINTENANT)
        self.assertTrue(c["disponible"])
        self.assertEqual(c["voix"], ["Précédent historique, rebond de 10 % sur le Nasdaq.", "Un an après, la Bourse avait monté dans 82 % des 28 cas, contre 75 % en temps normal."])
        h.update(cas=8, fiable=False)
        self.assertIn("Peu de cas, donc peu fiable.", B.carte_precedent(p, MAINTENANT)["voix"])
        p["donnees"]["date"] = "2026-01-05"
        self.assertFalse(B.carte_precedent(p, MAINTENANT)["disponible"], "donnée trop ancienne")
        self.assertFalse(B.carte_precedent(None, MAINTENANT)["disponible"])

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
        long = dict(CFG, duree={"mots_max": 80})
        d = A.executer(self.data, MAINTENANT, config=long, lire=self.longue)
        self.assertEqual(sum(c["type"] == "conseil" for c in d["cartes"]), 2)
        self.assertEqual(d["retires"], ["B", "Société C Inc. · C", "Société B Inc. · B", "Fonds monde:Energy · XLE"])


if __name__ == "__main__":
    unittest.main()
