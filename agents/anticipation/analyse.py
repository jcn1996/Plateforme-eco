"""
Calculs de l'agent anticipation (fonctions pures, sans lecture ni écriture de fichiers).

- mesures de prix : MM200, écart à la MM200, RSI 14, volatilité à 3 mois et son percentile sur 3 ans, séances depuis
  le dernier cours sous la MM200, percentile du cours sur 5 ans ;
- valorisation par rapport à son propre historique sur 5 ans (PER reconstitué pour une entreprise) ;
- statut « point d'entrée » ;
- signaux d'anticipation : or (banques centrales, ETF), commerciaux, entreprises, pays, compression.
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from datetime import date, timedelta

from ..matieres_premieres.analyse import conformes, date_fr, fr, jour, percentile  # noqa: F401 (réexportés)

STATUTS = ("Délaissé à surveiller", "Début de retournement", "Bonne thèse, attendre un repli", "Étiré")
Serie = list[tuple[str, float]]


# ------------------------------------------------------------------ mesures de prix

def _moyennes_mobiles(valeurs: list[float], n: int) -> list[float | None]:
    res, somme = [], 0.0
    for i, v in enumerate(valeurs):
        somme += v
        if i >= n:
            somme -= valeurs[i - n]
        res.append(somme / n if i >= n - 1 else None)
    return res


def rsi(valeurs: list[float], n: int = 14) -> list[float | None]:
    """RSI de Wilder pour chaque séance (None avant n + 1 séances)."""
    res: list[float | None] = [None] * len(valeurs)
    if len(valeurs) <= n:
        return res
    hausses = [max(0.0, valeurs[i] - valeurs[i - 1]) for i in range(1, n + 1)]
    baisses = [max(0.0, valeurs[i - 1] - valeurs[i]) for i in range(1, n + 1)]
    mh, mb = sum(hausses) / n, sum(baisses) / n
    res[n] = 100.0 if mb == 0 else 100 - 100 / (1 + mh / mb)
    for i in range(n + 1, len(valeurs)):
        d = valeurs[i] - valeurs[i - 1]
        mh = (mh * (n - 1) + max(0.0, d)) / n
        mb = (mb * (n - 1) + max(0.0, -d)) / n
        res[i] = 100.0 if mb == 0 else 100 - 100 / (1 + mh / mb)
    return res


def volatilite(valeurs: list[float], fin: int, n: int = 63) -> float | None:
    """Volatilité annualisée (%) des rendements quotidiens sur les n séances qui finissent à l'indice `fin`."""
    if fin - n < 0:
        return None
    r = [math.log(valeurs[i] / valeurs[i - 1]) for i in range(fin - n + 1, fin + 1) if valeurs[i - 1] > 0 and valeurs[i] > 0]
    if len(r) < n * 0.8:
        return None
    m = sum(r) / len(r)
    return math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1)) * math.sqrt(252) * 100


def mesures_prix(serie: Serie, cfg_pe: dict) -> dict | None:
    """Mesures du point d'entrée à partir des clôtures quotidiennes (au moins 220 séances)."""
    if not serie or len(serie) < 220:
        return None
    dates = [d for d, _ in serie]
    v = [float(x) for _, x in serie]
    mm = _moyennes_mobiles(v, 200)
    r = rsi(v)
    dernier = len(v) - 1
    ecart = (v[-1] / mm[-1] - 1) * 100
    # Séances depuis le dernier cours sous la MM200 (0 : sous la MM200 aujourd'hui ; None : au-dessus depuis plus d'un an)
    depuis_sous = None
    for k in range(0, min(260, len(v) - 199)):
        i = dernier - k
        if mm[i] is not None and v[i] < mm[i]:
            depuis_sous = k
            break
    rsi_recent = [x for x in r[-cfg_pe["jours_franchissement"]:] if x is not None]
    vol = volatilite(v, dernier)
    # Percentile de la volatilité à 3 mois sur 3 ans (une mesure par semaine)
    debut3 = date.fromisoformat(dates[-1]) - timedelta(days=3 * 365)
    vols = [volatilite(v, i) for i in range(dernier, 63, -5) if dates[i] >= debut3.isoformat()]
    vols = [x for x in vols if x is not None]
    debut5 = (date.fromisoformat(dates[-1]) - timedelta(days=cfg_pe["annees_valorisation"] * 365)).isoformat()
    cinq_ans = [x for d, x in serie if d >= debut5]
    return {
        "cours": round(v[-1], 4), "date": dates[-1], "mm200": round(mm[-1], 4), "ecart_mm200_pct": round(ecart, 1),
        "rsi14": round(r[-1], 1) if r[-1] is not None else None,
        "rsi_min_recent": round(min(rsi_recent), 1) if rsi_recent else None,
        "seances_depuis_sous_mm200": depuis_sous,
        "volatilite_3m_pct": round(vol, 1) if vol is not None else None,
        "volatilite_percentile_3a": percentile(vols, vol) if vol is not None and len(vols) >= 52 else None,
        "percentile_cours_5a": percentile(cinq_ans, v[-1]) if len(cinq_ans) >= 250 else None,
        "annees_historique": round(len(serie) / 252, 1),
    }


