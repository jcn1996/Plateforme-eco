"""
Recommandations de Jarvis (fonctions pures, sans IA) : recoupe les avis de tous les agents sur des actions, des pays et
indices, et des thématiques. Lecture seule : ne change ni les signaux, ni les sélections, ni le portefeuille démo.

Chaque agent consulté donne un avis {agent, sens (+1 favorable, 0 neutre, −1 défavorable, None donnée absente), texte}.
Une action n'est conseillée que si elle passe les exclusions (détresse financière, alerte comptable, avis « Éviter »…)
et si assez d'agents sont favorables. Le niveau de confiance ne dépasse jamais « moyenne » : la convergence des signaux
n'est pas encore validée par le backtest.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from .briefing import _age_h, carte, nombre
from .ton import replique

SENS = {"Renforcer fortement": 1, "Renforcer": 1, "Neutre": 0, "Alléger": -1, "Éviter": -1}
ACHAT, PISTE, REPLI, REPRISE = "Achat envisageable", "Piste à étudier", "Attendre un repli", "Attendre un redressement"
OUVERTS = (ACHAT, PISTE)  # point d'entrée favorable ; « piste » quand la confiance est faible
MAX_CONFIANCE = "Jamais au-dessus de « moyenne » : la convergence des signaux n'est pas encore validée par le backtest."


# Objection dite à voix haute, en langage courant (le détail chiffré reste à l'écran)
CONTRE_VOIX = {"Valorisation": "le prix est déjà élevé", "Chef d'orchestre": "le chef d'orchestre est défavorable", "Secteur": "son secteur est mal noté", "Pays": "son pays est mal noté",
               "Macro": "la phase économique de son pays est défavorable aux actions", "Géopolitique": "le risque géopolitique de son pays est élevé",
               "Risque": "le risque de son pays est élevé", "Initiés": "des dirigeants vendent massivement", "Anticipation": "le cours est déjà monté très haut"}


def avis(agent: str, nom: str, sens: int | None, texte: str) -> dict:
    return {"agent": agent, "nom": nom, "sens": sens, "texte": texte}


def _donnees(x) -> dict:
    return (x or {}).get("donnees") or {}


def _index(liste, cle="cle") -> dict:
    return {x.get(cle): x for x in liste or [] if x.get(cle)}


def _recent(jour: str | None, maintenant: datetime, jours: int) -> bool:
    return bool(jour) and jour[:10] >= (maintenant.date() - timedelta(days=jours)).isoformat()


def moyenne_40_semaines(hebdo) -> tuple[float, float] | None:
    """(moyenne, écart du cours en %) sur 40 semaines : équivalent hebdomadaire de la moyenne à 200 jours."""
    v = [float(x[1]) for x in hebdo or [] if x and x[1]]
    if len(v) < 40:
        return None
    m = sum(v[-40:]) / 40
    return m, (v[-1] / m - 1) * 100


def _zone(fiche: dict, pays: dict) -> str:
    """Zone des secteurs du chef d'orchestre où ranger la société."""
    if fiche.get("pays") == "US":
        return "etats_unis"
    if fiche.get("region") == "europe":
        return "europe"
    return "emergents" if (pays.get(fiche.get("pays")) or {}).get("zone") in ("emergents", "chine") else "monde"


def _avis_note(agent: str, nom: str, note: float | None, texte: str) -> dict:
    return avis(agent, nom, None if note is None else 1 if note >= 60 else -1 if note < 35 else 0, texte)


# ------------------------------------------------------------------ Actions

