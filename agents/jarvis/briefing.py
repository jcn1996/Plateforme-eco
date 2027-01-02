"""
Composition du briefing de Jarvis (fonctions pures : ni réseau, ni fichier).

Chaque carte : {id, type, agent (bulle qui s'illumine), titre, voix (phrases lues et sous-titrées),
faits ([{libelle, texte}] affichés), date_donnee, source, route, disponible}.
Aucun chiffre n'est inventé : il vient d'une sortie d'agent ; absent, la carte le dit.
Les portefeuilles réels ne passent jamais ici : leur carte est calculée sur le téléphone (js/jarvis.js).
"""
from __future__ import annotations

from datetime import date, datetime

from agents.commun.sante import lire_iso

from .ton import situation_baisse

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
# Indicateurs de stress en langage courant (à défaut : nom donné par l'agent risque)
INDICATEURS = {
    "hy_us": "le coût du crédit des entreprises américaines fragiles",
    "hy_eu": "le coût du crédit des entreprises européennes fragiles",
    "ig_us": "le coût du crédit des grandes entreprises américaines",
    "vix": "la nervosité de la Bourse américaine (VIX)",
}


def nombre(x: float, decimales: int = 1) -> str:
    """Nombre à la française : 27 264,4 ; −12,7 (les zéros inutiles sont gardés)."""
    t = f"{abs(round(x, decimales)):,.{decimales}f}".replace(",", "\u202f").replace(".", ",")
    return f"−{t}" if round(x, decimales) < 0 else t


def jour_fr(iso: str | None, annee: bool = False) -> str:
    d = date.fromisoformat(iso[:10])
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]}{f' {d.year}' if annee else ''}"


def phrase(texte: str) -> str:
    t = str(texte).strip()
    return t if t[-1:] in ".!?…" else f"{t}."


def carte(id_: str, type_: str, agent: str, titre: str, voix: list[str], faits=(), date_donnee=None, source="", route=None, disponible=True) -> dict:
    return {"id": id_, "type": type_, "agent": agent, "titre": titre, "voix": [phrase(v) for v in voix],
            "faits": [{"libelle": a, "texte": b} for a, b in faits if b], "date_donnee": date_donnee, "source": source, "route": route,
            "disponible": disponible}


def _age_h(iso: str | None, maintenant: datetime) -> float | None:
    t = lire_iso(iso)
    return None if t is None else (maintenant - t).total_seconds() / 3600


# ------------------------------------------------------------------ Nasdaq

def baisse_depuis_sommet(points: list[tuple[str, float]]) -> dict | None:
    """Écart (%) entre la dernière clôture et la plus haute clôture de la série."""
    points = [(d, float(v)) for d, v in points if v is not None and float(v) > 0]
    if len(points) < 2:
        return None
    sommet = max(points, key=lambda p: p[1])
    fin = points[-1]
    return {"sommet": sommet[1], "date_sommet": sommet[0], "cours": fin[1], "date": fin[0], "debut": points[0][0],
            "baisse_pct": round((fin[1] / sommet[1] - 1) * 100, 1)}


def carte_nasdaq(points: list[tuple[str, float]], complet: bool) -> dict:
    """`complet` : historique complet de l'indice ; sinon, la série d'un an de l'agent marchés."""
    b = baisse_depuis_sommet(points)
    if b is None:
        return carte("nasdaq", "nasdaq", "marches", "Nasdaq 100", ["Baisse du Nasdaq : donnée indisponible aujourd'hui"], disponible=False)
    sommet = "son sommet historique" if complet else "son plus haut sur un an"
    if b["date_sommet"] == b["date"]:
        voix, valeur = f"Le Nasdaq 100 a clôturé à {sommet} le {jour_fr(b['date'])}", "au sommet"
    else:
        valeur = f"{nombre(b['baisse_pct'])} %"
        voix = f"Le Nasdaq 100 est {nombre(abs(b['baisse_pct']))} % sous {sommet} du {jour_fr(b['date_sommet'])}"
    return carte(
        "nasdaq", "nasdaq", "marches", "Nasdaq 100", [voix],
        [("Depuis le sommet", valeur),
         ("Sommet (clôture)", f"{nombre(b['sommet'], 0)} pts, le {jour_fr(b['date_sommet'], True)}"),
         ("Dernière clôture", f"{nombre(b['cours'], 0)} pts, le {jour_fr(b['date'], True)}"),
         ("Attention", None if complet else "Historique complet indisponible aujourd'hui : calcul sur un an seulement.")],
        b["date"], f"Yahoo Finance, clôtures depuis le {jour_fr(b['debut'], True)}") | {"humeur": situation_baisse(b["baisse_pct"])}


