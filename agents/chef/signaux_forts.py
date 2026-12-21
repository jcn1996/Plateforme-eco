"""
Écran « Signaux d'achat forts » (consigne n° 13) : les actifs où les signaux convergent. AIDE À LA DÉCISION SEULEMENT :
aucune règle de sélection du chef d'orchestre ni du trader ne change (méthode gelée jusqu'à fin février 2027) ; la liste
n'entre ni dans « Où investir », ni dans le portefeuille démo, ni dans les alertes. Méthode : agents/chef/methode.md
(§ 4 quater) ; réglages : agents/chef/config.json → signaux_forts.

Trois familles de signaux :
- moteur : momentum sur 12 mois hors dernier mois, révisions des analystes, surprise sur les résultats ;
- confirmation : achats groupés de dirigeants, rachats d'actions financés par le cash, proximité du plus haut sur
  52 semaines ;
- sécurité (filtres éliminatoires) : note de qualité d'au moins 60, pas de zone de détresse (Altman), vente à découvert
  sous 10 % du flottant.
Filtre de valorisation : exclue si plus de 30 % au-dessus de son secteur ET de sa moyenne historique (PER et VE/EBITDA
sur 5 exercices) ; « valorisation tendue » si une seule des deux conditions ; « valorisation attractive » si sous les deux.
Une société n'apparaît que si elle passe tous les filtres de sécurité ET coche au moins 2 signaux moteurs et 1 signal de
confirmation. Au plus 5 actifs, classés par nombre de signaux ; l'or et les matières premières y figurent quand l'agent
anticipation leur donne un signal fort. Sinon : « Aucun signal fort aujourd'hui ».

Suivi (data/chef/suivi_signaux_forts.json) : chaque actif qui entre dans l'écran est daté ; sa performance à 1, 3 et 6 mois
est comparée au MSCI World (ETF URTH), cours ajustés Yahoo Finance.

    python -m agents.chef.signaux_forts                 # données du jour (data/), suivi compris
    python -m agents.chef.signaux_forts --sans-suivi    # sans appel réseau
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

from ..commun.journal import journal
from ..commun.sortie import ecrire_json, enveloppe, lire_json, maintenant_iso
from ..entreprises import financier as F
from ..entreprises import signaux_achat as SA
from ..entreprises import valorisation_historique as VH
from ..pays.textes import nb
from . import suivi as SU
from . import tendance as TD

LOG = journal("agent-chef")
RACINE = Path(__file__).resolve().parents[2]

LIBELLES = {
    "momentum": "Momentum 12 mois hors dernier mois", "revisions": "Révisions des analystes", "surprise": "Surprise sur les résultats",
    "achats_groupes": "Achats groupés de dirigeants", "rachats": "Rachats d'actions financés par le cash",
    "plus_haut_52s": "Proximité du plus haut sur 52 semaines",
    "qualite": "Note de qualité", "altman": "Pas de zone de détresse (Altman)", "vente_decouvert": "Vente à découvert",
}
COURTS = {"momentum": "momentum", "revisions": "révisions", "surprise": "surprise sur les résultats",
          "achats_groupes": "achats de dirigeants", "rachats": "rachats d'actions", "plus_haut_52s": "plus haut sur 52 semaines"}
FAMILLES = {"moteur": ("momentum", "revisions", "surprise"), "confirmation": ("achats_groupes", "rachats", "plus_haut_52s"),
            "securite": ("qualite", "altman", "vente_decouvert")}


def _s(ok: bool | None, texte: str, **valeurs) -> dict:
    """Un signal : coché (True), non coché (False) ou inconnu (None : donnée absente, jamais estimée)."""
    return {"ok": ok, "texte": texte, **{k: v for k, v in valeurs.items() if v is not None}}


# ------------------------------------------------------------------ données

class Donnees:
    """Fichiers des autres agents (data/), lus une fois."""

    def __init__(self, data: Path, config_chef: dict):
        self.data = Path(data)
        self.config_chef = config_chef
        self.cfg = config_chef["signaux_forts"]
        cfg_ent = json.loads((RACINE / "agents" / "entreprises" / "config.json").read_text(encoding="utf-8"))
        self.cfg_sa = cfg_ent["signaux_achat"]
        self.cfg_af = cfg_ent["analyse_financiere"]
        self.cfg_vh = cfg_ent["valorisation_historique"]
        self._comptes = None
        corps = lambda nom: (lire_json(self.data / nom) or {}).get("donnees")  # noqa: E731
        self.entreprises = [e for e in corps("entreprises.json") or [] if isinstance(e, dict) and e.get("ticker")]
        self.inities = corps("inities.json")
        self.anticipation = corps("anticipation.json") or {}
        self.risque = corps("risque.json") or {}
        self.mp = corps("matieres_premieres.json") or {}
        self.stock_dyn = (lire_json(self.data / "entreprises" / "dynamique.json") or {}).get("societes") or {}

    def fiche(self, e: dict) -> dict:
        chemin = e.get("fiche")
        return ((lire_json(self.data / chemin.removeprefix("data/")) or {}).get("donnees") or {}) if chemin else {}

    def comptes(self, t: str) -> dict | None:
        """Stock de comptes de l'agent entreprises (lu à la demande : fiches publiées avant la valorisation historique)."""
        if self._comptes is None:
            self._comptes = (lire_json(self.data / "entreprises" / "comptes.json") or {}).get("societes") or {}
        return self._comptes.get(t)

    @property
    def palier(self) -> str | None:
        return (self.risque.get("mondial") or {}).get("palier")


