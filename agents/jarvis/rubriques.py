"""
Plan de l'appli pour Jarvis : data/menu-index.json, et un résumé court et daté par rubrique publique (data/jarvis/<id>.json).

À chaque question, seuls les résumés de 1 à 3 rubriques sont lus. Une rubrique sans classement explicite est « privé » :
elle n'a alors ni fichier, ni résumé, et le relais refuse de la transmettre. Les noms viennent du Menu (js/menu.js) ; un test échoue si une entrée manque ici.
"""
from __future__ import annotations

import re
from pathlib import Path

from agents.commun.sortie import ecrire_json, enveloppe, lire_json

from .conseils import _donnees
from .contexte import _cles, _court

PUBLIC, PRIVE = "public", "privé"


def _r(nom, description, synonymes, route=None, action=None, fichier=None, type_=PRIVE):
    return {"nom": nom, "description": description, "synonymes": synonymes, "route": route, "action": action, "fichier": fichier, "type": type_}


def _ecran(t, i=None):
    return {"type": t, **({"id": i} if i else {})}


RUBRIQUES = {
    "accueil": _r("Accueil", "Jarvis et le résumé de ses agents", ["accueil", "page d'accueil", "réseau des agents", "résumé du jour"], _ecran("accueil"), fichier="data/jarvis.json", type_=PUBLIC),
    "investir": _r("Où investir", "chef d'orchestre : verdicts et allocation", ["où investir", "chef d'orchestre", "allocation", "verdicts", "secteurs", "entreprises", "obligations", "liste du mois", "immobilier"], _ecran("investir"), fichier="data/chef.json", type_=PUBLIC),
    "conseils": _r("Recommandations de Jarvis", "actions, indices, thématiques : pour, contre, point d'entrée", ["recommandations", "recommandation", "conseils", "conseil", "que faire", "que acheter", "quoi acheter", "acheter", "action", "actions", "pistes", "idées", "thématiques", "regarder en premier"], _ecran("conseils"), fichier="data/jarvis.json", type_=PUBLIC),
    "signaux-forts": _r("Signaux d'achat forts", "les actifs où les signaux convergent", ["signaux d'achat", "signal d'achat", "signaux forts", "convergence"], _ecran("signaux-forts"), fichier="data/signaux_forts.json", type_=PUBLIC),
    "briefing": _r("Brief du matin", "verdict, faits d'hier, agenda, signaux, pistes ; bilan le samedi", ["brief du matin", "briefing", "brief", "point du matin", "bilan de la semaine"], _ecran("brief"), fichier="data/jarvis_matin.json", type_=PUBLIC),
    "briefing-chef": _r("Briefing du chef d'orchestre", "synthèse complète et alertes du jour", ["briefing du chef", "synthèse du chef", "alertes du jour"], _ecran("synthese"), fichier="data/chef.json", type_=PUBLIC),
    "marches": _r("Marchés", "indices, devises, or, pétrole : dernières cotations", ["marchés", "marché", "bourse", "nasdaq", "s&p", "cac 40", "dow jones", "indices", "indice", "bitcoin", "euro dollar", "cours du jour", "séance"], _ecran("accueil", "marches"), fichier="data/marches.json", type_=PUBLIC),
    "macro": _r("Vue macro", "cycle, récession, banques centrales", ["macro", "économie", "économique", "inflation", "récession", "banque centrale", "banques centrales", "taux", "fed", "bce", "croissance", "cycle", "chômage"], _ecran("macro"), fichier="data/macro.json", type_=PUBLIC),
    "classement": _r("Pays · Classement", "notes et flux d'investissement des ETF (1 semaine, 1 mois, 3 mois)", ["classement", "pays", "meilleur pays", "note des pays", "flux d'investissement", "flux etf", "globe", "carte du monde"], _ecran("classement"), fichier="data/pays.json", type_=PUBLIC),
    "pepites": _r("Pépites", "sociétés candidates", ["pépites", "pépite", "petites sociétés", "petites valeurs"], _ecran("pepites"), fichier="data/pepites.json", type_=PUBLIC),
    "matieres": _r("Matières premières", "faut-il s'exposer sur 3 à 12 mois ?", ["matières premières", "matière première", "pétrole", "métaux", "gaz", "agricole"], _ecran("matieres"), fichier="data/matieres_premieres.json", type_=PUBLIC),
    "geopolitique": _r("Géopolitique", "événements et risque par pays", ["géopolitique", "guerre", "conflit", "tensions", "actualités", "actualité", "sanctions", "blocus", "nouvelles du monde"], _ecran("geopolitique"), fichier="data/geopolitique.json", type_=PUBLIC),
    "risque": _r("Risque", "stress financier et contradicteur", ["risque", "risques", "stress", "stress financier", "krach", "danger", "vigilance", "crédit", "volatilité", "vix"], _ecran("risque"), fichier="data/risque.json", type_=PUBLIC),
    "inities": _r("Initiés", "dirigeants, super-investisseurs, activistes", ["initiés", "dirigeants", "super-investisseurs", "buffett", "activistes", "élus", "congrès"], _ecran("inities"), fichier="data/inities.json", type_=PUBLIC),
    "alternatives": _r("Données alternatives", "l'activité réelle avant l'officiel", ["données alternatives", "activité réelle", "camions", "fret", "satellites", "électricité", "offres d'emploi"], _ecran("alternatives"), fichier="data/donnees_alternatives.json", type_=PUBLIC),
    "precedents": _r("Précédents historiques", "ce qui a suivi des situations comparables ; largeur du marché", ["précédents historiques", "précédents", "précédent", "dans le passé", "historiquement", "largeur du marché", "situations comparables"], _ecran("precedents"), fichier="data/precedents.json", type_=PUBLIC),
    "labo": _r("Labo maths", "marchés calmes, normaux ou tendus : tendance, volatilité, excès, fourchette à 1 mois", ["labo maths", "labo", "labo math", "maths", "volatilité", "fourchette", "actifs tendus", "marchés tendus"], _ecran("labo"), fichier="data/labo/synthese.json", type_=PUBLIC),
    "anticipation": _r("Anticipation", "mouvements haussiers avant qu'ils soient installés ; point d'entrée", ["anticipation", "anticiper", "avant les autres", "point d'entrée", "points d'entrée", "rebond"], _ecran("anticipation"), fichier="data/anticipation.json", type_=PUBLIC),
    "portefeuille": _r("Portefeuille démo", "agent trader, 100 000 € virtuels", ["portefeuille démo", "trader démo", "trader", "démo", "portefeuille virtuel"], _ecran("portefeuille"), fichier="data/portefeuille.json", type_=PUBLIC),
    "bilan": _r("Bilan du mois", "démo, MSCI World, momentum seul, liste, signaux", ["bilan du mois", "bilan mensuel", "bilan"], _ecran("bilan"), fichier="data/bilan/index.json", type_=PUBLIC),
    "fiabilite-chef": _r("Fiabilité du chef d'orchestre", "performance des verdicts", ["fiabilité du chef", "fiabilité", "performance des verdicts", "se trompe"], _ecran("fiabilite-chef"), fichier="data/chef/suivi.json", type_=PUBLIC),
    "backtest": _r("Backtest", "quels signaux sont vraiment prédictifs", ["backtest", "prédictif", "prédictifs", "signaux testés", "marche vraiment"], _ecran("backtest"), fichier="data/backtest/resultats.json", type_=PUBLIC),
    "registre": _r("Registre des propositions d'achat", "sociétés proposées par Jarvis et leur performance depuis", ["registre", "registre des propositions", "performance des recommandations", "performance des propositions", "sociétés proposées", "propositions d'achat"], _ecran("registre"), fichier="data/registre.json", type_=PUBLIC),
    "observation": _r("Signaux en observation", "initiés, analystes, guidance : suivis sans décider", ["signaux en observation", "observation", "analystes", "guidance"], _ecran("observation"), fichier="data/observation.json", type_=PUBLIC),
    "sante": _r("Santé des agents", "exécutions et sources", ["santé des agents", "état des agents", "agents en panne", "panne", "mes agents"], _ecran("sante"), fichier="data/journal/index.json", type_=PUBLIC),
    # Privé : portefeuilles réels, historique personnel, choix et réglages de l'appareil
    "mes-portefeuilles": _r("Mes portefeuilles", "portefeuilles réels, sur cet appareil uniquement", ["mes portefeuilles", "mon portefeuille", "mes positions", "mes lignes", "mes titres", "ma plus-value", "mes plus-values", "mes gains", "mes pertes", "mon argent", "mes placements", "mes investissements", "mon pea", "mon compte", "mon assurance vie", "portefeuille réel"], _ecran("mes-portefeuilles")),
    "mes-alertes": _r("Mes alertes", "règles personnelles", ["mes alertes", "mes règles", "mon alerte"], _ecran("mes-alertes")),
    "analyser": _r("Analyser une entreprise", "analyse à la demande", ["analyser une entreprise", "nouvelle analyse"], action="analyser"),
    "analyses": _r("Mes analyses", "résultats des analyses demandées", ["mes analyses", "mes demandes", "mon historique", "mes recherches"], _ecran("analyses")),
    "fiabilite": _r("Fiabilité des recommandations", "suivi des analyses que vous avez demandées", ["fiabilité des recommandations", "fiabilité de mes analyses"], _ecran("fiabilite")),
    "comparaison": _r("Comparateur", "pays ou entreprises côte à côte, choisis sur cet appareil", ["comparateur", "ma comparaison"], _ecran("comparaison")),
    "legende": _r("Légende des couleurs", "points et couleurs des panneaux", ["légende", "légende des couleurs"], action="legende"),
    "leger": _r("Mode léger", "économie de batterie", ["mode léger", "économie de batterie", "mes réglages", "mes préférences", "mon code"], action="leger"),
}


