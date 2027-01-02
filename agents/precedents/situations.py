"""
Les 32 situations (regles.md, fixées avant les résultats). Fonctions pures.

Chaque règle reçoit un contexte et renvoie les séances de déclenchement, dans l'ordre. Une séance n'est renvoyée que si tout
ce qu'elle utilise est connu à sa clôture : couper les données à une date ne change aucun déclenchement antérieur (test).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

FAMILLES = {"chutes": "Chutes et rebonds", "elans": "Séries et élans", "calendrier": "Calendrier", "peur": "Peur et largeur", "economie": "Économie"}


@dataclass
class Contexte:
    """Séries datées. `cours` : clôtures de l'indice étudié ; les autres peuvent manquer (None)."""
    cours: pd.Series
    vix: pd.Series | None = None
    largeur: pd.Series | None = None      # % d'actions en hausse, par séance
    taux: pd.Series | None = None         # taux directeur (haut de la fourchette), quotidien
    courbe: pd.Series | None = None       # 10 ans − 3 mois, moyenne mensuelle datée du 1er du mois
    chomage: pd.Series | None = None      # mensuel, daté du 1er du mois
    petrole: pd.Series | None = None      # mensuel, daté du 1er du mois


@dataclass
class Situation:
    cle: str
    famille: str
    nom: str
    regle: str
    declenche: Callable[[Contexte], list]
    source: str | None = None             # série du contexte indispensable (None : l'indice seul)
    parametres: dict = field(default_factory=dict)


# ------------------------------------------------------------------ outils

def _seance(cours: pd.Series, jour: pd.Timestamp):
    """Première séance à partir de `jour`, ou None si elle n'a pas encore eu lieu."""
    i = cours.index.searchsorted(jour)
    return cours.index[i] if i < len(cours) else None


def _front(niveau: pd.Series, entre, sort) -> list:
    """Dates où `entre` devient vrai, une fois réarmé par `sort`."""
    res, arme = [], True
    for d, v in niveau.items():
        if arme and entre(v):
            res.append(d)
            arme = False
        elif not arme and sort(v):
            arme = True
    return res


def _periodes_finies(cours: pd.Series, freq: str) -> pd.Series:
    """Rendement (%) des mois ou trimestres terminés, daté de la première séance de la période suivante."""
    p = cours.index.to_period(freq)
    fins = cours.groupby(p).last()
    debuts = pd.Series(cours.index, index=p).groupby(level=0).first()
    r = (fins / fins.shift(1) - 1).round(9) * 100
    # Première période : souvent incomplète, pas de rendement ; dernière période : pas encore terminée
    return pd.Series(r.values[1:-1], index=pd.DatetimeIndex(debuts.values[2:]), dtype=float)


def _mensuel(cours: pd.Series, serie: pd.Series, entre, sort, jour_publication: int = 1) -> list:
    """Série mensuelle datée du 1er du mois M, connue à partir du `jour_publication` du mois M+1."""
    connus = [(_seance(cours, d + pd.DateOffset(months=1) + pd.Timedelta(days=jour_publication - 1)), v) for d, v in serie.items()]
    connus = [(d, v) for d, v in connus if d is not None]
    return _front(pd.Series([v for _, v in connus], index=[d for d, _ in connus], dtype=float), entre, sort)


def plus_haut_12m(cours: pd.Series) -> pd.Series:
    return cours.rolling("365D").max()


# ------------------------------------------------------------------ 1. chutes et rebonds

def chute(ctx: Contexte, seuil: float) -> list:
    return _front((ctx.cours / plus_haut_12m(ctx.cours) - 1).round(9), lambda x: x <= -seuil / 100, lambda x: x >= 0)


def rebond(ctx: Contexte, seuil: float) -> list:
    res, creux, fini = [], None, False
    for (d, v), haut in zip(ctx.cours.items(), plus_haut_12m(ctx.cours)):
        if v >= haut:
            creux, fini = None, False
        elif creux is None and not fini and round(v / haut - 1, 9) <= -seuil / 100:
            creux = v
        elif creux is not None:
            creux = min(creux, v)
            if round(v / creux - 1, 9) >= seuil / 100:
                res.append(d)
                creux, fini = None, True
    return res


def periode(ctx: Contexte, freq: str, seuil: float) -> list:
    r = _periodes_finies(ctx.cours, freq)
    return list(r.index[r <= seuil] if seuil < 0 else r.index[r >= seuil])


def seance(ctx: Contexte, seuil: float) -> list:
    r = ctx.cours.pct_change().round(9) * 100
    return list(r.index[r <= seuil])


# ------------------------------------------------------------------ 2. séries et élans

def serie_mois(ctx: Contexte, n: int, hausse: bool) -> list:
    res, k = [], 0
    for d, r in _periodes_finies(ctx.cours, "M").items():
        k = k + 1 if (r > 0) == hausse and r != 0 else 0
        if k == n:
            res.append(d)
    return res