# ------------------------------------------------------------------ signaux d'une société

def signaux_achat(f: dict, dyn: dict | None, cfg_sa: dict, jour: date) -> dict:
    """Bloc de l'agent entreprises (fiche) ; à défaut, recalculé avec les mêmes fonctions sur le stock de l'agent."""
    if f.get("signaux_achat"):
        return f["signaux_achat"]["signaux"]
    return SA.bloc(dyn, {"pays": f.get("pays"), "cours_hebdo": f.get("cours_hebdo")}, cfg_sa, jour)["signaux"]


def momentum(f: dict, config_chef: dict) -> dict | None:
    m = TD.mesures(f.get("cours_hebdo") or [], config_chef)
    return m if m and m.get("perf_12_1") is not None else None


def _moy(x: list) -> float | None:
    x = [v for v in x if v is not None]
    return round(sum(x) / len(x), 1) if x else None


def valorisation(t: str, f: dict, d: Donnees, jour: date) -> dict:
    """Filtre de valorisation : écart au secteur (agent entreprises) et à la moyenne historique sur 5 exercices."""
    cfg = d.cfg["valorisation"]
    seuil = cfg["seuil_tendue_pct"]
    v = f.get("valorisation") or {}
    fin = f.get("financier")
    hist = f.get("valorisation_historique")
    if hist is None:  # fiche publiée avant la valorisation historique : même calcul sur le stock de l'agent
        r = d.comptes(t)
        hist = VH.calculer(r, v.get("per"), v.get("ev_ebitda"), fin, d.cfg_vh, jour) if r else None
    hist = hist or {}
    e_sect = _moy([v.get("per_secteur"), None if fin else v.get("ev_ebitda_secteur")])
    e_hist = hist.get("ecart_pct")
    det = lambda a, b: ", ".join(f"{n} {nb(x, 0, signe=True)} %" for n, x in (("PER", a), ("VE/EBITDA", b)) if x is not None)  # noqa: E731
    d_sect = det(v.get("per_secteur"), None if fin else v.get("ev_ebitda_secteur"))
    d_hist = det(hist.get("ecart_per_pct"), hist.get("ecart_ev_ebitda_pct"))
    haut_s = e_sect is not None and e_sect > seuil
    haut_h = e_hist is not None and e_hist > seuil
    if haut_s and haut_h:
        statut, texte = "exclue", (f"plus de {nb(seuil, 0)} % au-dessus de son secteur ({nb(e_sect, 0, signe=True)} % : {d_sect}) "
                                   f"et de sa moyenne historique ({nb(e_hist, 0, signe=True)} % : {d_hist})")
    elif haut_s or haut_h:
        statut = "tendue"
        texte = (f"valorisation tendue : {nb(e_sect, 0, signe=True)} % par rapport à son secteur ({d_sect})" if haut_s
                 else f"valorisation tendue : {nb(e_hist, 0, signe=True)} % par rapport à sa moyenne historique ({d_hist})")
    elif e_sect is not None and e_hist is not None and e_sect < 0 and e_hist < 0:
        statut, texte = "attractive", f"valorisation attractive : sous son secteur ({nb(e_sect, 0, signe=True)} %) et sous sa moyenne historique ({nb(e_hist, 0, signe=True)} %)"
    elif e_sect is None and e_hist is None:
        statut, texte = "inconnue", "valorisation non comparable (écarts au secteur et à l'historique non disponibles)"
    else:
        statut, texte = "neutre", "valorisation dans les normes" + ("" if e_hist is not None else " du secteur (historique non disponible)") \
            + ("" if e_sect is not None else " (écart au secteur non disponible)")
    per, per_m = v.get("per"), hist.get("per_moyen")
    per_negatif = ((f.get("indicateurs") or {}).get("per_secteur") or {}).get("affichage") == "PER négatif"
    morceaux = [f"PER {nb(per, 1)}" if per else ("PER négatif" if per_negatif else "PER n. d."),
                (f"moyenne {hist.get('periode')} {nb(per_m, 1)} ({hist.get('n_per')} exercices)" if per_m else "moyenne historique du PER n. d."),
                (f"écart au secteur {nb(e_sect, 0, signe=True)} %" if e_sect is not None else "écart au secteur n. d.")]
    return {"statut": statut, "texte": texte, "ligne": " · ".join(morceaux),
            "per": per, "per_moyen": per_m, "periode": hist.get("periode"), "n_per": hist.get("n_per"),
            "ev_ebitda": v.get("ev_ebitda"), "ev_ebitda_moyen": hist.get("ev_ebitda_moyen"),
            "per_secteur": v.get("per_secteur"), "ev_ebitda_secteur": None if fin else v.get("ev_ebitda_secteur"),
            "ecart_secteur_pct": e_sect, "ecart_historique_pct": e_hist,
            "historique": hist.get("texte") or "valorisation historique non disponible"}


