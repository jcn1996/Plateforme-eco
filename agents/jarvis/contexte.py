"""
Résumé public des données de tous les agents, pour la conversation avec Jarvis ; découpé par rubrique dans rubriques.py.

Texte court et daté, sans aucun portefeuille (ni réel, ni démo) : c'est tout ce que l'IA reçoit avec la question.
Fonctions pures ; une source absente est signalée, jamais remplacée.
"""
from __future__ import annotations

import json

from .briefing import _premier_texte
from .conseils import _donnees

MAX_TEXTE = 320


def _court(t, n: int = MAX_TEXTE) -> str | None:
    t = " ".join(str(t).split()) if t else None
    return t if not t or len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def _cles(x: dict, *cles) -> dict:
    return {k: x[k] for k in cles if x.get(k) is not None}


def _verdicts(liste, n: int) -> list[dict]:
    """Les mieux notés et les moins bien notés, avec ce qui joue pour et contre."""
    liste = sorted([x for x in liste or [] if x.get("score") is not None], key=lambda x: -x["score"])
    garde = liste if len(liste) <= 2 * n else liste[:n] + liste[-n // 2:]
    return [{**_cles(x, "nom", "symbole", "score", "verdict", "conviction"), "pour": [i["famille"] for i in x.get("pour") or []][:3], "contre": [i["famille"] for i in x.get("contre") or []][:3]} for x in garde]


def _conseil(x: dict) -> dict:
    return {**_cles(x, "nom", "symbole", "action", "confiance", "favorables", "defavorables", "entree", "doublon", "cours", "devise", "date_cours", "depuis"),
            "pour": [_court(t) for t in x["pour"]], "contre": [_court(t) for t in x["contre"]], "jai_tort_si": x["changer_avis"],
            "avis": [f"{a['nom']} : {_court(a['texte'], 140)} ({ {1: 'pour', 0: 'neutre', -1: 'contre'}.get(a['sens'], 'donnée absente') })" for a in x["avis"]]}


def composer(lus: dict, jarvis: dict) -> dict:
    """`lus` : sorties des agents ; `jarvis` : données du briefing du jour."""
    chef, sf, geo, macro, risque = (_donnees(lus.get(k)) for k in ("chef", "signaux_forts", "geopolitique", "macro", "risque"))
    antic, marches, ini = (_donnees(lus.get(k)) for k in ("anticipation", "marches", "inities"))
    c = jarvis["conseils"]
    zones = (macro.get("cycle") or {}).get("zones") or []
    evts = sorted(geo.get("evenements") or [], key=lambda e: (-(e.get("gravite") or 0), str(e.get("dernier"))), reverse=False)[:14]
    liste_marches = marches if isinstance(marches, list) else marches.get("cotations") or []
    return {
        "date": jarvis["date"],
        "donnees_du": {k: ((v or {}).get("meta") or {}).get("genere_le") for k, v in lus.items()},
        "absents": [k for k, v in lus.items() if not v],
        "briefing": [{"titre": x["titre"], "dit": " ".join(x["voix"]), "faits": [f"{f['libelle']} : {_court(f['texte'])}" for f in x["faits"]], "date": x["date_donnee"]} for x in jarvis["cartes"]],
        "recommandations": {**{k: [_conseil(x) for x in c[k]] for k in ("actions", "indices", "themes")}, "taille": c["taille"], "regle": c["regle"],
                            "ecartees": [f"{x['nom']} ({x['origine']}) : {_court(' ; '.join(x['raisons']), 200)}" for x in c["ecartees"]]},
        "marches": [_cles(m, "nom", "valeur", "unite", "variation", "variation_1an", "heure", "statut") for m in liste_marches if isinstance(m, dict)],
        "climat": _cles(chef.get("regime") or {}, "palier", "score_risque", "phase_monde", "phases"),
        "verdicts_du_chef": {"pays": _verdicts(chef.get("pays"), 8), "secteurs": _verdicts(chef.get("secteurs"), 8), "entreprises": _verdicts(chef.get("entreprises"), 10),
                             "matieres": _verdicts(chef.get("matieres"), 20), "or": _verdicts([chef["or"]] if chef.get("or") else [], 1), "obligations": _verdicts(chef.get("obligations"), 4)},
        "signaux_achat_forts": [f"{x.get('nom') or x.get('ticker')} ({x.get('symbole')}) : {_court(x.get('verdict'))}" for x in sf.get("lignes") or []],
        "anticipation": [_court(f"{x.get('nom')} : {x.get('raison')}", 220) for x in (antic.get("retenus") or [])[:8]],
        "economie": {"zones": [_cles(z, "cle", "nom", "phase", "depuis", "date_donnees") for z in zones],
                     "banques_centrales": [_cles(b, "nom", "taux", "dernier_mouvement", "prochaine_reunion") for b in macro.get("banques_centrales") or []],
                     "recession": [f"{s.get('libelle')} : {s.get('valeur')}, {s.get('texte')} ({s.get('date')})" for s in (macro.get("recession") or {}).get("signaux") or []],
                     "marches": [_cles(m, "nom", "valeur", "unite", "variation_3m", "variation_12m", "date") for m in macro.get("marches") or []],
                     "scenario_contraire": [_court(t) for t in (macro.get("contre_scenario") or [])[:3]]},
        "risque": {"explication": (risque.get("mondial") or {}).get("explication"), "scenario_contraire": [_court(t.get("texte") if isinstance(t, dict) else t) for t in ((risque.get("mondial") or {}).get("contre") or [])[:3]]},
        "actualites": [{**_cles(e, "titre", "gravite", "categorie_libelle", "pays_noms", "dernier", "confiance", "sources_independantes"), "resume": _court(_premier_texte(e.get("resume"))), "contre": _court(_premier_texte(e.get("contre")))} for e in evts],
        "dirigeants_acheteurs": [f"{x['societe']} : {x.get('titre') or x.get('fonction')}, {x.get('montant'):.0f} {x.get('devise') or ''} (déposé le {x.get('depot')})" for x in
                                 sorted([y for y in (ini.get("dirigeants") or {}).get("achats") or [] if isinstance(y.get("montant"), (int, float)) and y.get("societe")], key=lambda y: str(y.get("depot")), reverse=True)[:12]],
    }


def taille_ko(x: dict) -> float:
    return round(len(json.dumps(x, ensure_ascii=False).encode()) / 1024, 1)