# ------------------------------------------------------------------ valorisation (propre historique sur 5 ans)

def valorisation_entreprise(serie: Serie, comptes: dict | None, annees: int = 5) -> dict | None:
    """Percentile du PER actuel dans son propre historique sur `annees` ans (une mesure par semaine) : cours divisé par
    le bénéfice par action du dernier exercice publié à cette date. Bénéfice négatif : ratio cours / chiffre d'affaires.
    Les écarts de devise ou de cotation en centimes sont constants et n'ont pas d'effet sur un percentile."""
    if not serie or not comptes:
        return None
    annuels = sorted((a for a in comptes.get("annuel") or [] if a.get("fin") and a.get("actions")), key=lambda a: a["fin"])
    if len(annuels) < 2:
        return None
    dernier = annuels[-1]
    cle = "resultat_net" if (dernier.get("resultat_net") or 0) > 0 else "ca" if (dernier.get("ca") or 0) > 0 else None
    if not cle:
        return None
    debut = (jour(serie[-1][0]) - timedelta(days=annees * 365)).isoformat()
    points = []
    for i, (d, c) in enumerate(serie):
        if d < debut or (i % 5 and i != len(serie) - 1):
            continue
        # Exercice publié (environ 2 mois après la clôture) à cette date
        connus = [a for a in annuels if (jour(a["fin"]) + timedelta(days=60)).isoformat() <= d] or annuels[:1]
        a = connus[-1]
        par_action = (a.get(cle) or 0) / a["actions"]
        if par_action > 0:
            points.append(c / par_action)
    if len(points) < 52:
        return None
    actuel = points[-1]
    return {"percentile": percentile(points, actuel), "ratio": round(actuel, 1), "mesures": len(points),
            "methode": "PER (cours / bénéfice par action du dernier exercice)" if cle == "resultat_net"
            else "cours / chiffre d'affaires par action (bénéfice négatif)"}


def valorisation_historique(points: list[float], actuel: float | None, methode: str, minimum: int = 52) -> dict | None:
    if actuel is None or len(points) < minimum:
        return None
    return {"percentile": percentile(points, actuel), "ratio": round(actuel, 2), "mesures": len(points), "methode": methode}


def valorisation_par_cours(m: dict | None) -> dict | None:
    """Repli quand le ratio de valorisation n'a pas d'historique : percentile du cours sur 5 ans."""
    if not m or m.get("percentile_cours_5a") is None:
        return None
    return {"percentile": m["percentile_cours_5a"], "ratio": None, "mesures": None,
            "methode": "percentile du cours sur 5 ans (approximation : pas d'historique gratuit du ratio de valorisation)"}


# ------------------------------------------------------------------ point d'entrée

