"""Mesures du labo maths (regles.md). Fonctions pures : chaque mesure n'utilise que les cours reçus."""
from __future__ import annotations

import numpy as np
import pandas as pd

SEANCES_AN = 252
MOIS = 21
FENETRE = 504
BLOC = 5
TIRAGES = 1000
ESSAIS_MIN = 30
SAUT_MAX = 3.0


class CoursInutilisables(ValueError):
    """Historique trop court ou irrégulier : aucune mesure n'est publiée."""


def _a(x, d=1):
    return None if x is None or not np.isfinite(x) else round(float(x), d)


def preparer(cours: pd.Series) -> pd.Series:
    """Cours positifs et réguliers ; un prix négatif (pétrole, avril 2020) n'a pas de variation en % : l'historique repart après."""
    s = cours.dropna()
    mauvais = np.flatnonzero(s.to_numpy() <= 0)
    if len(mauvais):
        s = s.iloc[mauvais[-1] + 1:]
    if len(s) < SEANCES_AN + 1:
        raise CoursInutilisables(f"historique trop court ({len(s)} séances)")
    if np.abs(np.diff(np.log(s.to_numpy()))).max() > np.log(SAUT_MAX):
        raise CoursInutilisables("cours irréguliers")
    return s


def rang(serie: np.ndarray, valeur: float) -> float | None:
    """% des valeurs passées inférieures à `valeur`."""
    s = serie[np.isfinite(serie)]
    return _a((s < valeur).mean() * 100, 0) if len(s) >= SEANCES_AN and np.isfinite(valeur) else None


def tendance(s: pd.Series, vol_an: float) -> dict:
    res = {}
    for m in (3, 6, 12):
        depart = s[:s.index[-1] - pd.DateOffset(months=m)]
        if len(depart) and vol_an > 0:
            g = (s.iloc[-1] / depart.iloc[-1] - 1) * 100
            res[str(m)] = {"gain_pct": _a(g), "force": _a(g / (vol_an * np.sqrt(m / 12)))}
    return res


def volatilite(r: np.ndarray) -> dict:
    v = pd.Series(r).rolling(20).std().to_numpy() * np.sqrt(SEANCES_AN) * 100
    passe = v[-5 * SEANCES_AN:]
    return {"niveau_pct": _a(v[-1]), "rang_pct": rang(passe, v[-1]), "annees": _a(np.isfinite(passe).sum() / SEANCES_AN, 1)}


def exces(s: pd.Series, vol_an: float) -> dict:
    ecart = ((s / s.rolling(200).mean() - 1) * 100).to_numpy()
    baisse = ((s / s.cummax() - 1) * 100).to_numpy()
    sommet = s.idxmax()
    # Un sommet sans recul (premiers mois de la série) fausserait le rang : on attend un an
    return {"ecart_mm200_pct": _a(ecart[-1]), "ecart_force": _a(ecart[-1] / vol_an, 2) if vol_an > 0 else None, "ecart_rang_pct": rang(ecart, ecart[-1]), "baisse_pct": _a(baisse[-1]),
            "baisse_rang_pct": rang(-baisse[SEANCES_AN:], -baisse[-1]), "sommet": _a(s.max(), 4), "sommet_date": sommet.date().isoformat(), "depuis": s.index[0].date().isoformat()}


def _departs(graine: int = 1) -> np.ndarray:
    """Débuts des morceaux de 5 séances, les mêmes pour tous les actifs (résultats reproductibles)."""
    return np.random.default_rng(graine).integers(0, FENETRE - BLOC + 1, size=(TIRAGES, MOIS // BLOC + 1))


DEPARTS = _departs()
QUANTILES = (5, 25, 75, 95)


def fourchettes(r: np.ndarray, fins: np.ndarray) -> np.ndarray:
    """Pour chaque position de `fins` : quantiles 5, 25, 75, 95 du rendement logarithmique à 21 séances, avec les FENETRE rendements qui précèdent."""
    c = np.concatenate([[0.0], np.cumsum(r)])
    res = np.empty((len(fins), 4))
    reste = MOIS - BLOC * (MOIS // BLOC)
    for k, f in enumerate(fins):
        base = f - FENETRE
        moyenne = (c[f] - c[base]) / FENETRE
        d = base + DEPARTS
        somme = (c[d[:, :-1] + BLOC] - c[d[:, :-1]]).sum(axis=1) + c[d[:, -1] + reste] - c[d[:, -1]]
        res[k] = np.percentile(somme - MOIS * moyenne, QUANTILES)
    return res


def fourchette(s: pd.Series, r: np.ndarray) -> dict | None:
    """Fourchette à 1 mois et réussite des fourchettes passées (`r[i]` : rendement de la séance i à la séance i+1)."""
    n = len(r)
    if n < FENETRE:
        return None
    q = fourchettes(r, np.array([n]))[0]
    pct = [(np.exp(x) - 1) * 100 for x in q]
    prix = float(s.iloc[-1])
    res = {"zone_90_pct": [_a(pct[0]), _a(pct[3])], "zone_50_pct": [_a(pct[1]), _a(pct[2])],
           "zone_90_prix": [float(f"{prix * (1 + pct[i] / 100):.5g}") for i in (0, 3)], "zone_50_prix": [float(f"{prix * (1 + pct[i] / 100):.5g}") for i in (1, 2)]}
    fins = np.arange(n - MOIS, FENETRE - 1, -MOIS)
    if len(fins):
        c = np.concatenate([[0.0], np.cumsum(r)])
        vrai, p = c[fins + MOIS] - c[fins], fourchettes(r, fins)
        res["essais"] = int(len(fins))
        res["reussite_90_pct"] = _a(((vrai >= p[:, 0]) & (vrai <= p[:, 3])).mean() * 100, 0)
        res["reussite_50_pct"] = _a(((vrai >= p[:, 1]) & (vrai <= p[:, 2])).mean() * 100, 0)
        res["fiable"] = bool(len(fins) >= ESSAIS_MIN)
    return res


def mesurer(cours: pd.Series) -> dict:
    s = preparer(cours)
    simples = s.pct_change().to_numpy()[1:]
    vol_an = np.std(simples[-250:], ddof=1) * np.sqrt(SEANCES_AN) * 100
    return {"date": s.index[-1].date().isoformat(), "cours": float(f"{s.iloc[-1]:.6g}"), "tendance": tendance(s, vol_an), "volatilite": volatilite(simples),
            "exces": exces(s, vol_an), "fourchette": fourchette(s, np.diff(np.log(s.to_numpy())))}