def examiner_action(ticker: str, fiche: dict, ctx: dict, maintenant: datetime, cfg: dict) -> dict:
    """Avis de chaque agent, exclusions, point d'entrée et conclusion pour une société."""
    sf, ch, li = ctx["forts"].get(ticker), ctx["entreprises"].get(ticker), ctx["liste"].get(ticker)
    reco = fiche.get("recommandation") or {}
    altman = ((fiche.get("analyse_financiere") or {}).get("details") or {}).get("altman") or {}
    liste, exclus = [], []

    # Exclusions : jamais de conseil d'achat, quels que soient les autres avis
    if altman.get("zone") == "détresse":
        exclus.append(f"zone de détresse financière (Z-score d'Altman {nombre(altman['z'], 2)})")
    for a in fiche.get("alertes") or []:
        exclus.append(f"alerte comptable : {a['titre'][0].lower()}{a['titre'][1:]} ({a['texte']})")
    if reco.get("si_non_detenu") == "Éviter":
        exclus.append("l'agent entreprises dit « Éviter »")
    if ch and SENS.get(ch.get("verdict")) == -1:
        exclus.append(f"le chef d'orchestre dit « {ch['verdict']} »")
    if li and li.get("alerte_sortie"):
        exclus.append("alerte de sortie dans « Où investir »")
    if not _recent(reco.get("date_cours"), maintenant, cfg["age_max_cours_j"]):
        exclus.append("cours absent ou trop ancien")

    liste.append(avis("chef", "Signaux d'achat forts", 1 if sf else 0, f"{sf['nombre_signaux']} signaux convergents" if sf else "pas dans la liste du jour"))
    dit = reco.get("si_non_detenu")
    liste.append(avis("entreprises", "Entreprises", {"Acheter": 1, "Attendre": 0, "Acheter sur repli": 0, "Éviter": -1}.get(dit), f"« {dit} », note {fiche.get('note')}/100" if dit else "avis non publié"))
    liste.append(avis("chef", "Chef d'orchestre", SENS.get(ch["verdict"]) if ch else None, f"« {ch['verdict']} », score {nombre(ch['score'], 0)}/100" if ch else "société non suivie"))
    liste.append(avis("backtest", "Où investir (règles du backtest)", 1 if li else 0, f"retenue, conviction {li['conviction']}" if li else "non retenue"))
    ecart = (reco.get("valeur") or {}).get("ecart_pct") if (reco.get("valeur") or {}).get("fiable") else None
    statut = ((sf or {}).get("valorisation") or {}).get("statut")
    sens = 1 if statut == "attractive" else -1 if statut == "tendue" else None if ecart is None and not statut else 0
    if not statut and ecart is not None:
        sens = 1 if ecart >= 15 else -1 if ecart <= -20 else 0
    liste.append(avis("entreprises", "Valorisation", sens, "; ".join(t for t in (f"valorisation {statut}" if statut else "", f"valeur estimée {'+' if ecart > 0 else ''}{nombre(ecart, 0)} % par rapport au cours" if ecart is not None else "") if t).replace(";", " ;") or "non calculable"))
    ini = ctx["inities"].get(ticker)
    if ini:
        achats, ventes = ini.get("texte_achats"), ini.get("ventes_massives")
        v = ventes.get("texte") if isinstance(ventes, dict) else str(ventes or "")
        liste.append(avis("inities", "Initiés", -1 if ventes else 1 if (ini.get("score_achats") or 0) >= 50 else 0, v or achats or ini.get("texte_conviction") or "rien de notable"))
    else:
        liste.append(avis("inities", "Initiés", None, "aucune donnée"))
    zone = _zone(fiche, ctx["pays"])
    sec = ctx["secteurs"].get(f"{zone}:{fiche.get('secteur_gics')}")
    liste.append(avis("chef", "Secteur", SENS.get(sec["verdict"]) if sec else None, f"{sec['nom']} : « {sec['verdict']} »" if sec else "secteur non suivi"))
    p = ctx["pays"].get(fiche.get("pays"))
    liste.append(avis("pays", "Pays", SENS.get(p["verdict"]) if p else None, f"{p['nom']} : « {p['verdict']} », score {nombre(p['score'], 0)}/100" if p else "pays non suivi"))
    fam = (p or {}).get("familles") or {}
    for cle, agent, nom in (("cycle", "macro", "Macro"), ("geopolitique", "geopolitique", "Géopolitique"), ("risque", "risque", "Risque")):
        x = ((ch or {}).get("familles") or {}).get(cle) or fam.get(cle) or {}
        liste.append(_avis_note(agent, nom, x.get("note"), x.get("texte") or "aucune donnée"))

    # Point d'entrée : agent anticipation, sinon écart à la moyenne de 40 semaines
    pe = ctx["entrees"].get(ticker) or {}
    m = moyenne_40_semaines(fiche.get("cours_hebdo"))
    mes = pe.get("mesures") or {}
    gap, moy = (mes.get("ecart_mm200_pct"), mes.get("mm200")) if mes.get("mm200") and _recent(mes.get("date"), maintenant, cfg["age_max_cours_j"]) else (m[1], m[0]) if m else (None, None)
    st = pe.get("statut")
    liste.append(avis("anticipation", "Anticipation", 1 if st in cfg["statuts_favorables"] else -1 if st == "Étiré" else 0 if pe else None, f"« {st} »" if st else "aucun cas particulier" if pe else "société non suivie"))
    if gap is None:
        action, entree = REPRISE, "Tendance non calculable : pas d'achat sans point d'entrée."
    elif gap > cfg["etire_pct"] or st in ("Étiré", "Bonne thèse, attendre un repli"):
        action, entree = REPLI, f"Cours {nombre(gap, 0)} % au-dessus de sa moyenne à 200 jours : mieux vaut attendre un repli."
    elif gap < 0 and st not in cfg["statuts_favorables"]:
        action, entree = REPRISE, f"Cours {nombre(abs(gap), 0)} % sous sa moyenne à 200 jours : attendre qu'il repasse au-dessus."
    else:
        action, entree = ACHAT, f"Cours {nombre(abs(gap), 0)} % {'au-dessus' if gap >= 0 else 'au-dessous'} de sa moyenne à 200 jours ; entrer en plusieurs fois."

    plus = sum(a["sens"] == 1 for a in liste)
    moins = sum(a["sens"] == -1 for a in liste)
    devise = reco.get("devise") or ""
    tort = list(reco.get("conditions_invalidation") or [])[:2]
    if moy and gap is not None and gap >= 0:
        tort.append(f"Cours durablement sous {nombre(moy, 2)} {devise} (moyenne à 200 jours).".replace("  ", " "))
    pour, contre = [], []
    if sf:
        pour.append(sf["verdict"].split(" : ", 1)[-1].split(" ; ")[0].split(", confirmés")[0][:1].upper() + sf["verdict"].split(" : ", 1)[-1].split(" ; ")[0].split(", confirmés")[0][1:] + ".")
    if fiche.get("verdict"):
        points = fiche["verdict"].split("points forts : ")
        pour.append(f"Points forts des comptes : {points[1].split(' ; point')[0].rstrip('.')}." if len(points) > 1 else fiche["verdict"])
    contre += [f"{a['nom']} : {a['texte'].rstrip('.')}." for a in liste if a["sens"] == -1]
    # Les objections propres à la société passent avant la remarque générale sur le chiffre d'affaires
    contre += sorted(fiche.get("contre_scenario") or [], key=lambda t: t.startswith("La croissance du chiffre d'affaires repose"))
    return {"id": f"action-{ticker}", "famille": "action", "cle": ticker, "nom": fiche.get("nom") or ticker, "symbole": ticker, "pays": fiche.get("pays"), "secteur": fiche.get("secteur_gics"),
            "secteur_nom": fiche.get("secteur_nom"), "action": action, "entree": entree, "avis": liste, "favorables": plus, "defavorables": moins,
            "pour": pour or ["non publié"], "contre": contre[:4] or ["Aucune objection publiée : cela ne veut pas dire qu'il n'y en a pas."], "changer_avis": tort,
            "exclusions": exclus, "contre_voix": next((CONTRE_VOIX[a["nom"]] for a in liste if a["sens"] == -1 and a["nom"] in CONTRE_VOIX), None), "cours": reco.get("cours"), "devise": devise, "date_cours": reco.get("date_cours"), "fort": bool(sf)}


