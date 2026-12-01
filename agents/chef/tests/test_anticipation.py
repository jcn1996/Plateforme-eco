"""Signaux d'anticipation dans le chef d'orchestre : affichés, poids 0, score inchangé, hors alertes pendant le test
(données en mémoire, sans réseau ni lecture des vrais config/ et data/)."""
import copy
import json
import unittest
from pathlib import Path

from agents.chef import anticipation as AN

CONFIG = json.loads((Path(__file__).resolve().parents[1] / "config.json").read_text(encoding="utf-8"))

ANT = {
    "date": "2026-11-30",
    "points_entree": {
        "entreprises": {"AAA": {"statut": "Début de retournement", "raison": "cours repassé au-dessus de sa MM200", "retenu": True,
                                "mesures": {"ecart_mm200_pct": 1.2}, "valorisation": {"percentile": 9}}},
        "pays": {"FR": {"statut": "Délaissé à surveiller", "raison": "sous sa MM200", "retenu": False, "mesures": {"ecart_mm200_pct": -4}}},
        "matieres": {"or": {"statut": None, "raison": "aucun des quatre cas"}},
    },
    "signaux_actifs": [
        {"type": "achats_groupes", "cle": "AAA", "actif": "AAA", "titre": "Alpha : achats groupés", "statut_validation": "en test"},
        {"type": "or_achats_consecutifs", "cle": "or-chine", "actif": "or", "titre": "Or : Chine", "statut_validation": "validé"},
    ],
    "validation": {"achats_groupes": {"valide": False}, "or_achats_consecutifs": {"valide": True}},
    "retenus": [{"cle": "AAA"}], "etires": [],
    "signaux_forts": [{"rang": 1, "actif": "AAA", "cle": "AAA", "categorie": "entreprise", "nom": "Alpha",
                       "familles": ["Achats d'initiés", "Révisions de bénéfices"], "statut_entree": "Début de retournement"}],
    "a_surveiller": [{"actif": "or"}],
}


class TestAnticipationChef(unittest.TestCase):
    def lignes(self):
        return [{"id": "entreprise-AAA", "type": "entreprises", "cle": "AAA", "ticker": "AAA", "score": 61.0},
                {"id": "pays-FR", "type": "pays", "cle": "FR", "score": 48.0},
                {"id": "or", "type": "or", "cle": "or", "score": 55.0},
                {"id": "oblig-us-longues", "type": "obligations", "cle": "us-longues", "score": 50.0}]

    def test_affiche_avec_poids_nul(self):
        lignes = self.lignes()
        avant = [l["score"] for l in lignes]
        r = AN.annoter(lignes, ANT, CONFIG)
        self.assertEqual([l["score"] for l in lignes], avant)  # score inchangé
        a = lignes[0]["anticipation"]
        self.assertEqual(a["statut"], "Début de retournement")
        self.assertTrue(a["retenu"])
        self.assertEqual(a["poids"], 0)
        self.assertTrue(a["signal_fort"])
        self.assertEqual(a["familles"], ["Achats d'initiés", "Révisions de bénéfices"])
        self.assertFalse(lignes[2]["anticipation"]["signal_fort"])  # or : signal isolé, à surveiller
        self.assertEqual(lignes[1]["anticipation"]["statut"], "Délaissé à surveiller")
        self.assertEqual([s["type"] for s in lignes[2]["anticipation"]["signaux"]], ["or_achats_consecutifs"])
        self.assertNotIn("anticipation", lignes[3])
        self.assertEqual((r["poids"], r["lignes_annotees"], r["types_valides"]), (0, 3, ["or_achats_consecutifs"]))
        self.assertEqual(([x["cle"] for x in r["signaux_forts"]], r["a_surveiller"]), (["AAA"], 1))

    def test_type_valide_sans_decision_humaine_reste_a_zero(self):
        self.assertEqual(CONFIG["anticipation"]["types_admis"], [])  # période de test : rien n'est admis
        self.assertEqual(AN.poids_type("or_achats_consecutifs", ANT, CONFIG), 0.0)
        admis = copy.deepcopy(CONFIG)
        admis["anticipation"].update({"types_admis": ["or_achats_consecutifs", "achats_groupes"], "poids_si_admis": 5})
        self.assertEqual(AN.poids_type("or_achats_consecutifs", ANT, admis), 5.0)
        self.assertEqual(AN.poids_type("achats_groupes", ANT, admis), 0.0)  # admis mais pas validé

    def test_hors_alertes_pendant_le_test(self):
        self.assertFalse(AN.alerte_admise(ANT["signaux_actifs"][1], CONFIG)[0])
        admis = copy.deepcopy(CONFIG)
        admis["anticipation"]["types_admis"] = ["or_achats_consecutifs"]
        self.assertTrue(AN.alerte_admise(ANT["signaux_actifs"][1], admis)[0])
        self.assertFalse(AN.alerte_admise(ANT["signaux_actifs"][0], admis)[0])

    def test_sans_fichier(self):
        lignes = self.lignes()
        lignes[0]["anticipation"] = {"statut": "ancien"}
        r = AN.annoter(lignes, None, CONFIG)
        self.assertFalse(r["disponible"])
        self.assertNotIn("anticipation", lignes[0])


if __name__ == "__main__":
    unittest.main()
