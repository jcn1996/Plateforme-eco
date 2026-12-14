"""Secret SEC_USER_AGENT saisi avec un retour à la ligne final : l'en-tête doit rester valide.

Cas réel (21/11/2026 → 14/12/2026) : « InvalidHeader … '***\\n' » → liste des CIK indisponible,
lot entreprises du backtest non calculé à chaque exécution.
"""
import os
import tempfile
import unittest
from unittest import mock

from agents.backtest.donnees import FournisseurReel


class TestUserAgent(unittest.TestCase):
    def _ua(self, valeur):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"SEC_USER_AGENT": valeur}):
            return FournisseurReel(cache=d).ua

    def test_retour_a_la_ligne_retire(self):
        self.assertEqual(self._ua("Plateforme eco contact@exemple.org\n"), "Plateforme eco contact@exemple.org")

    def test_vide_equivaut_a_absent(self):
        self.assertIsNone(self._ua("  \n"))


if __name__ == "__main__":
    unittest.main()