def confiance(favorables: int, defavorables: int, cfg: dict) -> str:
    return "moyenne" if favorables >= cfg["favorables_moyenne"] and defavorables <= 1 else "faible"


def choisir_actions(ctx: dict, lire_fiche, maintenant: datetime, cfg: dict) -> tuple[list[dict], list[dict]]:
    """Actions conseillées (signaux forts d'abord, un secteur une seule fois) et candidates écartées avec leurs raisons."""
    tickers = list(ctx["forts"]) + [t for t, x in ctx["entreprises"].items() if SENS.get(x.get("verdict")) == 1] + list(ctx["liste"])
    examens = []
    for t in dict.fromkeys(tickers):
        fiche = lire_fiche(t)
        if fiche:
            examens.append(examiner_action(t, fiche, ctx, maintenant, cfg))
    bons, ecartes = [], []
    for e in examens:
        if e["exclusions"]:
            ecartes.append(e)
        elif e["favorables"] >= cfg["favorables_min"] and e["favorables"] - e["defavorables"] >= cfg["ecart_min"]:
            e["confiance"] = confiance(e["favorables"], e["defavorables"], cfg)
            if e["action"] == ACHAT and e["confiance"] == "faible":
                e["action"] = PISTE
            bons.append(e)
        elif e["fort"] or e["cle"] in ctx["liste"]:
            e["exclusions"] = [f"convergence insuffisante : {e['favorables']} favorable(s), {e['defavorables']} défavorable(s)"]
            ecartes.append(e)
    # Achat envisageable, puis piste, puis attente ; à égalité : les signaux forts, puis la convergence
    bons.sort(key=lambda e: ((ACHAT, PISTE).index(e["action"]) if e["action"] in OUVERTS else 2, not e["fort"], -(e["favorables"] - e["defavorables"]), e["cle"]))
    choix, secteurs = [], set()
    for e in bons:
        if e["secteur"] in secteurs:
            continue
        secteurs.add(e["secteur"])
        choix.append(e)
        if len(choix) == cfg["max"]:
            break
    ecartes.sort(key=lambda e: (not e["fort"], e["cle"]))
    return choix, [{"cle": e["cle"], "nom": e["nom"], "origine": "Signaux d'achat forts" if e["fort"] else "Où investir" if e["cle"] in ctx["liste"] else "Chef d'orchestre", "raisons": e["exclusions"]} for e in ecartes]