def record(ctx: Contexte) -> list:
    res, haut, dernier = [], -np.inf, None
    for d, v in ctx.cours.items():
        if v > haut:
            if dernier is not None and (d - dernier).days >= 365:
                res.append(d)
            haut, dernier = v, d
    return res


def moyenne_200(ctx: Contexte, dessus: bool, seances: int = 120) -> list:
    m = ctx.cours.rolling(200).mean()
    res, k = [], 0
    for d, v, x in zip(ctx.cours.index, ctx.cours, m):
        if np.isnan(x):
            continue
        cote = v > x
        if cote == dessus:
            if k >= seances:
                res.append(d)
            k = 0
        else:
            k += 1
    return res


# ------------------------------------------------------------------ 3. calendrier

def _annees(cours: pd.Series) -> range:
    """Années dont le début est observé (la première année de la série ne l'est pas)."""
    return range(cours.index[0].year + 1, cours.index[-1].year + 1)


def debut_mois(ctx: Contexte, mois: int) -> list:
    dates = [_seance(ctx.cours, pd.Timestamp(a, mois, 1)) for a in range(ctx.cours.index[0].year, ctx.cours.index[-1].year + 1)
             if pd.Timestamp(a, mois, 1) > ctx.cours.index[0]]
    return [d for d in dates if d is not None]


def annee_mandat(ctx: Contexte, rang: int) -> list:
    """rang 1 : année qui suit l'élection (2025, 2021…) ; rang 4 : année d'élection (2024, 2020…)."""
    return [d for a in _annees(ctx.cours) if a % 4 == rang % 4 and (d := _seance(ctx.cours, pd.Timestamp(a, 1, 1))) is not None]


def cinq_jours(ctx: Contexte, hausse: bool) -> list:
    res = []
    for a in _annees(ctx.cours):
        i = ctx.cours.index.searchsorted(pd.Timestamp(a, 1, 1))
        if i + 4 < len(ctx.cours) and (ctx.cours.iloc[i + 4] > ctx.cours.iloc[i - 1]) == hausse:
            res.append(ctx.cours.index[i + 4])
    return res


# ------------------------------------------------------------------ 4. peur et largeur

def _sur_seances(ctx: Contexte, serie: pd.Series) -> pd.Series:
    return serie[serie.index.isin(ctx.cours.index)]


def vix_haut(ctx: Contexte, seuil: float) -> list:
    return _front(_sur_seances(ctx, ctx.vix), lambda x: x >= seuil, lambda x: x < 20)


def vix_reflux(ctx: Contexte) -> list:
    res, haut = [], False
    for d, v in _sur_seances(ctx, ctx.vix).items():
        if v >= 30:
            haut = True
        elif haut and v < 20:
            res.append(d)
            haut = False
    return res


def largeur_90(ctx: Contexte) -> list:
    s = _sur_seances(ctx, ctx.largeur)
    return list(s.index[s >= 90])


# ------------------------------------------------------------------ 5. économie

def premiere_baisse_taux(ctx: Contexte) -> list:
    t = ctx.taux
    baisses = list(t.index[t.diff() < 0])
    res = [d for i, d in enumerate(baisses) if (d - (baisses[i - 1] if i else t.index[0])).days >= 365]
    return [s for d in res if (s := _seance(ctx.cours, d)) is not None]


def courbe_inversee(ctx: Contexte) -> list:
    res, k = [], 0
    for d, v in ctx.courbe.items():
        if v < 0:
            if k >= 12:
                res.append(d)
            k = 0
        else:
            k += 1
    return [s for d in res if (s := _seance(ctx.cours, d + pd.DateOffset(months=1))) is not None]


def chomage_monte(ctx: Contexte) -> list:
    m = ctx.chomage.rolling(3).mean()
    return _mensuel(ctx.cours, (m - m.shift(1).rolling(12).min()).dropna().round(4), lambda x: x >= 0.5, lambda x: x < 0.1, 10)


def choc_petrolier(ctx: Contexte) -> list:
    return _mensuel(ctx.cours, ((ctx.petrole / ctx.petrole.shift(12) - 1) * 100).dropna(), lambda x: x >= 50, lambda x: x < 25)


# ------------------------------------------------------------------ liste

def _s(cle, famille, nom, regle, f, source=None, **p):
    return Situation(cle, famille, nom, regle, lambda ctx: f(ctx, **p), source, p)


