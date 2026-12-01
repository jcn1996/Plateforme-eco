"""
Signaux de l'agent anticipation (data/anticipation.json) dans le chef d'orchestre : AFFICHÉS, avec un poids de 0.

Chaque opportunité (pays, matière première, or, entreprise) et chaque ligne de la liste reçoit un bloc « anticipation » :
statut du point d'entrée, signaux d'anticipation actifs, « signal fort » (au moins deux familles concordantes, point
d'entrée non étiré ; dix au plus) et statut de validation. Le score n'est pas modifié (méthode gelée).

Un type de signal ne peut peser que s'il remplit DEUX conditions : validé par le suivi de l'agent anticipation
(taux de réussite et rendement à 3, 6 et 12 mois) ET inscrit à la main dans `anticipation.types_admis` de
agents/chef/config.json. Le chef d'orchestre ne modifie donc jamais sa méthode de lui-même, et pas pendant la période
de test en cours : la liste est vide.
"""
from __future__ import annotations

from pathlib import Path

from ..commun.sortie import lire_json

CATEGORIES = {"pays": "pays", "matieres": "matieres", "or": "matieres", "entreprises": "entreprises"}


def lire(data: Path) -> dict | None:
    return (lire_json(Path(data) / "anticipation.json") or {}).get("donnees")


def _actif(l: dict) -> tuple[str | None, str | None]:
    t = l.get("type")
    cat = CATEGORIES.get(t)
    if cat == "entreprises":
        return cat, l.get("ticker") or l.get("cle")
    return cat, l.get("cle")


def poids_type(type_: str, ant: dict, config: dict) -> float:
    """Poids d'un type de signal dans la note : 0 sauf type validé ET admis par une décision humaine."""
    c = config.get("anticipation") or {}
    valide = ((ant.get("validation") or {}).get(type_) or {}).get("valide")
    return float(c.get("poids_si_admis", 0)) if valide and type_ in (c.get("types_admis") or []) else 0.0


def bloc(l: dict, ant: dict, config: dict) -> dict | None:
    cat, cle = _actif(l)
    if not cat or not cle:
        return None
    pe = ((ant.get("points_entree") or {}).get(cat) or {}).get(cle)
    actif = "or" if l.get("type") == "or" else cle
    signaux = [s for s in ant.get("signaux_actifs") or [] if (s.get("actif") or s.get("cle")) == actif]
    if not pe and not signaux:
        return None
    fort = next((x for x in ant.get("signaux_forts") or [] if x.get("actif") == actif), None)
    return {
        "statut": (pe or {}).get("statut"), "raison": (pe or {}).get("raison"), "retenu": bool((pe or {}).get("retenu")),
        "signal_fort": bool(fort), "familles": (fort or {}).get("familles") or [], "rang_fort": (fort or {}).get("rang"),
        "ecart_mm200_pct": ((pe or {}).get("mesures") or {}).get("ecart_mm200_pct"),
        "valorisation_percentile": ((pe or {}).get("valorisation") or {}).get("percentile"),
        "signaux": [{"type": s["type"], "titre": s.get("titre"), "statut_validation": s.get("statut_validation", "en test"),
                     "poids": poids_type(s["type"], ant, config)} for s in signaux],
        "poids": max([poids_type(s["type"], ant, config) for s in signaux] or [0.0]),
        "date": ant.get("date"),
    }


def annoter(lignes: list[dict], ant: dict | None, config: dict) -> dict:
    """Ajoute le bloc « anticipation » aux lignes (sans toucher au score). Renvoie le résumé publié dans chef.json."""
    c = config.get("anticipation") or {}
    if not ant:
        for l in lignes:
            l.pop("anticipation", None)
        return {"disponible": False, "poids": 0, "regle": c.get("regle")}
    n = 0
    for l in lignes:
        b = bloc(l, ant, config)
        if b:
            l["anticipation"] = b
            n += 1
        else:
            l.pop("anticipation", None)
    validation = ant.get("validation") or {}
    return {"disponible": True, "date": ant.get("date"), "lignes_annotees": n, "poids": 0 if not c.get("types_admis") else c.get("poids_si_admis", 0),
            "types_valides": sorted(t for t, v in validation.items() if v.get("valide")),
            "types_admis": list(c.get("types_admis") or []),
            "types_en_test": sorted(t for t, v in validation.items() if not v.get("valide")),
            "signaux_forts": [{k: x.get(k) for k in ("rang", "categorie", "cle", "nom", "familles", "statut_entree")} for x in ant.get("signaux_forts") or []],
            "a_surveiller": len(ant.get("a_surveiller") or []),
            "retenus": ant.get("retenus") or [], "etires": ant.get("etires") or [], "regle": c.get("regle")}


def alerte_admise(s: dict, config: dict) -> tuple[bool, str | None]:
    """Un signal d'anticipation n'entre dans les alertes que s'il est validé et admis (jamais pendant le test)."""
    admis = (config.get("anticipation") or {}).get("types_admis") or []
    if s.get("statut_validation") == "validé" and s.get("type") in admis:
        return True, None
    return False, "signal d'anticipation en test (affiché sur les fiches, poids 0, hors alertes)"