# ------------------------------------------------------------------ Pays, indices et thématiques (chef d'orchestre : il pèse déjà tous les agents)

def _avis_familles(x: dict) -> list[dict]:
    return [_avis_note(f.get("agent") or "chef", f.get("libelle") or k, f.get("note"), f.get("texte") or "") for k, f in (x.get("familles") or {}).items()]


def examiner_fonds(x: dict, famille: str, maintenant: datetime, cfg: dict) -> dict | None:
    """Pays ou secteur « Renforcer » : None s'il n'a ni fonds coté, ni tendance récente."""
    t = x.get("suivi_tendance") or {}
    if SENS.get(x.get("verdict")) != 1 or not x.get("symbole") or not _recent(t.get("date"), maintenant, cfg["age_max_cours_j"]):
        return None
    liste = _avis_familles(x)
    gap = (t["cours"] / t["mm200"] - 1) * 100 if t.get("mm200") else None
    if gap is None or gap < 0:
        action, entree = REPRISE, "Cours sous sa moyenne à 200 jours : attendre qu'il repasse au-dessus." if gap is not None else "Tendance non calculable."
    elif x.get("tendance_excessive") or gap > cfg["etire_pct"]:
        action, entree = REPLI, f"Cours {nombre(gap, 0)} % au-dessus de sa moyenne à 200 jours : mieux vaut attendre un repli."
    else:
        action, entree = ACHAT, f"Cours {nombre(gap, 0)} % au-dessus de sa moyenne à 200 jours ; entrer en plusieurs fois."
    textes = {k: f for k, f in (x.get("familles") or {}).items()}
    dire = lambda l: [f"{i['famille']} : {(textes.get(i['cle']) or {}).get('texte') or ''}".rstrip(" :.") + "." for i in l or []]
    sym = x["symbole"]
    plus, moins = sum(a["sens"] == 1 for a in liste), sum(a["sens"] == -1 for a in liste)
    tort = [s for s in x.get("donner_tort") or [] if not any(s.startswith(f"{i['famille']} (") for i in x.get("contre") or [])][:2]
    if t.get("mm200") and gap is not None and gap >= 0:
        tort.append(f"Cours du fonds durablement sous {nombre(t['mm200'], 2)} (moyenne à 200 jours).")
    sur = "moyenne" if x.get("conviction") in ("moyenne", "forte") and action == ACHAT else "faible"
    if action == ACHAT and sur == "faible":
        action = PISTE
    return {"id": f"{famille}-{x['cle']}", "famille": famille, "cle": x["cle"], "nom": x["nom"], "symbole": sym, "secteur": x.get("secteur"), "score": x["score"], "action": action, "entree": entree,
            "avis": liste, "favorables": plus, "defavorables": moins, "pour": dire(x.get("pour"))[:3] or ["non publié"], "contre": dire(x.get("contre"))[:3] or ["Aucune objection publiée : cela ne veut pas dire qu'il n'y en a pas."],
            "changer_avis": tort, "confiance": sur,
            "cours": t.get("cours"), "devise": x.get("devise") or "", "date_cours": t.get("date"),
            "note_fonds": None if "." in sym else f"{sym} est coté aux États-Unis : souvent indisponible en Europe, chercher un fonds européen (UCITS) équivalent."}


