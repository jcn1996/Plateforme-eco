"""Tests de l'agent anticipation, sans réseau : python -m unittest discover -s agents/anticipation -t .
Données figées (agents/anticipation/tests/donnees, régénérables par generer_donnees.py) : séries synthétiques
déterministes construites pour illustrer chaque cas. Les tests n'utilisent jamais les vrais config/ et data/ :
tout est copié et écrit dans des dossiers temporaires."""
import json
import math
import shutil
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from agents.anticipation import analyse as A
from agents.anticipation import suivi as S
from agents.anticipation.agent import main
from agents.anticipation.sources import lien_wgc, lire_sdmx_mensuel
from agents.commun.sortie import lire_json

DOSSIER = Path(__file__).resolve().parent
DONNEES = DOSSIER / "donnees"
CFG = json.loads((DOSSIER.parent / "config.json").read_text(encoding="utf-8"))
PE = CFG["point_entree"]


def quotidienne(valeurs, fin=date(2026, 11, 27)):
    n = len(valeurs)
    return [((fin - timedelta(days=n - 1 - k)).isoformat(), v) for k, v in enumerate(valeurs)]


class TestSources(unittest.TestCase):
    def test_lire_sdmx(self):
        xml = ('<message:DataSet><Series COUNTRY="CHN" INDICATOR="RGV_REVS" UNIT="FTO" FREQUENCY="M">'
               '<Obs TIME_PERIOD="2026-M09" OBS_VALUE="77470000" DERIVATION_TYPE="O"/>'
               '<Obs TIME_PERIOD="2026-M10" OBS_VALUE="78300000"/></Series></message:DataSet>')
        self.assertEqual(lire_sdmx_mensuel(xml), [("2026-09", 77470000.0), ("2026-10", 78300000.0)])
        self.assertEqual(lire_sdmx_mensuel("<vide/>"), [])

    def test_lien_wgc(self):
        html = '<a href="/download/file/7741/Changes_latest_as_of_Nov2026_IFS.xlsx">x</a>'
        self.assertEqual(lien_wgc(html), "/download/file/7741/Changes_latest_as_of_Nov2026_IFS.xlsx")
        self.assertIsNone(lien_wgc("<html></html>"))


