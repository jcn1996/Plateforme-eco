"""
Agent anticipation (sans IA) : repérer les mouvements haussiers AVANT qu'ils soient installés, au lieu de confirmer une
tendance déjà faite.

Deux modes :
- « complet » (chaque lundi) : réserves d'or des banques centrales (FMI ; Chine : réserves déclarées par la PBoC ;
  World Gold Council en vérification croisée), flux des ETF or (parts de GLD et IAU), rachats d'actions (Yahoo
  Finance), cours sur 6 ans des actifs suivis ; lecture des autres agents (COT des commerciaux, 13F et achats
  d'initiés, révisions de bénéfices, comptes, données alternatives, indicateurs avancés) ; tous les signaux ;
- « entree » (chaque jour, léger) : cours et parts des ETF or ; point d'entrée, compression et convergence ; les
  signaux hebdomadaires de la dernière exécution complète sont repris tels quels.

Sorties : data/anticipation.json (appli, chef d'orchestre), data/signaux/anticipation.json (chef d'orchestre et
contradicteur), data/anticipation/suivi.json (validation à 3, 6 et 12 mois), data/historique/anticipation/,
data/recap/anticipation-AAAA-MM-JJ.md, data/journal/agent-anticipation.json.

Règles de conduite : agents/anticipation/regles.md. Les signaux restent « en test » (poids 0 chez le chef
d'orchestre) tant que le suivi ne les a pas validés ET qu'une personne n'a pas décidé d'en tenir compte.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ..commun import sante
from ..commun.journal import journal
from ..commun.sortie import ecrire_json, enveloppe, lire_json
from . import analyse as A
from . import suivi as S
from .sources import Capture, FournisseurReel, FournisseurTest, depuis_jour, depuis_mois

LOG = journal("agent-anticipation")
VERSION_AGENT = "1.1"
VERSION_REGLES = 2  # 2 : signaux resserrés, convergence (signaux forts), or regroupé
DOSSIER = Path(__file__).resolve().parent
RACINE = DOSSIER.parents[1]
WORKFLOW = "agent-anticipation.yml"
FICHIER_JOURNAL = "agent-anticipation.json"
SYMBOLE_OR = "GC=F"

NOMS_SOURCES = {
    "fmi_or": "FMI, réserves d'or officielles (API SDMX, jeu IL, mensuel ; Chine : déclarations de la PBoC)",
    "wgc": "World Gold Council, statistiques mensuelles des banques centrales (vérification croisée)",
    "etf_parts": "Émetteurs des ETF or : SSGA (fichier des VL quotidiennes de GLD), iShares (page du fonds IAU)",
    "cours": "Yahoo Finance via yfinance, cours quotidiens sur 6 ans des actifs suivis",
    "rachats": "Yahoo Finance via yfinance, rachats, cash-flow disponible et nombre d'actions trimestriels",
}
ACCESSOIRES = {"wgc"}  # échec = information, sans dégrader l'agent


# ------------------------------------------------------------------ lecture des autres agents

def lire(data: Path, nom: str):
    j = lire_json(data / nom)
    if j is None:
        return None
    return j.get("donnees") if isinstance(j, dict) and "donnees" in j else j


class Contexte:
    """Données des autres agents (lecture seule)."""

    def __init__(self, data: Path, surveillance: Path):
        self.data = Path(data)
        self.pays = [p for p in (lire(data, "pays.json") or []) if isinstance(p, dict) and p.get("code")]
        mp = lire(data, "matieres_premieres.json") or {}
        self.matieres = [m for m in mp.get("matieres") or [] if isinstance(m, dict)]
        self.entreprises = {e["ticker"]: e for e in (lire(data, "entreprises.json") or []) if isinstance(e, dict) and e.get("ticker")}
        self.dynamique = ((lire_json(data / "entreprises" / "dynamique.json") or {}).get("societes")) or {}
        self.comptes = ((lire_json(data / "entreprises" / "comptes.json") or {}).get("societes")) or {}
        ini = lire(data, "inities.json") or {}
        self.inities = ini.get("societes") or {}
        self.achats_dirigeants = ((ini.get("dirigeants") or {}).get("achats")) or []
        alt = lire(data, "donnees_alternatives.json") or {}
        self.alternatives = {p["code"]: p for p in alt.get("pays") or [] if isinstance(p, dict) and p.get("code")}
        self.macro = lire(data, "macro.json") or {}
        self.surveillance = {s.get("ticker") for s in ((lire_json(surveillance) or {}).get("societes") or []) if s.get("ticker")}
        port = lire(data, "portefeuille.json") or {}
        self.portefeuille = {p.get("ticker") for p in port.get("positions") or [] if p.get("ticker")}
        self.pepites = {p.get("ticker") for p in (lire(data, "pepites.json") or []) if isinstance(p, dict) and p.get("ticker")}
        chef = lire(data, "chef.json") or {}
        self.chef = {l.get("ticker") for l in ((chef.get("liste") or {}).get("lignes") or []) if l.get("ticker")} \
            | {x.get("ticker") for x in (((chef.get("selections") or {}).get("entreprises") or {}).get("retenues") or []) if x.get("ticker")}
        self.lus = {"pays.json": bool(self.pays), "matieres_premieres.json": bool(self.matieres), "entreprises.json": bool(self.entreprises),
                    "entreprises/dynamique.json": bool(self.dynamique), "entreprises/comptes.json": bool(self.comptes),
                    "inities.json": bool(self.inities), "donnees_alternatives.json": bool(self.alternatives), "macro.json": bool(self.macro)}


def entreprises_suivies(ctx: Contexte, cfg: dict) -> list[str]:
    """Surveillance, portefeuille démo, pépites, liste du chef d'orchestre ; puis les candidates aux signaux (révisions
    à la hausse, achats groupés), dans la limite de `suivies_max`."""
    ce = cfg["entreprises"]
    cand = ce["candidats"]
    prioritaires = [t for t in sorted(ctx.surveillance | ctx.portefeuille | ctx.pepites | ctx.chef) if t in ctx.entreprises]
    candidates = []
    for t, e in ctx.entreprises.items():
        rev = A.revision_90j(ctx.dynamique.get(t), cand["analystes_min"])
        ini = ctx.inities.get(t) or {}
        if (rev is not None and rev >= cand["revision_min_pct"]) or (ini.get("acheteurs_30j") or 0) >= ce["acheteurs_groupes_min"] \
                or len(A.super_investisseurs_distincts(ini)) >= ce["super_investisseurs_min"]:
            candidates.append((-(rev or 0), t))
    vus = set(prioritaires)
    res = list(prioritaires)
    for _, t in sorted(candidates):
        if t not in vus:
            res.append(t)
            vus.add(t)
    return res[:ce["suivies_max"]]


# ------------------------------------------------------------------ collecte

def appeler(nom: str, appel, etats: dict):
    try:
        r = appel()
        etats[nom] = "ok" if r else "vide"
        LOG.info("Source %s : %s", nom, etats[nom])
        return r
    except Exception as e:  # une source en panne n'arrête pas l'agent
        etats[nom] = f"erreur : {str(e)[:160]}"
        (LOG.warning if nom in ACCESSOIRES else LOG.error)("Source %s indisponible : %s", nom, str(e)[:200])
        return None


# ------------------------------------------------------------------ historique (PER des pays, indicateurs avancés)

def lire_historique(dossier: Path, aujourdhui: date, annees: int = 5) -> list[dict]:
    limite = (aujourdhui - timedelta(days=annees * 365)).isoformat()
    res = []
    for chemin in sorted(Path(dossier).glob("????-??-??.json")):
        if chemin.stem >= limite and chemin.stem < aujourdhui.isoformat():
            res.append({"date": chemin.stem, **((lire_json(chemin) or {}).get("donnees") or {})})
    return res


def points_cli(p: dict, historique: list[dict]) -> list[tuple[str, float]]:
    ia = ((p.get("indicateurs") or {}).get("indicateur_avance")) or {}
    pts = {}
    for h in historique:
        pts.update((h.get("cli_pays") or {}).get(p["code"]) or {})
    if ia.get("valeur") is not None and ia.get("date"):
        pts[ia["date"]] = ia["valeur"]
        prec = ia.get("precedent") or {}
        if prec.get("valeur") is not None and prec.get("date"):
            pts.setdefault(prec["date"], prec["valeur"])
        if ia.get("valeur_3_mois") is not None:
            a, m = (int(x) for x in ia["date"].split("-"))
            m -= 3
            if m <= 0:
                a, m = a - 1, m + 12
            pts.setdefault(f"{a}-{m:02d}", ia["valeur_3_mois"])
    return sorted(pts.items())


def per_pays(p: dict) -> float | None:
    v = ((p.get("indicateurs") or {}).get("valorisation")) or {}
    return v.get("per")


# ------------------------------------------------------------------ point d'entrée par actif

def actifs(ctx: Contexte, suivies: list[str]) -> list[dict]:
    res = []
    for p in ctx.pays:
        if p.get("etf"):
            res.append({"categorie": "pays", "cle": p["code"], "nom": p.get("nom") or p["code"], "symbole": p["etf"], "note": p.get("note")})
    for m in ctx.matieres:
        if m.get("symbole"):
            res.append({"categorie": "matiere", "cle": m["cle"], "nom": m["nom"], "symbole": m["symbole"], "note": m.get("note")})
    for t in suivies:
        e = ctx.entreprises[t]
        res.append({"categorie": "entreprise", "cle": t, "nom": e.get("nom") or t, "symbole": t, "note": e.get("note")})
    return res


def positionnement(a: dict, ctx: Contexte) -> dict | None:
    if a["categorie"] == "entreprise":
        ini = ctx.inities.get(a["cle"]) or {}
        if ini.get("score_achats") is None and ini.get("conviction") is None:
            return None
        return {"texte": "; ".join(x for x in (ini.get("texte_achats"), ini.get("texte_conviction")) if x),
                "achats_initiés": ini.get("score_achats"), "super_investisseurs": ini.get("conviction")}
    if a["categorie"] == "matiere":
        m = next((x for x in ctx.matieres if x["cle"] == a["cle"]), {})
        pos = (m.get("sous_notes") or {}).get("positionnement") or {}
        c = pos.get("commerciaux")
        if c:
            return {"texte": f"commerciaux au percentile {A.fr(c['percentile'], 0)} sur 3 ans", "percentile_commerciaux": c["percentile"]}
        if pos.get("percentile") is not None:
            return {"texte": f"gérants (managed money) au percentile {A.fr(pos['percentile'], 0)} sur 3 ans", "percentile_gerants": pos["percentile"]}
        return None
    p = next((x for x in ctx.pays if x["code"] == a["cle"]), {})
    fl = ((p.get("detail") or {}).get("flux_etrangers")) or {}
    if fl.get("note") is None:
        return None
    return {"texte": f"flux étrangers : note {A.fr(fl['note'], 0)}/100", "note_flux": fl["note"]}


def ameliore(a: dict, ctx: Contexte, cfg: dict) -> tuple[bool, str]:
    """Fondamentaux qui s'améliorent (règle centrale) : (oui/non, pourquoi)."""
    if a["categorie"] == "entreprise":
        e = ctx.entreprises[a["cle"]]
        rev = A.revision_90j(ctx.dynamique.get(a["cle"]), cfg["entreprises"]["analystes_min"])
        if rev is not None and rev > 0:
            return True, f"BPA attendu {A.fr(rev, 1, True)} % sur 90 jours"
        prec = (e.get("precedent") or {}).get("note")
        if prec is not None and e.get("note") is not None and e["note"] > prec:
            return True, f"note en hausse ({A.fr(prec, 0)} → {A.fr(e['note'], 0)})"
        return False, "pas de révision à la hausse ni de note en progrès"
    if a["categorie"] == "pays":
        p = next(x for x in ctx.pays if x["code"] == a["cle"])
        ia = ((p.get("indicateurs") or {}).get("indicateur_avance")) or {}
        if (ia.get("pente_3_mois") or 0) > 0:
            return True, f"indicateur avancé {A.fr(ia['pente_3_mois'], 2, True)} pt sur 3 mois"
        alt = ctx.alternatives.get(a["cle"]) or {}
        if alt.get("lecture") == "accélération":
            return True, "données alternatives en accélération"
        return False, "indicateur avancé sans amélioration"
    m = next(x for x in ctx.matieres if x["cle"] == a["cle"])
    sn = m.get("sous_notes") or {}
    for k, lib in (("stocks", "stocks"), ("courbe", "courbe des prix à terme")):
        if ((sn.get(k) or {}).get("note") or 0) >= 55:
            return True, f"{lib} favorables ({A.fr(sn[k]['note'], 0)}/100)"
    c = ((sn.get("positionnement") or {}).get("commerciaux")) or {}
    if (c.get("percentile") or 0) >= 70:
        return True, f"commerciaux acheteurs (percentile {A.fr(c['percentile'], 0)})"
    return False, "ni stocks, ni courbe, ni commerciaux favorables"