def choisir_fonds(liste, famille: str, maintenant: datetime, cfg: dict) -> list[dict]:
    res, vus = [], set()
    ex = [e for x in liste or [] if (e := examiner_fonds(x, famille, maintenant, cfg))]
    ex.sort(key=lambda e: ((ACHAT, PISTE).index(e["action"]) if e["action"] in OUVERTS else 2, -e["score"]))
    for e in ex:
        cle = e["secteur"] or e["cle"]
        if cle not in vus:
            vus.add(cle)
            res.append(e)
    return res[:cfg["max"]]


# ------------------------------------------------------------------ Assemblage

def _suivre(idee: dict, precedents: dict, jour: str) -> dict:
    """Date et cours du premier conseil : l'écran montre l'évolution depuis, bonne ou mauvaise."""
    p = precedents.get(idee["id"]) or {}
    garde = p.get("depuis") and (p.get("action") in OUVERTS) == (idee["action"] in OUVERTS)
    return {**idee, "depuis": p["depuis"] if garde else jour, "cours_depuis": p.get("cours_depuis") if garde else idee["cours"]}


def conseiller(lus: dict, lire_fiche, maintenant: datetime, jour: str, cfg: dict, precedent: dict | None = None) -> dict:
    """Toutes les recommandations du jour. `lire_fiche(ticker)` : fiche détaillée de l'agent entreprises, ou None."""
    c, sf = _donnees(lus.get("chef")), _donnees(lus.get("signaux_forts"))
    manques = []
    for cle, nom in (("chef", "chef d'orchestre"), ("signaux_forts", "signaux d'achat forts")):
        age = _age_h(((lus.get(cle) or {}).get("meta") or {}).get("genere_le"), maintenant)
        if age is None or age > cfg["age_max_h"]:
            manques.append(f"{nom} : données absentes ou trop anciennes")
    ok_chef, ok_forts = not any(m.startswith("chef") for m in manques), not any(m.startswith("signaux") for m in manques)
    if not ok_chef:
        c = {}
    for cle, nom in (("anticipation", "anticipation"), ("inities", "initiés")):
        if not lus.get(cle):
            manques.append(f"agent {nom} : données absentes")
    ctx = {"forts": _index([x for x in sf.get("lignes") or [] if x.get("type") == "entreprise"], "ticker") if ok_forts else {},
           "entreprises": _index(c.get("entreprises")), "liste": _index([x for x in (c.get("liste") or {}).get("lignes") or [] if x.get("categorie") == "entreprises"]),
           "secteurs": _index(c.get("secteurs")), "pays": _index(c.get("pays")), "inities": _donnees(lus.get("inities")).get("societes") or {},
           "entrees": (_donnees(lus.get("anticipation")).get("points_entree") or {}).get("entreprises") or {}}
    # Sans le chef d'orchestre, le recoupement est impossible : aucun conseil
    actions, ecartees = choisir_actions(ctx, lire_fiche, maintenant, cfg) if ok_chef else ([], [])
    avant = {x["id"]: x for l in ("actions", "indices", "themes") for x in (precedent or {}).get(l) or []}
    suivre = lambda l: [_suivre(x, avant, jour) for x in l]
    r = c.get("regime") or {}
    taille = sf.get("taille") or {} if ok_forts else {}
    us = ctx["pays"].get("US")
    themes = choisir_fonds(c.get("secteurs"), "theme", maintenant, cfg)
    for x in actions:
        t = next((t for t in themes if t["secteur"] == x["secteur"]), None)
        x["doublon"] = f"Même secteur que la thématique « {t['nom']} » : choisir l'une ou l'autre, pas les deux." if t else None
    return {
        "date": jour, "disponible": ok_chef, "manques": manques,
        "contexte": {"palier": r.get("palier"), "phase_monde": r.get("phase_monde"), "score_risque": r.get("score_risque"),
                     "etats_unis": {"verdict": us["verdict"], "score": us["score"]} if us else None},
        "taille": taille.get("texte") or "Taille non suggérée : palier de risque indisponible.",
        "actions": suivre(actions), "indices": suivre(choisir_fonds(c.get("pays"), "indice", maintenant, cfg)), "themes": suivre(themes),
        "ecartees": ecartees,
        "regle": (f"Actions : au moins {cfg['favorables_min']} avis favorables et {cfg['ecart_min']} de plus que les défavorables ; un seul titre par secteur ; exclusion en cas de détresse financière, "
                  "d'alerte comptable ou d'avis « Éviter ». Indices et thématiques : verdict « Renforcer » du chef d'orchestre, qui pèse tous les agents. " + MAX_CONFIANCE),
    }