def evaluer_societe(e: dict, f: dict, mom: dict | None, d: Donnees, jour: date) -> dict:
    cfg = d.cfg
    t = e["ticker"]
    sa = signaux_achat(f, d.stock_dyn.get(t), d.cfg_sa, jour)
    sig = {}
    # --- moteur
    if mom and mom.get("force_relative") is not None:
        ok = mom["perf_12_1"] > 0 and mom["force_relative"] >= cfg["momentum_percentile_min"]
        sig["momentum"] = _s(ok, f"{nb(mom['perf_12_1'], 1, signe=True)} % sur 12 mois hors dernier mois (percentile "
                                 f"{nb(mom['force_relative'], 0)} des sociétés analysées)", valeur=mom["perf_12_1"], percentile=mom["force_relative"])
    else:
        sig["momentum"] = _s(None, "non disponible (moins de 12 mois de cours)")
    dyn = f.get("dynamique") or {}
    rev = dyn.get("revisions") or {}
    r90, r30 = rev.get("90j_pct"), rev.get("30j_pct")
    if dyn.get("fiabilite") != "normale":
        sig["revisions"] = _s(None, f"non retenues (moins de {cfg['revisions']['analystes_min']} analystes)")
    elif r90 is None:
        sig["revisions"] = _s(None, "non disponibles")
    else:
        ok = r90 >= cfg["revisions"]["hausse_90j_min_pct"] and (r30 is None or r30 >= cfg["revisions"]["hausse_30j_min_pct"])
        sig["revisions"] = _s(ok, f"BPA attendu {nb(r90, 1, signe=True)} % sur 90 jours"
                              + (f", {nb(r30, 1, signe=True)} % sur 30 jours" if r30 is not None else ""), valeur=r90)
    s = sa.get("surprise") or {}
    sig["surprise"] = _s(s.get("sens") == 1 if s.get("disponible") else None, s.get("texte") or "non disponible",
                         valeur=s.get("derniere_pct"))
    # --- confirmation
    if d.inities is None:
        sig["achats_groupes"] = _s(None, "agent initiés indisponible")
    else:
        n = ((d.inities.get("societes") or {}).get(t) or {}).get("acheteurs_30j") or 0
        ok = n >= cfg["achats_groupes_min"]
        sig["achats_groupes"] = _s(ok, f"{n} dirigeant{'s' if n > 1 else ''} acheteur{'s' if n > 1 else ''} sur le marché en 30 jours"
                                   + ("" if ok else f" (au moins {cfg['achats_groupes_min']} attendus)"), valeur=n)
    sig["rachats"] = rachats(t, f, d, cfg["rachats"])
    p = sa.get("plus_haut_52s") or {}
    sig["plus_haut_52s"] = _s(p.get("sens") == 1 if p.get("disponible") else None, p.get("texte") or "non disponible", valeur=p.get("ratio_pct"))
    # --- sécurité (filtres éliminatoires)
    q = (((f.get("analyse_financiere") or {}).get("sous_notes") or {}).get("qualite") or {}).get("note")
    sig["qualite"] = (_s(q >= cfg["qualite_min"], f"{q}/100" + ("" if q >= cfg["qualite_min"] else f" (au moins {cfg['qualite_min']} exigés)"), valeur=q)
                      if q is not None else _s(None, "note de qualité non calculée"))
    if f.get("financier"):
        sig["altman"] = _s(True, "sans objet (société financière : le Z-score d'Altman ne s'applique pas)", sans_objet=True)
    else:
        z = ((((f.get("analyse_financiere") or {}).get("indicateurs") or {}).get("altman_z")) or {}).get("valeur")
        zone = F.zone_altman(z, d.cfg_af) if z is not None else None
        sig["altman"] = (_s(zone != "détresse", f"Z-score {nb(z, 2)} : zone {zone}", valeur=z) if zone
                         else _s(None, "Z-score d'Altman non calculable"))
    v = sa.get("vente_decouvert") or {}
    if v.get("disponible"):
        sig["vente_decouvert"] = _s(v.get("sens", 0) >= 0, v["texte"], valeur=v.get("part_flottant_pct"))
    elif e.get("pays") != "US" and cfg["vente_decouvert_inconnue_admise_hors_us"]:
        sig["vente_decouvert"] = _s(True, "non publiée hors États-Unis (aucune source gratuite) : filtre non vérifiable", non_verifiable=True)
    else:
        sig["vente_decouvert"] = _s(None, v.get("texte") or "non disponible")
    for k, x in sig.items():
        x["libelle"] = LIBELLES[k]
    moteurs = [k for k in FAMILLES["moteur"] if sig[k]["ok"]]
    confs = [k for k in FAMILLES["confirmation"] if sig[k]["ok"]]
    securite = [k for k in FAMILLES["securite"] if sig[k]["ok"] is not True]
    exclusions = [f"{LIBELLES[k]} : {sig[k]['texte']}" for k in securite]
    if e.get("holding"):
        exclusions.append("holding, fonds ou véhicule d'investissement (exclus comme dans « Où investir »)")
    convergence = not exclusions and len(moteurs) >= cfg["moteurs_min"] and len(confs) >= cfg["confirmations_min"]
    valo = valorisation(t, f, d, jour)
    exclue_valo = cfg["valorisation"]["actif"] and valo["statut"] == "exclue"
    retenue = convergence and not exclue_valo
    return {"valorisation": valo, "convergence": convergence, "exclue_valorisation": exclue_valo,"cle": t, "type": "entreprise", "ticker": t, "nom": e.get("nom") or t, "pays": e.get("pays"), "secteur": e.get("secteur_nom"),
            "note": e.get("note"), "signaux": sig, "moteurs": moteurs, "confirmations": confs, "exclusions": exclusions,
            "nombre_signaux": len(moteurs) + len(confs), "retenue": retenue, "symbole": t,
            "tendance": {"m3": (f.get("momentum") or {}).get("m3"), "m6": (f.get("momentum") or {}).get("m6"), "m12": (f.get("momentum") or {}).get("m12")}}


