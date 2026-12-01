"""
Validation des signaux d'anticipation en conditions réelles (data/anticipation/suivi.json).

Chaque signal est enregistré avec le cours de l'actif à la première clôture disponible à partir du jour du signal, puis
mesuré à 3, 6 et 12 mois. Réussite : rendement positif (négatif pour un signal « baissier », ex. commerciaux très
vendeurs). Un type de signal est « validé » quand, à chaque horizon, au moins `n_min` signaux sont mesurés, le taux de
réussite atteint `taux_min_pct` % et le rendement moyen (dans le sens du signal) est positif.

Tant qu'un type n'est pas validé, le chef d'orchestre l'affiche avec un poids de 0. Une fois validé, rien ne change
automatiquement : la décision d'en tenir compte reste humaine (agents/chef/config.json, « anticipation »).
"""
from __future__ import annotations

import bisect
from datetime import date, timedelta


def _jours(h: int) -> int:
    return round(h * 30.44)


def cle_signal(s: dict) -> str:
    return f"{s['type']}|{s['cle']}|{s['date']}"


def enregistrer(suivi: list[dict], signaux: list[dict], symboles: dict[str, str], fenetre_jours: int) -> list[dict]:
    """Ajoute les nouveaux signaux (un seul par type et par actif sur `fenetre_jours` jours). Renvoie les ajouts.
    symboles : {cle d'actif: symbole Yahoo} ; un signal sans symbole n'est pas suivi."""
    ajouts = []
    derniers = {}
    for r in suivi:
        k = (r["type"], r["cle"])
        derniers[k] = max(derniers.get(k, ""), r["date_signal"])
    for s in signaux:
        sym = symboles.get(s.get("actif") or s["cle"])
        if not sym:
            continue
        k = (s["type"], s["cle"])
        if k in derniers and (date.fromisoformat(s["date"]) - date.fromisoformat(derniers[k])).days < fenetre_jours:
            continue
        r = {"id": cle_signal(s), "type": s["type"], "cle": s["cle"], "nom": s.get("nom"), "symbole": sym, "date_signal": s["date"],
             "sens": -1 if s.get("sens") == "baissier" else 1, "cours_depart": None, "date_depart": None, "performance": {}}
        if s["type"] == "signal_fort":
            r["familles"] = sorted(s.get("familles") or [])
        elif s.get("force"):
            r["force"] = s["force"]
        suivi.append(r)
        ajouts.append(r)
        derniers[k] = s["date"]
    return ajouts


def _cours_a_partir(serie: list[tuple[str, float]], d: str):
    dates = [x for x, _ in serie]
    i = bisect.bisect_left(dates, d)
    return serie[i] if i < len(serie) else None


def mesurer(suivi: list[dict], cours: dict[str, list[tuple[str, float]]], horizons: list[int]) -> int:
    """Cours de départ et performances arrivées à échéance. Renvoie le nombre de mesures nouvelles."""
    n = 0
    for r in suivi:
        serie = cours.get(r["symbole"])
        if not serie:
            continue
        if r["cours_depart"] is None:
            p = _cours_a_partir(serie, r["date_signal"])
            if not p or (date.fromisoformat(p[0]) - date.fromisoformat(r["date_signal"])).days > 7:
                continue
            r["date_depart"], r["cours_depart"] = p[0], p[1]
        for h in horizons:
            if str(h) in r["performance"]:
                continue
            cible = (date.fromisoformat(r["date_depart"]) + timedelta(days=_jours(h))).isoformat()
            if serie[-1][0] < cible:
                continue
            p = _cours_a_partir(serie, cible)
            if p and r["cours_depart"]:
                pct = round((p[1] / r["cours_depart"] - 1) * 100, 2)
                r["performance"][str(h)] = {"date": p[0], "cours": p[1], "pct": pct, "reussite": pct * r["sens"] > 0}
                n += 1
    return n


def resume(suivi: list[dict], types: dict, cfg: dict) -> dict:
    """{type: {libelle, enregistres, horizons: {h: {n, taux_reussite_pct, rendement_moyen_pct}}, valide, raison}}."""
    res = {}
    for t, d in types.items():
        recs = [r for r in suivi if r["type"] == t]
        horizons, manques = {}, []
        for h in cfg["horizons_mois"]:
            mes = [r["performance"][str(h)] for r in recs if str(h) in r["performance"]]
            signes = [m["pct"] * r["sens"] for r in recs for m in [r["performance"].get(str(h))] if m]
            x = {"n": len(mes), "taux_reussite_pct": round(sum(1 for m in mes if m["reussite"]) / len(mes) * 100, 1) if mes else None,
                 "rendement_moyen_pct": round(sum(signes) / len(signes), 2) if signes else None}
            horizons[str(h)] = x
            if x["n"] < cfg["n_min"]:
                manques.append(f"{h} mois : {x['n']} mesure(s) sur {cfg['n_min']} requises")
            elif x["taux_reussite_pct"] < cfg["taux_min_pct"]:
                manques.append(f"{h} mois : taux de réussite de {x['taux_reussite_pct']} % (minimum {cfg['taux_min_pct']} %)")
            elif x["rendement_moyen_pct"] <= 0:
                manques.append(f"{h} mois : rendement moyen de {x['rendement_moyen_pct']} %")
        res[t] = {"libelle": d["libelle"], "enregistres": len(recs), "horizons": horizons, "valide": not manques,
                  "raison": "validé à 3, 6 et 12 mois (décision humaine requise avant tout poids dans la note)" if not manques
                  else "en test : " + " ; ".join(manques)}
    return res


def _stats(recs: list[dict], horizons: list[int]) -> dict:
    res = {}
    for h in horizons:
        mes = [(r["performance"][str(h)], r["sens"]) for r in recs if str(h) in r["performance"]]
        res[str(h)] = {"n": len(mes), "taux_reussite_pct": round(sum(1 for m, _ in mes if m["reussite"]) / len(mes) * 100, 1) if mes else None,
                       "rendement_moyen_pct": round(sum(m["pct"] * s for m, s in mes) / len(mes), 2) if mes else None}
    return res


def resume_convergence(suivi: list[dict], cfg: dict) -> dict:
    """La convergence apporte-t-elle quelque chose ? Signaux forts (chacun suivi séparément), par combinaison de familles,
    comparés aux signaux individuels restés « à surveiller »."""
    h = cfg["horizons_mois"]
    forts = [r for r in suivi if r["type"] == "signal_fort"]
    combinaisons = {}
    for r in forts:
        combinaisons.setdefault(" + ".join(r.get("familles") or []), []).append(r)
    isoles = [r for r in suivi if r["type"] != "signal_fort" and r.get("force") == "à surveiller"]
    return {"signaux_forts": {"enregistres": len(forts), "horizons": _stats(forts, h)},
            "a_surveiller": {"enregistres": len(isoles), "horizons": _stats(isoles, h)},
            "par_combinaison": {k: {"enregistres": len(v), "horizons": _stats(v, h)} for k, v in sorted(combinaisons.items())},
            "lecture": "Comparer, à chaque horizon, le taux de réussite et le rendement moyen des signaux forts à ceux des signaux isolés."}
