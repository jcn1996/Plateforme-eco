"""Écran « Signaux d'achat forts » (consigne n° 13) : règles de convergence, filtres de sécurité, matières, suivi.

    python -m unittest agents.chef.tests.test_signaux_forts
"""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from agents.chef import signaux_forts as SF
from agents.commun.sortie import ecrire_json, enveloppe

RACINE = Path(__file__).resolve().parents[3]
CONFIG = json.loads((RACINE / "agents" / "chef" / "config.json").read_text(encoding="utf-8"))
JOUR = "2026-12-18"


def sa(surprise=1, haut=1, vd=(3.0, 0), pays="US"):
    """Bloc « signaux_achat » d'une fiche (agent entreprises)."""
    s = {"surprise": {"disponible": surprise is not None, "sens": surprise or 0, "derniere_pct": 8.0, "texte": "surprise de +8 %"},
         "plus_haut_52s": {"disponible": haut is not None, "sens": haut or 0, "ratio_pct": 95.0, "texte": "95 % du plus haut"}}
    s["vente_decouvert"] = ({"disponible": True, "part_flottant_pct": vd[0], "sens": vd[1], "texte": f"{vd[0]} % du flottant"}
                            if vd else {"disponible": False, "texte": "non publiée"})
    return {"poids_note": 0, "signaux": s}


def fiche(qualite=70, z=3.5, r90=5.0, fiab="normale", secteur=None, hist=None, **k):
    """secteur : écart du PER et du VE/EBITDA à la médiane du secteur (%) ; hist : écart à la moyenne de 5 exercices (%)."""
    return {"valorisation": {"per": 20.0, "ev_ebitda": 12.0, "per_secteur": secteur, "ev_ebitda_secteur": secteur},
            "valorisation_historique": {"per_moyen": 18.0, "n_per": 4, "periode": "2022–2025", "ecart_pct": hist,
                                        "ecart_per_pct": hist, "ecart_ev_ebitda_pct": hist, "texte": "test"},
            "signaux_achat": sa(**k), "dynamique": {"fiabilite": fiab, "revisions": {"90j_pct": r90, "30j_pct": 1.0}},
            "analyse_financiere": {"sous_notes": {"qualite": {"note": qualite}}, "indicateurs": {"altman_z": {"valeur": z}}},
            "momentum": {"m3": 4.0, "m6": 9.0, "m12": 20.0}}


def monter(dossier: Path, societes: dict, anticipation=None, palier="Calme", inities=None):
    """Petit dossier data/ : entreprises.json + fiches + agents annexes."""
    liste = []
    for t, (pays, f) in societes.items():
        liste.append({"ticker": t, "nom": f"Société {t}", "pays": pays, "note": 60, "fiche": f"data/entreprises/{t}.json"})
        ecrire_json(dossier / "entreprises" / f"{t}.json", enveloppe(f | {"pays": pays}, "test"))
    ecrire_json(dossier / "entreprises.json", enveloppe(liste, "test"))
    ecrire_json(dossier / "risque.json", enveloppe({"mondial": {"palier": palier}}, "test"))
    ecrire_json(dossier / "anticipation.json", enveloppe(anticipation or {}, "test"))
    ecrire_json(dossier / "inities.json", enveloppe(inities or {"societes": {}}, "test"))