def statut_point_entree(m: dict | None, note: float | None, note_haute: float, valo: dict | None, cfg: dict) -> tuple[str | None, str]:
    """(statut, raison). Statut None : aucun des quatre cas (pas de badge)."""
    if not m:
        return None, "historique de cours insuffisant (moins de 220 séances)"
    e, r = m["ecart_mm200_pct"], m.get("rsi14")
    vp = (valo or {}).get("percentile")
    haute = note is not None and note >= note_haute
    if e > cfg["etire_ecart_pct"]:
        return "Étiré", (f"cours {fr(e, 1, True)} % au-dessus de sa MM200 (au-delà de {fr(cfg['etire_ecart_pct'], 0)} %)"
                         + (f" malgré une note haute ({fr(note, 0)}/100)" if haute else ""))
    if haute and (e > cfg["repli_ecart_pct"] or (r is not None and r > cfg["rsi_haut"])):
        return "Bonne thèse, attendre un repli", (f"note {fr(note, 0)}/100, mais cours {fr(e, 1, True)} % au-dessus de sa MM200"
                                                   + (f", RSI {fr(r, 0)}" if r is not None else ""))
    recent = m.get("seances_depuis_sous_mm200")
    franchit = 0 <= e <= cfg["retournement_ecart_pct"] and recent is not None and 0 < recent <= cfg["jours_franchissement"]
    rebond = r is not None and r > 50 and (m.get("rsi_min_recent") or 100) < cfg["rsi_bas"] and e > -cfg["retournement_ecart_pct"]
    if (franchit or rebond) and vp is not None and vp <= cfg["valorisation_retournement_max"]:
        quoi = (f"cours repassé au-dessus de sa MM200 il y a {recent} séance(s) ({fr(e, 1, True)} %)" if franchit
                else f"RSI remonté à {fr(r, 0)} après un passage à {fr(m['rsi_min_recent'], 0)}")
        return "Début de retournement", f"{quoi} ; valorisation au percentile {fr(vp, 0)} de ses 5 ans"
    if e < 0 and vp is not None and vp <= cfg["valorisation_basse"]:
        return "Délaissé à surveiller", f"cours {fr(e, 1, True)} % sous sa MM200, valorisation au percentile {fr(vp, 0)} de ses 5 ans"
    return None, "aucun des quatre cas"


def retenu(statut: str | None, valo: dict | None, ameliore: bool, cfg: dict) -> bool:
    """Règle centrale : valorisation basse, fondamentaux qui s'améliorent et début de retournement."""
    vp = (valo or {}).get("percentile")
    return statut == "Début de retournement" and vp is not None and vp <= cfg["valorisation_retenu_max"] and ameliore


# ------------------------------------------------------------------ or : banques centrales

def achats_nets(serie: Serie, onces_par_tonne: float) -> list[tuple[str, float]]:
    """Variations mensuelles des réserves (onces fines) → achats nets en tonnes, mois consécutifs seulement."""
    res = []
    for (m0, v0), (m1, v1) in zip(serie, serie[1:]):
        a0, mo0 = (int(x) for x in m0.split("-"))
        a1, mo1 = (int(x) for x in m1.split("-"))
        if (a1 * 12 + mo1) - (a0 * 12 + mo0) == 1:
            res.append((m1, round((v1 - v0) / onces_par_tonne, 2)))
    return res


def mois_consecutifs(nets: list[tuple[str, float]], minimum: float) -> int:
    n = 0
    for _, x in reversed(nets):
        if x < minimum:
            break
        n += 1
    return n


def banques_centrales(series: dict[str, Serie], cfg: dict) -> dict:
    """Résumé par zone : achats nets mensuels (tonnes), mois consécutifs d'achats, sommes sur 6 mois."""
    res = {}
    for cle, z in cfg["zones"].items():
        serie = series.get(cle) or []
        nets = achats_nets(serie, cfg["onces_par_tonne"])
        if len(nets) < 3:
            continue
        s6 = sum(x for _, x in nets[-6:])
        p6 = sum(x for _, x in nets[-12:-6]) if len(nets) >= 12 else None
        res[cle] = {"nom": z["nom"], "dernier_mois": nets[-1][0], "achat_dernier_mois_t": nets[-1][1],
                    "mois_consecutifs": mois_consecutifs(nets, cfg["achat_net_min_tonnes"]),
                    "achats_6m_t": round(s6, 1), "achats_6m_precedents_t": round(p6, 1) if p6 is not None else None,
                    "reserves_t": round(serie[-1][1] / cfg["onces_par_tonne"], 1),
                    "achats_mensuels": [[m, x] for m, x in nets[-24:]]}
    return res


def composantes_or_bc(bc: dict, cfg: dict) -> list[dict]:
    """Constats sur les banques centrales (achats consécutifs, accélération), par zone."""
    res = []
    for cle, z in bc.items():
        n = z["mois_consecutifs"]
        if n >= cfg["mois_consecutifs_min"]:
            res.append({"cle": "achats_consecutifs", "zone": cle,
                        "texte": f"{z['nom']} : achats nets {n} mois de suite jusqu'à {z['dernier_mois']} "
                                 f"({fr(z['achat_dernier_mois_t'], 1)} t le dernier mois, {fr(z['achats_6m_t'], 1)} t sur 6 mois)",
                        "mesures": {"mois_consecutifs": n, "achats_6m_t": z["achats_6m_t"], "dernier_mois": z["dernier_mois"]}})
        p6, s6 = z.get("achats_6m_precedents_t"), z["achats_6m_t"]
        if p6 is not None and s6 > 0 and ((p6 > 0 and s6 >= cfg["acceleration_ratio_min"] * p6)
                                         or (p6 <= 0 and s6 >= 6 * cfg["achat_net_min_tonnes"])):
            res.append({"cle": "acceleration", "zone": cle,
                        "texte": f"{z['nom']} : accélération, {fr(s6, 1)} t achetées sur 6 mois contre {fr(p6, 1)} t sur les 6 mois précédents",
                        "mesures": {"achats_6m_t": s6, "achats_6m_precedents_t": p6}})
    return res


