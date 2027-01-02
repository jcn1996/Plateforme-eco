"""
Pistes du brief (data/pistes.json) : liste stable de 5 à 8 idées, tirées des sélections existantes. Sans IA. Ne change aucun signal ni aucune sélection.

- Viennent de la liste d'investissement du chef d'orchestre et des recommandations ouvertes de Jarvis ; jamais un actif déjà en « signal d'achat fort ».
- Deux changements par jour au plus, chacun expliqué par un fait. Exceptions : la toute première liste, et une invalidation atteinte (sortie immédiate).
- Ordre des changements : passée en signal fort, plus retenue, renforcée, puis nouvelle (seulement pour revenir à 5, ou jusqu'à 8 si l'actif vient d'entrer dans sa sélection).
- Invalidation, fixée le jour d'entrée et jamais déplacée : moyenne des 200 dernières séances si le cours est au-dessus ; sinon 15 % sous le cours du jour.
  Gardée en proportion du cours d'un jour connu : une division d'actions ne la fausse pas.
- Une piste retirée reste dans le fichier : sa performance entre dans le bilan du samedi.
"""
from __future__ import annotations

from datetime import date, timedelta

from . import briefing as B
from . import registre as G
from .conseils import OUVERTS

MIN, MAX, CHANGEMENTS = 5, 8, 2
RECENT_J = 7  # « vient d'entrer » dans sa sélection
REPLI = 0.85
CONVICTION = {"faible": 1, "moyenne": 3, "forte": 5}


def candidates(chef: dict, conseils: dict) -> tuple[dict, set]:
    """{symbole: candidate} et sources lisibles."""
    res, lisibles = {}, set()

    def ajouter(source, symbole, force, depuis, pour, contre, score=0, **k):
        if not symbole:
            return
        x = res.setdefault(symbole, {"symbole": symbole, "sources": [], "force": 0, "score": 0, "depuis": depuis, "pourquoi": [], "pourquoi_pas": [], **k})
        x["sources"].append(source)
        x["force"] += force
        x["score"] = max(x["score"], score or 0)
        x["depuis"] = max(filter(None, (x["depuis"], depuis)), default=None)
        x["pourquoi"] += [p for p in pour[:2] if p not in x["pourquoi"]]
        x["pourquoi_pas"] += [p for p in contre[:2] if p not in x["pourquoi_pas"]]

    if (chef.get("liste") or {}).get("lignes") is not None:
        lisibles.add("liste")
        for l in chef["liste"]["lignes"]:
            f = l.get("fiche") or {}
            societe = l.get("categorie") == "entreprises"
            ajouter("liste", l.get("symbole"), CONVICTION.get(l.get("conviction"), 1), l.get("date_entree"), f.get("pour") or [], f.get("contre") or [], l.get("score_selection"), nom=l["nom"], type=l.get("categorie"), devise=l.get("devise") or "USD",
                    route={"type": "entreprise", "id": l["cle"]} if societe else {"type": "investir"})
    if conseils.get("disponible"):
        lisibles.add("jarvis")
        for k in ("actions", "indices", "themes"):
            for a in conseils.get(k) or []:
                if a.get("action") in OUVERTS:
                    ajouter("jarvis", a.get("symbole"), max(1, (a.get("favorables") or 0) - (a.get("defavorables") or 0)), a.get("depuis"), a.get("pour") or [], a.get("contre") or [], a.get("score"), nom=a["nom"], type=k, devise=a.get("devise") or "USD",
                            route={"type": "entreprise", "id": a["cle"]} if k == "actions" else {"type": "conseils"})
    return res, lisibles


NOMS = {"liste": "la liste d'investissement", "jarvis": "les recommandations de Jarvis"}


def reperes(serie: list, jusqua: str) -> dict | None:
    """Dernier cours et moyenne des 200 dernières séances terminées."""
    s = [x for x in serie or [] if x[1] and x[0] <= jusqua]
    if not s or (date.fromisoformat(jusqua) - date.fromisoformat(s[-1][0])).days > 7:
        return None
    return {"date": s[-1][0], "cours": s[-1][1], "mm200": sum(x[1] for x in s[-200:]) / 200 if len(s) >= 200 else None}


def fixer(r: dict | None) -> dict | None:
    """Niveau d'invalidation : {ref_date, ratio, regle}."""
    if not r:
        return None
    if r["mm200"] and r["cours"] > r["mm200"]:
        return {"ref_date": r["date"], "ratio": r["mm200"] / r["cours"], "regle": "sa moyenne des 200 dernières séances au jour d'entrée"}
    return {"ref_date": r["date"], "ratio": REPLI, "regle": "15 % sous le cours du jour d'entrée"}


def niveau(p: dict, serie: list) -> float | None:
    i = p.get("invalidation")
    ref = next((x[1] for x in serie or [] if i and x[0] == i["ref_date"]), None)
    return ref * i["ratio"] if ref else None


def entree(r: dict | None) -> str:
    if not r or not r["mm200"]:
        return "cours ou moyenne 200 jours indisponible : pas de point d'entrée calculé"
    e = (r["cours"] / r["mm200"] - 1) * 100
    if e <= 0:
        return f"attendre qu'il repasse au-dessus de sa moyenne 200 jours ({B.nombre(r['mm200'], 2)})"
    return f"attendre un repli : {B.nombre(e, 0)} % au-dessus de sa moyenne 200 jours" if e > 20 else f"possible, en plusieurs fois : {B.nombre(e, 0)} % au-dessus de sa moyenne 200 jours"