def rachats(t: str, f: dict, d: Donnees, cfg: dict) -> dict:
    """Rachats d'actions financés par le cash : signal « rachats importants » de l'agent anticipation (4 derniers
    trimestres) ; à défaut, dernier exercice de l'agent entreprises : rachats d'au moins `pct_capi_min` % de la
    capitalisation, couverts par le flux de trésorerie disponible, nombre d'actions en baisse sur 3 ans."""
    for s in d.anticipation.get("signaux_actifs") or []:
        if s.get("type") == "rachats_importants" and s.get("cle") == t:
            return _s(True, s.get("titre") or "rachats importants payés par le cash-flow (agent anticipation)", source="agent anticipation")
    af = f.get("analyse_financiere") or {}
    det = ((af.get("details") or {}).get("rendement_actionnaire_detail")) or {}
    ind = af.get("indicateurs") or {}
    r = det.get("rachats")
    fcf = (ind.get("fcf_yield") or {}).get("valeur")
    act = (ind.get("evolution_actions") or {}).get("valeur")
    if r is None or fcf is None:
        return _s(None, "rachats ou flux de trésorerie disponible non publiés")
    ok = r >= cfg["pct_capi_min"] and r <= fcf and (act is not None and act < 0)
    texte = f"rachats de {nb(r, 1)} % de la capitalisation sur le dernier exercice, flux de trésorerie disponible {nb(fcf, 1)} %"
    if act is not None:
        texte += f", actions {nb(act, 1, signe=True)} % sur 3 ans"
    if not ok:
        raison = (f"moins de {nb(cfg['pct_capi_min'], 0)} % de la capitalisation" if r < cfg["pct_capi_min"]
                  else "supérieurs au flux de trésorerie disponible" if r > fcf else "nombre d'actions non en baisse")
        texte += f" ({raison})"
    return _s(ok, texte, valeur=r, source="comptes annuels (agent entreprises)")