def signal_or(bc: dict, etf: dict | None, cfg_or: dict, etat_etf: str | None = None) -> list[dict]:
    """UN seul signal « Or » qui regroupe achats consécutifs, accélération et retour des flux des ETF : le même phénomène
    n'est compté qu'une fois. etat_etf : raison quand les flux des ETF ne sont pas disponibles (source manquante)."""
    comp = composantes_or_bc(bc, cfg_or)
    if etf and etf.get("retour"):
        comp.append({"cle": "retour_flux_etf", "zone": "etf",
                     "texte": f"ETF ({', '.join(etf['etf'])}) : parts {fr(etf['variation_pct'], 2, True)} % en {etf['mois']} après "
                              f"{etf['mois_decollecte']} mois de décollecte sur les {etf['fenetre_mois']} précédents",
                     "mesures": {"variation_pct": etf["variation_pct"], "mois_decollecte": etf["mois_decollecte"]}})
    if not comp:
        return []
    etf_txt = ("" if etf else f" Flux des ETF : {etat_etf or 'source manquante'}.")
    return [{"type": "or", "cle": "or", "actif": "or", "categorie": "or", "nom": "Or",
             "titre": f"Or : {len(comp)} constat(s) favorable(s) sur les achats officiels et les flux",
             "explication": " ; ".join(c["texte"] for c in comp) + f". {cfg_or['decalage_mois'][0].upper() + cfg_or['decalage_mois'][1:]}.{etf_txt} {cfg_or['mention']}",
             "composantes": comp, "mesures": {"composantes": [c["cle"] for c in comp]}}]


# ------------------------------------------------------------------ or : flux des ETF

def parts_mensuelles(serie: Serie) -> list[tuple[str, float]]:
    """Dernier relevé de chaque mois : [(« AAAA-MM », parts)]."""
    par_mois = {}
    for d, v in sorted(serie):
        par_mois[d[:7]] = v
    return sorted(par_mois.items())


def flux_etf_or(parts: dict[str, Serie], cfg: dict) -> dict | None:
    """Variation mensuelle des parts (moyenne des ETF disponibles, en %) et lecture « retour des flux »."""
    mensuel = {}
    for s, serie in parts.items():
        m = parts_mensuelles(serie)
        for (m0, v0), (m1, v1) in zip(m, m[1:]):
            if v0 > 0:
                mensuel.setdefault(m1, []).append((v1 / v0 - 1) * 100)
    mois = sorted(mensuel)
    if len(mois) < cfg["fenetre_mois"] + 1:
        return None
    var = [(m, round(sum(x) / len(x), 2)) for m, x in ((m, mensuel[m]) for m in mois)]
    dernier = var[-1]
    avant = var[-1 - cfg["fenetre_mois"]:-1]
    decollecte = sum(1 for _, x in avant if x < 0)
    return {"mois": dernier[0], "variation_pct": dernier[1], "mois_decollecte": decollecte, "fenetre_mois": cfg["fenetre_mois"],
            "retour": dernier[1] >= cfg["collecte_min_pct"] and decollecte >= cfg["mois_decollecte_min"],
            "variations": [[m, x] for m, x in var[-24:]], "etf": sorted(parts)}


# ------------------------------------------------------------------ matières premières : commerciaux

