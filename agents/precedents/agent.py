"""
Précédents historiques (sans IA, lecture seule) : que s'est-il passé après des situations comparables ?

Règles : regles.md, fixées avant les résultats. Écrit data/precedents.json, data/precedents/largeur.json et son journal ; ni signal,
ni sélection, ni poids, ni ordre. Une source absente : les situations concernées sont marquées indisponibles, rien n'est inventé.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from agents.commun import sante
from agents.commun.journal import journal
from agents.commun.sortie import ecrire_json, enveloppe, lire_json

from . import calculs as C
from . import largeur as L
from .situations import FAMILLES, SITUATIONS, Contexte, episodes

LOG = journal("agent-precedents")
RACINE = Path(__file__).resolve().parents[2]
VERSION = "1.0"
WORKFLOW = "agent-precedents.yml"
INDICES = {"sp500": ("^GSPC", "S&P 500", 20000), "nasdaq": ("^IXIC", "Nasdaq Composite", 12000)}
NOMS_SOURCES = {"sp500": "Yahoo Finance (S&P 500)", "nasdaq": "Yahoo Finance (Nasdaq Composite)", "vix": "Yahoo Finance (VIX)",
                "largeur": "Actions du S&P 500", "fonds": "Yahoo Finance (SPY, RSP, secteurs)", "taux": "FRED (taux directeur)",
                "courbe": "FRED (taux 10 ans et 3 mois)", "chomage": "FRED (chômage)", "petrole": "FRED (pétrole WTI)"}
DEBUT_LARGEUR = "1990-01-01"
REFAIRE_LARGEUR_J = 90  # composition et divisions d'actions changent : historique entier refait tous les 3 mois


def lire_largeur(f, fichier: Path, maintenant: datetime) -> tuple[pd.Series, pd.DataFrame, int]:
    """Part des actions en hausse depuis 1990 (historique enregistré + 15 derniers mois), cours récents, nombre de membres."""
    membres = f.membres_sp500()
    garde = (lire_json(fichier) or {}).get("donnees") or {}
    complet = sante.lire_iso(garde.get("complet_le"))
    recents = f.panier(membres, (maintenant - timedelta(days=460)).date().isoformat(), False)
    if recents.shape[1] < 400:
        raise ValueError(f"cours reçus pour {recents.shape[1]} actions seulement")
    part = L.part_en_hausse(recents, 400).iloc[1:]
    if complet is None or maintenant - complet > timedelta(days=REFAIRE_LARGEUR_J) or not garde.get("points"):
        ancien, complet = L.part_en_hausse(f.panier(membres, DEBUT_LARGEUR, False)), maintenant
        ancien = [[d.date().isoformat(), float(x)] for d, x in ancien.items()]
    else:
        ancien = garde["points"]
    serie = L.fusionner(ancien, part)
    ecrire_json(fichier, enveloppe({"complet_le": sante.iso(complet), "membres": len(membres), "points": [[d.date().isoformat(), float(x)] for d, x in serie.items()]},
                                   "agent-precedents", version_agent=VERSION, description="% d'actions du S&P 500 (membres actuels) en hausse, par séance"), compact=True)
    return serie, recents, recents.shape[1]


def collecter(f, data: Path, maintenant: datetime) -> tuple[dict, dict]:
    """Séries lues et état de chaque source."""
    lus, etats = {}, {}

    def lire(cle, fonction):
        try:
            lus[cle] = fonction()
            etats[cle] = {"etat": "ok"}
        except Exception as e:  # réseau, format, historique tronqué
            LOG.warning("%s indisponible : %s", NOMS_SOURCES[cle], str(e)[:200])
            etats[cle] = {"etat": "échec", "detail": str(e)[:150]}

    for cle, (symbole, _, minimum) in INDICES.items():
        lire(cle, lambda: f.indice(symbole, minimum))
    lire("vix", lambda: f.indice("^VIX", 8000))
    lire("largeur", lambda: lire_largeur(f, data / "precedents" / "largeur.json", maintenant))
    lire("fonds", lambda: f.panier(["SPY", "RSP", *L.SECTEURS], (maintenant - timedelta(days=400)).date().isoformat(), True))

    def taux():
        avant, apres = f.fred("DFEDTAR"), f.fred("DFEDTARU")
        return pd.concat([avant[avant.index < apres.index[0]], apres])
    lire("taux", taux)
    lire("courbe", lambda: (f.fred("GS10") - f.fred("TB3MS")).dropna())
    lire("chomage", lambda: f.fred("UNRATE"))
    lire("petrole", lambda: f.fred("WTISPLC"))
    return lus, etats


def etudier_tout(lus: dict) -> list[dict]:
    autres = {k: lus.get(k) for k in ("vix", "taux", "courbe", "chomage", "petrole")} | {"largeur": lus["largeur"][0] if "largeur" in lus else None}
    fiches = []
    for s in SITUATIONS:
        fiche = {"cle": s.cle, "famille": s.famille, "nom": s.nom, "regle": s.regle, "indices": {}}
        if s.source and autres.get(s.source) is None:
            fiche["indisponible"] = f"Donnée absente aujourd'hui : {NOMS_SOURCES[s.source]}."
        else:
            for cle in INDICES:
                if cle not in lus:
                    continue
                cours = lus[cle]
                debut = max(cours.index[0], autres[s.source].index[0]) if s.source else cours.index[0]
                ctx = Contexte(cours=cours, **autres)
                dates = [d for d in s.declenche(ctx) if d >= debut]
                fiche["indices"][cle] = C.etudier(cours, dates, dates if s.famille == "calendrier" else episodes(dates), debut)
        fiches.append(fiche)
    return fiches


def executer(data: Path, maintenant: datetime, fournisseur) -> dict:
    lus, etats = collecter(fournisseur, data, maintenant)
    sortie, chemin = data / "precedents.json", data / "journal" / "agent-precedents.json"
    if "sp500" not in lus:  # sans l'indice principal, l'ancien fichier (daté) est gardé
        raise RuntimeError("S&P 500 indisponible : fichier précédent conservé")
    fiches = etudier_tout(lus)
    largeur = None
    if "largeur" in lus:
        part, recents, n = lus["largeur"]
        largeur = L.composer(part, L.part_au_dessus_mm200(recents, 400), lus.get("fonds", pd.DataFrame()), n)
    donnees = {
        "date": lus["sp500"].index[-1].date().isoformat(), "actives": C.choisir_actives(fiches), "familles": FAMILLES, "situations": fiches,
        "indices": {k: {"nom": n, "symbole": s, "depuis": lus[k].index[0].date().isoformat(), "date": lus[k].index[-1].date().isoformat()}
                    for k, (s, n, _) in INDICES.items() if k in lus},
        "hasard": {k: C.bilan_hasard(fiches, k) for k in INDICES if k in lus}, "cas_min": C.CAS_MIN, "largeur": largeur,
        "mention": "Probabilités passées, pas une prévision. Cours hors dividendes. Aucun effet sur les signaux, les sélections ou le portefeuille démo.",
    }
    ecrire_json(sortie, enveloppe(donnees, "Yahoo Finance, FRED", version_agent=VERSION, producteur="agent-precedents"), compact=True)
    j = lire_json(chemin) or {"meta": {}, "donnees": []}
    ancien = (j.get("meta") or {}).get("sante")
    j["donnees"] = (j.get("donnees") or [])[-89:] + [{"genere_le": sante.iso(maintenant), "date": donnees["date"], "actives": donnees["actives"],
                                                      "indisponibles": [f["cle"] for f in fiches if f.get("indisponible")], "hasard": donnees["hasard"]}]
    j["meta"] = {**(j.get("meta") or {}), "genere_le": sante.iso(maintenant), "source": "agent-precedents"}
    ecrire_json(chemin, j)
    sources = [{"nom": NOMS_SOURCES[k], **e} for k, e in etats.items()]
    sante.enregistrer_sante(chemin, sante.bloc_sante("precedents", "Précédents historiques", 21, WORKFLOW, sources, maintenant, ancien), forcer=True)
    LOG.info("Situations actives : %s ; hasard : %s", ", ".join(donnees["actives"]) or "aucune", donnees["hasard"])
    return donnees


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Précédents historiques, en lecture seule")
    p.add_argument("--data", default=str(RACINE / "data"), help="dossier des données (copie pour un essai)")
    data = Path(p.parse_args(argv).data)
    maintenant = datetime.now(timezone.utc).replace(microsecond=0)
    from .sources import FournisseurReel
    try:
        executer(data, maintenant, FournisseurReel(RACINE / "agents" / ".cache" / "precedents", maintenant))
    except Exception as e:
        LOG.exception("Échec")
        sante.noter_tentative(data / "journal" / "agent-precedents.json", "echec", str(e)[:200], maintenant)
        return 1
    return 0