# ------------------------------------------------------------------ matières premières (agent anticipation)

def _perf(pts: list, jours: int) -> float | None:
    from datetime import timedelta
    p = TD._points(pts)
    if len(p) < 2:
        return None
    fin, dernier = p[-1]
    ancien = TD._cours_au(p, fin - timedelta(days=jours))
    return round((dernier / ancien - 1) * 100, 1) if ancien else None


def matieres(d: Donnees) -> list[dict]:
    """Or et matières premières avec un signal fort de l'agent anticipation (familles concordantes)."""
    par_cle = {m["cle"]: m for m in d.mp.get("matieres") or []}
    res = []
    for s in d.anticipation.get("signaux_forts") or []:
        if s.get("categorie") not in ("or", "matiere"):
            continue
        m = par_cle.get(s.get("cle")) or {}
        serie = m.get("serie") or []
        familles = s.get("familles") or []
        res.append({"cle": f"mp:{s['cle']}", "type": "matiere", "matiere": s["cle"], "nom": s.get("nom") or m.get("nom") or s["cle"],
                    "symbole": m.get("symbole"), "familles": familles, "titres": s.get("titres") or [],
                    "nombre_signaux": len(familles), "raison": s.get("raison"), "retenue": True,
                    "tendance": {"m3": _perf(serie, 91), "m6": _perf(serie, 182), "m12": _perf(serie, 365)}})
    return res


# ------------------------------------------------------------------ écran

def taille_ligne(palier: str | None, cfg: dict) -> dict:
    t = cfg["tailles"].get(palier or "")
    if not t:
        return {"palier": palier, "libelle": None, "part": None, "texte": "palier de risque inconnu : taille de ligne non suggérée"}
    return {"palier": palier, **t, "texte": f"Palier « {palier} » : ligne {t['libelle']} ({t['explication']})"}


def phrase(l: dict) -> str:
    """Phrase-verdict, construite par règles (sans IA)."""
    if l["type"] == "matiere":
        return f"{l['nom']} : signal fort de l'agent anticipation, {len(l['familles'])} familles concordantes ({', '.join(f.lower() for f in l['familles'])})."
    m = [COURTS[k] for k in l["moteurs"]]
    c = [COURTS[k] for k in l["confirmations"]]
    et = lambda x: x[0] if len(x) == 1 else ", ".join(x[:-1]) + " et " + x[-1]  # noqa: E731
    fin = {"tendue": " ; attention, valorisation tendue", "attractive": " ; valorisation attractive"}.get((l.get("valorisation") or {}).get("statut"), "")
    return f"{l['nom']} : {et(m)} convergent, confirmés par {et(c)} ; filtres de sécurité passés{fin}."