def suivre(precedent: dict, chef: dict, conseils: dict, signaux: set, series: dict, jour: str) -> dict:
    """Liste du jour. `signaux` : symboles déjà en signal d'achat fort ; `series` : cours {symbole: [(jour, cours, …)]}."""
    cands, lisibles = candidates(chef, conseils)
    lignes = [dict(p) for p in precedent.get("lignes") or []]
    actives = [p for p in lignes if not p["retrait"]]
    hier = (date.fromisoformat(jour) - timedelta(days=1)).isoformat()
    premiere, reste = not lignes, CHANGEMENTS

    def statuer(p, statut, motif):
        p.update(statut=statut, statut_le=jour, motif=motif)
        if statut == "retirée":
            p["retrait"] = jour

    for p in actives:  # hors quota : le niveau fixé d'avance est atteint
        n, r = niveau(p, series.get(p["symbole"])), reperes(series.get(p["symbole"]), hier)
        if n and r and r["cours"] < n:
            statuer(p, "retirée", f"invalidation atteinte : cours de {B.nombre(r['cours'], 2)}, sous {B.nombre(n, 2)}, le {B.jour_fr(r['date'])}")
    for p in actives:
        if not p["retrait"] and p["symbole"] in signaux and reste:
            statuer(p, "retirée", "passée en signal d'achat fort")
            reste -= 1
    for p in actives:
        if not p["retrait"] and p["symbole"] not in cands and set(p["sources"]) <= lisibles and reste:
            statuer(p, "retirée", f"n'est plus dans {' ni dans '.join(NOMS[s] for s in p['sources'])}")
            reste -= 1
    for p in actives:
        c = cands.get(p["symbole"])
        if p["retrait"] or not c:
            continue
        nouvelles = [s for s in c["sources"] if s not in p["sources"]]
        if (nouvelles or c["force"] > p["force"] + 1) and reste and p["detection"] != jour:
            statuer(p, "renforcée", f"entre aussi dans {NOMS[nouvelles[0]]}" if nouvelles else f"plus d'avis favorables : {c['force']} de plus que les défavorables, contre {p['force']}")
            reste -= 1
        elif p["statut"] != "maintenue" and p["statut_le"] != jour:
            p.update(statut="maintenue", motif=None)
        if p["statut"] == "renforcée" and p["statut_le"] == jour or not nouvelles and c["force"] <= p["force"]:
            p.update(sources=c["sources"], force=c["force"])
        p.update(pourquoi=c["pourquoi"][:2], pourquoi_pas=c["pourquoi_pas"][:2])
    en_cours = [p for p in lignes if not p["retrait"]]
    deja = {p["symbole"] for p in en_cours} | {p["symbole"] for p in lignes if p["retrait"] and (date.fromisoformat(jour) - date.fromisoformat(p["retrait"])).days <= G.REPRISE_J}
    libres = sorted((c for s, c in cands.items() if s not in deja and s not in signaux), key=lambda c: (-c["force"], -len(c["sources"]), -c["score"], c["nom"]))
    for c in libres:
        recente = c["depuis"] and 0 <= (date.fromisoformat(jour) - date.fromisoformat(c["depuis"])).days <= RECENT_J
        if len(en_cours) >= MAX or not (premiere or reste) or (len(en_cours) >= MIN and not (recente and not premiere)):
            continue
        p = {"detection": jour, "retrait": None, "mesure": None, **{k: c[k] for k in ("symbole", "nom", "type", "devise", "route", "sources", "force")}, "pourquoi": c["pourquoi"][:2], "pourquoi_pas": c["pourquoi_pas"][:2], "invalidation": None}
        statuer(p, "nouvelle", f"retenue par {' et '.join(NOMS[s] for s in c['sources'])}{f', depuis le {B.jour_fr(c['depuis'])}' if c['depuis'] else ''}")
        lignes.append(p)
        en_cours.append(p)
        reste -= not premiere
    for p in lignes:
        serie = series.get(p["symbole"])
        p["mesure"] = G.mesurer(p, series, p["detection"], hier) or p["mesure"]
        if p["retrait"]:
            continue
        r = reperes(serie, hier)
        p["invalidation"] = p["invalidation"] or fixer(r)
        n = niveau(p, serie)
        p["niveau"] = round(n, 4) if n else p.get("niveau")
        p["entree"] = entree(r)
        p["cours"], p["date_cours"] = (round(r["cours"], 4), r["date"]) if r else (p.get("cours"), p.get("date_cours"))
    return {"date": jour, "lignes": lignes, "bilan": G.bilan(lignes, jour), "regle": "Deux changements par jour au plus, sauf invalidation atteinte. Les pistes retirées restent dans le bilan."}


def symboles(precedent: dict, chef: dict, conseils: dict) -> set:
    """Cours à télécharger : pistes suivies, retirées comprises, et candidates."""
    lignes = (precedent.get("lignes") or []) + list(candidates(chef, conseils)[0].values())
    return {l["symbole"] for l in lignes} | {c for l in lignes if (c := G._change(l.get("devise")))} | {G.INDICE, "EURUSD=X"}