def _tri(liste, cle, n):
    return sorted([x for x in liste or [] if isinstance(x.get(cle), (int, float))], key=lambda x: -x[cle])[:n]


def _resumes(data: Path, contexte: dict) -> dict:
    """Contenu de chaque résumé : { id: fonction() → (date, données) }. Fichier absent : None."""
    def lu(f):
        return _donnees(lire_json(data / f)) or None

    def de(f, fabrique):
        x = lu(f)
        return fabrique(x) if x else None

    def pays(liste):
        return [{**_cles(p, "nom", "note", "niveau"), "verdict": _court(p.get("verdict"), 130), "fonds": p.get("etf")} for p in sorted(liste, key=lambda p: -(p.get("note") or 0))]

    def flux(liste):
        r = []
        for p in liste:
            f = (p.get("detail") or {}).get("flux_etrangers") or {}
            r.append({"nom": p["nom"], **_cles(p, "note", "niveau"), "flux_du_fonds": {"fonds": f.get("symbole"), "part_de_l_encours_pct_1_mois": f["valeur"], **_cles(f, "flux_musd", "tendance_flux", "date", "confiance")} if f.get("valeur") is not None else "donnée absente"})
        return {"limite": "flux des seuls fonds pays cotés aux États-Unis", "pays": r}

    def matiere(m):
        return _cles(m, "nom", "cours", "unite", "date_cours", "variation_1m", "variation_12m", "note", "verdict", "confiance")

    def situation(p, cle):
        s = next(x for x in p["situations"] if x["cle"] == cle)
        r = {"nom": s["nom"], "regle": s["regle"]}
        for i, v in (s.get("indices") or {}).items():
            if v:
                r[p["indices"][i]["nom"]] = {k: w for k, w in v.items() if k in ("en_cours", "fiable", "verdict", "cas", "horizons", "ressort")}
        return r

    def sante():
        index = lire_json(data / "journal" / "index.json")
        r = []
        for x in (index or {}).get("donnees") or []:
            # Le journal des analyses à la demande contient vos recherches : historique personnel, jamais résumé
            b = None if "analyse" in x["agent"] else ((lire_json(data / "journal" / x["fichier"]) or {}).get("meta") or {}).get("sante")
            if b:
                r.append({"nom": x["libelle"], **_cles(b, "derniere_execution", "prochaine_prevue", "degrade", "sources_ok", "sources_total"), "sources_en_defaut": [s["nom"] for s in b.get("sources") or [] if s.get("etat") == "échec"][:3]})
        return r or None

    def fiabilite(suivi):
        par = {}
        for x in suivi:
            for mois, s in (x.get("suivi") or {}).items():
                if s and s.get("reussite") is not None:
                    c = par.setdefault(mois, {}).setdefault(x["verdict"], [0, 0])
                    c[0] += 1
                    c[1] += bool(s["reussite"])
        return {"verdicts_enregistres": len(suivi), "premier": min(x["date"] for x in suivi), "resultats_par_mois_ecoules": {m: {v: {"juges": n, "reussis": ok, "reussite_pct": round(100 * ok / n)} for v, (n, ok) in t.items()} for m, t in par.items()}}

    def bilan():
        mois = lu("bilan/index.json")
        dernier = mois[0] if isinstance(mois, list) and mois else None
        dernier = dernier.get("mois") if isinstance(dernier, dict) else dernier
        b = lu(f"bilan/{dernier}.json") if dernier else None
        return {"mois": dernier, **{k: v for k, v in b.items() if isinstance(v, (str, int, float))}} if b else None

    c = contexte
    return {
        "accueil": lambda: {"briefing": c["briefing"], "climat": c["climat"]},
        "briefing": lambda: c.get("briefing_lu"),
        "briefing-chef": lambda: {"climat": c["climat"], "verdicts_du_chef": {k: v[:3] for k, v in c["verdicts_du_chef"].items()}},
        "conseils": lambda: {"avertissement": "signaux non validés par le backtest", **{k: [{a: b for a, b in x.items() if a not in ("avis", "doublon", "depuis")} for x in c["recommandations"][k]] for k in ("actions", "indices", "themes")}, "regle": c["recommandations"]["regle"], "ecartees": c["recommandations"]["ecartees"][:8]},
        "investir": lambda: {"climat": c["climat"], "verdicts": {k: [f"{x.get('nom', '?')} : {x.get('score')}/100, {x.get('verdict')}, conviction {x.get('conviction')} ; pour : {', '.join(x.get('pour') or []) or 'rien'} ; contre : {', '.join(x.get('contre') or []) or 'rien'}" for x in l] for k, l in c["verdicts_du_chef"].items()}, "liste_du_mois": [_cles(x, "nom", "categorie", "secteur_nom", "conviction") for x in ((lu("chef.json") or {}).get("liste") or {}).get("lignes") or []]},
        "signaux-forts": lambda: c["signaux_achat_forts"],
        "marches": lambda: {"cotations": c["marches"], "nasdaq_face_a_son_sommet": [x for x in c["briefing"] if x["titre"].startswith("Nasdaq")]},
        "classement": lambda: {"notes": de("pays.json", pays), "flux": de("pays.json", flux)},
        "macro": lambda: c["economie"],
        "pepites": lambda: de("pepites.json", lambda l: [{**_cles(x, "nom", "ticker", "pays", "secteur_nom", "note", "confiance"), "verdict": _court(x.get("verdict"), 150), "piege_de_valeur": (x.get("revue_critique") or {}).get("piege_de_valeur")} for x in _tri(l, "note", 15)]),
        "matieres": lambda: de("matieres_premieres.json", lambda d: [matiere(m) for m in d.get("matieres") or []]),
        "geopolitique": lambda: c["actualites"],
        "risque": lambda: {**c["risque"], "palier": c["climat"].get("palier"), "score_sur_100": c["climat"].get("score_risque")},
        "inities": lambda: de("inities.json", lambda d: {"achats_de_dirigeants": c["dirigeants_acheteurs"], "societes_les_plus_achetees": [{"nom": x.get("nom"), "texte": _court(x.get("texte"), 180)} for x in ((d.get("dirigeants") or {}).get("societes") or [])[:10]],
                                                         "super_investisseurs": [_cles(x, "nom", "societe", "trimestre_texte", "nb_positions") for x in d.get("super_investisseurs") or []], "convictions": [{"nom": x.get("nom"), "texte": _court(x.get("texte"), 140)} for x in (d.get("conviction") or [])[:8]]}),
        "alternatives": lambda: de("donnees_alternatives.json", lambda d: {"pays": [_cles(p, "nom", "score", "texte") for p in d.get("pays") or []], "indicateurs": [_cles(i, "nom", "pays", "valeur", "unite", "date", "variation_1m", "variation_12m", "perimee") for i in d.get("indicateurs") or []]}),
        "precedents": lambda: de("precedents.json", lambda d: {"date": d["date"], "mention": d["mention"], "en_ce_moment": [situation(d, k) for k in d.get("actives") or []], "hasard": d.get("hasard"), "situations_suivies": [s["nom"] for s in d["situations"]],
                                                               "largeur": {k: v for k, v in (d.get("largeur") or {}).items() if k not in ("historique", "secteurs")}}),
        "labo": lambda: de("labo/synthese.json", lambda d: {"synthese": d.get("phrase"), "modeles_avances": (d.get("modeles") or {}).get("phrase"), "ecarts": (d.get("ecarts") or {}).get("phrase"), "mention": "probabilité, pas prévision", "grands_actifs": [{"nom": g["nom"], "etats": g["etats"], "date": g["mesure"]["date"], "gain_6_mois_pct": ((g["mesure"].get("tendance") or {}).get("6") or {}).get("gain_pct"), "fourchette_1_mois_90_pct": (g["mesure"].get("fourchette") or {}).get("zone_90_pct")} for g in d.get("grands") or [] if g.get("mesure")],
                                                            **{k: [_cles(x, "nom", "ecart_pct", "rang_pct") for x in d.get(k) or []] for k in ("hausse", "baisse")}}),
        "anticipation": lambda: c["anticipation"],
        "portefeuille": lambda: de("portefeuille.json", lambda d: {"nature": "portefeuille VIRTUEL de démonstration, public", **_cles(d, "maj", "capital_initial", "valeur_actuelle", "gain_eur", "liquidites_pct", "palier", "statut"), "performance": (d.get("statistiques") or {}).get("performance"),
                                                                   "msci_world": (d.get("statistiques") or {}).get("performance_msci_world"), "positions": [_cles(x, "nom", "poche", "poids", "plus_value_pct") for x in d.get("positions") or []]}),
        "bilan": bilan,
        "fiabilite-chef": lambda: de("chef/suivi.json", fiabilite),
        "backtest": lambda: de("backtest/resultats.json", lambda d: {"jour": d.get("jour"), "verdicts": d.get("verdicts"), "en_bref": [_court(t, 420) for t in d.get("en_bref") or []]}),
        "registre": lambda: de("registre.json", lambda d: {"bilan": d.get("bilan"), "regle": d.get("regle"), "societes": [{**_cles(l, "nom", "symbole", "detection", "retrait"), **_cles(l.get("mesure") or {}, "date", "perf_eur", "sp500", "ecart")} for l in (d.get("lignes") or [])[:20]]}),
        "observation": lambda: de("observation.json", lambda d: {**_cles(d, "dernier_jour", "resume", "regle", "mention")}),
        "sante": sante,
    }


