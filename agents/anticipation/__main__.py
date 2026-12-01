"""Point d'entrée : python -m agents.anticipation [--mode complet|entree] [--test] [--capturer]"""
import sys

from .agent import main

sys.exit(main())
