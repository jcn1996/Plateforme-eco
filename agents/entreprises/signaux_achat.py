"""
Trois signaux d'achat supplémentaires de l'agent entreprises (consigne n° 13). Règles : agents/entreprises/signaux_achat.md ;
paramètres : section « signaux_achat » de agents/entreprises/config.json.

1. Surprise sur les résultats : écart entre le bénéfice par action publié et l'estimation moyenne des analystes, pour les
   4 derniers trimestres (Yahoo Finance, modules earningsHistory et earnings : date de publication). Signal positif si la
   dernière surprise dépasse +5 % et a été publiée il y a moins de 60 jours.
2. Proximité du plus haut sur 52 semaines : dernier cours rapporté à la plus haute clôture des 52 dernières semaines
   (cours quotidiens ajustés de Yahoo Finance, à défaut clôtures hebdomadaires). Signal positif au-dessus de 90 %.
3. Vente à découvert : part du flottant vendue à découvert et nombre de jours pour la couvrir (Yahoo Finance, module
   defaultKeyStatistics ; à défaut, relevé bimensuel de FINRA rapporté au flottant de Yahoo, sociétés américaines).
   Au-dessus de 10 % du flottant : signal négatif, qui exclut la société de l'écran « Signaux d'achat forts ».

Ces signaux ont un POIDS DE 0 : ils n'entrent ni dans la note, ni dans la recommandation, ni dans les sélections du chef
d'orchestre ou du trader (méthode gelée jusqu'à fin février 2027). Ils servent à l'écran « Signaux d'achat forts »
(agents/chef/signaux_forts.py) et au backtest mensuel. Une donnée absente reste absente : jamais estimée.
"""
from __future__ import annotations

import time
from datetime import date, timedelta

from ..commun.journal import journal
from ..pays.textes import nb

LOG = journal("agent-entreprises")

FINRA_URL = "https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest"


def _jour(d) -> date | None:
    try:
        return date.fromisoformat(str(d)[:10])
    except (TypeError, ValueError):
        return None


def date_fr(d) -> str:
    return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(str(d)) >= 10 else "date inconnue"


# ------------------------------------------------------------------ plus haut sur 52 semaines

def plus_haut_52s(cours: list) -> dict | None:
    """Cours quotidiens [(date, clôture, volume), …] → plus haute clôture des 365 derniers jours (date comprise)."""
    pts = [(p[0], float(p[1])) for p in cours or [] if p and p[1] is not None and float(p[1]) > 0]
    if not pts:
        return None
    fin = _jour(pts[-1][0])
    fen = [(d, c) for d, c in pts if _jour(d) and _jour(d) > fin - timedelta(days=365)]
    d_max, c_max = max(fen, key=lambda x: x[1])
    return {"cours": round(c_max, 4), "date": d_max, "debut": fen[0][0], "dernier": round(pts[-1][1], 4),
            "date_dernier": pts[-1][0], "source": "clôtures quotidiennes ajustées (Yahoo Finance)"}


def proximite(haut: dict | None, cours_hebdo: list | None, cfg: dict) -> dict:
    """Proximité du plus haut sur 52 semaines. `haut` : plus_haut_52s() des cours quotidiens (mis à jour chaque jour) ;
    à défaut, clôtures hebdomadaires de la fiche (approximation signalée)."""
    if not haut and cours_hebdo:
        h = plus_haut_52s([(p[0], p[1]) for p in cours_hebdo])
        if h:
            haut = {**h, "source": "clôtures hebdomadaires (approximation : clôtures quotidiennes pas encore relevées)"}
    if not haut or not haut.get("cours") or not haut.get("dernier"):
        return {"cle": "plus_haut_52s", "libelle": "Proximité du plus haut sur 52 semaines", "disponible": False, "sens": 0,
                "texte": "non disponible (cours insuffisants)"}
    ratio = haut["dernier"] / haut["cours"] * 100
    sens = 1 if ratio > cfg["seuil_pct"] else 0
    return {"cle": "plus_haut_52s", "libelle": "Proximité du plus haut sur 52 semaines", "disponible": True, "sens": sens,
            "ratio_pct": round(ratio, 1), "plus_haut": haut["cours"], "date_plus_haut": haut["date"], "cours": haut["dernier"],
            "date_cours": haut.get("date_dernier"), "source": haut.get("source"),
            "texte": f"cours à {nb(ratio, 1)} % du plus haut sur 52 semaines (atteint le {date_fr(haut['date'])})"
                     + (f" : au-dessus de {nb(cfg['seuil_pct'], 0)} %" if sens else "")}