def valorisation(a: dict, mesures: dict | None, ctx: Contexte, serie, historique: list[dict], cfg: dict) -> dict | None:
    if a["categorie"] == "entreprise":
        v = A.valorisation_entreprise(serie, ctx.comptes.get(a["cle"]), cfg["point_entree"]["annees_valorisation"])
        return v or A.valorisation_par_cours(mesures)
    if a["categorie"] == "pays":
        p = next(x for x in ctx.pays if x["code"] == a["cle"])
        hist = [h["per_pays"][a["cle"]] for h in historique if (h.get("per_pays") or {}).get(a["cle"]) is not None]
        actuel = per_pays(p)
        v = A.valorisation_historique(hist + ([actuel] if actuel is not None else []), actuel, "PER de l'ETF du pays (historique propre de l'agent)")
        return v or A.valorisation_par_cours(mesures)
    return A.valorisation_par_cours(mesures)


def points_entree(liste: list[dict], cours: dict, ctx: Contexte, historique: list[dict], cfg: dict) -> dict:
    cpe = cfg["point_entree"]
    res = {"pays": {}, "matieres": {}, "entreprises": {}}
    for a in liste:
        serie = cours.get(a["symbole"])
        m = A.mesures_prix(serie, cpe)
        v = valorisation(a, m, ctx, serie, historique, cfg)
        cat = {"pays": "pays", "matiere": "matieres", "entreprise": "entreprises"}[a["categorie"]]
        statut, raison = A.statut_point_entree(m, a.get("note"), cpe["note_haute"][cat], v, cpe)
        am, pourquoi = ameliore(a, ctx, cfg)
        res[cat][a["cle"]] = {
            "nom": a["nom"], "symbole": a["symbole"], "note": a.get("note"), "statut": statut, "raison": raison,
            "mesures": {k: (m or {}).get(k) for k in ("cours", "date", "mm200", "ecart_mm200_pct", "rsi14", "volatilite_3m_pct",
                                                      "volatilite_percentile_3a", "seances_depuis_sous_mm200")} if m else None,
            "valorisation": v, "positionnement": positionnement(a, ctx),
            "fondamentaux": {"ameliorent": am, "texte": pourquoi},
            "retenu": A.retenu(statut, v, am, cpe),
        }
    return res