def signaux_commerciaux(matieres: list[dict], cfg: dict) -> list[dict]:
    res = []
    for m in matieres:
        c = ((m.get("sous_notes") or {}).get("positionnement") or {}).get("commerciaux")
        if not c or c.get("percentile") is None:
            continue
        p = c["percentile"]
        if p >= cfg["percentile_haut"]:
            sens, lecture = "haussier", "les commerciaux (producteurs, négociants) n'ont presque jamais été aussi acheteurs : lecture haussière"
        elif p <= cfg["percentile_bas"]:
            sens, lecture = "baissier", "les commerciaux n'ont presque jamais été aussi vendeurs : ils couvrent une production à des prix jugés hauts"
        else:
            continue
        res.append({"type": "commerciaux_extreme", "cle": m["cle"], "actif": m["cle"], "categorie": "matiere", "sens": sens,
                    "titre": f"{m['nom']} : commerciaux à un extrême (percentile {fr(p, 0)} sur 3 ans)",
                    "explication": f"Position nette des commerciaux de {fr(c['net'], 0, True)} contrats au {date_fr(c.get('date'))}, percentile "
                                   f"{fr(p, 0)} sur 3 ans : {lecture}.",
                    "mesures": {"percentile": p, "net": c["net"]}, "source": "CFTC, Commitments of Traders (via l'agent matières premières)"})
    return res


# ------------------------------------------------------------------ entreprises

def analystes_0y(dyn: dict | None) -> int:
    return int(((((dyn or {}).get("analystes") or {}).get("estimations") or {}).get("0y") or {}).get("analystes") or 0)


def revision_90j(dyn: dict | None, analystes_min: int) -> float | None:
    """Variation (%) de l'estimation de BPA de l'exercice en cours sur 90 jours."""
    est = ((((dyn or {}).get("analystes") or {}).get("estimations") or {}).get("0y")) or {}
    bpa = est.get("bpa") or {}
    a, b = bpa.get("actuel"), bpa.get("90j")
    if a is None or not b or b <= 0 or (est.get("analystes") or 0) < analystes_min:
        return None
    return round((a / b - 1) * 100, 2)


def rachats_annuels(comptes: dict | None) -> float | None:
    """Rachats nets du dernier exercice (montant positif) d'après data/entreprises/comptes.json."""
    a = sorted((x for x in (comptes or {}).get("annuel") or [] if x.get("fin")), key=lambda x: x["fin"])
    if not a or a[-1].get("rachats") is None:
        return None
    return -float(a[-1]["rachats"])


_SUFFIXES = re.compile(r"\b(LTD|LIMITED|INC|LLC|LP|L P|LLP|CO|CORP|CORPORATION|PLC|SA|AG|NV|BV|GMBH|PTE|BRANCH|FUND|FUNDS|TRUST|"
                       r"PARTNERS|CAPITAL|HOLDINGS?|GROUP|MANAGEMENT|ADVISORS?|INVESTMENTS?|INSURANCE|REINSURANCE)\b")


def personne(nom: str) -> str:
    """Clé d'un déclarant : majuscules, sans ponctuation, mots triés (« Gregg Williams » = « WILLIAMS GREGG »).
    Toutes les entités juridiques (fonds, sociétés) d'une même déclaration de groupe se ramènent à « ENTITE » :
    elles ne comptent qu'une fois par société."""
    n = re.sub(r"[^A-Z0-9 ]", " ", unicodedata.normalize("NFKD", str(nom or "")).encode("ascii", "ignore").decode().upper())
    if _SUFFIXES.search(n):
        return "ENTITE"
    return " ".join(sorted(m for m in n.split() if len(m) > 1))


def acheteurs_distincts(ticker: str, soc: dict | None, achats: list[dict], jour: str, fenetre_jours: int) -> list[str]:
    """Dirigeants acheteurs DISTINCTS sur la fenêtre, d'après les achats détaillés de l'agent initiés (achats récents de
    la société et liste globale des achats) : chaque personne ne compte qu'une fois, quel que soit le nombre de
    déclarations ; un groupe d'entités juridiques compte pour un acheteur."""
    debut = (date.fromisoformat(jour) - timedelta(days=fenetre_jours)).isoformat()
    noms = {}
    for a in list((soc or {}).get("achats_recents") or []) + [x for x in achats or [] if x.get("ticker") == ticker]:
        d = str(a.get("date") or "")[:10]
        if d and d >= debut and a.get("declarant"):
            noms.setdefault(personne(a["declarant"]), a["declarant"])
    return sorted(noms.values())


def super_investisseurs_distincts(soc: dict | None) -> list[dict]:
    """Super-investisseurs DISTINCTS (un investisseur présent par plusieurs fonds ne compte qu'une fois) qui ouvrent ou
    renforcent une position au dernier 13F."""
    vus = {}
    for x in (soc or {}).get("super_investisseurs") or []:
        if isinstance(x, dict) and x.get("mouvement") in ("nouvelle", "renforcement"):
            vus.setdefault(x.get("cle") or personne(x.get("nom")), x)
    return list(vus.values())