AVEC_NOMS = ("investir", "conseils", "classement", "pepites", "matieres")  # actifs cités : « Et Astellas ? » mène à la bonne rubrique
FORMES = re.compile(r",? (Inc|Corp|Corporation|Company|Co|Ltd|Limited|PLC|plc|N\.?V|S\.?A|SE|AG|ASA|AB|Holdings?|Group)\.?$")


def _noms(contenu) -> list[str]:
    """Noms présents dans un résumé, sans forme juridique."""
    trouves: dict[str, None] = {}

    def voir(x):
        if isinstance(x, dict):
            if isinstance(x.get("nom"), str):
                n = x["nom"].split(" — ")[0].strip()
                while FORMES.search(n):
                    n = FORMES.sub("", n).strip(" ,")
                trouves[n] = None
            for v in x.values():
                voir(v)
        elif isinstance(x, list):
            for v in x:
                voir(v)
    voir(contenu)
    return list(trouves)


def _date(data: Path, fichier: str) -> str | None:
    """Date de la donnée elle-même, sinon date de production du fichier."""
    x = lire_json(data / fichier.removeprefix("data/")) or {}
    d = x.get("donnees")
    for k in ("date", "maj", "jour", "dernier_jour"):
        if isinstance(d, dict) and d.get(k):
            return str(d[k])[:10]
    dates = [str((x.get("meta") or {}).get("genere_le") or "")[:10]]
    if fichier.endswith("journal/index.json"):  # l'index n'est pas daté : dernier passage d'un agent
        dates = [str((((lire_json(data / "journal" / j["fichier"]) or {}).get("meta") or {}).get("sante") or {}).get("derniere_execution") or "")[:10] for j in d or []]
    return max(dates, default="") or None