# ------------------------------------------------------------------ signaux

def rachats_entreprise(t: str, ctx: Contexte, yahoo: dict | None) -> dict | None:
    """Rachats sur 12 mois, cash-flow disponible et variation du nombre d'actions sur un an. Yahoo Finance (4 derniers
    trimestres, bilans trimestriels) d'abord ; chaque donnée absente est prise dans les comptes annuels de l'agent
    entreprises."""
    c = ctx.comptes.get(t) or {}
    cours = (c.get("cours") or [[None, None]])[-1][1]
    actions = c.get("actions")
    if not cours or not actions or (c.get("devise_comptes") and c.get("devise_cours") and c["devise_comptes"] != c["devise_cours"]):
        return None
    capi = actions * cours * (c.get("centimes") or 1.0)
    if capi <= 0:
        return None
    annuels = sorted((x for x in c.get("annuel") or [] if x.get("fin")), key=lambda x: x["fin"])
    dernier = annuels[-1] if annuels else {}
    y = (yahoo or {}).get(t) or {}
    sources = []
    if y.get("rachats_12m") is not None:
        montant = y["rachats_12m"]
        sources.append(f"Yahoo Finance, {y['trimestres']} derniers trimestres (au {A.date_fr(y['date'])})")
    else:
        montant = A.rachats_annuels(c)
        if montant is None:
            return None
        sources.append("comptes annuels de l'agent entreprises")
    fcf = y.get("fcf_12m") if y.get("fcf_12m") is not None else dernier.get("fcf")
    if y.get("actions") and y.get("actions_1an"):
        var = round((y["actions"] / y["actions_1an"] - 1) * 100, 2)
    elif len(annuels) >= 2 and annuels[-1].get("actions") and annuels[-2].get("actions"):
        var = round((annuels[-1]["actions"] / annuels[-2]["actions"] - 1) * 100, 2)
        if y:
            sources.append("nombre d'actions des comptes annuels")
    else:
        var = None
    return {"montant": montant, "pct_capi": round(montant / capi * 100, 2), "fcf_12m": fcf, "variation_actions_pct": var,
            "source": " ; ".join(sources)}