class TestEcran(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def calcul(self, societes, **k):
        monter(self.data, societes, **k)
        return SF.calculer(SF.Donnees(self.data, CONFIG), date.fromisoformat(JOUR))

    def test_convergence_requise(self):
        e = self.calcul({
            "AAA": ("US", fiche()),                                   # révisions + surprise, confirmé par le plus haut
            "BBB": ("US", fiche(surprise=0)),                         # un seul moteur (momentum inconnu)
            "CCC": ("US", fiche(haut=0)),                             # aucune confirmation
        })
        self.assertEqual([l["ticker"] for l in e["lignes"]], ["AAA"])
        l = e["lignes"][0]
        self.assertEqual(l["moteurs"], ["revisions", "surprise"])
        self.assertEqual(l["confirmations"], ["plus_haut_52s"])
        self.assertIn("révisions et surprise sur les résultats convergent", l["verdict"])
        self.assertTrue(any(m["cle"] == "momentum" and m["inconnu"] for m in l["manquants"]))
        self.assertEqual(e["poids"], 0)
        self.assertEqual([x["ticker"] for x in e["presque"]], ["CCC"])

    def test_filtres_de_securite(self):
        e = self.calcul({
            "QUA": ("US", fiche(qualite=55)),
            "ALT": ("US", fiche(z=1.0)),
            "VAD": ("US", fiche(vd=(14.0, -1))),
            "USX": ("US", fiche(vd=None)),          # États-Unis : vente à découvert inconnue → exclue
            "EUR": ("FR", fiche(vd=None)),          # hors États-Unis : non vérifiable, admise
        })
        self.assertEqual([l["ticker"] for l in e["lignes"]], ["EUR"])
        self.assertTrue(e["lignes"][0]["signaux"]["vente_decouvert"]["non_verifiable"])
        self.assertEqual(e["compteurs"]["exclues_vente_decouvert"], 1)

    def test_aucun_signal(self):
        e = self.calcul({"AAA": ("US", fiche(surprise=0, haut=0))})
        self.assertTrue(e["aucun"])
        self.assertEqual(e["message"], "Aucun signal fort aujourd'hui")

    def test_taille_selon_palier_et_matiere(self):
        anti = {"signaux_forts": [{"categorie": "or", "cle": "or", "nom": "Or", "familles": ["Banques centrales", "Positionnement"],
                                   "titres": ["Achats des banques centrales"]},
                                  {"categorie": "pays", "cle": "FR", "nom": "France", "familles": ["a", "b"]}]}
        e = self.calcul({"AAA": ("US", fiche())}, anticipation=anti, palier="Tension")
        self.assertEqual([l["cle"] for l in e["lignes"]], ["AAA", "mp:or"])   # classées par nombre de signaux (3 puis 2)
        self.assertEqual(e["taille"]["libelle"], "petite")
        e = self.calcul({"AAA": ("US", fiche())}, palier="Calme")
        self.assertEqual(e["taille"]["libelle"], "normale")

    def test_maximum_cinq(self):
        e = self.calcul({f"T{i}": ("US", fiche()) for i in range(8)})
        self.assertEqual(len(e["lignes"]), CONFIG["signaux_forts"]["max_actifs"])
        self.assertEqual(e["compteurs"]["retenues"], 8)


class TestValorisation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def calcul(self, societes, actif=True):
        monter(self.data, societes)
        config = json.loads(json.dumps(CONFIG))
        config["signaux_forts"]["valorisation"]["actif"] = actif
        return SF.calculer(SF.Donnees(self.data, config), date.fromisoformat(JOUR))

    def test_regle_de_valorisation(self):
        societes = {
            "CHER": ("US", fiche(secteur=40.0, hist=35.0)),     # > 30 % au-dessus du secteur ET de l'historique : exclue
            "SECT": ("US", fiche(secteur=40.0, hist=10.0)),     # une seule condition : tendue
            "HIST": ("US", fiche(secteur=-5.0, hist=31.0)),     # une seule condition : tendue
            "BON": ("US", fiche(secteur=-10.0, hist=-20.0)),    # sous les deux : attractive
            "MOY": ("US", fiche(secteur=-10.0, hist=5.0)),      # dans les normes
            "INC": ("US", fiche(secteur=50.0, hist=None)),      # historique absent : jamais exclue sur une donnée manquante
        }
        e = self.calcul(societes)
        statuts = {l["ticker"]: l["valorisation"]["statut"] for l in e["lignes"]}
        self.assertNotIn("CHER", statuts)
        self.assertEqual(statuts["SECT"], "tendue")
        self.assertEqual(statuts["HIST"], "tendue")
        self.assertEqual(statuts["BON"], "attractive")
        self.assertEqual(statuts["MOY"], "neutre")
        self.assertEqual(statuts["INC"], "tendue")
        self.assertEqual(e["compteurs"]["exclues_valorisation"], 1)
        bon = next(l for l in e["lignes"] if l["ticker"] == "BON")
        self.assertEqual(bon["valorisation"]["ligne"], "PER 20,0 · moyenne 2022–2025 18,0 (4 exercices) · écart au secteur −10 %")
        self.assertIn("valorisation attractive", bon["verdict"])
        self.assertIn("valorisation tendue", next(l for l in e["lignes"] if l["ticker"] == "SECT")["verdict"])
        # Sans le filtre (comparaison avant / après) : la même société reste, signalée exclue
        e = self.calcul(societes, actif=False)
        self.assertIn("CHER", [l["ticker"] for l in e["lignes"]])
        self.assertEqual(e["compteurs"]["valorisation"]["exclue"], 1)

    def test_ecartee_du_top(self):
        e = self.calcul({"CHER": ("US", fiche(secteur=40.0, hist=35.0)), "BON": ("US", fiche())})
        self.assertEqual([x["ticker"] for x in e["filtre_valorisation"]["avant"]], ["BON", "CHER"])
        self.assertEqual([x["ticker"] for x in e["filtre_valorisation"]["ecartes"]], ["CHER"])
        self.assertEqual([l["ticker"] for l in e["lignes"]], ["BON"])

    def test_historique_recalcule_sur_le_stock(self):
        f = fiche(secteur=40.0)
        del f["valorisation_historique"]  # fiche publiée avant la valorisation historique
        f["valorisation"]["per"] = 30.0
        monter(self.data, {"AAA": ("US", f)})
        an = [{"fin": f"{a}-12-31", "resultat_net": 100.0, "actions": 10.0} for a in (2025, 2024, 2023)]
        ecrire_json(self.data / "entreprises" / "comptes.json", {"meta": {}, "societes": {"AAA": {
            "annuel": an, "actions": 10.0, "valorisation_historique": {"prix": {x["fin"]: 150.0 for x in an}}}}})
        e = SF.calculer(SF.Donnees(self.data, CONFIG), date.fromisoformat(JOUR))
        self.assertEqual(e["lignes"], [])  # PER 30 contre 15 de moyenne (+100 %) et +40 % sur le secteur : exclue
        self.assertEqual(e["filtre_valorisation"]["ecartes"][0]["ticker"], "AAA")


class TestSuivi(unittest.TestCase):
    def test_entree_datee_puis_mesuree(self):
        with tempfile.TemporaryDirectory() as tmp:
            chemin = Path(tmp) / "suivi.json"
            cfg = CONFIG["signaux_forts"]["suivi"]
            ligne = {"cle": "AAA", "type": "entreprise", "nom": "A", "symbole": "AAA", "nombre_signaux": 3,
                     "moteurs": ["revisions", "surprise"], "confirmations": ["plus_haut_52s"]}
            r = SF.suivre(chemin, [ligne], "2026-01-05", cfg)
            self.assertEqual(r["ajoutes"], 1)
            # Toujours dans l'écran le lendemain : pas de nouvelle entrée ; relance le même jour : idem
            self.assertEqual(SF.suivre(chemin, [ligne], "2026-01-06", cfg)["ajoutes"], 0)
            self.assertEqual(SF.suivre(chemin, [ligne], "2026-01-06", cfg)["ajoutes"], 0)
            series = {"AAA": [["2026-01-05", 100.0], ["2026-02-03", 110.0]], "URTH": [["2026-01-05", 100.0], ["2026-02-03", 102.0]]}
            r = SF.suivre(chemin, [], "2026-02-10", cfg, series_fn=lambda s: series)
            self.assertEqual(r["mesures"], 1)
            self.assertEqual(r["bilan"]["1"]["n"], 1)
            self.assertEqual(r["bilan"]["1"]["taux_battent_indice_pct"], 100)
            self.assertAlmostEqual(r["bilan"]["1"]["relative_moyenne_pct"], 8.0)
            # Sortie puis retour dans l'écran : nouvelle entrée datée
            self.assertEqual(SF.suivre(chemin, [ligne], "2026-02-11", cfg)["ajoutes"], 1)


if __name__ == "__main__":
    unittest.main()
