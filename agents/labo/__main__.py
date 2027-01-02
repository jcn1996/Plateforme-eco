"""Point d'entrée : python -m agents.labo [--mode complet|quotidien] [--data dossier]"""
import sys

from .agent import main

sys.exit(main())