def series_etf(res_etf: dict | None, historique: list[dict], data: Path, aujourdhui: date) -> tuple[dict, dict]:
    """Séries des parts de GLD et IAU : relevés des émetteurs du jour, relevés accumulés par l'agent (historique) et relevés
    quotidiens de l'agent matières premières (parts × VL de Yahoo, depuis novembre 2026). Renvoie ({etf: série},
    {etf: relevés du jour à enregistrer})."""
    series: dict[str, dict[str, float]] = {}
    limite = (aujourdhui - timedelta(days=3 * 365)).isoformat()
    for chemin in sorted((data / "historique" / "matieres_premieres").glob("????-??-??.json")):
        if chemin.stem < limite:
            continue
        for etf, r in ((((lire_json(chemin) or {}).get("donnees") or {}).get("etf")) or {}).items():
            if etf in ("GLD", "IAU") and r.get("date") and r.get("parts"):
                series.setdefault(etf, {})[r["date"]] = float(r["parts"])
    for h in historique:
        for etf, pts in (h.get("etf_parts") or {}).items():
            for d, v in pts:
                series.setdefault(etf, {})[d] = float(v)
    du_jour = {}
    for etf, r in (res_etf or {}).items():
        for d, v in r["serie"]:
            series.setdefault(etf, {})[d] = float(v)
        du_jour[etf] = [list(x) for x in r["serie"][-5:]]
    return {e: sorted(s.items()) for e, s in series.items() if s}, du_jour


