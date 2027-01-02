"""
Chiffres économiques américains pour le brief : ce qui a été publié depuis le dernier brief, et ce qui sort aujourd'hui (FRED, API officielle).

- Publication réelle : date à laquelle FRED a reçu le chiffre pour la première fois (« vintages »), pas la période mesurée. Une simple révision ne compte pas.
- Aucune prévision d'économistes gratuite et fiable : le chiffre est comparé au précédent, et le brief le dit.
- Europe et Asie : pas de calendrier gratuit équivalent, non couvertes ici (les décisions de leurs banques centrales le sont, dans matin.py).
Lecture seule. Sans FRED_API_KEY ou en cas de panne : None, et le brief écrit « source non disponible ».
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from agents.commun.journal import journal

LOG = journal("agent-jarvis")
API = "https://api.stlouisfed.org/fred/"
NEW_YORK, PARIS, CHICAGO = ZoneInfo("America/New_York"), ZoneInfo("Europe/Paris"), ZoneInfo("America/Chicago")
TAUX_HAUT = "les taux pourraient rester élevés plus longtemps, ce qui pèse sur les actions"
TAUX_BAS = "une baisse des taux redevient plus crédible, ce qui aide les actions"
SOLIDE, FAIBLE = "l'économie américaine tient bon, mais une baisse des taux s'éloigne", "l'économie américaine ralentit, ce qui rapproche une baisse des taux"
# série : (publication, nom, calcul, unité, décimales, heure de New York, si plus haut, si plus bas)
SERIES = {
    "CPIAUCSL": (10, "l'inflation américaine sur un an", "an", "%", 1, (8, 30), TAUX_HAUT, TAUX_BAS),
    "PAYEMS": (50, "les créations d'emplois américaines du mois", "ecart", "milliers", 0, (8, 30), SOLIDE, FAIBLE),
    "UNRATE": (50, "le chômage américain", "brut", "%", 1, (8, 30), FAIBLE, SOLIDE),
    "PCEPI": (54, "l'inflation américaine suivie par la banque centrale, sur un an", "an", "%", 1, (8, 30), TAUX_HAUT, TAUX_BAS),
    "A191RL1Q225SBEA": (53, "la croissance américaine, en rythme annuel", "brut", "%", 1, (8, 30), SOLIDE, FAIBLE),
    "RSAFS": (9, "les ventes au détail américaines sur un mois", "mois", "%", 1, (8, 30), SOLIDE, FAIBLE),
    "JTSJOL": (192, "les offres d'emploi américaines", "brut", "milliers", 0, (10, 0), SOLIDE, FAIBLE),
    "INDPRO": (13, "la production industrielle américaine sur un mois", "mois", "%", 1, (9, 15), SOLIDE, FAIBLE),
    "ICSA": (180, "les inscriptions hebdomadaires au chômage américain", "brut", "", 0, (8, 30), FAIBLE, SOLIDE),
}


def lire(chemin: str, params: dict) -> dict:  # pragma: no cover - réseau
    q = urllib.parse.urlencode({**params, "api_key": os.environ["FRED_API_KEY"], "file_type": "json"})
    with urllib.request.urlopen(f"{API}{chemin}?{q}", timeout=20) as r:
        return json.loads(r.read())


def valeur(points: list[tuple[str, float]], i: int, calcul: str) -> float | None:
    """Valeur affichée du point i : brute, écart ou variation sur un mois, variation sur un an."""
    v = points[i][1]
    if calcul == "brut":
        return v
    if calcul == "an":
        j = points[i][0]
        ref = next((x for d, x in points if d == f"{int(j[:4]) - 1}{j[4:]}"), None)
        return (v / ref - 1) * 100 if ref else None
    if abs(i) >= len(points):
        return None
    avant = points[i - 1][1]
    return v - avant if calcul == "ecart" else (v / avant - 1) * 100


def publication(observations: list[dict], debut_fenetre: str) -> tuple[str, list[tuple[str, float]]] | None:
    """(jour de première publication du dernier point, points actuels). None si la date exacte n'est pas connue (antérieure à la fenêtre)."""
    lus = [o for o in observations if o.get("value") not in (None, ".", "")]
    if not lus:
        return None
    dernier, fin = max(o["date"] for o in lus), max(o["realtime_end"] for o in lus)
    paru = min(o["realtime_start"] for o in lus if o["date"] == dernier)
    points = sorted((o["date"], float(o["value"])) for o in lus if o["realtime_end"] == fin)
    return (paru, points) if paru > debut_fenetre else ("", points)


def heure_paris(jour: str, heure: tuple[int, int]) -> str:
    h = datetime.combine(date.fromisoformat(jour), time(*heure), NEW_YORK).astimezone(PARIS)
    return f"{h.hour} h {h.minute:02d}" if h.minute else f"{h.hour} h"


def relever(jour: str, maintenant: datetime, lire=lire) -> dict | None:
    """{publies: [...], prevus: [...], erreurs: n} ; None si rien n'a pu être lu."""
    if lire is globals()["lire"] and not os.environ.get("FRED_API_KEY"):
        LOG.warning("FRED_API_KEY absente : pas de chiffres économiques")
        return None
    fin = min(jour, maintenant.astimezone(CHICAGO).date().isoformat())  # FRED refuse une date future à son heure
    debut = (date.fromisoformat(fin) - timedelta(days=10)).isoformat()
    calendriers, publies, prevus, erreurs = {}, [], [], 0
    for serie, (pub, nom, calcul, unite, dec, heure, haut, bas) in SERIES.items():
        try:
            o = lire("series/observations", {"series_id": serie, "realtime_start": debut, "realtime_end": fin, "observation_start": (date.fromisoformat(fin) - timedelta(days=560)).isoformat()})
            p = publication(o.get("observations") or [], debut)
            if not p or len(p[1]) < 2:
                continue
            paru, points = p
            reel, avant = valeur(points, -1, calcul), valeur(points, -2, calcul)
            if reel is None or avant is None:
                continue
            x = {"serie": serie, "nom": nom, "unite": unite, "decimales": dec, "periode": points[-1][0], "reel": round(reel, dec), "precedent": round(avant, dec), "haut": haut, "bas": bas,
                 "source": f"FRED ({serie})", "url": f"https://fred.stlouisfed.org/series/{serie}"}
            if paru:
                publies.append({**x, "date": paru})
            if pub not in calendriers:
                c = lire("release/dates", {"release_id": pub, "include_release_dates_with_no_data": "true", "sort_order": "desc", "limit": 100})
                calendriers[pub] = {d["date"] for d in c.get("release_dates") or []}
            if jour in calendriers[pub]:
                prevus.append({**x, "date": jour, "heure": heure_paris(jour, heure)})
        except Exception as e:  # réseau, format : le brief se passe de ce chiffre (jamais l'adresse, qui contient la clé)
            LOG.warning("FRED %s : %s", serie, type(e).__name__)
            erreurs += 1
    return None if erreurs == len(SERIES) else {"publies": publies, "prevus": prevus, "erreurs": erreurs}