class TestCalculs(unittest.TestCase):
    def test_rsi_et_mm200(self):
        hausse = [100 + k for k in range(300)]
        self.assertEqual(A.rsi(hausse)[-1], 100.0)
        m = A.mesures_prix(quotidienne(hausse), PE)
        self.assertAlmostEqual(m["mm200"], sum(hausse[-200:]) / 200)
        self.assertGreater(m["ecart_mm200_pct"], 0)
        self.assertIsNone(A.mesures_prix(quotidienne(hausse[:100]), PE))  # moins de 220 séances

    def test_statuts(self):
        base = {"ecart_mm200_pct": 0.0, "rsi14": 50, "rsi_min_recent": 45, "seances_depuis_sous_mm200": None}
        bas = {"percentile": 10}
        self.assertEqual(A.statut_point_entree({**base, "ecart_mm200_pct": 25}, 80, 65, bas, PE)[0], "Étiré")
        self.assertIn("malgré une note haute", A.statut_point_entree({**base, "ecart_mm200_pct": 25}, 80, 65, bas, PE)[1])
        self.assertEqual(A.statut_point_entree({**base, "ecart_mm200_pct": 12}, 70, 65, bas, PE)[0], "Bonne thèse, attendre un repli")
        self.assertEqual(A.statut_point_entree({**base, "ecart_mm200_pct": 3, "rsi14": 75}, 70, 65, bas, PE)[0], "Bonne thèse, attendre un repli")
        self.assertEqual(A.statut_point_entree({**base, "ecart_mm200_pct": 2, "seances_depuis_sous_mm200": 4}, 50, 65, bas, PE)[0],
                         "Début de retournement")
        # Franchissement de la MM200 mais valorisation chère : pas de « début de retournement »
        self.assertIsNone(A.statut_point_entree({**base, "ecart_mm200_pct": 2, "seances_depuis_sous_mm200": 4}, 50, 65, {"percentile": 80}, PE)[0])
        self.assertEqual(A.statut_point_entree({**base, "ecart_mm200_pct": -8}, 50, 65, bas, PE)[0], "Délaissé à surveiller")
        self.assertEqual(A.statut_point_entree(None, 50, 65, bas, PE), (None, "historique de cours insuffisant (moins de 220 séances)"))

    def test_regle_centrale(self):
        self.assertTrue(A.retenu("Début de retournement", {"percentile": 20}, True, PE))
        self.assertFalse(A.retenu("Début de retournement", {"percentile": 20}, False, PE))  # fondamentaux sans progrès
        self.assertFalse(A.retenu("Début de retournement", {"percentile": 60}, True, PE))   # valorisation pas basse
        self.assertFalse(A.retenu("Délaissé à surveiller", {"percentile": 10}, True, PE))   # pas encore de retournement

    def test_valorisation_entreprise(self):
        serie = quotidienne([100.0] * 1300)
        comptes = {"annuel": [{"fin": f"{a}-12-31", "resultat_net": (a - 2018) * 1e8, "ca": 1e10, "actions": 1e8} for a in range(2019, 2026)]}
        v = A.valorisation_entreprise(serie, comptes)
        # Bénéfice en hausse à cours constant : PER au plus bas de son historique (le dernier exercice couvre ~9 mois d'égalités)
        self.assertLess(v["percentile"], 30)
        baisse = {"annuel": [{**a, "resultat_net": (2027 - int(a["fin"][:4])) * 1e8} for a in comptes["annuel"]]}
        self.assertEqual(A.valorisation_entreprise(serie, baisse)["percentile"], 100.0)
        self.assertIn("PER", v["methode"])
        perte = {"annuel": [{**a, "resultat_net": -1} for a in comptes["annuel"]]}
        self.assertIn("chiffre d'affaires", A.valorisation_entreprise(serie, perte)["methode"])

    def test_banques_centrales(self):
        otp = CFG["or"]["onces_par_tonne"]
        mois = [f"{a}-{m:02d}" for a in (2025, 2026) for m in range(1, 13)][:22]
        v, serie = 1e9, []
        for i, m in enumerate(mois):
            v += (2 if i < 16 else 10) * otp
            serie.append((m, v))
        bc = A.banques_centrales({"monde": serie}, CFG["or"])
        self.assertEqual(bc["monde"]["mois_consecutifs"], 21)
        self.assertEqual({c["cle"] for c in A.composantes_or_bc(bc, CFG["or"])}, {"achats_consecutifs", "acceleration"})
        # Un seul signal « Or » qui regroupe les constats (même phénomène compté une fois), flux des ETF déclarés manquants
        s = A.signal_or(bc, None, CFG["or"], "source manquante : test")
        self.assertEqual(len(s), 1)
        self.assertEqual((s[0]["type"], s[0]["cle"], len(s[0]["composantes"])), ("or", "or", 2))
        self.assertIn(CFG["or"]["mention"], s[0]["explication"])
        self.assertIn("source manquante", s[0]["explication"])
        self.assertEqual(A.signal_or({}, None, CFG["or"]), [])
        # Un mois de vente interrompt la série ; un mois manquant n'est pas compté comme une variation
        serie[-1] = (serie[-1][0], serie[-2][1] - 5 * otp)
        self.assertEqual(A.banques_centrales({"monde": serie}, CFG["or"])["monde"]["mois_consecutifs"], 0)
        self.assertEqual(len(A.achats_nets([("2026-01", 1.0), ("2026-03", 2.0)], otp)), 0)

    def test_flux_etf(self):
        parts = {"GLD": [(f"2026-{m:02d}-15", 100 - m if m < 11 else 95) for m in range(1, 12)]}
        f = A.flux_etf_or(parts, CFG["etf_or"])
        self.assertTrue(f["retour"])
        s = A.signal_or({}, f, CFG["or"])
        self.assertEqual([c["cle"] for c in s[0]["composantes"]], ["retour_flux_etf"])
        sans = A.flux_etf_or({"GLD": [(f"2026-{m:02d}-15", 100 + m) for m in range(1, 12)]}, CFG["etf_or"])
        self.assertFalse(sans["retour"])  # collecte continue : pas de « retour »

    def entreprise(self, rev=6.0, ecart=-10.0, note=60, analystes=8, rachats=None, acheteurs=(), si=(), brut=False):
        e = {"ticker": "T", "nom": "Test", "note": note}
        return A.signaux_entreprise(e, {"ecart_mm200_pct": ecart}, rev, rachats, list(acheteurs), list(si), CFG["entreprises"], analystes, brut)

    def test_revisions_resserrees(self):
        s, r = self.entreprise()
        self.assertEqual([x["type"] for x in s], ["revisions_sous_mm200"])
        cas = {"révision inférieure à 5 %": dict(rev=4.0), "moins de 5 analystes": dict(analystes=4),
               "pas de retard": dict(ecart=-3.0), "chute, pas retard": dict(ecart=-30.0), "note de l'agent entreprises": dict(note=50)}
        for raison, kw in cas.items():
            s, r = self.entreprise(**kw)
            self.assertEqual(s, [], raison)
            self.assertIn(raison, r[0][1])
        self.assertEqual(self.entreprise(rev=2.0), ([], []))  # sous l'ancienne règle : ni signal ni écarté

    def test_rachats_resserres(self):
        ok = {"montant": 6e8, "pct_capi": 6.0, "fcf_12m": 8e8, "variation_actions_pct": -4.0, "source": "test"}
        self.assertEqual([x["type"] for x in self.entreprise(rev=None, rachats=ok)[0]], ["rachats_importants"])
        cas = {"inférieurs à 5 %": dict(pct_capi=4.0), "supérieurs au cash-flow": dict(fcf_12m=5e8),
               "cash-flow disponible inconnu": dict(fcf_12m=None), "moins de 3 %": dict(variation_actions_pct=-1.0),
               "évolution du nombre d'actions inconnue": dict(variation_actions_pct=None)}
        for raison, kw in cas.items():
            s, r = self.entreprise(rev=None, rachats={**ok, **kw})
            self.assertEqual(s, [], raison)
            self.assertIn(raison, r[0][1])

    def test_achats_distincts(self):
        recents = [{"declarant": n, "date": "2026-11-20"} for n in ("Foran Joseph Wm", "FORAN JOSEPH WM", "Wm Foran Joseph")]
        globaux = [{"ticker": "T", "declarant": "Manulife (Singapore) Pte. Ltd.", "date": "2026-11-21"},
                   {"ticker": "T", "declarant": "Manulife (International) Ltd", "date": "2026-11-21"},
                   {"ticker": "T", "declarant": "Ancien Achat", "date": "2026-09-01"},
                   {"ticker": "U", "declarant": "Autre Société", "date": "2026-11-21"}]
        noms = A.acheteurs_distincts("T", {"achats_recents": recents}, globaux, "2026-11-30", 30)
        self.assertEqual(len(noms), 2)  # une personne écrite de trois façons + un groupe d'entités ; achat ancien et autre société exclus
        si = A.super_investisseurs_distincts({"super_investisseurs": [{"cle": "marks", "nom": "Howard Marks", "mouvement": "nouvelle"},
                                                                     {"cle": "marks", "nom": "Howard Marks", "mouvement": "nouvelle"},
                                                                     {"cle": "loeb", "nom": "Daniel Loeb", "mouvement": None}]})
        self.assertEqual(len(si), 1)
        s, r = self.entreprise(rev=None, acheteurs=noms, si=si, brut=True)
        self.assertEqual(s, [])
        self.assertIn("doublons retirés", r[0][1])
        s, _ = self.entreprise(rev=None, acheteurs=["A", "B", "C"])
        self.assertEqual(s[0]["mesures"]["dirigeants_distincts"], 3)

    def test_convergence_et_plafond(self):
        cfg = CFG["convergence"]
        sig = lambda t, cle, sens="haussier": {"type": t, "cle": cle, "actif": cle, "categorie": "entreprise", "titre": f"{cle} {t}", "sens": sens}  # noqa: E731
        pe = {"entreprises": {}}
        signaux = []
        for k in range(12):  # 12 actifs à deux familles + TROIS : 10 retenus, 3 au-delà du plafond
            c = f"E{k:02d}"
            pe["entreprises"][c] = {"nom": c, "statut": None, "note": 50 + k, "mesures": {"ecart_mm200_pct": -6}, "valorisation": {"percentile": 30}}
            signaux += [sig("revisions_sous_mm200", c), sig("achats_groupes", c)]
        pe["entreprises"]["TROIS"] = {"nom": "TROIS", "statut": None, "note": 40, "mesures": {"ecart_mm200_pct": -6}}
        signaux += [sig(t, "TROIS") for t in ("revisions_sous_mm200", "achats_groupes", "rachats_importants")]
        pe["entreprises"]["ETIRE"] = {"nom": "ETIRE", "statut": "Étiré", "note": 90, "mesures": {"ecart_mm200_pct": 25}}
        signaux += [sig("rachats_importants", "ETIRE"), sig("compression", "ETIRE")]
        signaux += [sig("rachats_importants", "SEUL")]
        pe["entreprises"]["DOUBLE"] = {"nom": "DOUBLE", "statut": None, "note": 99, "mesures": {"ecart_mm200_pct": -6}}
        signaux += [sig("achats_groupes", "DOUBLE"), sig("achats_groupes", "DOUBLE")]  # même famille deux fois : isolé
        forts, surveiller, ecarts = A.converger(signaux, pe, cfg)
        self.assertEqual(len(forts), 10)
        self.assertEqual(forts[0]["cle"], "TROIS")  # 3 familles d'abord, malgré une note plus basse
        self.assertEqual([x["cle"] for x in forts[1:4]], ["E11", "E10", "E09"])  # puis par note
        self.assertEqual(ecarts["au-delà du plafond de 10 signaux forts"], 3)
        self.assertEqual(ecarts["point d'entrée « Étiré »"], 1)
        self.assertEqual(ecarts["signal isolé (une seule famille)"], 2)  # SEUL et DOUBLE
        self.assertEqual(len(surveiller), 6)

    def test_commerciaux(self):
        m = [{"cle": "cuivre", "nom": "Cuivre", "sous_notes": {"positionnement": {"commerciaux": {"net": 1.0, "percentile": 95.0, "date": "2026-11-24"}}}},
             {"cle": "ble", "nom": "Blé", "sous_notes": {"positionnement": {"commerciaux": {"net": -1.0, "percentile": 5.0, "date": "2026-11-24"}}}},
             {"cle": "mais", "nom": "Maïs", "sous_notes": {"positionnement": {"commerciaux": {"net": 0.0, "percentile": 50.0}}}},
             {"cle": "or", "nom": "Or", "sous_notes": {"positionnement": {"percentile": 5.0}}}]
        s = {x["cle"]: x["sens"] for x in A.signaux_commerciaux(m, CFG["matieres"])}
        self.assertEqual(s, {"cuivre": "haussier", "ble": "baissier"})

    def test_retournement_cli(self):
        pts = [("2026-04", 99.8), ("2026-05", 99.5), ("2026-06", 99.2), ("2026-07", 99.0), ("2026-08", 98.9), ("2026-09", 99.0), ("2026-10", 99.2)]
        self.assertTrue(A.retournement_cli(pts, CFG["pays"])["retournement"])
        hausse_continue = [(m, 100 + k / 10) for k, (m, _) in enumerate(pts)]
        self.assertFalse(A.retournement_cli(hausse_continue, CFG["pays"])["retournement"])  # pas de creux
        au_dessus = [(m, v + 2) for m, v in pts]
        self.assertFalse(A.retournement_cli(au_dessus, CFG["pays"])["retournement"])  # creux au-dessus de 100

    def test_compression(self):
        m = {"volatilite_percentile_3a": 5.0, "volatilite_3m_pct": 6.0, "ecart_mm200_pct": 2.0, "seances_depuis_sous_mm200": 3}
        a = {"cle": "cuivre", "categorie": "matiere", "nom": "Cuivre"}
        self.assertEqual(len(A.signal_compression(a, m, CFG["compression"])), 1)
        self.assertEqual(A.signal_compression(a, {**m, "ecart_mm200_pct": 7.0}, CFG["compression"]), [])  # trop loin au-dessus
        self.assertEqual(A.signal_compression(a, {**m, "volatilite_percentile_3a": 40.0}, CFG["compression"]), [])

    def test_suivi_et_validation(self):
        serie = [((date(2025, 1, 1) + timedelta(days=k)).isoformat(), 100 + k * 0.1) for k in range(500)]
        suivi = []
        signaux = [{"type": "compression", "cle": "X", "date": "2025-01-02", "force": "à surveiller"},
                   {"type": "compression", "cle": "X", "date": "2025-01-10"},
                   {"type": "commerciaux_extreme", "cle": "X", "date": "2025-01-02", "sens": "baissier", "force": "à surveiller"},
                   {"type": "signal_fort", "cle": "X", "date": "2025-01-02", "familles": ["Rachats d'actions", "Compression de volatilité"]}]
        ajouts = S.enregistrer(suivi, signaux, {"X": "SYM"}, 30)
        self.assertEqual(len(ajouts), 3)  # le second signal « compression » à 8 jours est un doublon
        self.assertEqual(S.mesurer(suivi, {"SYM": serie}, [3, 6, 12]), 9)
        conv = S.resume_convergence(suivi, CFG["validation"])
        self.assertEqual(conv["signaux_forts"]["horizons"]["3"]["n"], 1)
        self.assertEqual(list(conv["par_combinaison"]), ["Compression de volatilité + Rachats d'actions"])
        self.assertEqual(conv["a_surveiller"]["enregistres"], 2)
        hausse = next(r for r in suivi if r["type"] == "compression")
        self.assertTrue(hausse["performance"]["3"]["reussite"])
        baisse = next(r for r in suivi if r["type"] == "commerciaux_extreme")
        self.assertFalse(baisse["performance"]["3"]["reussite"])  # signal baissier, cours en hausse
        types = {k: CFG["signaux"][k] for k in ("compression",)}
        r = S.resume(suivi, types, CFG["validation"])["compression"]
        self.assertFalse(r["valide"])
        self.assertIn("1 mesure(s) sur 20", r["raison"])
        # 20 signaux gagnants à chaque horizon : type validé
        suivi = [{"type": "compression", "sens": 1, "performance": {h: {"pct": 5.0, "reussite": True} for h in ("3", "6", "12")}}] * 20
        self.assertTrue(S.resume(suivi, types, CFG["validation"])["compression"]["valide"])


