"""Séries de cours compactes pour les graphiques de secours de l'appli (Lightweight Charts).

Quand le widget gratuit de TradingView ne peut pas afficher un symbole (ou en mode ⚡), l'appli
trace un graphique simple à partir de ces séries, déjà récupérées par les agents :
[[date ISO, clôture], …] sur environ un an.
"""
from __future__ import annotations

from datetime import date, timedelta


def _jour(d) -> date:
    if isinstance(d, date):
        return d
    return date.fromisoformat(str(d)[:10])


def serie_graphique(points, jours: int = 372, hebdo: bool = False, decimales: int = 4) -> list[list]:
    """Points [(date, clôture, …)] → [[\"AAAA-MM-JJ\", clôture]] sur les `jours` derniers jours.
    hebdo=True ne garde que la dernière clôture de chaque semaine (fiches des entreprises : ~53 points)."""
    propres = []
    for p in points or []:
        try:
            c = float(p[1])
        except (TypeError, ValueError, IndexError):
            continue
        if c != c or c <= 0:  # NaN ou valeur aberrante
            continue
        propres.append((_jour(p[0]), c))
    if not propres:
        return []
    propres.sort()
    debut = propres[-1][0] - timedelta(days=jours)
    propres = [p for p in propres if p[0] >= debut]
    if hebdo:
        par_semaine = {}
        for d, c in propres:
            par_semaine[d.isocalendar()[:2]] = (d, c)  # la dernière séance de la semaine l'emporte
        propres = sorted(par_semaine.values())
    return [[d.isoformat(), round(c, decimales)] for d, c in propres]


def filtrer_ancrage(serie, devise: dict | None):
    """Retire d'une série de change Yahoo les cotations impossibles pour une devise ancrée au dollar.

    `devise` est le bloc « devise » de la config de l'agent pays ; s'il contient
    « ancrage » : {"parite": 3.75, "tolerance_pct": 2}, tout point éloigné de plus de tolerance_pct %
    de la parité (unités de devise pour 1 dollar) est une erreur de cotation et est écarté.
    Cas réel (07/12/2026) : SAR=X publié vers 3,86 au lieu de 3,75 → −3 % « sur 3 mois » pour un riyal ancré.
    Renvoie (série filtrée, nombre de points retirés)."""
    anc = (devise or {}).get("ancrage")
    if not serie or not anc:
        return serie, 0
    parite, tol = float(anc["parite"]), float(anc.get("tolerance_pct", 2)) / 100
    garde = [pt for pt in serie if pt[1] and abs(float(pt[1]) / parite - 1) <= tol]
    return garde, len(serie) - len(garde)
