"""
Composition du briefing de Jarvis (fonctions pures : ni réseau, ni fichier).

Chaque carte : {id, type, agent (bulle qui s'illumine), titre, voix (phrases lues et sous-titrées),
faits ([{libelle, texte}] affichés), date_donnee, source, route, disponible}.
Aucun chiffre n'est inventé : il vient d'une sortie d'agent ; absent, la carte le dit.
Les portefeuilles réels ne passent jamais ici : leur carte est calculée sur le téléphone (js/jarvis.js).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from agents.commun.sante import lire_iso

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
CATEGORIES = ("entreprises", "matieres", "pays")  # de la liste du chef : mêmes clés que les bulles et les points d'entrée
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
        b["date"], f"Yahoo Finance, clôtures depuis le {jour_fr(b['debut'], True)}")


# ------------------------------------------------------------------ Signaux du chef d'orchestre

def _point_entree(ligne: dict, points: dict) -> dict | None:
    groupe = points.get(ligne.get("categorie")) or {}
    return groupe.get(ligne.get("cle")) or groupe.get(ligne.get("ticker"))


def signaux_solides(chef: dict | None, anticipation: dict | None, maintenant: datetime, cfg: dict) -> tuple[list[dict], str | None]:
    """Lignes de la liste du chef d'orchestre à conviction forte, sans alerte de sortie, dont le point d'entrée (agent
    anticipation) est favorable et récent. Renvoie (lignes, raison si les données ne permettent pas de conclure)."""
    d = (chef or {}).get("donnees") or {}
    age = _age_h(((chef or {}).get("meta") or {}).get("genere_le"), maintenant)
    lignes = (d.get("liste") or {}).get("lignes")
    if lignes is None or age is None or age > cfg["age_max_chef_h"]:
        return [], "sélections du chef d'orchestre absentes ou trop anciennes"
    points = ((anticipation or {}).get("donnees") or {}).get("points_entree")
    if not points:
        return [], "points d'entrée de l'agent anticipation indisponibles"
    limite = (maintenant.date() - timedelta(days=cfg["age_max_cours_j"])).isoformat()
    res, perimes, examines = [], 0, 0
    for li in lignes:
        if li.get("conviction") != cfg["conviction"] or li.get("alerte_sortie"):
            continue
        pe = _point_entree(li, points)
        if not pe:
            continue
        examines += 1
        if str((pe.get("mesures") or {}).get("date") or "") < limite:
            perimes += 1
            continue
        if pe.get("statut") in cfg["statuts_favorables"]:
            res.append({"ligne": li, "entree": pe})
    if examines and perimes == examines:
        return [], "cours des points d'entrée trop anciens"
    rang = {s: i for i, s in enumerate(cfg["statuts_favorables"])}
    res.sort(key=lambda x: (rang[x["entree"]["statut"]], -(x["ligne"].get("score_selection") or 0)))
    return res[:cfg["max"]], None


def _backtest(ligne: dict) -> str | None:
    """Résultat au backtest des combinaisons qui retiennent la ligne (None s'il n'est pas publié)."""
    v = [b for b in ligne.get("backtest") or [] if isinstance(b, dict) and b.get("ecart_indice_pct") is not None]
    if not v:
        return None
    return " ; ".join(f"{b['combinaison']} : {'+' if b['ecart_indice_pct'] > 0 else ''}{nombre(b['ecart_indice_pct'])} pt par an contre l'indice" for b in v)


def carte_signal(s: dict, rang: int) -> dict:
    li, pe = s["ligne"], s["entree"]
    fiche = li.get("fiche") or {}
    pour, contre = (fiche.get("pour") or [None])[0], (fiche.get("contre") or [None])[0]
    m = pe.get("mesures") or {}
    ecart = m.get("ecart_mm200_pct")
    if pe["statut"] == "Délaissé à surveiller":
        entree = "à surveiller" + (f", encore {nombre(abs(ecart), 0)} % sous sa moyenne à 200 jours" if ecart is not None else "")
    else:
        entree = pe["statut"][0].lower() + pe["statut"][1:]
    voix = [f"{li['nom']} : {entree}"]
    voix.append(f"Pour : {pour[0].lower() + pour[1:]}" if pour else "Pour : raison non publiée")
    voix.append(f"Contre : {contre if contre[1:2].isupper() or contre[1:2] == '-' else contre[0].lower() + contre[1:]}" if contre else "Contre : objection non publiée")
    cours = f" · cours {nombre(m['cours'], 2)}{' ' + li['devise'] if li.get('devise') else ''} le {jour_fr(m['date'])}" if m.get("cours") is not None and m.get("date") else ""
    return carte(
        f"signal-{li['cle']}", "signal", li["categorie"] if li.get("categorie") in CATEGORIES else "chef", li["nom"], voix,
        [("Pourquoi", pour or "non publié"), ("Pourquoi pas", contre or "non publié"),
         ("Point d'entrée", f"{pe['statut']} : {pe.get('raison') or 'raison non publiée'}{cours}"),
         ("Backtest", _backtest(li) or "résultat non disponible pour cette règle")],
        m.get("date"), "Chef d'orchestre et agent anticipation",
        {"type": "entreprise", "id": li["ticker"]} if li.get("categorie") == "entreprises" else {"type": "investir"}) | {"rang": rang}


def cartes_signaux(chef: dict | None, anticipation: dict | None, maintenant: datetime, cfg: dict) -> list[dict]:
    solides, raison = signaux_solides(chef, anticipation, maintenant, cfg)
    jour = ((chef or {}).get("donnees") or {}).get("date")
    if raison:
        return [carte("signaux-indisponibles", "rien", "chef", "Signaux", [f"Je ne peux pas juger les signaux aujourd'hui : {raison}", "Donc rien à faire"],
                      date_donnee=jour, source="Chef d'orchestre", route={"type": "investir"}, disponible=False)]
    if not solides:
        return [carte("rien-a-faire", "rien", "chef", "Rien à faire aujourd'hui", ["Aucun signal solide : rien à faire aujourd'hui"],
                      [("Règle", "Conviction forte et point d'entrée favorable : aucune ligne de la liste ne réunit les deux.")],
                      jour, "Chef d'orchestre et agent anticipation", {"type": "investir"})]
    cartes = [carte_signal(s, i + 1) for i, s in enumerate(solides)]
    if all(_backtest(s["ligne"]) is None for s in solides):
        cartes[0]["voix"].append("Le résultat de ces règles au backtest n'est pas disponible.")
    return cartes


# ------------------------------------------------------------------ Précédent, actualités, risque

def carte_precedent() -> dict:
    """Étape 2 (script des précédents historiques) : tant qu'il n'existe pas, la carte le dit."""
    return carte("precedent", "precedent", "backtest", "Précédent historique", ["Précédent historique : pas encore disponible"],
                 [("État", "Cette rubrique arrivera avec l'étape 2.")], disponible=False)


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
                 m.get("date_donnees"), "Agent risque", {"type": "risque"})


# ------------------------------------------------------------------ Assemblage

def compter_mots(cartes: list[dict]) -> int:
    return sum(len(v.split()) for c in cartes for v in c["voix"])


def composer(nasdaq: dict, signaux: list[dict], actualites: list[dict], risque: dict, mots_max: int) -> tuple[list[dict], list[str]]:
    """Ordre du briefing (les portefeuilles, calculés sur le téléphone, passent avant). Trop long : on retire la seconde
    actualité, puis le troisième signal, puis le deuxième ; ce qui est retiré est indiqué."""
    signaux, actualites, retires = list(signaux), list(actualites), []
    def tout():
        return [nasdaq, *signaux, carte_precedent(), *actualites, risque]
    while compter_mots(tout()) > mots_max and (len(actualites) > 1 or len(signaux) > 1):
        retires.append((actualites if len(actualites) > 1 else signaux).pop()["titre"])
    return tout(), retires
