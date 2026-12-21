"""
Valorisation historique d'une société : PER et VE/EBITDA moyens sur les 5 derniers exercices (3 au minimum), comparés à
la valorisation actuelle. Règles : agents/entreprises/valorisation_historique.md ; paramètres : config.json →
valorisation_historique. Sert au filtre de valorisation de l'écran « Signaux d'achat forts » (agents/chef/signaux_forts.py)
et au backtest ; POIDS DE 0 dans la note et la recommandation.

Pour chaque exercice (comptes annuels de Yahoo Finance déjà collectés par l'agent) :
- capitalisation à la clôture de l'exercice = clôture mensuelle du mois de clôture (Yahoo Finance, ajustée des seules
  divisions d'actions, comme les nombres d'actions publiés), convertie dans la devise des comptes au change du même mois,
  × nombre d'actions de l'exercice ;
- PER = capitalisation / résultat net (exercice bénéficiaire, PER entre 0 et 200) ;
- VE/EBITDA = (capitalisation + dette totale − trésorerie) / EBITDA (EBITDA positif, entre 0 et 100), comme le VE/EBITDA
  actuel (analyse.py) ; non utilisé pour les banques et assurances.
Une donnée absente (cours, change, actions, résultat) écarte l'exercice, jamais estimée ; moins de 3 exercices : moyenne
« non disponible ».
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from ..commun.journal import journal
from ..pays.textes import nb

LOG = journal("agent-entreprises")
SOURCE = "Yahoo Finance (comptes annuels, clôtures et change mensuels)"


def mois_cloture(fin: str) -> str:
    """Mois dont la clôture représente la fin d'exercice (« AAAA-MM ») : exercices de 52-53 semaines finissant dans les 7
    premiers jours d'un mois → mois précédent."""
    d = date.fromisoformat(fin)
    if d.day <= 7:
        d = date.fromordinal(d.replace(day=1).toordinal() - 1)
    return d.strftime("%Y-%m")


def exercices_retenus(annuel: list[dict], aujourdhui: date, cfg: dict) -> list[dict]:
    """Les `annees_max` exercices les plus récents clos depuis moins de `annees_max` ans (et un trimestre)."""
    limite = cfg["annees_max"] * 365 + 120
    return [a for a in annuel if a.get("fin") and (aujourdhui - date.fromisoformat(a["fin"])).days <= limite][:cfg["annees_max"]]


def prix_exercices(r: dict, mensuels: dict[str, float] | None, change: dict[str, dict[str, float]], aujourdhui: date,
                   cfg: dict) -> dict[str, float]:
    """Cours par action à chaque clôture d'exercice, dans la devise des comptes : {fin: prix}."""
    if not mensuels:
        return {}
    dc, dk = r.get("devise_cours"), r.get("devise_comptes")
    res = {}
    for a in exercices_retenus(r.get("annuel") or [], aujourdhui, cfg):
        m = mois_cloture(a["fin"])
        c = mensuels.get(m)
        if c is None:
            continue
        prix = c / (r.get("centimes") or 1)
        if dc and dk and dc != dk:
            fx_c = 1.0 if dc == "USD" else (change.get(dc) or {}).get(m)
            fx_k = 1.0 if dk == "USD" else (change.get(dk) or {}).get(m)
            if not fx_c or not fx_k:
                continue  # change du mois inconnu : exercice écarté
            prix = prix * fx_c / fx_k
        res[a["fin"]] = round(prix, 6)
    return res


def collecter(f, base: dict, cfg: dict, aujourdhui: date) -> dict:
    """Cours de clôture des exercices (stock de l'agent, clé `valorisation_historique`) : sociétés sans relevé, relevé de
    plus de `frequence_jours` jours, ou nouvel exercice publié. Clôtures mensuelles groupées (100 sociétés par requête)."""
    yahoo = f.yahoo
    if not hasattr(yahoo, "cours_mensuels"):
        return {"a_jour": len(base), "collectes": 0}
    a_faire = []
    for t, r in base.items():
        vh = r.get("valorisation_historique") or {}
        fins = [a["fin"] for a in exercices_retenus(r.get("annuel") or [], aujourdhui, cfg)]
        verifie = vh.get("verifie_le")
        vieux = not verifie or (aujourdhui - date.fromisoformat(verifie[:10])).days >= cfg["frequence_jours"]
        if fins and (vieux or vh.get("fins") != fins):
            a_faire.append(t)
    a_faire = a_faire[:cfg["max_par_execution"]]
    if not a_faire:
        return {"a_jour": len(base), "collectes": 0}
    mensuels = yahoo.cours_mensuels(a_faire, cfg["periode"])
    devises = set()
    for t in a_faire:
        r = base[t]
        if r.get("devise_cours") != r.get("devise_comptes"):
            devises |= {r.get("devise_cours"), r.get("devise_comptes")}
    change = yahoo.change_mensuel({d for d in devises if d and d != "USD"}, cfg["periode"]) if devises else {}
    n = 0
    quand = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for t in a_faire:
        r = base[t]
        if t not in mensuels:
            continue  # aucune clôture : nouvel essai à la prochaine exécution
        r["valorisation_historique"] = {"verifie_le": quand, "fins": [a["fin"] for a in exercices_retenus(r["annuel"], aujourdhui, cfg)],
                                        "prix": prix_exercices(r, mensuels.get(t), change, aujourdhui, cfg), "source": SOURCE}
        n += 1
    return {"demandes": len(a_faire), "collectes": n, "sans_cours": len(a_faire) - n}