def signaux_entreprise(e: dict, m: dict | None, rev: float | None, rachats: dict | None, acheteurs: list[str], si: list[dict],
                       cfg: dict, analystes: int = 0, achats_bruts: bool = False) -> tuple[list[dict], list[tuple[str, str]]]:
    """e : ligne de data/entreprises.json ; m : mesures de prix (ou None) ; rev : révision du BPA sur 90 jours (%) ;
    rachats : {montant, pct_capi, fcf_12m, variation_actions_pct, source} ; acheteurs : dirigeants distincts sur 30 jours ;
    si : super-investisseurs distincts acheteurs ; analystes : nombre d'analystes de l'estimation ; achats_bruts : la société
    passait l'ancienne règle des achats groupés (comptes bruts de l'agent initiés). Renvoie (signaux, écartés [(type, raison)]) ; un candidat n'est compté
    comme écarté que s'il passait l'ancienne règle (`candidats`)."""
    t, nom = e["ticker"], e.get("nom") or e["ticker"]
    base = {"cle": t, "actif": t, "categorie": "entreprise", "nom": nom}
    res, rejets = [], []
    cand = cfg["candidats"]
    ecart = (m or {}).get("ecart_mm200_pct")
    # Révisions de bénéfices alors que le cours est en retard (pas en chute)
    if rev is not None and rev >= cand["revision_min_pct"] and ecart is not None and ecart < 0:
        raison = None
        if rev < cfg["revision_min_pct"]:
            raison = f"révision inférieure à {fr(cfg['revision_min_pct'], 0)} %"
        elif analystes < cfg["analystes_min"]:
            raison = f"moins de {cfg['analystes_min']} analystes"
        elif ecart > cfg["ecart_mm200_max"]:
            raison = f"cours moins de {fr(abs(cfg['ecart_mm200_max']), 0)} % sous la MM200 (pas de retard)"
        elif ecart < cfg["ecart_mm200_min"]:
            raison = f"cours plus de {fr(abs(cfg['ecart_mm200_min']), 0)} % sous la MM200 (chute, pas retard)"
        elif e.get("note") is None or e["note"] < cfg["note_min"]:
            raison = f"note de l'agent entreprises inférieure à {cfg['note_min']}"
        if raison:
            rejets.append(("revisions_sous_mm200", raison))
        else:
            res.append({**base, "type": "revisions_sous_mm200",
                        "titre": f"{nom} : BPA attendu relevé de {fr(rev, 1, True)} % en 90 jours, cours {fr(ecart, 1, True)} % sous sa MM200",
                        "explication": f"{analystes} analystes relèvent leur estimation de bénéfice par action de l'exercice ({fr(rev, 1, True)} % "
                                       f"sur 90 jours) alors que le cours reste {fr(ecart, 1, True)} % sous sa moyenne 200 jours, note "
                                       f"{fr(e['note'], 0)}/100 : le marché n'a pas encore suivi.",
                        "mesures": {"revision_90j_pct": rev, "ecart_mm200_pct": ecart, "analystes": analystes, "note": e["note"]}})
    # Rachats d'actions payés par le cash-flow, nombre d'actions réellement en baisse
    if rachats and rachats.get("pct_capi") is not None and rachats["pct_capi"] >= cand["rachats_pct_capi_min"]:
        fcf, var = rachats.get("fcf_12m"), rachats.get("variation_actions_pct")
        raison = None
        if rachats["pct_capi"] < cfg["rachats_pct_capi_min"]:
            raison = f"rachats inférieurs à {fr(cfg['rachats_pct_capi_min'], 0)} % de la capitalisation"
        elif fcf is None:
            raison = "cash-flow disponible inconnu"
        elif rachats["montant"] > fcf:
            raison = "rachats supérieurs au cash-flow disponible (financés par la dette ou la trésorerie)"
        elif var is None:
            raison = "évolution du nombre d'actions inconnue"
        elif var > -cfg["baisse_actions_min_pct"]:
            raison = f"nombre d'actions en baisse de moins de {fr(cfg['baisse_actions_min_pct'], 0)} % sur un an (émissions)"
        if raison:
            rejets.append(("rachats_importants", raison))
        else:
            res.append({**base, "type": "rachats_importants",
                        "titre": f"{nom} : rachats de {fr(rachats['pct_capi'], 1)} % de la capitalisation, payés par le cash-flow, actions {fr(var, 1, True)} % sur un an",
                        "explication": f"Rachats d'actions sur 12 mois équivalant à {fr(rachats['pct_capi'], 1)} % de la capitalisation, couverts à "
                                       f"{fr(rachats['montant'] / fcf * 100, 0)} % par le cash-flow disponible ; nombre d'actions {fr(var, 1, True)} % sur un an, "
                                       f"net des émissions ({rachats['source']}).",
                        "mesures": {"rachats_pct_capi": rachats["pct_capi"], "couverture_fcf_pct": round(rachats["montant"] / fcf * 100, 1),
                                    "variation_actions_pct": var}})
    # Achats groupés : personnes distinctes
    n_dir, n_si = len(acheteurs), len(si)
    if n_dir >= cfg["acheteurs_groupes_min"] or n_si >= cfg["super_investisseurs_min"]:
        morceaux = []
        if n_dir >= cfg["acheteurs_groupes_min"]:
            morceaux.append(f"{n_dir} dirigeants distincts acheteurs sur {cfg['fenetre_achats_jours']} jours ({', '.join(acheteurs[:5])})")
        if n_si >= cfg["super_investisseurs_min"]:
            morceaux.append(f"{n_si} super-investisseurs distincts ont ouvert ou renforcé une position ("
                            + ", ".join(f"{x.get('nom')} : {x['mouvement']}" for x in si[:4]) + ")")
        res.append({**base, "type": "achats_groupes", "titre": f"{nom} : achats groupés d'initiés ou de super-investisseurs",
                    "explication": " ; ".join(morceaux) + ".", "mesures": {"dirigeants_distincts": n_dir, "super_investisseurs_distincts": n_si},
                    "source": "agent initiés (SEC EDGAR, formulaires 4 et 13F)"})
    elif achats_bruts:
        rejets.append(("achats_groupes", "moins de 3 dirigeants ou 2 super-investisseurs distincts (doublons retirés)"))
    return res, rejets