def manquants(l: dict) -> list[dict]:
    if l["type"] != "entreprise":
        return []
    return [{"cle": k, "libelle": LIBELLES[k], "famille": fam, "texte": l["signaux"][k]["texte"],
             "inconnu": l["signaux"][k]["ok"] is None}
            for fam in ("moteur", "confirmation") for k in FAMILLES[fam] if not l["signaux"][k]["ok"]]


def calculer(d: Donnees, jour: date) -> dict:
    cfg = d.cfg
    fiches, moms = {}, []
    for e in d.entreprises:
        f = d.fiche(e)
        if not f:
            continue
        fiches[e["ticker"]] = (e, f)
        m = momentum(f, d.config_chef)
        if m:
            moms.append((e["ticker"], m))
    # Force relative du momentum 12-1 : percentile parmi les sociétés analysées (rangs moyens pour les égalités)
    vals = sorted(m["perf_12_1"] for _, m in moms)
    par_t = {}
    for t, m in moms:
        inf = sum(1 for x in vals if x < m["perf_12_1"])
        eg = sum(1 for x in vals if x == m["perf_12_1"])
        par_t[t] = m | {"force_relative": round(100 * (inf + 0.5 * eg) / len(vals), 1)}
    evaluees = [evaluer_societe(e, f, par_t.get(t), d, jour) for t, (e, f) in fiches.items()]
    ordre = lambda x: (-x["nombre_signaux"], -len(x["moteurs"]), -(x["note"] or 0), x["nom"])  # noqa: E731
    retenues = sorted((x for x in evaluees if x["retenue"]), key=ordre)
    # Avant le filtre de valorisation : les mêmes règles sans lui (comparaison affichée)
    avant = sorted((x for x in evaluees if x["convergence"]), key=ordre)
    mps = sorted(matieres(d), key=lambda x: (-x["nombre_signaux"], x["nom"]))[:cfg["max_matieres"]]
    lignes = (mps + retenues)[:cfg["max_actifs"]]
    lignes.sort(key=lambda x: -x["nombre_signaux"])  # classées par nombre de signaux (tri stable : ordre d'entrée sinon)
    lignes_avant = sorted((mps + avant)[:cfg["max_actifs"]], key=lambda x: -x["nombre_signaux"])
    cles = {l["cle"] for l in lignes}
    ecartes = [{"cle": x["cle"], "type": x["type"], "ticker": x.get("ticker"), "nom": x["nom"], "texte": x["valorisation"]["texte"], "ligne": x["valorisation"]["ligne"]}
               for x in lignes_avant if x["cle"] not in cles and x.get("exclue_valorisation")]
    taille = taille_ligne(d.palier, cfg)
    for rang, l in enumerate(lignes, 1):
        l["rang"] = rang
        l["verdict"] = phrase(l)
        l["manquants"] = manquants(l)
        l["taille"] = taille
    compteurs = {"societes_analysees": len(evaluees),
                 "securite_passee": sum(1 for x in evaluees if not x["exclusions"]),
                 "deux_moteurs": sum(1 for x in evaluees if not x["exclusions"] and len(x["moteurs"]) >= cfg["moteurs_min"]),
                 "retenues": len(retenues), "matieres_signal_fort": len(matieres(d)),
                 "par_signal": {k: sum(1 for x in evaluees if x["signaux"][k]["ok"]) for fams in FAMILLES.values() for k in fams},
                 "exclues_vente_decouvert": sum(1 for x in evaluees if x["signaux"]["vente_decouvert"]["ok"] is False),
                 "convergentes_avant_valorisation": len(avant),
                 "exclues_valorisation": sum(1 for x in avant if x["exclue_valorisation"]),
                 "valorisation": {st: sum(1 for x in retenues if x["valorisation"]["statut"] == st)
                                  for st in ("attractive", "neutre", "tendue", "inconnue", "exclue")}}
    return {"date": jour.isoformat(), "palier": d.palier, "taille": taille, "lignes": [allege(l) for l in lignes],
            "aucun": not lignes, "message": None if lignes else "Aucun signal fort aujourd'hui",
            "filtre_valorisation": {"actif": cfg["valorisation"]["actif"], "seuil_pct": cfg["valorisation"]["seuil_tendue_pct"],
                                    "avant": [{"cle": x["cle"], "ticker": x.get("ticker"), "nom": x["nom"], "nombre_signaux": x["nombre_signaux"],
                                               "statut": (x.get("valorisation") or {}).get("statut")} for x in lignes_avant],
                                    "ecartes": ecartes},
            "presque": [allege(x) for x in sorted((x for x in evaluees if not x["retenue"] and not x["exclusions"] and not x["exclue_valorisation"]
                                                    and len(x["moteurs"]) >= cfg["moteurs_min"]),
                                                   key=lambda x: (-x["nombre_signaux"], -(x["note"] or 0)))[:cfg["presque_max"]]],
            "compteurs": compteurs, "regle": cfg["regle"], "mention": cfg["mention"], "poids": 0,
            "sources": ["agent entreprises (fiches, dynamique des résultats, signaux d'achat)", "agent initiés", "agent anticipation",
                        "agent risque (palier)", "agent matières premières (cours)"]}