class TestAgent(unittest.TestCase):
    """Exécutions complète puis légère sur les données figées, dans un dossier temporaire."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="anticipation-"))
        shutil.copytree(DONNEES / "data", cls.tmp, dirs_exist_ok=True)
        cls.args = ["--test", "--data", str(cls.tmp), "--surveillance", str(DONNEES / "surveillance.json")]
        cls.code = main(cls.args + ["--date", "2026-11-30"])
        cls.d = lire_json(cls.tmp / "anticipation.json")["donnees"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_execution_complete(self):
        self.assertEqual(self.code, 0)
        self.assertEqual(self.d["mode"], "complet")
        self.assertEqual(self.d["poids_chef"], 0)

    def test_signaux_attendus(self):
        vus = {(s["type"], s["cle"]) for s in self.d["signaux_actifs"]}
        for attendu in [("or", "or"), ("commerciaux_extreme", "cuivre"), ("revisions_sous_mm200", "CCC"), ("rachats_importants", "CCC"),
                        ("rachats_importants", "BBB"), ("achats_groupes", "CCC"), ("achats_groupes", "AAA"), ("achats_groupes", "BBB"),
                        ("pays_retournement_cli", "FR"), ("compression", "cuivre")]:
            self.assertIn(attendu, vus)
        self.assertEqual(len(vus), 10)
        self.assertEqual(sum(1 for s in self.d["signaux_actifs"] if s["actif"] == "or"), 1)  # or : une seule fiche
        self.assertNotIn(("pays_retournement_cli", "US"), vus)  # valorisation chère
        self.assertFalse(any(s["cle"] == "ZZZ" for s in self.d["signaux_actifs"]))  # doublons et rachats financés par la dette
        self.assertTrue(all(s["statut_validation"] == "en test" for s in self.d["signaux_actifs"]))
        ccc = next(s for s in self.d["signaux_actifs"] if s["type"] == "achats_groupes" and s["cle"] == "CCC")
        self.assertEqual(ccc["mesures"]["dirigeants_distincts"], 4)  # « BETA BRUNO » et « Bruno Beta » : une personne

    def test_signaux_forts(self):
        forts = self.d["signaux_forts"]
        self.assertEqual([(x["cle"], len(x["familles"])) for x in forts], [("CCC", 3), ("cuivre", 2)])
        surv = {x["cle"]: x["raison"] for x in self.d["a_surveiller"]}
        self.assertEqual(surv["BBB"], "point d'entrée « Étiré »")
        self.assertEqual({k for k, v in surv.items() if v.startswith("signal isolé")}, {"AAA", "FR", "or"})
        e = self.d["ecartes"]
        self.assertEqual(e["filtres"]["rachats_importants"], {"rachats supérieurs au cash-flow disponible (financés par la dette ou la trésorerie)": 1})
        self.assertEqual(list(e["filtres"]["achats_groupes"].values()), [1])
        self.assertEqual(e["convergence"], {"point d'entrée « Étiré »": 1, "signal isolé (une seule famille)": 3})
        self.assertEqual(self.d["compteurs"]["signaux_forts"], 2)
        self.assertTrue(self.d["points_entree"]["entreprises"]["CCC"]["signal_fort"])

    def test_points_entree(self):
        pe = self.d["points_entree"]
        self.assertEqual(pe["entreprises"]["AAA"]["statut"], "Début de retournement")
        self.assertEqual(pe["entreprises"]["BBB"]["statut"], "Étiré")
        self.assertEqual(pe["entreprises"]["CCC"]["statut"], "Délaissé à surveiller")
        self.assertEqual(pe["pays"]["US"]["statut"], "Bonne thèse, attendre un repli")
        self.assertIn("compression", pe["matieres"]["cuivre"]["signaux"])
        self.assertEqual([r["cle"] for r in self.d["retenus"]], ["AAA"])
        self.assertEqual([r["cle"] for r in self.d["etires"]], ["BBB"])
        self.assertIn("approximation", pe["matieres"]["or"]["valorisation"]["methode"])

    def test_or_et_mentions(self):
        o = self.d["or"]
        self.assertTrue(o["etf"]["retour"])  # parts lues chez les émetteurs (SSGA, iShares)
        self.assertEqual(o["etf"]["etf"], ["GLD", "IAU"])
        self.assertIn("non déclarés", o["mention"])
        self.assertIn("décalage", o["decalage"])
        self.assertEqual(o["banques_centrales"]["chine"]["mois_consecutifs"], 12)

    def test_fichiers_et_sante(self):
        sig = lire_json(self.tmp / "signaux" / "anticipation.json")["donnees"]
        self.assertTrue(all(s["poids"] == 0 and s["statut_validation"] == "en test" for s in sig))
        # Seuls les signaux forts sont d'importance moyenne (revus par le contradicteur) ; les isolés sont « faible »
        self.assertEqual(sorted(s["cle"] for s in sig if s["importance"] == "moyenne"), ["CCC", "cuivre"])
        self.assertTrue(all(s["type"] == "signal_fort" for s in sig if s["importance"] == "moyenne"))
        self.assertTrue((self.tmp / "recap" / "anticipation-2026-11-30.md").exists())
        self.assertTrue((self.tmp / "historique" / "anticipation" / "2026-11-30.json").exists())
        suivi = lire_json(self.tmp / "anticipation" / "suivi.json")["donnees"]
        # chaque signal individuel et chaque signal fort séparément
        self.assertEqual(len(suivi["signaux"]), len(self.d["signaux_actifs"]) + len(self.d["signaux_forts"]))
        self.assertEqual(sum(1 for r in suivi["signaux"] if r["type"] == "signal_fort"), 2)
        s = lire_json(self.tmp / "journal" / "agent-anticipation.json")["meta"]["sante"]
        self.assertEqual(s["workflow"], "agent-anticipation.yml")
        self.assertFalse(s["degrade"])  # World Gold Council absent : simple information
        wgc = next(x for x in s["sources"] if x["nom"].startswith("World Gold Council"))
        self.assertEqual(wgc["etat"], "information")

    def test_mode_leger(self):
        code = main(self.args + ["--mode", "entree", "--date", "2026-12-01"])
        self.assertEqual(code, 0)
        d = lire_json(self.tmp / "anticipation.json")["donnees"]
        self.assertEqual(d["mode"], "entree")
        self.assertEqual(d["derniere_execution_complete"], "2026-11-30")
        self.assertIn(("or", "or"), {(s["type"], s["cle"]) for s in d["signaux_actifs"]})  # repris
        self.assertEqual([x["cle"] for x in d["signaux_forts"]], ["CCC", "cuivre"])
        sig = lire_json(self.tmp / "signaux" / "anticipation.json")["donnees"]
        self.assertEqual(len([s for s in sig if s["type"] == "or"]), 1)  # pas de doublon
        suivi = lire_json(self.tmp / "anticipation" / "suivi.json")["donnees"]["signaux"]
        self.assertEqual(len(suivi), len({r["id"] for r in suivi}))

    def test_textes_conformes(self):
        textes = [s["titre"] + s["explication"] for s in self.d["signaux_actifs"]]
        self.assertTrue(A.conformes(textes))


class TestCommerciauxMatieres(unittest.TestCase):
    """L'agent matières premières publie la position des commerciaux, sans effet sur sa note."""

    def test_commerciaux_publies(self):
        from agents.matieres_premieres import analyse as MP
        cfg = json.loads((DOSSIER.parents[1] / "matieres_premieres" / "config.json").read_text(encoding="utf-8"))
        jour = date(2026, 11, 7)
        lignes = [{"date": (jour - timedelta(weeks=156 - k)).isoformat(), "long": 1000, "short": 1000, "oi": 50000,
                   "comm_long": 5000 + 10 * k, "comm_short": 5000} for k in range(157)]
        p = MP.positionnement(lignes, jour, cfg["seuils"])
        self.assertGreaterEqual(p["commerciaux"]["percentile"], 99)
        sans = MP.positionnement([{k: v for k, v in l.items() if not k.startswith("comm")} for l in lignes], jour, cfg["seuils"])
        self.assertIsNone(sans["commerciaux"])
        self.assertEqual(p["note"], sans["note"])


if __name__ == "__main__":
    unittest.main()