# ------------------------------------------------------------------ pays

def retournement_cli(points: list[tuple[str, float]], cfg: dict) -> dict | None:
    """points : [(« AAAA-MM », valeur)] de l'indicateur avancé. Retournement : dernière valeur au-dessus de la précédente
    d'au moins `remontee_min_pts`, après un creux sous `creux_max` précédé d'une baisse, sur les 7 derniers mois."""
    p = sorted(dict(points).items())[-7:]
    if len(p) < 3:
        return None
    (m1, v1), (m0, v0) = p[-1], p[-2]
    avant = p[:-1]
    i_creux = min(range(len(avant)), key=lambda i: avant[i][1])
    creux = avant[i_creux]
    baisse_avant = i_creux > 0 and avant[0][1] > creux[1]
    ok = v1 - v0 >= cfg["remontee_min_pts"] and creux[1] <= cfg["creux_max"] and baisse_avant and v1 > creux[1]
    return {"retournement": ok, "valeur": v1, "mois": m1, "precedente": v0, "creux": creux[1], "mois_creux": creux[0]}


def signal_pays(p: dict, points: list[tuple[str, float]], cfg: dict, alt: dict | None = None) -> list[dict]:
    r = retournement_cli(points, cfg)
    if not r or not r["retournement"]:
        return []
    v = ((p.get("indicateurs") or {}).get("valorisation")) or {}
    if v.get("a_verifier") or v.get("valeur") is None:
        return []
    basse = v["valeur"] < 0 or (v.get("note") or 0) >= cfg["note_valorisation_min"]
    if not basse:
        return []
    alt_txt = ""
    if alt and alt.get("lecture"):
        alt_txt = f" Données alternatives : activité « {alt['lecture']} » (score {fr(alt.get('score'), 0)}/100)."
    return [{"type": "pays_retournement_cli", "cle": p["code"], "actif": p["code"], "categorie": "pays", "nom": p.get("nom"),
             "titre": f"{p.get('nom')} : indicateur avancé qui se retourne depuis un creux, valorisation basse",
             "explication": f"Indicateur avancé de l'OCDE à {fr(r['valeur'], 2)} en {r['mois']} ({fr(r['valeur'] - r['precedente'], 2, True)} pt), "
                            f"après un creux à {fr(r['creux'], 2)} en {r['mois_creux']} ; PER de {fr(v.get('per'), 1)}, "
                            f"{fr(v['valeur'], 0, True)} % par rapport à la médiane des pays suivis.{alt_txt}",
             "mesures": {"cli": r["valeur"], "creux": r["creux"], "valorisation_relative_pct": v["valeur"]}}]


# ------------------------------------------------------------------ compression

