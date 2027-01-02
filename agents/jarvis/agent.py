"""
Jarvis (lecture seule) : écrit data/jarvis.json (synthèse et recommandations, sans IA) et, une fois par jour de semaine, data/jarvis_matin.json (brief lu par l'accueil, voir matin.py), data/pistes.json et brief/*.md.

Lit les sorties publiques des agents (chef, signaux d'achat forts, entreprises, anticipation, initiés, géopolitique, risque) et l'historique du Nasdaq 100
(Yahoo Finance ; à défaut, la série d'un an de l'agent marchés). N'écrit que data/jarvis.json, data/jarvis_matin.json, data/pistes.json, brief/, data/pertinence.json, data/registre.json, data/jarvis/<rubrique>.json, data/menu-index.json et son journal :
ni signal, ni sélection, ni ordre. Ne lit aucun portefeuille.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from agents.commun import sante
from agents.commun.journal import journal
from agents.commun.sortie import ecrire_json, enveloppe, lire_json

from . import briefing as B
from . import conseils as C
from . import contexte as X
from . import economie as E
from . import matin as M
from . import pertinence as P
from . import registre as G
from . import rubriques as R
from . import ton as T

LOG = journal("agent-jarvis")
RACINE = Path(__file__).resolve().parents[2]
CONFIG = json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
NEW_YORK = ZoneInfo("America/New_York")
SYMBOLE = "^NDX"
FICHIERS = {"chef": "chef.json", "anticipation": "anticipation.json", "geopolitique": "geopolitique.json", "risque": "risque.json",
            "signaux_forts": "signaux_forts.json", "inities": "inities.json", "macro": "macro.json", "marches": "marches.json"}


def clotures_finies(points: list[tuple[str, float]], maintenant: datetime) -> list[tuple[str, float]]:
    """Retire la séance du jour tant qu'elle n'est pas terminée à New York : son cours n'est pas une clôture."""
    ny = maintenant.astimezone(NEW_YORK)
    return [p for p in points if p[0] < ny.date().isoformat() or (p[0] == ny.date().isoformat() and ny.time() >= time(16, 30))]


def historique_yahoo() -> list[tuple[str, float]]:
    import yfinance as yf
    s = yf.Ticker(SYMBOLE).history(period="max", auto_adjust=False)["Close"].dropna()
    return [(i.date().isoformat(), float(v)) for i, v in s.items()]


def nasdaq(data: Path, maintenant: datetime, lire=historique_yahoo) -> tuple[dict, dict]:
    """Carte Nasdaq et état de la source."""
    secours = clotures_finies([tuple(p) for p in ((lire_json(data / "cours" / "marches.json") or {}).get("donnees") or {}).get(SYMBOLE) or []], maintenant)
    try:
        points = clotures_finies(lire(), maintenant)
        # Un historique tronqué ou en retard donnerait un faux sommet ou un cours périmé
        if len(points) < 2500:
            raise ValueError(f"historique trop court ({len(points)} séances)")
        if secours and points[-1][0] < secours[-1][0]:
            raise ValueError(f"historique en retard (arrêté au {points[-1][0]})")
        return B.carte_nasdaq(points, True), {"nom": "Yahoo Finance (Nasdaq 100)", "etat": "ok"}
    except Exception as e:  # réseau, format, historique incomplet
        LOG.warning("Historique du Nasdaq indisponible : %s", str(e)[:150])
        return B.carte_nasdaq(secours, False), {"nom": "Yahoo Finance (Nasdaq 100)", "etat": "secours" if secours else "échec", "detail": str(e)[:150]}


def lire_fiche(data: Path, ticker: str) -> dict | None:
    """Fiche détaillée d'une société (agent entreprises)."""
    f = data / "entreprises" / "fiches" / f"{ticker}.json"
    if "/" in ticker or not f.is_file():
        return None
    d = lire_json(f) or {}
    return d.get("donnees", d) or None