def detecter(ctx: Contexte, res: dict, liste: list[dict], cours: dict, historique: list[dict], cfg: dict, jour: str,
             complet: bool, precedents: list[dict], parts_etf: dict, etat_etf: str | None) -> tuple[list[dict], dict, dict]:
    """Signaux du jour : tous en mode complet ; en mode « entree », signaux hebdomadaires repris + compression.
    Renvoie (signaux, résumé or, écartés par les filtres {type: {raison: nombre}})."""
    signaux, resume_or, rejets = [], {}, {}
    if complet:
        bc = A.banques_centrales(res.get("fmi_or") or {}, cfg["or"])
        etf = A.flux_etf_or(parts_etf, cfg["etf_or"]) if parts_etf else None
        resume_or = {"banques_centrales": bc, "etf": etf, "etf_etat": None if etf else (etat_etf or "historique des parts insuffisant"),
                     "mention": cfg["or"]["mention"], "decalage": cfg["or"]["decalage_mois"], "wgc": res.get("wgc")}
        signaux += A.signal_or(bc, etf, cfg["or"], resume_or["etf_etat"])
        signaux += A.signaux_commerciaux(ctx.matieres, cfg["matieres"])
        ce = cfg["entreprises"]
        for a in liste:
            if a["categorie"] != "entreprise":
                continue
            t = a["cle"]
            dyn, ini = ctx.dynamique.get(t), ctx.inities.get(t) or {}
            m = A.mesures_prix(cours.get(a["symbole"]), cfg["point_entree"])
            brut = (ini.get("acheteurs_30j") or 0) >= ce["acheteurs_groupes_min"] or sum(
                1 for x in ini.get("super_investisseurs") or [] if isinstance(x, dict) and x.get("mouvement") in ("nouvelle", "renforcement")) >= 2
            s, r = A.signaux_entreprise(ctx.entreprises[t], m, A.revision_90j(dyn, ce["candidats"]["analystes_min"]),
                                        rachats_entreprise(t, ctx, res.get("rachats")),
                                        A.acheteurs_distincts(t, ini, ctx.achats_dirigeants, jour, ce["fenetre_achats_jours"]),
                                        A.super_investisseurs_distincts(ini), ce, A.analystes_0y(dyn), brut)
            signaux += s
            for typ, raison in r:
                rejets.setdefault(typ, {})
                rejets[typ][raison] = rejets[typ].get(raison, 0) + 1
        for p in ctx.pays:
            signaux += A.signal_pays(p, points_cli(p, historique), cfg["pays"], ctx.alternatives.get(p["code"]))
    else:
        signaux += [s for s in precedents if s["type"] in cfg["signaux"] and s["type"] not in ("compression", "signal_fort")]
    for a in liste:
        signaux += A.signal_compression(a, A.mesures_prix(cours.get(a["symbole"]), cfg["point_entree"]), cfg["compression"])
    for s in signaux:
        d = cfg["signaux"][s["type"]]
        s.setdefault("date", jour)
        s.setdefault("importance", d["importance"])
        s.setdefault("source", "agent anticipation")
        s.setdefault("sens", "haussier")
        s["libelle_type"] = d["libelle"]
    return signaux, resume_or, rejets


def signaux_forts_publics(forts: list[dict], jour: str) -> list[dict]:
    """Un signal « signal_fort » par actif retenu (revu par le contradicteur, affiché par le chef d'orchestre)."""
    return [{"date": jour, "type": "signal_fort", "cle": x["cle"], "actif": x["actif"], "categorie": x["categorie"], "nom": x["nom"],
             "importance": "moyenne", "sens": "haussier", "familles": x["familles"],
             "titre": f"{x['nom']} : signal fort ({', '.join(x['familles']).lower()})",
             "explication": " ; ".join(x["titres"]) + f". Point d'entrée : {x['statut_entree'] or 'sans statut particulier'}.",
             "source": "agent anticipation (convergence de plusieurs familles de signaux)"} for x in forts]


def ecrire_signaux(chemin: Path, nouveaux: list[dict], aujourdhui: date, validation: dict) -> list[dict]:
    """Publie les signaux forts (importance moyenne) et les signaux isolés « à surveiller » (importance faible : ni le
    contradicteur ni les alertes ne les reprennent)."""
    existants = (lire_json(chemin) or {}).get("donnees") or []
    vus = {(s["type"], s["cle"], s["date"]) for s in existants}
    publics = []
    for s in nouveaux:
        if (s["type"], s["cle"], s["date"]) in vus:
            continue
        v = validation.get(s["type"]) or {}
        importance = s.get("importance") if s["type"] == "signal_fort" else "faible"
        publics.append({k: s.get(k) for k in ("date", "type", "cle", "titre", "explication", "source", "categorie", "sens", "nom", "familles")}
                       | {"importance": importance, "force": "fort" if s["type"] == "signal_fort" else s.get("force", "à surveiller"),
                          "statut_validation": "validé" if v.get("valide") else "en test", "poids": 0})
    tous = existants + publics
    limite = (aujourdhui - timedelta(days=180)).isoformat()
    tous = sorted((s for s in tous if s["date"] >= limite), key=lambda s: s["date"], reverse=True)
    ecrire_json(chemin, enveloppe(tous, "agent-anticipation", fictif=False, version_agent=VERSION_AGENT,
                                  description="Signaux d'anticipation pour le chef d'orchestre (affichés, poids 0 tant qu'ils sont en test) et le contradicteur : "
                                              "signaux forts (importance moyenne) et signaux isolés à surveiller (importance faible), 180 derniers jours"))
    return publics


# ------------------------------------------------------------------ santé et récapitulatif

def sources_sante(etats: dict, lus: dict) -> list[dict]:
    res = []
    for nom, etat in etats.items():
        n = NOMS_SOURCES.get(nom, nom)
        if etat == "ok":
            res.append({"nom": n, "etat": "ok"})
        elif nom in ACCESSOIRES:
            detail = etat.removeprefix("erreur : ").removesuffix(" (vérification croisée facultative)")
            res.append({"nom": n, "etat": "information", "detail": detail + " (vérification croisée facultative)"})
        elif etat == "vide":
            res.append({"nom": n, "etat": "partielle", "detail": "aucune donnée reçue"})
        else:
            res.append({"nom": n, "etat": "échec", "detail": etat.removeprefix("erreur : ")})
    for f, ok in lus.items():
        res.append({"nom": f"Lecture de data/{f} (autre agent)", "etat": "ok" if ok else "partielle",
                    "detail": None if ok else "fichier absent ou vide : signaux correspondants non calculés"})
    return res