# ------------------------------------------------------------------ Précédent, actualités, risque

def carte_precedent(precedents: dict | None = None, maintenant: datetime | None = None, age_max_j: int = 7) -> dict:
    """Première situation active (agents/precedents) : ce qui a suivi, comparé à une période quelconque."""
    d = (precedents or {}).get("donnees") or {}
    absente = lambda t: carte("precedent", "precedent", "backtest", "Précédent historique", [t], date_donnee=d.get("date"), source="Agent précédents historiques", route={"type": "precedents"}, disponible=False)
    if not d.get("date") or (maintenant and (maintenant.date() - date.fromisoformat(d["date"])).days > age_max_j):
        return absente("Précédent historique : donnée indisponible ou trop ancienne")
    s = next((x for x in d.get("situations") or [] if x["cle"] in d.get("actives", [])[:1]), None)
    if s is None:
        return absente("Précédent historique : aucune situation particulière en ce moment")
    cle = next(k for k, x in s["indices"].items() if x["active"])
    x, nom = s["indices"][cle], {"sp500": "S&P 500", "nasdaq": "Nasdaq"}[cle]
    h = x["horizons"]["12"]
    if h.get("mediane_pct") is None:
        return absente(f"Précédent historique : {s['nom']}, aucun cas passé à mesurer")
    q, fiable = h.get("quelconque") or {}, h["fiable"]
    gain = lambda v: f"{'+' if round(v, 1) > 0 else ''}{nombre(v)} %"
    voix = [f"Précédent historique, {s['nom'][0].lower() + s['nom'][1:]} sur le {nom}",
            f"Un an après, la Bourse avait monté dans {nombre(h['hausses_pct'], 0)} % des {h['cas']} cas" + (f", contre {nombre(q['hausses_pct'], 0)} % en temps normal" if q else "")]
    if not fiable:
        voix.append("Peu de cas, donc peu fiable")
    return carte("precedent", "precedent", "backtest", s["nom"], voix,
                 [("Règle", s["regle"]), ("En cours depuis", jour_fr(x["derniere"], True)),
                  ("Un an après", f"{nombre(h['hausses_pct'], 0)} % de hausses, gain médian {gain(h['mediane_pct'])}, pire cas {gain(h['pire_pct'])}"),
                  ("Période quelconque", f"{nombre(q['hausses_pct'], 0)} % de hausses, gain médian {gain(q['mediane_pct'])}" if q else None),
                  ("Fiabilité", f"{h['cas']} cas" + ("" if fiable else " : peu fiable") + ". Probabilités passées, pas une prévision.")],
                 d["date"], "Agent précédents historiques", {"type": "precedents"})


def choisir_actualites(geo: dict | None, maintenant: datetime, cfg: dict) -> list[dict]:
    evts = ((geo or {}).get("donnees") or {}).get("evenements") or []
    bons = []
    for e in evts:
        age = _age_h(e.get("dernier"), maintenant)
        if age is not None and age <= cfg["age_max_h"] and (e.get("gravite") or 0) >= cfg["gravite_min"] and e.get("titre") and e.get("confiance") != "faible":
            bons.append(e)
    bons.sort(key=lambda e: (-(e.get("gravite") or 0), -(e.get("score_selection") or 0)))
    choix = []
    for e in bons:
        # La seconde actualité parle d'autre chose : ni la même catégorie, ni les mêmes pays
        if any(e.get("categorie") == c.get("categorie") or (set(e.get("pays") or []) - {"US"}) & (set(c.get("pays") or []) - {"US"}) for c in choix):
            continue
        choix.append(e)
        if len(choix) == cfg["max"]:
            break
    return choix