def allege(l: dict) -> dict:
    """Ligne publiée (les signaux gardent leur texte, sans les champs de travail)."""
    return {k: v for k, v in l.items() if k not in ("retenue", "convergence")}


# ------------------------------------------------------------------ suivi à 1, 3 et 6 mois contre le MSCI World

def suivre(chemin: Path, lignes: list[dict], jour: str, cfg: dict, series_fn=None) -> dict:
    """Date chaque actif qui ENTRE dans l'écran (absent de l'écran précédent), puis mesure sa performance à 1, 3 et 6
    mois contre le MSCI World (ETF URTH). Mêmes règles d'échéance et de cours que le suivi des verdicts (suivi.py)."""
    brut = lire_json(chemin) or {}
    historique = brut.get("donnees") or []
    prec = (brut.get("meta") or {}).get("actifs") or {}
    # Nouvelle exécution le même jour : comparée à l'écran de la veille (une entrée n'est pas datée deux fois)
    actifs_avant = set(prec.get("cles_veille") or []) if prec.get("date") == jour else set(prec.get("cles") or [])
    ajouts = 0
    deja = {(h["cle"], h["date"]) for h in historique}
    for l in lignes:
        if l["cle"] in actifs_avant or (l["cle"], jour) in deja or not l.get("symbole"):
            continue
        historique.append({"id": f"{l['cle']}:{jour}", "cle": l["cle"], "type": l["type"], "nom": l["nom"], "symbole": l["symbole"],
                           "indice": cfg["indice"], "date": jour, "nombre_signaux": l["nombre_signaux"],
                           "signaux": (l.get("moteurs") or []) + (l.get("confirmations") or []) or l.get("familles") or [], "suivi": {}})
        ajouts += 1
    cfg_su = {"horizons_mois": cfg["horizons_mois"], "abandon_jours": cfg["abandon_jours"], "reussite": {"entree": {"relative_min": 0.0}}}
    for h in historique:
        h["verdict"] = "entree"  # règle de réussite : battre l'indice
    attente = SU.a_mesurer(historique, date.fromisoformat(jour), cfg_su)
    mesures, erreur = 0, None
    if attente and series_fn:
        try:
            symboles = sorted({h["symbole"] for h in attente} | {cfg["indice"]})
            mesures = SU.mesurer(historique, series_fn(symboles), date.fromisoformat(jour), cfg_su)
        except Exception as e:  # noqa: BLE001 — Yahoo indisponible : nouvel essai au prochain passage
            erreur = str(e)[:200]
    for h in historique:
        h.pop("verdict", None)
    resume = bilan(historique, cfg["horizons_mois"])
    cles = [l["cle"] for l in lignes]
    meta = {"version": 1, "genere_le": maintenant_iso(), "source": "agent-chef (signaux d'achat forts)", "fictif": False,
            "description": "Actifs entrés dans l'écran « Signaux d'achat forts », datés, et leur performance à 1, 3 et 6 mois contre le MSCI World (ETF URTH)",
            "indice": cfg["indice"], "horizons_mois": cfg["horizons_mois"], "bilan": resume,
            "actifs": {"date": jour, "cles": cles, "cles_veille": sorted(actifs_avant)}}
    ecrire_json(chemin, {"meta": meta, "donnees": historique})
    return {"ajoutes": ajouts, "mesures": mesures, "en_attente": len(attente), "total": len(historique), "erreur": erreur, "bilan": resume}


