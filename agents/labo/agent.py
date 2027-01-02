"""
Labo maths, base (sans IA, lecture seule) : tendance, volatilité, excès et fourchette à 1 mois de chaque actif suivi (regles.md).

- complet (samedi) : toutes les entreprises, fonds pays et matières premières ;
- quotidien : fonds pays, matières premières, entreprises citées par Jarvis, les signaux forts, la surveillance et le portefeuille démo.

Écrit data/labo/<initiale>.json (entreprises), data/labo/marches.json (pays, matières, grands indices, Bitcoin), la page (synthese.json, index.json) et son journal. Ni signal, ni note, ni ordre.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agents.commun import sante
from agents.commun.journal import journal
from agents.commun.sortie import ecrire_json, enveloppe, lire_json

from . import calculs as C
from . import synthese as S

LOG = journal("agent-labo")
RACINE = Path(__file__).resolve().parents[2]
VERSION = "1.3"
WORKFLOW = "agent-labo.yml"
MARCHES = "marches"
CONTINUS = {"BTC-USD"}  # cotés aussi le week-end : ramenés aux jours de semaine, pour compter comme les autres (252 séances par an)
LOT = 300  # actions demandées à la fois : la mémoire reste faible
TAUX = "^IRX"  # bons du Trésor américain à 3 mois : taux sans risque
MENTION = "Probabilité, pas prévision."


def initiale(ticker: str) -> str:
    """Fichier d'une entreprise : première lettre ou premier chiffre du symbole (même règle dans js/labo.js)."""
    c = ticker[:1].upper()
    return c if c.isascii() and c.isalnum() else "autres"


def _donnees(chemin: Path):
    return (lire_json(chemin) or {}).get("donnees")


def univers(data: Path, config: Path, complet: bool) -> dict[str, set[str]]:
    """Fichier de sortie → symboles à calculer."""
    res = defaultdict(set)
    pays = _donnees(data / "pays.json") or []
    matieres = (_donnees(data / "matieres_premieres.json") or {}).get("matieres") or []
    res[MARCHES] = {p["etf"] for p in pays if p.get("etf")} | {m["symbole"] for m in matieres if m.get("symbole")} | {s for s, _ in S.PRINCIPAUX}
    connues = {e["ticker"] for e in _donnees(data / "entreprises.json") or []}
    if complet:
        choisies = connues
    else:
        conseils = (_donnees(data / "jarvis.json") or {}).get("conseils") or {}
        choisies = {x.get("symbole") for x in conseils.get("actions") or []}
        choisies |= {x.get("symbole") for x in (_donnees(data / "signaux_forts.json") or {}).get("lignes") or []}
        choisies |= {x.get("ticker") for x in (_donnees(data / "portefeuille.json") or {}).get("positions") or []}
        choisies |= {x.get("ticker") for x in (lire_json(config / "surveillance.json") or {}).get("societes") or []}
        choisies &= connues
    for t in choisies:
        res[initiale(t)].add(t)
    return dict(res)