def generer(data: Path, contexte: dict, rubriques: dict = RUBRIQUES) -> dict:
    """Écrit les résumés publics puis l'index ; renvoie l'index. Une rubrique privée n'a jamais de fichier ni de résumé."""
    resumes, index = _resumes(data, contexte), []
    for cle, r in rubriques.items():
        public = r.get("type") == PUBLIC
        x = {"id": cle, **{k: r[k] for k in ("nom", "synonymes", "description", "route", "action")}, "noms": [], "fichier": None, "resume": None, "date": None, "type": PUBLIC if public else PRIVE}
        if public:
            contenu = resumes[cle]()
            x.update(fichier=r["fichier"], date=_date(data, r["fichier"]))
            chemin = data / "jarvis" / f"{cle}.json"
            donnees = {"rubrique": r["nom"], "date": x["date"], "contenu": contenu if contenu else "donnée absente : l'agent n'a rien publié"}
            x["resume"] = f"data/jarvis/{cle}.json"
            x["noms"] = _noms(contexte.get("verdicts_du_chef") if cle == "investir" else contenu) if cle in AVEC_NOMS else []
            if (lire_json(chemin) or {}).get("donnees") != donnees:
                ecrire_json(chemin, enveloppe(donnees, "agent-jarvis", version_agent="3.0"), compact=True)
        index.append(x)
    if (lire_json(data / "menu-index.json") or {}).get("donnees") != index:
        ecrire_json(data / "menu-index.json", enveloppe(index, "agent-jarvis", version_agent="3.0"))
    return {x["id"]: x for x in index}