def _premier_texte(x) -> str | None:
    x = (x or [None])[0] if isinstance(x, list) else x
    return x.get("texte") if isinstance(x, dict) else x


def cartes_actualites(geo: dict | None, maintenant: datetime, cfg: dict) -> list[dict]:
    choix = choisir_actualites(geo, maintenant, cfg)
    if not choix:
        return [carte("actualite-1", "actualite", "geopolitique", "Actualité", ["Actualités : aucune information récente et fiable"],
                      date_donnee=((geo or {}).get("donnees") or {}).get("date"), source="Agent géopolitique", route={"type": "geopolitique"}, disponible=False)]
    res = []
    for i, e in enumerate(choix):
        n = e.get("sources_independantes")
        sources = [{"titre": s.get("titre"), "url": s["url"]} for s in (e.get("sources") or []) if str(s.get("url", "")).startswith("https://")][:2]
        c = carte(f"actualite-{i + 1}", "actualite", "geopolitique", e["titre"], [("Actualité : " if i == 0 else "Autre actualité : ") + e["titre"]],
                  [("En bref", _premier_texte(e.get("resume"))), ("Scénario contraire", _premier_texte(e.get("contre"))),
                   ("Gravité", f"{e['gravite']} sur 5" + (f" · {n} sources indépendantes" if n else ""))],
                  e["dernier"][:10], "Agent géopolitique", {"type": "geopolitique"})
        c["liens"] = sources
        res.append(c)
    return res


def carte_risque(risque: dict | None, maintenant: datetime, cfg: dict) -> dict:
    d = (risque or {}).get("donnees") or {}
    m = d.get("mondial") or {}
    age = _age_h(((risque or {}).get("meta") or {}).get("genere_le"), maintenant)
    if m.get("score") is None or age is None or age > cfg["age_max_h"]:
        return carte("risque", "risque", "risque", "Risque du jour", ["Risque du jour : donnée indisponible ou trop ancienne"],
                     date_donnee=m.get("date_donnees"), source="Agent risque", route={"type": "risque"}, disponible=False)
    voix = [f"Risque du jour : palier {m['palier']}, stress financier à {nombre(m['score'], 0)} sur 100"]
    p = (m.get("principaux") or [None])[0]
    tension = None
    if p and p.get("percentile") is not None:
        ind = next((i for i in d.get("indicateurs") or [] if i.get("cle") == p["cle"]), {})
        ans = ind.get("historique_annees")
        nom = INDICATEURS.get(p["cle"], p["nom"])
        tension = f"{nom[0].upper() + nom[1:]} : plus tendu que {nombre(p['percentile'], 0)} % du temps" + (f" sur {nombre(ans, 0)} ans" if ans else "")
        voix.append(f"Point de tension : {tension[0].lower() + tension[1:]}".replace(" : plus tendu", ", plus tendu"))
    return carte("risque", "risque", "risque", "Risque du jour", voix,
                 [("Palier", f"{m['palier']} · {nombre(m['score'], 0)}/100"), ("Point de tension", tension), ("Scénario contraire", _premier_texte(m.get("contre")))],
                 m.get("date_donnees"), "Agent risque", {"type": "risque"}) | {"humeur": str(m["palier"]).lower()}


# ------------------------------------------------------------------ Assemblage

def compter_mots(cartes: list[dict]) -> int:
    return sum(len(v.split()) for c in cartes for v in c["voix"])


def composer(nasdaq: dict, actions: list[dict], fonds: list[dict], actualites: list[dict], risque: dict, mots_max: int, precedent: dict | None = None) -> tuple[list[dict], list[str]]:
    """Ordre du briefing (les portefeuilles, calculés sur le téléphone, passent avant). Trop long : on retire la seconde
    actualité, puis les dernières actions, puis le second fonds ; ce qui est retiré est indiqué."""
    actions, fonds, actualites, retires = list(actions), list(fonds), list(actualites), []
    def tout():
        return [nasdaq, *actions, *fonds, precedent or carte_precedent(), *actualites, risque]
    while compter_mots(tout()) > mots_max:
        groupe = next((g for g in (actualites, actions, fonds) if len(g) > 1), None)
        if groupe is None:
            break
        retires.append(groupe.pop()["titre"])
    return tout(), retires