# ------------------------------------------------------------------ surprise sur les résultats

def surprise(analystes: dict | None, cfg: dict, aujourdhui: date) -> dict:
    """Dernière surprise de résultats (BPA publié contre estimation moyenne), 4 derniers trimestres affichés."""
    base = {"cle": "surprise", "libelle": "Surprise sur les résultats"}
    sp = [s for s in (analystes or {}).get("surprises") or [] if s.get("surprise_pct") is not None]
    if not sp:
        return base | {"disponible": False, "sens": 0, "texte": "non disponible (pas d'estimations publiées par Yahoo Finance)"}
    der = sp[-1]
    pub = _jour(der.get("publie_le"))
    age = (aujourdhui - pub).days if pub else None
    n_an = (analystes or {}).get("analystes")
    res = base | {"disponible": True, "derniere_pct": der["surprise_pct"], "trimestre": der["trimestre"], "publie_le": der.get("publie_le"),
                  "age_jours": age, "analystes": n_an,
                  "trimestres": [{k: s.get(k) for k in ("trimestre", "publie_le", "publie", "estime", "surprise_pct")} for s in sp[-4:]]}
    if age is None:
        return res | {"sens": 0, "texte": f"dernière surprise {nb(der['surprise_pct'], 1, signe=True)} % (trimestre clos le "
                                          f"{date_fr(der['trimestre'])}) ; date de publication inconnue : signal non retenu"}
    sens = 1 if der["surprise_pct"] > cfg["seuil_pct"] and age < cfg["age_max_jours"] else 0
    texte = (f"BPA publié le {date_fr(der['publie_le'])} {nb(der['surprise_pct'], 1, signe=True)} % par rapport à l'estimation moyenne"
             + (f" (il y a {age} jours)" if age >= 0 else ""))
    if der["surprise_pct"] > cfg["seuil_pct"] and age >= cfg["age_max_jours"]:
        texte += f" : publication de plus de {cfg['age_max_jours']} jours, signal échu"
    return res | {"sens": sens, "texte": texte}


# ------------------------------------------------------------------ vente à découvert

def vente_decouvert(analystes: dict | None, pays: str | None, cfg: dict, aujourdhui: date) -> dict:
    """Part du flottant vendue à découvert et jours pour couvrir. Au-dessus du seuil : signal négatif (exclusion de
    l'écran). Relevé plus ancien que `age_max_jours` : non retenu (donnée périmée)."""
    base = {"cle": "vente_decouvert", "libelle": "Vente à découvert"}
    vd = (analystes or {}).get("vente_decouvert") or {}
    part = vd.get("part_flottant_pct")
    if part is None:
        raison = ("aucune source gratuite hors États-Unis" if pays != "US"
                  else "non publiée par Yahoo Finance ni par FINRA pour cette société")
        return base | {"disponible": False, "sens": 0, "texte": f"non disponible ({raison})"}
    d = _jour(vd.get("date"))
    age = (aujourdhui - d).days if d else None
    res = base | {"part_flottant_pct": part, "jours_couverture": vd.get("jours_couverture"), "date": vd.get("date"),
                  "source": vd.get("source"), "age_jours": age}
    if age is None or age > cfg["age_max_jours"]:
        return res | {"disponible": False, "sens": 0,
                      "texte": f"relevé du {date_fr(vd.get('date'))} trop ancien (plus de {cfg['age_max_jours']} jours) : non retenu"}
    sens = -1 if part > cfg["seuil_pct"] else 0
    jours = vd.get("jours_couverture")
    texte = (f"{nb(part, 1)} % du flottant vendu à découvert" + (f", {nb(jours, 1)} jours pour couvrir" if jours is not None else "")
             + f" (relevé du {date_fr(vd.get('date'))}, {vd.get('source')})")
    if sens < 0:
        texte += f" : au-dessus de {nb(cfg['seuil_pct'], 0)} %, signal négatif"
    return res | {"disponible": True, "sens": sens, "texte": texte}


