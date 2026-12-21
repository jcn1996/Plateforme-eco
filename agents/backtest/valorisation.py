"""
Valorisation historique au backtest (lot entreprises) : seule et combinée au momentum. POIDS DE 0 : mesurée à part (section
« nouveaux_signaux » → « valorisation_historique »), jamais candidate aux combinaisons, à l'entretien ni au recalibrage
(méthode du chef d'orchestre et du trader gelée jusqu'à fin février 2027).

Données « telles qu'elles étaient connues » : à chaque fin de mois, PER et VE/EBITDA calculés par l'agent entreprises
(analyse.mesures) avec la capitalisation du jour et les comptes SEC déjà déposés (entreprises.py). Moyenne historique =
moyenne des PER (et VE/EBITDA) de fin de mois des 60 mois PRÉCÉDENTS (36 au minimum) : même idée que l'agent (moyenne sur
5 exercices, 3 au minimum), mesurée chaque mois faute de pouvoir rejouer les seuls exercices clos. Écart historique =
moyenne des écarts du PER et du VE/EBITDA à leur moyenne ; écart au secteur = moyenne de per_secteur et ev_ebitda_secteur
(médianes du secteur parmi les sociétés notées ce mois-là).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import combinaisons as CB
from . import reference as RF
from .signaux_achat import masque_momentum

LIBELLE = "Valorisation historique (décote du PER et du VE/EBITDA sur leur moyenne de 5 ans)"


def _moyenne(*panneaux: pd.DataFrame) -> pd.DataFrame:
    """Moyenne des panneaux disponibles, case par case (NaN si aucun)."""
    pile = np.stack([p.to_numpy(dtype=float) for p in panneaux])
    with np.errstate(invalid="ignore"):
        n = np.sum(~np.isnan(pile), axis=0)
        s = np.nansum(pile, axis=0)
        out = np.where(n > 0, s / np.where(n > 0, n, 1), np.nan)
    return pd.DataFrame(out, index=panneaux[0].index, columns=panneaux[0].columns)


def ecart_historique(multiple: pd.DataFrame, mois_max: int = 60, mois_min: int = 36) -> pd.DataFrame:
    """Écart (%) du multiple à sa moyenne des `mois_max` mois précédents (au moins `mois_min` valeurs)."""
    moyenne = multiple.shift(1).rolling(mois_max, min_periods=mois_min).mean()
    return (multiple / moyenne - 1) * 100


def panneaux(lot: dict, cfg_vh: dict) -> dict[str, pd.DataFrame]:
    v = lot["valorisation"]
    mx, mn = cfg_vh["annees_max"] * 12, cfg_vh["annees_min"] * 12
    per = v["per"].where((v["per"] > 0) & (v["per"] <= cfg_vh["per_max"]))
    ev = v["ev_ebitda"].where((v["ev_ebitda"] > 0) & (v["ev_ebitda"] <= cfg_vh["ev_ebitda_max"]))
    hist = _moyenne(ecart_historique(per, mx, mn), ecart_historique(ev, mx, mn))
    sect = _moyenne(v["per_secteur"], v["ev_ebitda_secteur"])
    return {"historique": hist, "secteur": sect}


def tester(lot: dict, cfg_bt: dict, cfg_vh: dict, cfg_filtre: dict, analyser, sep) -> dict:
    """Le signal seul (mesures habituelles : décote = −écart historique) et les règles de l'écran « Signaux d'achat
    forts », seules et combinées au momentum 12-1 (meilleurs 30 %) ; correction de Holm sur ces essais."""
    prix, retenues = lot["prix"], lot.get("retenues")
    p = panneaux(lot, cfg_vh)
    hist, sect = p["historique"].reindex_like(prix), p["secteur"].reindex_like(prix)
    if retenues is not None:
        garde = retenues.reindex_like(prix).fillna(False).astype(bool)
        hist, sect = hist.where(garde), sect.where(garde)
    res = analyser({"valorisation_historique": -hist})
    for k in res:
        res[k]["libelle"] = LIBELLE
    seuil = cfg_filtre["seuil_tendue_pct"]
    regles = {"sous_moyenne": (hist < 0).fillna(False),
              "attractive": ((hist < 0) & (sect < 0)).fillna(False),
              "non_exclue": ~((hist > seuil) & (sect > seuil)).fillna(False)}
    mom = masque_momentum(prix, retenues, cfg_bt["combinaisons"]["seuil_percentile"])
    indice_r = RF.indice_mensuel(prix, lot.get("indice"))
    momentum_r = (lot.get("reference") or {}).get("serie")
    frais = cfg_bt["frais"]["entreprises"]
    combos = [["sous_moyenne"], ["attractive"], ["sous_moyenne", "momentum"], ["attractive", "momentum"], ["non_exclue", "momentum"]]
    essais = []
    for combo in combos:
        m = None
        for k in combo:
            x = mom if k == "momentum" else regles[k]
            m = x if m is None else (m & x)
        if retenues is not None:
            m = m & retenues.reindex_like(m).fillna(False).astype(bool)
        ev = CB.evaluer(m.astype(bool), prix, lot.get("indice"), indice_r, momentum_r, frais, sep)
        essais.append({"signaux": combo, "ev": ev, "t_app": ev["comparaison"].get("apprentissage", {}).get("t_vs_indice")})
    libelles = {"momentum": "Momentum 12-1 (meilleurs 30 %)",
                "sous_moyenne": "PER et VE/EBITDA sous leur moyenne de 5 ans",
                "attractive": "Valorisation attractive (sous le secteur et sous la moyenne de 5 ans)",
                "non_exclue": f"Hors valorisation excessive (pas à la fois > {seuil:.0f} % au-dessus du secteur et de la moyenne de 5 ans)"}
    jugees = CB.juger(essais, cfg_bt["combinaisons"]["alpha"], libelles)
    couverture = float(hist.notna().any(axis=0).mean() * 100) if hist.size else 0.0
    return {"signaux": res, "regles": jugees, "couverture_pct": round(couverture, 0),
            "comparaison_filtre": "« Hors valorisation excessive + momentum » se lit face au « momentum seul » (référence) : "
                                  "le filtre de l'écran apporte-t-il quelque chose au momentum ?",
            "regle": "moyenne des 60 mois précédents (36 au minimum) des PER et VE/EBITDA de fin de mois, connus à la date ; "
                     "panier équipondéré, mensuel, frais compris ; correction de Holm sur les essais"}
