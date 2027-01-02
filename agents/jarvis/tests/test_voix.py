"""Voix de Jarvis : textes à enregistrer, diction, vérification (sans modèle ni réseau)."""
import json
import tempfile
import unittest
from pathlib import Path

from agents.jarvis import voix
from agents.jarvis.diction import a_dire, entier

JARVIS = {"date": "2027-01-02", "intro": "Briefing du 2 janvier.", "cartes": [{"voix": ["Le Nasdaq est à 12,7 %.", "Calme."]}, {"voix": ["Risque : 64 sur 100."]}]}


class TestDiction(unittest.TestCase):
    def test_nombres(self):
        for n, t in {0: "zéro", 21: "vingt et un", 71: "soixante et onze", 80: "quatre-vingts", 81: "quatre-vingt-un", 97: "quatre-vingt-dix-sept", 200: "deux cents", 1000: "mille", 200000: "deux cent mille", 80000: "quatre-vingt mille", 2000000: "deux millions"}.items():
            self.assertEqual(entier(n), t)

    def test_signes(self):
        self.assertEqual(a_dire("Repli de 12,7\u202f% au 1er janvier"), "Repli de douze virgule sept pour cent au premier janvier")
        self.assertEqual(a_dire("27\u202f264,05 et −0,3 %"), "vingt-sept mille deux cent soixante-quatre virgule zéro cinq et moins zéro virgule trois pour cent")


class TestEnregistrement(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        self.dits = []

    def lancer(self, jarvis=JARVIS, entendre=None, mesurer=None):
        def dire(t, graine):
            self.dits.append(t)
            self.dernier = t
            return [0.0] * 30000, 10000  # 3 s
        return voix.enregistrer(jarvis, self.d, outils=lambda: (dire, entendre or (lambda f: self.dernier), mesurer or (lambda f: (118, 5))), encoder=lambda s, h, f: f.write_bytes(b"son"), reglages={**voix.REGLAGES, "signes_par_seconde_min": 1})

    def test_un_son_par_carte_et_reprise(self):
        i = self.lancer()
        self.assertEqual([c["texte"] for c in i["clips"]], ["Bonjour. Briefing du 2 janvier.", "Le Nasdaq est à 12,7 %. Calme.", "Risque : 64 sur 100."])
        self.lancer()
        self.assertEqual(len(self.dits), 3)  # rien de refait
        suite = {**JARVIS, "cartes": [{"voix": ["Risque : 65 sur 100."]}]}
        i = self.lancer(suite)
        self.assertEqual(len(self.dits), 4)  # seul le texte changé
        self.assertEqual(len(i["clips"]), 2)
        self.assertEqual(len(list(self.d.glob("*.mp3"))), 4)  # les anciens restent un tour
        self.lancer(suite)
        self.assertEqual(len(list(self.d.glob("*.mp3"))), 2)

    def test_son_infidele_abandonne(self):
        i = self.lancer(entendre=lambda f: self.dernier.replace("soixante-quatre", "soixante-cinq") if "sur 100" in self.dernier else self.dernier.replace("12,7", "12,8"))
        self.assertEqual([c["texte"] for c in i["clips"]], ["Bonjour. Briefing du 2 janvier.", "Risque : 64 sur 100."])
        self.assertEqual(i["echecs"], 1)
        self.assertEqual(len(list(self.d.glob("*.mp3"))), 2)

    def test_fidelite(self):
        ok = lambda a, b: voix.fidele(a, b, voix.REGLAGES["fidelite_min"])
        self.assertTrue(ok("Précédent historique : pas encore disponible.", " précédents, historiques, pas encore disponibles."))
        self.assertTrue(ok("Indice pays : Émirats arabes unis. Achat envisageable, confiance moyenne. 5 avis pour, 1 contre.", "Indice pays, Emirat-Arab unis. Acha envisageable, confiance moyenne, 5 avis pour, un contre."))
        self.assertFalse(ok("Le Nasdaq est 12,7 % sous son sommet.", "Le Nasdaq est 12,8 % sous son sommet."))
        self.assertFalse(ok("Actualité : tensions militaires croissantes en Iran. Gravité 5 sur 5.", "Actualité : tensions militaires. Gravité 5 sur 5."))

    def test_debit_des_phrases_chiffrees(self):
        """Une phrase courte pleine de chiffres n'est pas lente ; une phrase coupée de silences le reste."""
        mini = voix.REGLAGES["signes_par_seconde_min"]
        for d in (3.7, 4.6):
            self.assertGreaterEqual(voix.debit("Le pétrole : −0,5 % en 5 séances.", d), mini)
        self.assertLess(voix.debit("Le pétrole recule cette semaine.", 6), mini)

    def test_essai_monotone_refait(self):
        mesures = iter([(83, 1.9), (110, 4.5), (118, 5), (200, 5), (150, 5), (160, 5), (170, 5), (180, 5)])
        i = self.lancer(mesurer=lambda f: next(mesures))
        self.assertEqual(len(i["clips"]), 3)
        self.assertEqual(len(self.dits), 2 + 1 + 5)  # 2e essai bon ; dernier texte : le moins éloigné des cinq
        self.assertEqual(len(list(self.d.glob("*.mp3"))), 3)

    def test_index_lisible(self):
        self.lancer()
        for c in json.loads((self.d / "index.json").read_text(encoding="utf-8"))["clips"]:
            self.assertRegex(c["fichier"], r"^[0-9a-f]{20}\.mp3$")


if __name__ == "__main__":
    unittest.main()