SITUATIONS = [
    _s("chute_10", "chutes", "Baisse de 10 %", "L'indice passe 10 % sous son plus haut des 12 derniers mois.", chute, seuil=10),
    _s("chute_20", "chutes", "Baisse de 20 %", "L'indice passe 20 % sous son plus haut des 12 derniers mois.", chute, seuil=20),
    _s("rebond_10", "chutes", "Rebond de 10 %", "Après une baisse d'au moins 10 %, l'indice remonte de 10 % depuis son point bas.", rebond, seuil=10),
    _s("rebond_20", "chutes", "Rebond de 20 %", "Après une baisse d'au moins 20 %, l'indice remonte de 20 % depuis son point bas.", rebond, seuil=20),
    _s("mois_5", "chutes", "Mois en baisse de 5 %", "Le mois terminé perd 5 % ou plus.", periode, freq="M", seuil=-5),
    _s("mois_10", "chutes", "Mois en baisse de 10 %", "Le mois terminé perd 10 % ou plus.", periode, freq="M", seuil=-10),
    _s("seance_4", "chutes", "Séance à −4 %", "L'indice perd 4 % ou plus en une séance.", seance, seuil=-4),
    _s("hausse_5_mois", "elans", "5 mois de hausse d'affilée", "Cinquième mois de hausse consécutif.", serie_mois, n=5, hausse=True),
    _s("baisse_3_mois", "elans", "3 mois de baisse d'affilée", "Troisième mois de baisse consécutif.", serie_mois, n=3, hausse=False),
    _s("trimestre_plus_10", "elans", "Trimestre à +10 %", "Le trimestre terminé gagne 10 % ou plus.", periode, freq="Q", seuil=10),
    _s("trimestre_moins_10", "elans", "Trimestre à −10 %", "Le trimestre terminé perd 10 % ou plus.", periode, freq="Q", seuil=-10),
    _s("record", "elans", "Record après un an d'attente", "Premier record historique depuis au moins 12 mois.", record),
    _s("mm200_dessus", "elans", "Retour au-dessus de la tendance", "L'indice repasse au-dessus de sa moyenne 200 jours après au moins 120 séances en dessous.", moyenne_200, dessus=True),
    _s("mm200_dessous", "elans", "Passage sous la tendance", "L'indice passe sous sa moyenne 200 jours après au moins 120 séances au-dessus.", moyenne_200, dessus=False),
    _s("janvier", "calendrier", "Début janvier", "Première séance de janvier.", debut_mois, mois=1),
    _s("mai", "calendrier", "Début mai", "Première séance de mai.", debut_mois, mois=5),
    _s("septembre", "calendrier", "Début septembre", "Première séance de septembre.", debut_mois, mois=9),
    _s("novembre", "calendrier", "Début novembre", "Première séance de novembre.", debut_mois, mois=11),
    _s("mandat_1", "calendrier", "1re année du mandat américain", "Première séance de l'année qui suit l'élection présidentielle.", annee_mandat, rang=1),
    _s("mandat_2", "calendrier", "2e année du mandat américain", "Première séance de la 2e année du mandat présidentiel.", annee_mandat, rang=2),
    _s("mandat_3", "calendrier", "3e année du mandat américain", "Première séance de la 3e année du mandat présidentiel.", annee_mandat, rang=3),
    _s("mandat_4", "calendrier", "Année d'élection américaine", "Première séance de l'année de l'élection présidentielle.", annee_mandat, rang=4),
    _s("janvier_5_hausse", "calendrier", "Cinq premiers jours de janvier en hausse", "L'indice monte sur les 5 premières séances de l'année.", cinq_jours, hausse=True),
    _s("janvier_5_baisse", "calendrier", "Cinq premiers jours de janvier en baisse", "L'indice baisse sur les 5 premières séances de l'année.", cinq_jours, hausse=False),
    _s("vix_30", "peur", "Peur élevée (VIX à 30)", "Le VIX clôture à 30 ou plus.", vix_haut, "vix", seuil=30),
    _s("vix_40", "peur", "Panique (VIX à 40)", "Le VIX clôture à 40 ou plus.", vix_haut, "vix", seuil=40),
    _s("vix_reflux", "peur", "La peur retombe", "Le VIX revient sous 20 après avoir atteint 30.", vix_reflux, "vix"),
    _s("largeur_90", "peur", "90 % des actions en hausse", "Au moins 90 % des actions du S&P 500 montent le même jour.", largeur_90, "largeur"),
    _s("baisse_taux", "economie", "Première baisse des taux américains", "La banque centrale américaine baisse son taux, pour la première fois depuis au moins 12 mois.", premiere_baisse_taux, "taux"),
    _s("courbe_inversee", "economie", "Courbe des taux inversée", "Le taux américain à 10 ans passe sous le taux à 3 mois, pour la première fois depuis 12 mois.", courbe_inversee, "courbe"),
    _s("chomage", "economie", "Chômage américain en hausse", "La moyenne 3 mois du chômage dépasse d'au moins 0,5 point son plus bas des 12 mois précédents.", chomage_monte, "chomage"),
    _s("petrole", "economie", "Choc pétrolier", "Le pétrole WTI gagne 50 % ou plus en 12 mois.", choc_petrolier, "petrole"),
]


def episodes(declenchements: list, mois: int = 12) -> list:
    """Un épisode ne compte qu'une fois : au moins `mois` mois entre deux cas retenus."""
    res = []
    for d in sorted(set(declenchements)):
        if not res or d >= res[-1] + pd.DateOffset(months=mois):
            res.append(d)
    return res