def _moyenne(x: list[float]) -> float | None:
    return sum(x) / len(x) if x else None


def calculer(r: dict, per_actuel: float | None, ev_actuel: float | None, financier, cfg: dict, aujourdhui: date) -> dict:
    """PER et VE/EBITDA moyens sur 5 exercices (3 au minimum), écarts de la valorisation actuelle à ces moyennes (en %)."""
    vh = r.get("valorisation_historique") or {}
    prix = vh.get("prix") or {}
    act_now = r.get("actions")
    annees, ecartes = [], []
    for a in exercices_retenus(r.get("annuel") or [], aujourdhui, cfg):
        fin, p, act = a["fin"], prix.get(a["fin"]), a.get("actions")
        if p is None:
            ecartes.append({"fin": fin, "raison": "cours ou change de clôture absent"})
            continue
        if not act or (act_now and not 0.5 <= act / act_now <= 2):
            ecartes.append({"fin": fin, "raison": "nombre d'actions absent ou incohérent"})
            continue
        cap = p * act
        rn, eb = a.get("resultat_net"), a.get("ebitda")
        per = cap / rn if rn and rn > 0 else None
        per = per if per is not None and 0 < per <= cfg["per_max"] else None
        ev = None
        if not financier and eb and eb > 0 and (a.get("dette_totale") is not None or a.get("tresorerie") is not None):
            ev = (cap + (a.get("dette_totale") or 0) - (a.get("tresorerie") or 0)) / eb
            ev = ev if 0 < ev <= cfg["ev_ebitda_max"] else None
        annees.append({"fin": fin, "per": round(per, 2) if per else None, "ev_ebitda": round(ev, 2) if ev else None})
    pers = [x["per"] for x in annees if x["per"]]
    evs = [x["ev_ebitda"] for x in annees if x["ev_ebitda"]]
    mini = cfg["annees_min"]
    per_m = _moyenne(pers) if len(pers) >= mini else None
    ev_m = _moyenne(evs) if len(evs) >= mini else None
    ecart_per = round((per_actuel / per_m - 1) * 100, 1) if per_m and per_actuel else None
    ecart_ev = round((ev_actuel / ev_m - 1) * 100, 1) if ev_m and ev_actuel and not financier else None
    ecarts = [x for x in (ecart_per, ecart_ev) if x is not None]
    fins = [x["fin"] for x in annees]
    if not vh:
        raison = "cours des exercices passés pas encore relevés"
    elif per_m is None and ev_m is None:
        raison = f"moins de {mini} exercices exploitables"
    else:
        raison = None
    return {"disponible": bool(ecarts) or per_m is not None or ev_m is not None,
            "per_moyen": round(per_m, 2) if per_m else None, "n_per": len(pers),
            "ev_ebitda_moyen": round(ev_m, 2) if ev_m else None, "n_ev_ebitda": len(evs),
            "per_actuel": round(per_actuel, 2) if per_actuel else None, "ev_ebitda_actuel": round(ev_actuel, 2) if ev_actuel and not financier else None,
            "ecart_per_pct": ecart_per, "ecart_ev_ebitda_pct": ecart_ev,
            "ecart_pct": round(sum(ecarts) / len(ecarts), 1) if ecarts else None,
            "periode": f"{fins[-1][:4]}–{fins[0][:4]}" if fins else None, "annees": annees, "ecartes": ecartes,
            "raison": raison, "texte": texte(per_m, len(pers), ecart_per, ev_m, len(evs), ecart_ev, raison),
            "source": SOURCE, "poids_note": 0}


def texte(per_m, n_per, ecart_per, ev_m, n_ev, ecart_ev, raison) -> str:
    morceaux = []
    if per_m:
        morceaux.append(f"PER moyen {nb(per_m, 1)} sur {n_per} exercices" + (f" (actuel {nb(ecart_per, 0, signe=True)} %)" if ecart_per is not None else ""))
    if ev_m:
        morceaux.append(f"VE/EBITDA moyen {nb(ev_m, 1)} sur {n_ev} exercices" + (f" (actuel {nb(ecart_ev, 0, signe=True)} %)" if ecart_ev is not None else ""))
    return " ; ".join(morceaux) if morceaux else f"valorisation historique non disponible ({raison or 'données insuffisantes'})"