def recap_markdown(jour: date, d: dict, nouveaux: list[dict], etats: dict) -> str:
    l = [f"# Agent anticipation — récapitulatif du {A.date_fr(jour.isoformat())}", "", f"Mode : {d['mode']}. Horizon : {d['horizon']}.", "",
         "Signaux affichés avec un poids de 0 chez le chef d'orchestre tant que le suivi ne les a pas validés.", "", "## Nouveaux signaux", ""]
    l += [f"- [{s['importance']}] {s['titre']}" for s in nouveaux if s["type"] == "signal_fort"] or ["- aucun signal fort"]
    l += ["", f"## Signaux forts ({len(d['signaux_forts'])} au plus {d['compteurs']['plafond']})", ""]
    l += [f"- {x['rang']}. {x['nom']} : {x['raison']} ; point d'entrée : {x['statut_entree'] or 'sans statut'}" for x in d["signaux_forts"]] or ["- aucun"]
    l += ["", f"## À surveiller ({len(d['a_surveiller'])} actifs)", ""]
    l += [f"- {k} : {n}" for k, n in d["ecartes"]["convergence"].items()] or ["- aucun"]
    l += ["", f"## Écartés par les filtres ({d['ecartes']['total_filtres']})", ""]
    l += [f"- {t} — {r} : {n}" for t, rs in d["ecartes"]["filtres"].items() for r, n in rs.items()] or ["- aucun"]
    l += ["", "## Cas retenus (valorisation basse, fondamentaux en progrès, début de retournement)", ""]
    l += [f"- {r['nom']} ({r['categorie']}) : {r['raison']}" for r in d["retenus"]] or ["- aucun"]
    l += ["", "## Actifs étirés", ""] + ([f"- {r['nom']} : {r['raison']}" for r in d["etires"]] or ["- aucun"])
    l += ["", "## Validation des types de signaux", ""]
    l += [f"- {v['libelle']} : {v['enregistres']} enregistré(s) ; {v['raison']}" for v in d["validation"].values()]
    erreurs = [k for k, v in etats.items() if v != "ok"]
    l += ["", "## Sources en échec", ""] + ([f"- {NOMS_SOURCES.get(k, k)} : {etats[k]}" for k in erreurs] or ["- aucune"])
    return "\n".join(l) + "\n"