def calculer(panier, symboles: list[str]) -> tuple[dict, dict]:
    """Mesures et raisons d'absence. `panier(symboles)` : cours quotidiens en colonnes."""
    mesures, absents = {}, {}
    for k in range(0, len(symboles), LOT):
        lot = symboles[k:k + LOT]
        try:
            cours = panier(lot)
        except Exception as e:
            LOG.warning("Lot %d indisponible : %s", k // LOT + 1, str(e)[:150])
            absents |= dict.fromkeys(lot, "cours indisponibles")
            continue
        for s in lot:
            if s not in cours:
                absents[s] = "cours indisponibles"
                continue
            try:
                mesures[s] = C.mesurer(cours[s][cours.index.day_of_week < 5] if s in CONTINUS else cours[s])
            except C.CoursInutilisables as e:
                absents[s] = str(e)
    return mesures, absents


def ecrire(data: Path, fichiers: dict[str, set[str]], mesures: dict, absents: dict, complet: bool, heure: str) -> None:
    for nom, symboles in fichiers.items():
        chemin = data / "labo" / f"{nom}.json"
        ancien = _donnees(chemin) or {}
        # Une panne ne remplace pas une mesure datée ; un cours irrégulier, si. Un historique qui raccourcit est un trou de la source, donc une panne. Le complet oublie les actifs disparus.
        garde = {s: v for s, v in ancien.items() if (s in symboles or not complet)}
        for s in symboles:
            if s in mesures:
                garde[s] = mesures[s]
            elif absents.get(s) == "cours irréguliers" or "date" not in garde.get(s, {}):
                garde[s] = {"absent": absents.get(s, "cours indisponibles")}
        if garde != ancien:
            ecrire_json(chemin, enveloppe(dict(sorted(garde.items())), "Yahoo Finance", version_agent=VERSION, producteur="agent-labo", mention=MENTION), compact=True)


def bilan(mesures: dict) -> dict:
    """Réussite moyenne des fourchettes, tous actifs confondus : la méthode tient-elle ses promesses ?"""
    f = [m["fourchette"] for m in mesures.values() if (m.get("fourchette") or {}).get("fiable")]
    if not f:
        return {"actifs": 0}
    n = sum(x["essais"] for x in f)
    return {"actifs": len(f), "essais": n, **{f"reussite_{z}_pct": round(sum(x[f"reussite_{z}_pct"] * x["essais"] for x in f) / n, 1) for z in (50, 90)}}


def modeles(data: Path, jour: str, panier, options) -> dict | None:
    """Modèles avancés des grands actifs. Jamais bloquants : les mesures de base passent d'abord."""
    try:
        from . import modeles as M
        cours = panier([s for s, _ in S.PRINCIPAUX] + [TAUX])
        series = {s: cours[s][cours.index.day_of_week < 5] for s, _ in S.PRINCIPAUX if s in cours}
        return M.composer(series, cours[TAUX] if TAUX in cours else None, options, S.PRINCIPAUX, _donnees(data / "backtest" / "resultats.json"), jour)
    except Exception as e:
        LOG.warning("Modèles avancés indisponibles : %s", str(e)[:200])
        return None


def ecarts(jour: str, avances: dict | None, sources) -> dict | None:
    """Détecteur d'écarts. Jamais bloquant."""
    try:
        from . import ecarts as E
        cours, resultats = sources(jour)
        return E.composer(cours, jour, bool((((avances or {}).get("essais") or {}).get("garch") or {}).get("garde")), resultats)
    except Exception as e:
        LOG.warning("Écarts indisponibles : %s", str(e)[:200])
        return None


def options_yahoo(fonds: str) -> dict:
    """Options du fonds pour l'échéance la plus proche de 30 jours (20 à 45 jours)."""
    import yfinance as yf
    t, jour = yf.Ticker(fonds), datetime.now(timezone.utc).date()
    duree = {e: (datetime.fromisoformat(e).date() - jour).days for e in t.options}
    e = min((e for e, d in duree.items() if 20 <= d <= 45), key=lambda e: abs(duree[e] - 30))
    c = t.option_chain(e)
    return {"echeance": e, "calls": c.calls, "puts": c.puts}


def executer(data: Path, config: Path, maintenant: datetime, complet: bool, panier, options=options_yahoo, sources=None) -> dict:
    fichiers = univers(data, config, complet)
    symboles = sorted(set().union(*fichiers.values()))
    if not symboles:
        raise RuntimeError("aucun actif à mesurer")
    mesures, absents = calculer(panier, symboles)
    if not mesures:
        raise RuntimeError("aucun cours reçu : mesures précédentes conservées")
    ecrire(data, fichiers, mesures, absents, complet, sante.iso(maintenant))
    jour = maintenant.date().isoformat()
    avances = modeles(data, jour, panier, options)
    synthese = S.ecrire(data, jour, VERSION, avances, ecarts(jour, avances, sources) if sources else None)
    LOG.info("Synthèse : %s", synthese["phrase"])
    LOG.info("Modèles : %s %s", (avances or {}).get("phrase"), (avances or {}).get("essais"))
    LOG.info("Écarts : %s", [(c["cle"], c["etat"], c.get("rang_pct"), c.get("raison")) for c in (synthese.get("ecarts") or {}).get("cartes") or []])
    b = bilan(mesures)
    chemin = data / "journal" / "agent-labo.json"
    j = lire_json(chemin) or {"meta": {}, "donnees": []}
    ancien = (j.get("meta") or {}).get("sante")
    raisons = defaultdict(int)
    for r in absents.values():
        raisons[r.split(" (")[0]] += 1
    j["donnees"] = (j.get("donnees") or [])[-89:] + [{"genere_le": sante.iso(maintenant), "mode": "complet" if complet else "quotidien", "mesures": len(mesures), "absents": dict(raisons), "fourchettes": b}]
    j["meta"] = {**(j.get("meta") or {}), "genere_le": sante.iso(maintenant), "source": "agent-labo"}
    ecrire_json(chemin, j)
    manquants = raisons.get("cours indisponibles", 0)
    source = {"nom": "Yahoo Finance (cours sur 10 ans)", "etat": "ok" if manquants <= 0.1 * len(symboles) else "partielle", "detail": f"{manquants} actif(s) sans cours sur {len(symboles)}" if manquants else None}
    sante.enregistrer_sante(chemin, sante.bloc_sante("labo", "Labo maths", 22, WORKFLOW, [source], maintenant, ancien), forcer=True)
    LOG.info("%d mesure(s), absents : %s ; fourchettes : %s", len(mesures), dict(raisons), b)
    return b


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Labo maths, en lecture seule")
    p.add_argument("--mode", choices=["complet", "quotidien"], default="quotidien")
    p.add_argument("--data", default=str(RACINE / "data"), help="dossier des données (copie pour un essai)")
    a = p.parse_args(argv)
    data, maintenant = Path(a.data), datetime.now(timezone.utc).replace(microsecond=0)
    from ..precedents.sources import FournisseurReel
    from . import ecarts as E
    f = FournisseurReel(RACINE / "agents" / ".cache" / "labo", maintenant)
    depuis = (maintenant - timedelta(days=3653)).date().isoformat()
    try:
        executer(data, RACINE / "config", maintenant, a.mode == "complet", lambda s: f.panier(s, depuis, True),
                 sources=lambda jour: E.lire_sources(lambda s: f.panier(s, E.DEPUIS, True), f.fred, jour))
    except Exception as e:
        LOG.exception("Échec")
        sante.noter_tentative(data / "journal" / "agent-labo.json", "echec", str(e)[:200], maintenant, a.mode)
        return 1
    return 0
