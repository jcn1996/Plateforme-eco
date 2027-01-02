"""Largeur du marché : la hausse est-elle partagée ? Fonctions pures."""
from __future__ import annotations

import numpy as np
import pandas as pd

SECTEURS = {"XLK": "Technologie", "XLC": "Communication", "XLY": "Consommation cyclique", "XLP": "Consommation de base", "XLV": "Santé",
            "XLF": "Finance", "XLI": "Industrie", "XLE": "Énergie", "XLB": "Matériaux", "XLU": "Services aux collectivités", "XLRE": "Immobilier"}
MEMBRES_MIN = 100


def part_en_hausse(cours: pd.DataFrame, minimum: int = MEMBRES_MIN) -> pd.Series:
    """% d'actions en hausse à chaque séance (actions cotées la veille et le jour même)."""
    v = cours.diff()
    n = v.notna().sum(axis=1)
    return ((v > 0).sum(axis=1) / n * 100)[n >= minimum].round(1)


def part_au_dessus_mm200(cours: pd.DataFrame, minimum: int = MEMBRES_MIN) -> float | None:
    m = cours.rolling(200, min_periods=190).mean().iloc[-1]
    v = cours.iloc[-1]
    ok = m.notna() & v.notna()
    return round(float((v[ok] > m[ok]).mean() * 100), 1) if ok.sum() >= minimum else None


def variation(s: pd.Series, mois: int) -> float | None:
    s = s.dropna()
    if s.empty or s.index[0] > (depart := s.index[-1] - pd.DateOffset(months=mois)):
        return None
    return round(float((s.iloc[-1] / s[:depart].iloc[-1] - 1) * 100), 1)


def composer(part: pd.Series, mm200: float | None, fonds: pd.DataFrame, membres: int) -> dict:
    """`fonds` : cours ajustés des dividendes de SPY, RSP et des fonds sectoriels."""
    def v(sym, m):
        return variation(fonds[sym], m) if sym in fonds else None
    secteurs = [{"symbole": s, "nom": n, "m1_pct": v(s, 1), "m3_pct": v(s, 3)} for s, n in SECTEURS.items()]
    secteurs = sorted([s for s in secteurs if s["m1_pct"] is not None], key=lambda s: -s["m1_pct"])
    ecarts = {}
    for m in (1, 3, 12):
        a, b = v("SPY", m), v("RSP", m)
        if a is not None and b is not None:
            ecarts[str(m)] = {"spy_pct": a, "rsp_pct": b, "ecart_pt": round(b - a, 1)}
    recente = part.iloc[-20:]
    return {"date": part.index[-1].date().isoformat(), "membres": membres, "hausse_pct": float(part.iloc[-1]), "hausse_moyenne_20_pct": round(float(recente.mean()), 1),
            "mm200_pct": mm200, "historique": [[d.date().isoformat(), float(x)] for d, x in part.iloc[-250:].items()],
            "taille": ecarts, "secteurs": secteurs, "secteurs_en_hausse": sum(1 for s in secteurs if s["m1_pct"] > 0),
            "biais": "Calcul sur les membres actuels du S&P 500 : les sociétés sorties de l'indice manquent, ce qui embellit le passé."}


def fusionner(ancien: list, nouveau: pd.Series) -> pd.Series:
    """Historique enregistré (jusqu'au début des nouvelles données) puis nouvelles données."""
    a = pd.Series({pd.Timestamp(d): float(x) for d, x in ancien}, dtype=float)
    return pd.concat([a[a.index < nouveau.index[0]] if len(a) else a, nouveau]) if len(nouveau) else a


def est_valide(part: pd.Series) -> bool:
    return len(part) > 0 and bool(np.isfinite(part.iloc[-1]))
