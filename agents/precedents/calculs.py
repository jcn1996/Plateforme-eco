"""Ce qui a suivi chaque situation : mesures à 1, 3, 6 et 12 mois, comparaison à une période quelconque, trajectoire. Fonctions pures."""
from __future__ import annotations

import numpy as np
import pandas as pd

HORIZONS = (1, 3, 6, 12)
SEMAINES = 52
CAS_MIN = 15
TIRAGES = 2000


def _a(x, d: int = 1):
    return None if x is None or np.isnan(x) else round(float(x), d)


def rendements(cours: pd.Series, dates: pd.DatetimeIndex, mois: int) -> np.ndarray:
    """Gain (%) entre la clôture de chaque date et la dernière clôture à +`mois` mois ; NaN si cette échéance n'est pas passée."""
    dates = pd.DatetimeIndex(dates)
    cibles = dates + pd.DateOffset(months=mois)
    v, i = cours.to_numpy(), cours.index
    fin = i.searchsorted(cibles, side="right") - 1
    res = (v[fin] / v[i.get_indexer(dates)] - 1) * 100
    res[np.asarray(cibles > i[-1])] = np.nan
    return res


def mesurer(cours: pd.Series, dates: list, debut: pd.Timestamp) -> dict:
    """Par horizon : cas, part de hausses, médiane, pire cas, et la même chose pour tous les départs depuis `debut`."""
    res = {}
    tous = cours.index[cours.index >= debut]
    for h in HORIZONS:
        r = rendements(cours, dates, h) if len(dates) else np.array([])
        r = r[~np.isnan(r)]
        b = rendements(cours, tous, h)
        b = b[~np.isnan(b)]
        m = {"cas": int(len(r)), "fiable": bool(len(r) >= CAS_MIN)}
        if len(b):
            m["quelconque"] = {"hausses_pct": _a((b > 0).mean() * 100, 0), "mediane_pct": _a(np.median(b))}
        if len(r):
            m |= {"hausses_pct": _a((r > 0).mean() * 100, 0), "mediane_pct": _a(np.median(r)), "pire_pct": _a(r.min())}
            if len(b):
                m |= {"ecart_mediane_pt": _a(np.median(r) - np.median(b)), "ecart_hausses_pt": _a((r > 0).mean() * 100 - (b > 0).mean() * 100, 0)}
        res[str(h)] = m
    return res


def part_du_hasard(cours: pd.Series, dates: list, debut: pd.Timestamp, graine: int = 1) -> float | None:
    """Part (%) des tirages de dates au hasard dont le gain médian à 12 mois s'écarte autant que celui des cas ; None sous le minimum de cas."""
    r = rendements(cours, dates, 12) if len(dates) else np.array([])
    r = r[~np.isnan(r)]
    b = rendements(cours, cours.index[cours.index >= debut], 12)
    b = b[~np.isnan(b)]
    if len(r) < CAS_MIN or len(b) < 250:
        return None
    tirages = np.random.default_rng(graine).choice(b, size=(TIRAGES, len(r)))
    ecart = np.abs(np.median(tirages, axis=1) - np.median(b))
    return _a((ecart >= abs(np.median(r) - np.median(b))).mean() * 100)


def chemin(cours: pd.Series, depart: pd.Timestamp) -> np.ndarray:
    """Gain (%) de semaine en semaine sur 12 mois ; NaN au-delà des données."""
    cibles = depart + pd.to_timedelta(np.arange(SEMAINES + 1) * 7, unit="D")
    i = cours.index.searchsorted(cibles, side="right") - 1
    v = cours.to_numpy()
    res = (v[i] / cours[depart] - 1) * 100
    res[np.asarray(cibles > cours.index[-1])] = np.nan
    return res


def trajectoire(cours: pd.Series, dates: list) -> dict | None:
    """Médiane, zone 25-75 % et pire cas réel, sur les seuls cas dont les 12 mois sont passés."""
    complets = [(d, c) for d in dates if not np.isnan((c := chemin(cours, d))).any()]
    if len(complets) < 2:
        return None
    m = np.array([c for _, c in complets])
    pire = int(m[:, -1].argmin())
    l = lambda x: [_a(y) for y in x]
    return {"cas": len(complets), "mediane": l(np.median(m, axis=0)), "bas": l(np.percentile(m, 25, axis=0)), "haut": l(np.percentile(m, 75, axis=0)),
            "pire": l(m[pire]), "pire_date": complets[pire][0].date().isoformat()}


def etudier(cours: pd.Series, declenchements: list, retenus: list, debut: pd.Timestamp, duree_active: int = 93) -> dict:
    """Fiche d'une situation pour un indice. `declenchements` : tous ; `retenus` : un par épisode."""
    dernier = declenchements[-1] if declenchements else None
    active = dernier is not None and (cours.index[-1] - dernier).days <= duree_active
    res = {"donnees_depuis": debut.date().isoformat(), "dates": [d.date().isoformat() for d in retenus], "horizons": mesurer(cours, retenus, debut),
           "hasard_pct": part_du_hasard(cours, retenus, debut), "trajectoire": trajectoire(cours, retenus), "active": bool(active),
           "derniere": dernier.date().isoformat() if dernier is not None else None}
    if active:
        c = chemin(cours, dernier)
        res["en_cours"] = [_a(x) for x in c[~np.isnan(c)]]
        res["depuis_pct"] = _a((cours.iloc[-1] / cours[dernier] - 1) * 100)
    return res


def choisir_actives(fiches: list[dict], maximum: int = 3) -> list[str]:
    """Situations à afficher : hors calendrier d'abord, puis la plus récente. Le résultat n'entre jamais dans le choix."""
    def date(f):
        return max(x["derniere"] for x in f["indices"].values() if x["active"])
    actives = [f for f in fiches if any(x["active"] for x in f["indices"].values())]
    actives.sort(key=date, reverse=True)
    actives.sort(key=lambda f: f["famille"] == "calendrier")
    return [f["cle"] for f in actives[:maximum]]


def bilan_hasard(fiches: list[dict], indice: str, seuil: float = 10) -> dict:
    p = [x["hasard_pct"] for f in fiches if (x := f["indices"].get(indice)) and x.get("hasard_pct") is not None]
    return {"testees": len(p), "ressortent": sum(1 for x in p if x < seuil), "attendu_par_hasard": round(len(p) * seuil / 100, 1)}