# ------------------------------------------------------------------ exécution

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Agent anticipation : repérer les mouvements haussiers avant qu'ils soient installés (sans IA)")
    ap.add_argument("--mode", choices=["complet", "entree"], default="complet", help="complet (lundi) ou entree (point d'entrée, quotidien)")
    ap.add_argument("--test", action="store_true", help="données de test (agents/anticipation/tests/donnees), sans réseau")
    ap.add_argument("--donnees-test", help="dossier des données de test")
    ap.add_argument("--capturer", action="store_true", help="enregistre les réponses réelles comme données de test")
    ap.add_argument("--data", default=str(RACINE / "data"), help="dossier data/ (lecture des autres agents et écriture)")
    ap.add_argument("--surveillance", default=str(RACINE / "config" / "surveillance.json"))
    ap.add_argument("--date", help="date du jour (AAAA-MM-JJ), utile pour les tests")
    args = ap.parse_args(argv)

    cfg = json.loads((DOSSIER / "config.json").read_text(encoding="utf-8"))
    aujourdhui = date.fromisoformat(args.date) if args.date else datetime.now(timezone.utc).date()
    jour = aujourdhui.isoformat()
    data = Path(args.data)
    dossier_test = Path(args.donnees_test) if args.donnees_test else DOSSIER / "tests" / "donnees"
    if args.test:
        f = FournisseurTest(dossier_test)
    else:
        f = FournisseurReel(RACINE / "agents" / ".cache" / "anticipation")
        if args.capturer:
            f = Capture(f, dossier_test)
    complet = args.mode == "complet"
    LOG.info("Agent anticipation %s — mode %s — %s", VERSION_AGENT, args.mode, "données de test" if args.test else "sources réelles")

    ancien = lire_json(data / "anticipation.json") or {}
    prec = ancien.get("donnees") or {}
    if not complet and (not prec or prec.get("version_regles") != VERSION_REGLES):
        LOG.info("Aucune exécution complète avec les règles en vigueur : passage en mode complet.")
        complet = True
    ctx = Contexte(data, Path(args.surveillance))
    suivies = entreprises_suivies(ctx, cfg)
    liste = actifs(ctx, suivies)
    chemin_suivi = data / "anticipation" / "suivi.json"
    suivi = ((lire_json(chemin_suivi) or {}).get("donnees") or {}).get("signaux") or []
    a_mesurer = {r["symbole"] for r in suivi if any(str(h) not in r["performance"] for h in cfg["validation"]["horizons_mois"])}
    symboles = sorted({a["symbole"] for a in liste} | a_mesurer | {SYMBOLE_OR})

    etats: dict[str, str] = {}
    res = {}
    if complet:
        co = cfg["or"]
        res["fmi_or"] = appeler("fmi_or", lambda: f.fmi_or(co["zones"], co["fmi_url"], depuis_mois(aujourdhui, 3)), etats)
        res["wgc"] = appeler("wgc", lambda: f.wgc(co["wgc_page"]), etats)
    # Parts des ETF or chez les émetteurs : relevées à chaque exécution (l'historique d'IAU s'accumule chaque jour)
    res["etf_parts"] = appeler("etf_parts", lambda: f.etf_parts(cfg["etf_or"]["emetteurs"], depuis_jour(aujourdhui, 3 * 365)), etats)
    cours = appeler("cours", lambda: f.cours(symboles, aujourdhui), etats) or {}
    if complet:
        res["rachats"] = appeler("rachats", lambda: f.rachats(suivies), etats)
    if not cours and not prec:
        LOG.error("Aucun cours disponible et aucune exécution précédente : fichiers inchangés.")
        return 1

    dossier_hist = data / "historique" / "anticipation"
    historique = lire_historique(dossier_hist, aujourdhui)
    pe = points_entree(liste, cours, ctx, historique, cfg) if cours else prec.get("points_entree") or {}
    parts_etf, releves_etf = series_etf(res.get("etf_parts"), historique, data, aujourdhui)
    etat_etf = None if res.get("etf_parts") else ("source manquante : " + etats.get("etf_parts", "").removeprefix("erreur : "))
    signaux, resume_or, rejets = detecter(ctx, res, liste, cours, historique, cfg, jour, complet, prec.get("signaux_actifs") or [],
                                          parts_etf, etat_etf)
    if not complet:
        resume_or = prec.get("or") or {}
        rejets = (prec.get("ecartes") or {}).get("filtres") or {}

    # Convergence : signaux forts (au moins 2 familles, point d'entrée non étiré), plafonnés ; les autres « à surveiller »
    forts, surveiller, ecarts_conv = A.converger(signaux, pe, cfg["convergence"])
    actifs_forts = {x["actif"] for x in forts}
    for s in signaux:
        s["force"] = "fort" if (s.get("actif") or s["cle"]) in actifs_forts else "à surveiller"
    publics_forts = signaux_forts_publics(forts, jour)
    for x, s in zip(forts, publics_forts):
        x["cle_signal"] = s["cle"]

    # Suivi des signaux (validation à 3, 6 et 12 mois) : chaque signal individuel ET chaque signal fort séparément
    sym_par_actif = {a["cle"]: a["symbole"] for a in liste} | {"or": SYMBOLE_OR}
    ajouts = S.enregistrer(suivi, signaux + publics_forts, sym_par_actif, cfg["validation"]["fenetre_doublon_jours"])
    mesures = S.mesurer(suivi, cours, cfg["validation"]["horizons_mois"])
    validation = S.resume(suivi, cfg["signaux"], cfg["validation"])

    for s in signaux + publics_forts:
        s["statut_validation"] = "validé" if validation[s["type"]]["valide"] else "en test"
    par_actif = {}
    for s in signaux:
        par_actif.setdefault(s.get("actif") or s["cle"], []).append(s["type"])
    for cat in pe.values():
        for cle, x in cat.items():
            x["signaux"] = sorted(set(par_actif.get(cle, [])))
            x["signal_fort"] = cle in actifs_forts
    tous_pe = [{"categorie": c, "cle": k, **x} for c, d in pe.items() for k, x in d.items()]
    retenus = [{"categorie": x["categorie"], "cle": x["cle"], "nom": x["nom"], "raison": f"{x['raison']} ; {x['fondamentaux']['texte']}"}
               for x in tous_pe if x.get("retenu")]
    etires = [{"categorie": x["categorie"], "cle": x["cle"], "nom": x["nom"], "note": x.get("note"), "raison": x["raison"]}
              for x in tous_pe if x.get("statut") == "Étiré" and x.get("note") is not None
              and x["note"] >= cfg["point_entree"]["note_haute"][x["categorie"]]]

    donnees = {
        "date": jour, "mode": "complet" if complet else "entree", "horizon": cfg["horizon"],
        "derniere_execution_complete": jour if complet else prec.get("derniere_execution_complete"),
        "version_regles": VERSION_REGLES,
        "or": resume_or, "signaux_forts": forts, "a_surveiller": surveiller,
        "compteurs": {"signaux_individuels": len(signaux), "actifs_signales": len(forts) + len(surveiller), "signaux_forts": len(forts),
                      "a_surveiller": len(surveiller), "plafond": cfg["convergence"]["plafond"],
                      "par_type": {k: sum(1 for s in signaux if s["type"] == k) for k in cfg["signaux"] if k != "signal_fort"}},
        "ecartes": {"filtres": rejets, "convergence": ecarts_conv,
                    "total_filtres": sum(n for r in rejets.values() for n in r.values()), "total_convergence": sum(ecarts_conv.values())},
        "signaux_actifs": signaux, "points_entree": pe, "retenus": retenus, "etires": etires,
        "validation": validation, "validation_convergence": S.resume_convergence(suivi, cfg["validation"]), "poids_chef": 0,
        "statuts": list(A.STATUTS),
        "regle": ("Signaux affichés avec un poids de 0 dans la note du chef d'orchestre tant que le suivi en conditions réelles ne les a pas "
                  f"validés (au moins {cfg['validation']['n_min']} signaux mesurés à 3, 6 et 12 mois, taux de réussite d'au moins "
                  f"{A.fr(cfg['validation']['taux_min_pct'], 0)} % et rendement moyen positif) ; même validé, un type de signal ne pèse "
                  "qu'après une décision humaine."),
        "methode": ("Point d'entrée : écart à la MM200, valorisation par rapport à son propre historique sur 5 ans, RSI 14, positionnement. "
                    "Règle centrale : retenir les cas qui croisent une valorisation basse, des fondamentaux qui s'améliorent et un début de "
                    f"retournement ; « Étiré » au-delà de {A.fr(cfg['point_entree']['etire_ecart_pct'], 0)} % au-dessus de la MM200."),
        "avertissement": "Analyse factuelle à titre informatif, sans conseil d'investissement.",
        "entreprises_suivies": len(suivies),
    }
    textes = [s["titre"] + " " + s["explication"] for s in signaux] + [x["raison"] for x in tous_pe]
    if not A.conformes(textes):
        LOG.error("Un texte contient un mot interdit : vérifier les règles de rédaction.")

    nouveaux = ecrire_signaux(data / "signaux" / "anticipation.json", publics_forts + signaux, aujourdhui, validation)
    objet = enveloppe(donnees, "agent-anticipation", fictif=False, version_agent=VERSION_AGENT,
                      mise_a_jour_precedente=(ancien.get("meta") or {}).get("genere_le"),
                      etat_des_sources={NOMS_SOURCES.get(k, k): v for k, v in etats.items()})
    ecrire_json(data / "anticipation.json", objet)
    ecrire_json(chemin_suivi, enveloppe({"signaux": suivi, "resume": validation}, "agent-anticipation", fictif=False, version_agent=VERSION_AGENT,
                                         description="Suivi des signaux d'anticipation : cours de départ et performance à 3, 6 et 12 mois"), compact=True)
    ecrire_json(dossier_hist / f"{jour}.json", {
        "meta": {"genere_le": objet["meta"]["genere_le"], "source": "agent-anticipation", "version_agent": VERSION_AGENT,
                 "description": "PER des pays et indicateurs avancés (historique propre), statuts du point d'entrée"},
        "donnees": {"per_pays": {p["code"]: per_pays(p) for p in ctx.pays if per_pays(p) is not None},
                    "cli_pays": {p["code"]: dict(points_cli(p, [])) for p in ctx.pays if points_cli(p, [])},
                    "statuts": {f"{c}:{k}": x.get("statut") for c, d in pe.items() for k, x in d.items()},
                    "etf_parts": releves_etf}})
    if complet:
        (data / "recap").mkdir(parents=True, exist_ok=True)
        (data / "recap" / f"anticipation-{jour}.md").write_text(recap_markdown(aujourdhui, donnees, nouveaux, etats), encoding="utf-8")

    chemin_journal = data / "journal" / FICHIER_JOURNAL
    j = lire_json(chemin_journal) or {"meta": {}, "donnees": []}
    j["donnees"] = (j.get("donnees", []) + [{"genere_le": objet["meta"]["genere_le"], "mode": donnees["mode"], "etat_des_sources": etats,
                                             "signaux": [s["titre"] for s in nouveaux], "suivi": {"ajouts": len(ajouts), "mesures": mesures}}])[-120:]
    j["meta"] = {**j.get("meta", {}), "genere_le": objet["meta"]["genere_le"], "source": "agent-anticipation", "version_agent": VERSION_AGENT,
                 "description": "État des sources, signaux et suivi, à chaque exécution"}
    ecrire_json(chemin_journal, j)
    maintenant = (datetime.combine(aujourdhui, datetime.min.time(), timezone.utc).replace(hour=6, minute=50) if args.date
                  else datetime.now(timezone.utc))
    precedent_sante = (j.get("meta") or {}).get("sante")
    if not complet and precedent_sante:  # mode léger : les sources hebdomadaires gardent leur dernier état
        anciennes = {s["nom"]: s for s in precedent_sante.get("sources", [])}
        for cle in ("fmi_or", "wgc", "rachats"):
            s = anciennes.get(NOMS_SOURCES[cle])
            if s:
                etats.setdefault(cle, "ok" if s["etat"] == "ok" else f"erreur : {s.get('detail') or s['etat']}")
    bloc = sante.bloc_sante("anticipation", "Agent anticipation", 13, WORKFLOW, sources_sante(etats, ctx.lus), maintenant, precedent_sante)
    sante.enregistrer_sante(chemin_journal, bloc, forcer=True)

    LOG.info("%d signal(aux) individuel(s), %d signal(aux) fort(s), %d actif(s) à surveiller ; %d écarté(s) par les filtres ; "
             "%d cas retenu(s), %d étiré(s) ; suivi : %d ajout(s), %d mesure(s)",
             len(signaux), len(forts), len(surveiller), donnees["ecartes"]["total_filtres"], len(retenus), len(etires), len(ajouts), mesures)
    LOG.info("Santé : %d/%d sources, %s", bloc["sources_ok"], bloc["sources_total"], "dégradé" if bloc["degrade"] else "aucun indicateur dégradé")
    return 0