AGENT_BULLE = {"action": "entreprises", "indice": "pays", "theme": "chef"}
TITRES = {"action": "Action", "indice": "Indice pays", "theme": "Thématique"}


def nom_dit(nom: str) -> str:
    """Nom lu à voix haute, sans la forme juridique (« Astellas Pharma Inc. » : « Astellas Pharma »)."""
    court = re.sub(r"[,\s]+(Inc|Ltd|Corp|Corporation|PLC|plc|PJSC|S\.?A|SE|AG|N\.?V|Co|Holdings?|Group|Limited|Company|S\.p\.A)\.?(?=$|[,\s])", "", nom).strip(" ,.")
    return (court or nom).replace(" — ", ", ")


def carte_conseil(x: dict, taille: str) -> dict:
    voix = [f"{TITRES[x['famille']]} : {nom_dit(x['nom'])}. {x['action']}, confiance {x['confiance']}",
            f"{x['favorables']} avis pour, {x['defavorables'] or 'aucun'} contre"]
    if x["famille"] == "action":
        voix.append(f"Le hic ? {x['contre_voix'][0].upper()}{x['contre_voix'][1:]}" if x.get("contre_voix") else "Les objections sont à l'écran")
    return carte(x["id"], "conseil", AGENT_BULLE[x["famille"]], f"{x['nom']} · {x['symbole']}", voix,
                 [("Avis", f"{x['action']} · confiance {x['confiance']} · {x['favorables']} pour, {x['defavorables']} contre"),
                  ("Pourquoi", x["pour"][0]), ("Pourquoi pas", x["contre"][0]), ("Point d'entrée", x["entree"]), ("Taille", taille),
                  ("J'ai tort si", x["changer_avis"][0] if x["changer_avis"] else None)],
                 x["date_cours"], "Synthèse des agents", {"type": "conseils"}) | ({"humeur": "unanime"} if not x["defavorables"] else {})


def cartes_conseils(c: dict) -> tuple[list[dict], list[dict]]:
    """(cartes des actions, cartes des indices et thématiques) pour le briefing : une idée de chaque pour les fonds."""
    route = {"type": "conseils"}
    if not c["disponible"]:
        return [carte("conseils-indisponibles", "rien", "chef", "Recommandations", ["Je ne peux rien conseiller aujourd'hui : les données du chef d'orchestre manquent ou sont trop anciennes", "Donc rien à faire"],
                      date_donnee=c["date"], source="Synthèse des agents", route=route, disponible=False)], []
    actions = [carte_conseil(x, c["taille"]) for x in c["actions"] if x["action"] in OUVERTS]
    if actions and not any(x["action"] == ACHAT for x in c["actions"]):
        tete = ["Côté actions, rien de solide aujourd'hui.", replique("pistes", c["date"]), "Il reste quelques pistes."]
        actions[0]["voix"] = tete + actions[0]["voix"]
    fonds = [carte_conseil(l[0], c["taille"]) for l in (c["indices"], c["themes"]) if l and l[0]["action"] in OUVERTS]
    if not actions:
        rien = "Actions : aucun achat solide aujourd'hui" if fonds else "Aucun signal solide : rien à faire aujourd'hui"
        attente = ", ".join(x["nom"] for x in c["actions"])
        actions = [carte("rien-a-faire", "rien", "chef", rien.split(" : ")[-1][0].upper() + rien.split(" : ")[-1][1:], [rien], [("À surveiller", f"{attente} (pas de bon point d'entrée aujourd'hui)" if attente else None), ("Règle", c["regle"])],
                         c["date"], "Synthèse des agents", route) | {"humeur": "rien"}]
    return actions, fonds