def executer(data: Path, maintenant: datetime, config: dict = CONFIG, lire=historique_yahoo, rediger=M.demander, forcer: bool = False, cours=None, economie=lambda *_: None) -> dict:
    lus = {k: lire_json(data / f) for k, f in FICHIERS.items()}
    sources = [{"nom": f"data/{FICHIERS[k]}", "etat": "ok" if v else "échec", "derniere_donnee_valide": ((v or {}).get("meta") or {}).get("genere_le")} for k, v in lus.items()]
    precedents = lire_json(data / "precedents.json")
    sources.append({"nom": "data/precedents.json", "etat": "ok" if precedents else "échec", "derniere_donnee_valide": ((precedents or {}).get("meta") or {}).get("genere_le")})
    c_nasdaq, s_nasdaq = nasdaq(data, maintenant, lire)
    jour = maintenant.astimezone(ZoneInfo("Europe/Paris")).date().isoformat()
    sortie = data / "jarvis.json"
    conseils = C.conseiller(lus, lambda t: lire_fiche(data, t), maintenant, jour, config["conseils"], ((lire_json(sortie) or {}).get("donnees") or {}).get("conseils"))
    actions, fonds = C.cartes_conseils(conseils)
    cartes, retires = B.composer(c_nasdaq, actions, fonds, B.cartes_actualites(lus["geopolitique"], maintenant, config["actualites"]),
                                 B.carte_risque(lus["risque"], maintenant, config["risque"]), config["duree"]["mots_max"],
                                 B.carte_precedent(precedents, maintenant))
    cartes = T.habiller(cartes, jour)
    donnees = {"date": jour, "date_courte": f"{jour[8:10]}/{jour[5:7]}", "redaction": "règles", "intro": f"Briefing du {B.jour_fr(jour)}. {T.replique('accroche', jour)}",
               "cartes": cartes, "retires": retires, "mots": B.compter_mots(cartes), "conseils": conseils,
               "mention": "Avis indicatif généré automatiquement, sans prise en compte de votre situation personnelle. Aucun ordre n'est passé."}
    if (lire_json(sortie) or {}).get("donnees") != donnees:
        ecrire_json(sortie, enveloppe(donnees, "agent-jarvis", version_agent="2.0"))
    # Registre des sociétés proposées à l'achat : tenu même sans cours ; une panne ici n'arrête rien
    try:
        ancien = (lire_json(data / "registre.json") or {}).get("donnees") or {}
        registre, erreur = G.executer(ancien, conseils if lus["chef"] and lus["anticipation"] else {}, ((lus["signaux_forts"] or {}).get("donnees") or {}), lambda t: lire_fiche(data, t), jour, cours)
        if registre != ancien:
            ecrire_json(data / "registre.json", enveloppe(registre, "agent-jarvis", version_agent="1.0"))
        LOG.info("Registre : %s société(s), %s mesurée(s)%s", registre["bilan"]["societes"], registre["bilan"]["mesurees"], f" ; cours : {erreur}" if erreur else "")
        sources.append({"nom": "Registre des propositions (cours Yahoo)", "etat": "secours" if erreur else "ok", **({"detail": erreur} if erreur else {})})
    except Exception as e:
        LOG.exception("Registre non écrit")
        sources.append({"nom": "Registre des propositions (cours Yahoo)", "etat": "échec", "detail": type(e).__name__})
    # Information la plus pertinente de chaque agent : avant le briefing, qui la cite
    try:
        pertinence = P.calculer(data, maintenant, jour)
        if (lire_json(data / "pertinence.json") or {}).get("donnees") != pertinence:
            ecrire_json(data / "pertinence.json", enveloppe(pertinence, "agent-jarvis", version_agent="1.0"), compact=True)
        LOG.info("Pertinence : %s information(s) examinée(s), %s au-dessus de %s", pertinence["examinees"], pertinence["retenues"], P.SEUIL)
        sources.append({"nom": "Pertinence", "etat": "secours" if pertinence["erreurs"] else "ok"})
    except Exception as e:
        LOG.exception("Pertinence non écrite")
        sources.append({"nom": "Pertinence", "etat": "échec", "detail": type(e).__name__})
    # Briefing du matin : une panne ici ne doit pas priver l'application des recommandations
    try:
        matin = M.executer(data, lus, conseils, lambda t: lire_fiche(data, t), maintenant, rediger, forcer, cours, economie)
        if matin:
            ecrire_json(data / "pistes.json", enveloppe(matin.pop("pistes"), "agent-jarvis", version_agent="1.0"))
            M.publier(matin, data.parent)
            ecrire_json(data / "jarvis_matin.json", enveloppe(matin, "agent-jarvis", version_agent="4.0"))
            LOG.info("Briefing du matin : rédaction %s, %s s, %s texte(s) refusé(s), coût %s $", matin["redaction"], matin["secondes_estimees"], matin["textes_refuses"], matin["cout_usd"])
            sources.append({"nom": "Relais de Jarvis (rédaction)", "etat": "ok" if matin["redaction"] == "claude" else "secours"})
    except Exception as e:
        LOG.exception("Briefing du matin non écrit")
        sources.append({"nom": "Briefing du matin", "etat": "échec", "detail": type(e).__name__})
    lu = (lire_json(data / "jarvis_matin.json") or {}).get("donnees") or {}
    # Ce que l'IA recevra avec une question (conversation) : synthèses publiques seulement
    R.generer(data, {**X.composer(lus, donnees), "briefing_lu": {"date": lu.get("date"), "textes": [" ".join(c["voix"]) for c in lu["cartes"]]} if lu.get("cartes") else None})
    chemin = data / "journal" / "agent-jarvis.json"
    precedent = ((lire_json(chemin) or {}).get("meta") or {}).get("sante")
    sources.append(s_nasdaq)
    entree = {"genere_le": sante.iso(maintenant), "cartes": [c["id"] for c in cartes], "retires": retires, "mots": donnees["mots"],
              "conseils": {k: [x["id"] for x in conseils[k]] for k in ("actions", "indices", "themes")}}
    j = lire_json(chemin) or {"meta": {}, "donnees": []}
    j["donnees"] = (j.get("donnees") or [])[-89:] + [entree]
    j["meta"] = {**(j.get("meta") or {}), "genere_le": entree["genere_le"], "source": "agent-jarvis"}
    ecrire_json(chemin, j)
    sante.enregistrer_sante(chemin, sante.bloc_sante("jarvis", "Jarvis (briefing)", 20, "agent-jarvis.yml", sources, maintenant, precedent), forcer=True)
    LOG.info("Briefing : %s (%s mots)%s", ", ".join(entree["cartes"]), donnees["mots"], f" ; retiré faute de place : {', '.join(retires)}" if retires else "")
    return donnees


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Jarvis : briefing en lecture seule")
    p.add_argument("--data", default=str(RACINE / "data"), help="dossier des données (copie pour un essai)")
    p.add_argument("--briefing", action="store_true", help="réécrit le briefing du matin maintenant, même le dimanche (essai à la main)")
    a = p.parse_args(argv)
    executer(Path(a.data), datetime.now(timezone.utc).replace(microsecond=0), forcer=a.briefing, cours=G.cours_yahoo, economie=E.relever)
    return 0