def signal_compression(actif: dict, m: dict | None, cfg: dict) -> list[dict]:
    if not m or m.get("volatilite_percentile_3a") is None:
        return []
    e, d = m["ecart_mm200_pct"], m.get("seances_depuis_sous_mm200")
    if not (m["volatilite_percentile_3a"] <= cfg["decile_max"] and 0 <= e <= cfg["ecart_max_pct"] and d is not None and 0 < d <= cfg["jours_franchissement"]):
        return []
    return [{"type": "compression", "cle": actif["cle"], "actif": actif["cle"], "categorie": actif["categorie"], "nom": actif["nom"],
             "titre": f"{actif['nom']} : volatilité au plus bas et cours qui franchit tout juste sa MM200",
             "explication": f"Volatilité à 3 mois de {fr(m['volatilite_3m_pct'], 1)} % (percentile {fr(m['volatilite_percentile_3a'], 0)} sur 3 ans) ; "
                            f"cours repassé au-dessus de sa MM200 il y a {d} séance(s), {fr(e, 1, True)} % au-dessus.",
             "mesures": {"volatilite_percentile_3a": m["volatilite_percentile_3a"], "ecart_mm200_pct": e}}]


# ------------------------------------------------------------------ convergence

def famille(s: dict, familles: dict) -> str | None:
    return familles.get(s["type"])


def converger(signaux: list[dict], points: dict, cfg: dict) -> tuple[list[dict], list[dict], dict]:
    """Règle de convergence. Un actif est « signal fort » s'il cumule au moins `familles_min` signaux HAUSSIERS de
    familles différentes et un point d'entrée connu et non « Étiré ». Au plus `plafond` signaux forts, classés par nombre de
    familles, puis note décroissante, puis percentile de valorisation croissant. Renvoie (forts, à surveiller, écarts)."""
    familles = cfg["familles"]
    cat_pe = {"entreprise": "entreprises", "pays": "pays", "matiere": "matieres", "or": "matieres"}
    par_actif: dict[str, list[dict]] = {}
    for s in signaux:
        par_actif.setdefault(s.get("actif") or s["cle"], []).append(s)
    candidats, surveiller, ecarts = [], [], Counter()
    for actif, liste in par_actif.items():
        haussiers = [s for s in liste if s.get("sens", "haussier") != "baissier"]
        fams = sorted({famille(s, familles) for s in haussiers if famille(s, familles)})
        cat = next((s["categorie"] for s in liste if s.get("categorie") in cat_pe), None)
        pe = (points.get(cat_pe.get(cat)) or {}).get(actif) if cat else None
        x = {"actif": actif, "cle": actif, "categorie": cat, "nom": (pe or {}).get("nom") or liste[0].get("nom") or actif,
             "familles": [familles.get(f, f) for f in fams],
             "types": sorted({s["type"] for s in liste}), "titres": [s["titre"] for s in liste],
             "statut_entree": (pe or {}).get("statut"), "note": (pe or {}).get("note"),
             "valorisation_percentile": ((pe or {}).get("valorisation") or {}).get("percentile"),
             "ecart_mm200_pct": ((pe or {}).get("mesures") or {}).get("ecart_mm200_pct")}
        if len(fams) < cfg["familles_min"]:
            x["raison"] = "signal isolé (une seule famille)" if fams else "signal baissier seul"
        elif not pe or not pe.get("mesures"):
            x["raison"] = "point d'entrée indisponible (cours insuffisants)"
        elif pe.get("statut") == "Étiré":
            x["raison"] = "point d'entrée « Étiré »"
        else:
            candidats.append(x)
            continue
        ecarts[x["raison"]] += 1
        surveiller.append(x)
    candidats.sort(key=lambda x: (-len(x["familles"]), -(x["note"] if x["note"] is not None else -1),
                                  x["valorisation_percentile"] if x["valorisation_percentile"] is not None else 101, x["nom"]))
    forts = candidats[:cfg["plafond"]]
    for x in candidats[cfg["plafond"]:]:
        x["raison"] = f"au-delà du plafond de {cfg['plafond']} signaux forts"
        ecarts[x["raison"]] += 1
        surveiller.append(x)
    for i, x in enumerate(forts, 1):
        x["rang"] = i
        x["raison"] = f"{len(x['familles'])} familles concordantes : " + ", ".join(x["familles"]).lower()
    surveiller.sort(key=lambda x: (-len(x["familles"]), x["nom"]))
    return forts, surveiller, dict(ecarts)
