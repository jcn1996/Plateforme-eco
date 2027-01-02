"""Sources réparées le 02/01/2027 (sans réseau) : BRI (repli sur le fichier complet), iShares (« 715 M »), Banque mondiale
(année pas encore publiée), Chambre des représentants (fichier de janvier), cours Yahoo tronqués."""
import io
import unittest
import zipfile
from datetime import date
from unittest import mock

from agents.commun import bri
from agents.commun.telechargement import ErreurSource
from agents.inities import agent as inities
from agents.matieres_premieres.sources import FournisseurReel as Matieres
from agents.pays.agent import _annuel
from agents.pays.croisement import choisir
from agents.pays.sources_flux import _nombre

CSV = ("STRUCTURE,FREQ:Frequency,REF_AREA:Reference area,TIME_PERIOD:Time period or range,OBS_VALUE:Observation Value\n"
       "x,M: Monthly,US: United States,2026-10,4.0\nx,M: Monthly,US: United States,2026-11,3.875\n"
       "x,D: Daily,US: United States,2026-12-21,4.125\nx,M: Monthly,US: United States,2026-12,NaN\n"
       'x,M: Monthly,GB: United Kingdom,2026-11,4\nx,M: Monthly,CL: Chile,2026-11,5\n')


def archive(texte=CSV):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("WS_CBPOL_csv_flat.csv", texte)
    return b.getvalue()


class Faux:
    def __init__(self, api=None, fichier=None):
        self.api, self.fichier = api, fichier

    def texte(self, url, params=None, entetes=None):
        if self.api is None:
            raise ErreurSource(f"{url} : HTTP 503")
        return self.api

    def octets(self, url, params=None, entetes=None):
        if self.fichier is None:
            raise ErreurSource(f"{url} : HTTP 404")
        return self.fichier


class TestReparations(unittest.TestCase):
    def test_bri_api_puis_fichier_complet(self):
        self.assertEqual(bri.taux_directeurs(Faux(api="A"), "M", ["US"], "2026-11"), "A")
        lignes = bri.taux_directeurs(Faux(fichier=archive()), "M", ["US", "GB"], "2026-11").split()
        self.assertEqual(lignes, ["REF_AREA,TIME_PERIOD,OBS_VALUE", "US,2026-11,3.875", "GB,2026-11,4"])
        with self.assertRaises(ErreurSource):
            bri.taux_directeurs(Faux(), "M", ["US"], "2026-11")
        with self.assertRaises(ErreurSource):  # aucun pays trouvé : une erreur, pas un résultat vide
            bri.taux_directeurs(Faux(fichier=archive()), "M", ["ZZ"], "2026-11")

    def test_ishares_montants_abreges(self):
        self.assertEqual(_nombre("1,383 M"), 1_383_000_000)
        self.assertEqual(_nombre("$24.1 B"), 24_100_000_000)
        self.assertEqual(_nombre("20,900,000"), 20_900_000)

    def test_annee_pas_encore_publiee(self):
        src = {"bm": {"FRA": {"2025": 1.0}, "USA": {"2025": 2.0}}}
        c = _annuel(src, "bm", "FRA", (2026,), "bm", "BM {annee}")
        self.assertTrue(c["pas_publiee"])
        self.assertNotIn("valeur", c)  # l'ancienne année n'est pas présentée comme la nouvelle
        fmi = {"source": "fmi", "nom": "FMI", "niveau": "internationale", "valeur": 1.2, "date": "2026", "nature": "annuelle"}
        rapport = choisir([c, fmi], None, None, date(2027, 1, 2))["sources"]
        self.assertEqual({s["source"]: s["statut"] for s in rapport}["bm"], "manquante")
        src["bm"]["USA"]["2026"] = 2.1
        self.assertNotIn("pas_publiee", _annuel(src, "bm", "FRA", (2026,), "bm", "BM {annee}"))

    def test_chambre_404_en_janvier_seulement(self):
        class F:
            def chambre_index(self, a):
                if a == 2027:
                    raise ErreurSource("…/2027FD.zip : HTTP 404")
                return "<FinancialDisclosure></FinancialDisclosure>"
        for jour, attendu in ((date(2027, 1, 2), "ok"), (date(2027, 2, 2), "erreur")):
            col = inities.Collecte()
            inities.collecter_elus(F(), col, {}, {"elus": {"conservation_jours": 90, "pdf_max_par_execution": 5}}, jour)
            self.assertTrue(col.etats["chambre"].startswith(attendu), col.etats)

    def test_cours_yahoo_tronque(self):
        import pandas as pd
        jours = pd.bdate_range("2026-09-01", periods=60)
        brut = {"Close": pd.DataFrame({"KC=F": range(1, 61), "CC=F": [None] * 59 + [5222.0]}, index=jours)}
        f = Matieres.__new__(Matieres)
        complet = [(d.strftime("%Y-%m-%d"), 5000.0) for d in jours]
        for seul, n in ((complet, 60), ([], 1)):
            with mock.patch.dict("sys.modules", yfinance=mock.Mock(download=lambda *a, **k: brut)), \
                    mock.patch.object(Matieres, "_cours_seul", return_value=seul) as appel:
                r = f.cours(["KC=F", "CC=F"], date(2026, 12, 1))
            appel.assert_called_once_with("CC=F")
            self.assertEqual(len(r["CC=F"]), n)


if __name__ == "__main__":
    unittest.main()