# ------------------------------------------------------------------ bloc de la fiche

def bloc(dyn: dict | None, s: dict, cfg: dict, aujourdhui: date) -> dict:
    """Bloc « signaux_achat » de la fiche : les trois signaux, avec un poids de 0 dans la note."""
    an = (dyn or {}).get("analystes")
    sig = [surprise(an, cfg["surprise"], aujourdhui),
           proximite(s.get("plus_haut_52s"), s.get("cours_hebdo"), cfg["plus_haut_52s"]),
           vente_decouvert(an, s.get("pays"), cfg["vente_decouvert"], aujourdhui)]
    return {"poids_note": 0, "mention": cfg["mention"], "signaux": {x["cle"]: x for x in sig},
            "positifs": [x["cle"] for x in sig if x["sens"] > 0], "negatifs": [x["cle"] for x in sig if x["sens"] < 0]}


# ------------------------------------------------------------------ secours FINRA (sociétés américaines)

class Finra:
    """Positions vendeuses consolidées publiées deux fois par mois par FINRA (API publique, sans clé)."""

    def __init__(self, session=None, pause: float = 0.25):
        import requests
        self.s = session or requests.Session()
        self.pause = pause

    def derniere(self, symbole: str, aujourdhui: date) -> dict | None:
        corps = {"limit": 10, "compareFilters": [{"compareType": "equal", "fieldName": "symbolCode", "fieldValue": symbole}],
                 "dateRangeFilters": [{"fieldName": "settlementDate", "startDate": (aujourdhui - timedelta(days=75)).isoformat(),
                                       "endDate": aujourdhui.isoformat()}]}
        r = self.s.post(FINRA_URL, json=corps, headers={"Accept": "application/json"}, timeout=30)
        time.sleep(self.pause)
        if r.status_code == 204 or not r.text.strip():
            return None
        r.raise_for_status()
        lignes = [x for x in r.json() or [] if x.get("settlementDate") and x.get("currentShortPositionQuantity") is not None]
        if not lignes:
            return None
        x = max(lignes, key=lambda l: l["settlementDate"])
        return {"actions": int(x["currentShortPositionQuantity"]), "jours_couverture": x.get("daysToCoverQuantity"),
                "date": x["settlementDate"]}


def completer_finra(soc: dict, pays: dict[str, str], finra, cfg: dict, aujourdhui: date) -> dict:
    """Sociétés américaines dont Yahoo ne donne pas la vente à découvert (mais le flottant) : relevé FINRA rapporté au
    flottant de Yahoo. Au plus `finra_max_par_execution` sociétés, les plus anciennes d'abord."""
    ok, echecs, absents = 0, [], 0
    if finra is None:
        return {"ok": 0, "echecs": 0, "absent": True}
    candidats = []
    for t, d in soc.items():
        an = d.get("analystes") or {}
        vd = an.get("vente_decouvert") or {}
        if pays.get(t) != "US" or not vd.get("flottant") or vd.get("source") == "Yahoo Finance":
            continue
        if vd.get("source") == "FINRA" and vd.get("verifie_le") and (aujourdhui - _jour(vd["verifie_le"])).days < cfg["finra_frequence_jours"]:
            continue
        candidats.append((vd.get("verifie_le") or "", t))
    for _, t in sorted(candidats)[:cfg["finra_max_par_execution"]]:
        vd = soc[t]["analystes"]["vente_decouvert"]
        try:
            x = finra.derniere(t.replace("-", "."), aujourdhui)
            vd["verifie_le"] = aujourdhui.isoformat()
            if not x:
                absents += 1
                continue
            vd.update({"part_flottant_pct": round(x["actions"] / vd["flottant"] * 100, 2), "jours_couverture": x["jours_couverture"],
                       "actions": x["actions"], "date": x["date"], "source": "FINRA"})
            ok += 1
        except Exception as e:  # noqa: BLE001 — FINRA indisponible : nouvel essai à l'exécution suivante
            echecs.append(f"{t} : {str(e)[:80]}")
    if echecs:
        LOG.warning("FINRA : %d échec(s), ex. %s", len(echecs), echecs[0])
    return {"ok": ok, "sans_releve": absents, "echecs": len(echecs), "exemples_echecs": echecs[:5]}