def bilan(historique: list[dict], horizons: list[int]) -> dict:
    """Par horizon : nombre de mesures, part des entrées qui battent le MSCI World, écart moyen."""
    res = {}
    for m in horizons:
        x = [h["suivi"][str(m)] for h in historique if (h["suivi"].get(str(m)) or {}).get("relative_pct") is not None]
        res[str(m)] = {"n": len(x), "taux_battent_indice_pct": round(sum(1 for s in x if s["relative_pct"] > 0) / len(x) * 100) if x else None,
                       "relative_moyenne_pct": round(sum(s["relative_pct"] for s in x) / len(x), 1) if x else None,
                       "perf_moyenne_pct": round(sum(s["perf_pct"] for s in x) / len(x), 1) if x else None}
    res["entrees"] = len(historique)
    return res


# ------------------------------------------------------------------ exécution

def executer(data: Path, config_chef: dict, jour: str, series_fn=None) -> dict:
    """Calcule l'écran (data/signaux_forts.json) et met à jour son suivi (data/chef/suivi_signaux_forts.json)."""
    d = Donnees(data, config_chef)
    ecran = calculer(d, date.fromisoformat(jour))
    s = suivre(Path(data) / "chef" / "suivi_signaux_forts.json", ecran["lignes"], jour, d.cfg["suivi"], series_fn)
    ecran["suivi"] = {"bilan": s["bilan"], "fichier": "data/chef/suivi_signaux_forts.json", "indice": d.cfg["suivi"]["indice"],
                      "indice_nom": config_chef["suivi"]["indices_noms"].get(d.cfg["suivi"]["indice"], d.cfg["suivi"]["indice"])}
    ecrire_json(Path(data) / "signaux_forts.json", enveloppe(ecran, "agent-chef (signaux d'achat forts)", fictif=False), compact=True)
    LOG.info("Signaux d'achat forts : %d actif(s) (%d sociétés analysées, %d passent la sécurité) ; suivi : %d entrée(s) ajoutée(s), %d mesure(s)",
             len(ecran["lignes"]), ecran["compteurs"]["societes_analysees"], ecran["compteurs"]["securite_passee"], s["ajoutes"], s["mesures"])
    return {"ecran": ecran, "suivi": s}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Écran « Signaux d'achat forts »")
    ap.add_argument("--data", default=str(RACINE / "data"))
    ap.add_argument("--date", help="AAAA-MM-JJ (défaut : aujourd'hui, UTC)")
    ap.add_argument("--sans-suivi", action="store_true", help="pas de cours Yahoo (suivi enregistré, non mesuré)")
    ap.add_argument("--sans-filtre-valorisation", action="store_true", help="écran sans le filtre de valorisation (comparaison)")
    a = ap.parse_args(argv)
    config = json.loads((RACINE / "agents" / "chef" / "config.json").read_text(encoding="utf-8"))
    jour = a.date or datetime.now(timezone.utc).date().isoformat()
    if a.sans_filtre_valorisation:
        config["signaux_forts"]["valorisation"]["actif"] = False
    series_fn = None
    if not a.sans_suivi:
        from .sources import FournisseurReel
        series_fn = FournisseurReel().series
    r = executer(Path(a.data), config, jour, series_fn)
    for l in r["ecran"]["lignes"]:
        print(f"{l['rang']}. {l['verdict']}")
    if r["ecran"]["aucun"]:
        print(r["ecran"]["message"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
