"""
Nouveaux signaux d'achat de l'agent entreprises au backtest (consigne n° 13) : surprise sur les résultats et proximité du
plus haut sur 52 semaines, seuls et combinés au momentum. La vente à découvert est « non testable » (config.json →
non_testables) : elle ne sert que de filtre d'exclusion dans l'écran « Signaux d'achat forts ».

Ces signaux ont un POIDS DE 0 : ils sont mesurés à part (section « nouveaux_signaux » du lot entreprises) et n'entrent ni
dans les combinaisons candidates, ni dans l'entretien des combinaisons du chef d'orchestre, ni dans la proposition de
pondérations (méthode gelée jusqu'à fin février 2027). Seuils : agents/entreprises/config.json → signaux_achat (mêmes
réglages que l'agent).

Données « telles qu'elles étaient connues » :
- surprise : dates de publication des résultats, BPA publié et estimation moyenne (Yahoo Finance, calendrier des résultats,
  depuis 2002 environ). Une publication n'est lue qu'à partir du lendemain (résultats souvent publiés après la clôture) ;
  à une fin de mois t, la dernière surprise publiée depuis moins de `age_max_jours` jours, bornée à ±50 % ; sinon pas de
  valeur (la société n'est pas classée ce mois-là) ;
- plus haut : clôture ajustée de fin de mois rapportée à la plus haute clôture ajustée des 365 jours précédents.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import combinaisons as CB
from . import reference as RF
from . import stats as S

LIBELLES = {"surprise_resultats": "Surprise sur les résultats (dernière, moins de 60 jours)",
            "plus_haut_52s": "Proximité du plus haut sur 52 semaines"}


def panneau_plus_haut(quotidien: pd.DataFrame, mois: pd.DatetimeIndex) -> pd.DataFrame:
    """Cours de fin de mois / plus haute clôture des 365 jours précédents (× 100)."""
    q = quotidien.sort_index()
    haut = q.rolling("365D", min_periods=150).max()
    der = q.reindex(mois, method="ffill")
    return (der / haut.reindex(mois, method="ffill") * 100).where(der.notna())


def panneau_surprise(publications: dict[str, list], mois: pd.DatetimeIndex, tickers: list[str], age_max_jours: int,
                     delai_jours: int = 1) -> pd.DataFrame:
    """publications : {ticker: [(date de publication 'AAAA-MM-JJ', surprise en %), …]} → dernière surprise connue à chaque
    fin de mois, publiée depuis moins de `age_max_jours` jours (bornée à ±50 %)."""
    out = pd.DataFrame(np.nan, index=mois, columns=tickers)
    for t in tickers:
        pts = sorted((pd.Timestamp(d) + pd.Timedelta(days=delai_jours), float(v)) for d, v in publications.get(t) or []
                     if v is not None and not pd.isna(v))
        if not pts:
            continue
        connues = [d for d, _ in pts]
        for i, m in enumerate(mois):
            k = int(np.searchsorted(connues, m, side="right")) - 1
            if k < 0:
                continue
            d, v = pts[k]
            if (m - d).days + delai_jours < age_max_jours:
                out.iat[i, out.columns.get_loc(t)] = max(-50.0, min(50.0, v))
    return out


def masque_momentum(prix: pd.DataFrame, retenues: pd.DataFrame | None, seuil_percentile: float) -> pd.DataFrame:
    """Meilleurs 30 % du momentum 12 mois hors dernier mois (règle des combinaisons du backtest)."""
    mom = RF.momentum_12_1(prix)
    if retenues is not None:
        mom = mom.where(retenues.reindex_like(mom).fillna(False).astype(bool))
    return ((S.percentile_transversal(mom) > seuil_percentile) & mom.notna()).fillna(False)


def tester(lot: dict, publications: dict[str, list] | None, cfg_bt: dict, cfg_sa: dict, analyser, sep) -> dict:
    """Mesures habituelles de chaque signal (IC, paniers, verdict) et règles de l'écran, seules et combinées au momentum.
    `analyser(signaux)` : fonction d'analyse du lot (mêmes horizons, frais et verdicts que les autres signaux)."""
    prix, retenues = lot["prix"], lot.get("retenues")
    signaux = {"plus_haut_52s": panneau_plus_haut(lot["quotidien"], prix.index).reindex(columns=prix.columns)}
    couverture = None
    if publications:
        signaux["surprise_resultats"] = panneau_surprise(publications, prix.index, list(prix.columns), cfg_sa["surprise"]["age_max_jours"])
        couverture = sum(1 for t in prix.columns if publications.get(t))
    if retenues is not None:
        signaux = {k: v.where(retenues.reindex_like(v).fillna(False).astype(bool)) for k, v in signaux.items()}
    res = analyser(signaux)
    for k in res:
        res[k]["libelle"] = LIBELLES[k]
    # Règles de l'écran : seuils de l'agent, seules et combinées au momentum (meilleurs 30 %)
    seuil_mom = cfg_bt["combinaisons"]["seuil_percentile"]
    regles = {"plus_haut_52s": signaux["plus_haut_52s"] > cfg_sa["plus_haut_52s"]["seuil_pct"]}
    if "surprise_resultats" in signaux:
        regles["surprise_resultats"] = signaux["surprise_resultats"] > cfg_sa["surprise"]["seuil_pct"]
    mom = masque_momentum(prix, retenues, seuil_mom)
    essais = []
    indice_r = RF.indice_mensuel(prix, lot.get("indice"))
    momentum_r = (lot.get("reference") or {}).get("serie")
    frais = cfg_bt["frais"]["entreprises"]
    combos = [[k] for k in regles] + [[k, "momentum"] for k in regles]
    if len(regles) == 2:
        combos.append(["surprise_resultats", "plus_haut_52s", "momentum"])
    for combo in combos:
        m = None
        for k in combo:
            x = mom if k == "momentum" else regles[k].fillna(False)
            m = x if m is None else (m & x)
        ev = CB.evaluer(m.astype(bool), prix, lot.get("indice"), indice_r, momentum_r, frais, sep)
        app = ev["comparaison"].get("apprentissage", {})
        essais.append({"signaux": combo, "ev": ev, "t_app": app.get("t_vs_indice")})
    libelles = {"momentum": "Momentum 12-1 (meilleurs 30 %)",
                "plus_haut_52s": f"Plus haut sur 52 semaines (> {cfg_sa['plus_haut_52s']['seuil_pct']:.0f} %)",
                "surprise_resultats": f"Surprise > +{cfg_sa['surprise']['seuil_pct']:.0f} % (moins de {cfg_sa['surprise']['age_max_jours']} jours)"}
    jugees = CB.juger(essais, cfg_bt["combinaisons"]["alpha"], libelles)
    return {"signaux": res, "regles": jugees,
            "couverture_surprises": {"societes_avec_historique": couverture, "societes": int(prix.shape[1])} if publications else None,
            "surprise_testee": "surprise_resultats" in signaux,
            "mention": "Poids de 0 : mesurés à part, hors combinaisons candidates, entretien des combinaisons et recalibrage "
                       "(méthode du chef d'orchestre et du trader gelée jusqu'à fin février 2027).",
            "regle": "règles de l'écran « Signaux d'achat forts » (seuils de l'agent entreprises), seules et combinées au momentum "
                     "12-1 (meilleurs 30 %) ; panier équipondéré, mensuel, frais compris ; correction de Holm sur les essais"}
