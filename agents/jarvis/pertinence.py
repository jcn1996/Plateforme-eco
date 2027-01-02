"""
Pertinence : quelle information mérite d'être mise en avant ? (data/pertinence.json, lecture seule, sans IA)

Une seule fonction, `noter`, note chaque information sur 100. Elle sert aux 12 panneaux, au briefing et à « Quoi de neuf ? » :
- nouveauté (30) : 30 le jour même ou la veille, puis décroît jusqu'à 0 à 14 jours ;
- rareté (25) : part de son propre historique qui est moins marquée (20 valeurs au moins) ;
- confirmation (25) : part des autres familles d'agents qui vont dans le même sens, parmi celles qui se prononcent ;
- encore exploitable (20) : ce qui reste du mouvement habituel d'un mois, ou de la durée de validité de la donnée.
Un critère non mesurable est exclu et son poids réparti sur les autres ; avec moins de 3 critères, rien n'est mis en avant.
Une donnée périmée n'est jamais candidate. Aucune donnée postérieure au jour du calcul n'est lue.

Ne change ni signal, ni sélection, ni ordre. Ne lit que des données publiques.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from pathlib import Path

from agents.commun.journal import journal
from agents.commun.sortie import lire_json

from . import briefing as B

LOG = journal("agent-jarvis")
POIDS = {"nouveaute": 30, "rarete": 25, "confirmation": 25, "exploitable": 20}
CRITERES_MIN = 3
SEUIL = 50  # au-dessous ou égal : « Rien de notable »
ECART = 10  # points de plus qu'il faut pour remplacer l'information déjà affichée
HISTORIQUE_MIN = 20
AGENTS = ("marches", "risque", "macro", "geopolitique", "matieres", "trader", "entreprises", "pays", "inities", "anticipation", "alternatives", "backtest")
NOMS_AGENTS = {"matieres_premieres": "matières premières", "geopolitique": "géopolitique", "macro": "économie", "risque": "risque", "pays": "pays", "entreprises": "entreprises", "inities": "initiés",
               "anticipation": "anticipation", "donnees_alternatives": "données alternatives", "marches": "marchés", "chef": "synthèse", "secteurs": "secteurs"}


# ------------------------------------------------------------------ outils de mesure

def _d(x):
    return (x or {}).get("donnees") or {}


def jour_de(x) -> str | None:
    """AAAA-MM-JJ, ou None si la date n'est pas au jour près."""
    m = re.match(r"\d{4}-\d{2}-\d{2}", str(x or ""))
    return m.group() if m else None


def jours(de: str | None, a: str) -> int | None:
    return (date.fromisoformat(a) - date.fromisoformat(de)).days if de else None


def borner(x: float) -> float:
    return max(0.0, min(1.0, x))


def part_moins_marquee(valeur: float, historique: list) -> float | None:
    """Part des valeurs passées moins marquées (en valeur absolue) ; None si l'historique est trop court."""
    h = [abs(v) for v in historique if isinstance(v, (int, float))]
    return sum(v < abs(valeur) for v in h) / len(h) if len(h) >= HISTORIQUE_MIN else None


def part_jours_sans(jours_avec: set, tous: list) -> float | None:
    """Rareté d'un changement : part des jours suivis où il n'y en a eu aucun de ce genre."""
    return 1 - len(jours_avec) / len(tous) if len(tous) >= HISTORIQUE_MIN else None


def dernier_changement(suite: list[tuple[str, object]]) -> tuple[str, object] | None:
    """(jour, valeur précédente) du dernier changement d'une suite datée ; None si elle n'a pas changé."""
    for i in range(len(suite) - 1, 0, -1):
        if suite[i][1] != suite[i - 1][1]:
            return suite[i][0], suite[i - 1][1]
    return None


def debut(suite: list[tuple[str, object]], test) -> str | None:
    """Premier jour de la période en cours où `test` est vrai."""
    d = None
    for j, v in reversed(suite):
        if v is None or not test(v):
            break
        d = j
    return d


def avis(x: dict | None, sauf: tuple = ()) -> dict:
    """{agent: -1, 0 ou 1} d'après les notes que le chef d'orchestre reçoit de chaque agent sur un actif."""
    notes: dict[str, list] = {}
    for f in ((x or {}).get("familles") or {}).values():
        if isinstance(f.get("note"), (int, float)) and f.get("agent") and f["agent"] not in sauf:
            notes.setdefault(f["agent"], []).append(f["note"])
    return {a: (1 if sum(n) / len(n) >= 55 else -1 if sum(n) / len(n) <= 45 else 0) for a, n in notes.items()}


# ------------------------------------------------------------------ note commune

def noter(f: dict, jour: str) -> dict:
    """
    Note sur 100 et détail des quatre critères. `f` : depuis (jour du fait), rarete (0 à 1), sens (-1, 1 ou None), autres {agent: sens},
    fait_du_mouvement (part du mouvement habituel déjà faite) ou, à défaut, date et validite (en jours).
    """
    mesures: dict[str, tuple[float, str] | None] = dict.fromkeys(POIDS)
    age = jours(jour_de(f.get("depuis")), jour)
    if age is not None and age >= 0:
        mesures["nouveaute"] = (borner(1 - (age - 1) / 13), "apparu aujourd'hui" if age == 0 else "apparu hier" if age == 1 else f"apparu il y a {age} jours")
    if f.get("rarete") is not None:
        r = borner(f["rarete"])
        mesures["rarete"] = (r, f.get("rarete_texte") or f"plus marqué que {round(r * 100)} % de son historique")
    autres = f.get("autres") or {}
    if f.get("sens") and autres:
        pour, contre = [a for a, s in autres.items() if s == f["sens"]], [a for a, s in autres.items() if s == -f["sens"]]
        dire = lambda l: ", ".join(NOMS_AGENTS.get(a, a) for a in l)
        texte = "; ".join(x for x in (f"confirmé par : {dire(pour)}" if pour else "", f"contredit par : {dire(contre)}" if contre else "") if x).replace(";", " ;")
        mesures["confirmation"] = (len(pour) / (len(pour) + len(contre)) if pour else 0.0, texte or "aucun autre agent ne confirme")
    if f.get("fait_du_mouvement") is not None:
        fait = f["fait_du_mouvement"]
        mesures["exploitable"] = (borner(1 - max(0.0, fait)), "le cours n'a pas encore bougé dans ce sens" if fait <= 0.05 else f"{min(100, round(fait * 100))} % du mouvement habituel d'un mois déjà fait")
    elif f.get("validite") and jour_de(f.get("date")):
        reste = 1 - jours(jour_de(f["date"]), jour) / f["validite"]
        mesures["exploitable"] = (borner(reste), f"donnée du {B.jour_fr(f['date'])}, valable {f['validite']} jours")
    total = sum(POIDS[k] for k, m in mesures.items() if m)
    criteres = {k: {"points": round(POIDS[k] * m[0]), "max": POIDS[k], "texte": m[1]} if m else {"points": None, "max": POIDS[k], "texte": "non mesurable, poids réparti sur les autres"} for k, m in mesures.items()}
    mesurables = sum(m is not None for m in mesures.values())
    note = round(sum(POIDS[k] * m[0] for k, m in mesures.items() if m) * 100 / total) if total else None
    return {"note": note, "mesurables": mesurables, "criteres": criteres}


def choisir(candidats: list[dict], ancien: str | None) -> dict | None:
    """Information affichée : la mieux notée, sauf si l'actuelle est encore candidate et à moins de 10 points."""
    bons = [c for c in candidats if c["note"] is not None and c["note"] > SEUIL and c["mesurables"] >= CRITERES_MIN and not c.get("hors_panneau")]
    if not bons:
        return None
    bons = [c for c in bons if c.get("prioritaire")] or bons
    meilleur = max(bons, key=lambda c: (c["note"], c["id"]))
    actuel = next((c for c in bons if c["id"] == ancien), None)
    return actuel if actuel and meilleur["note"] < actuel["note"] + ECART else meilleur


# ------------------------------------------------------------------ données et historiques

class Donnees:
    """Fichiers publics lus une seule fois ; les historiques s'arrêtent au jour du calcul."""

    def __init__(self, data: Path, jour: str):
        self.data, self.jour, self._lus = data, jour, {}

    def lire(self, f: str):
        if f not in self._lus:
            self._lus[f] = _d(lire_json(self.data / f))
        return self._lus[f]

    def historique(self, agent: str) -> list[tuple[str, dict]]:
        cle = f"historique/{agent}"
        if cle not in self._lus:
            fichiers = sorted(f for f in (self.data / cle).glob("2*.json") if f.stem <= self.jour)
            self._lus[cle] = [(f.stem, x) for f in fichiers if (x := _d(lire_json(f)))]
        return self._lus[cle]

    def frais(self, date_, validite: int) -> bool:
        a = jours(jour_de(date_), self.jour)
        return a is not None and 0 <= a <= validite

    def chef(self, famille: str, cle: str) -> dict | None:
        d = self.lire("chef.json")
        if not self.frais(d.get("date"), 3):
            return None
        return d.get("or") if (famille, cle) == ("matieres", "or") else next((x for x in d.get(famille) or [] if x.get("cle") == cle), None)

    def premiere_vue(self, id_: str) -> str | None:
        """Jour où l'information a été vue pour la première fois (None au tout premier calcul : on ne sait pas)."""
        p = self.lire("pertinence.json")
        return None if not p else (p.get("premieres_vues") or {}).get(id_, self.jour)


def pct(v: float, dec: int = 1) -> str:
    return f"{'+' if v >= 0 else '−'}{B.nombre(abs(v), dec)} %"


def info(id_: str, court: list, texte: str, date_: str, validite: int, source: str, **k) -> dict:
    return {"id": id_, "court": court, "texte": texte, "date": date_, "validite": validite, "source": source, **k}


def nom_court(nom: str) -> str:
    from .matin import nom_court as court
    return " ".join(court(str(nom)).replace(",", "").split()[:3])


# ------------------------------------------------------------------ informations candidates, agent par agent

NOMS_COURS = {"^NDX": "Nasdaq 100", "^GSPC": "S&P 500", "^FCHI": "CAC 40", "GC=F": "Or", "CL=F": "Pétrole WTI", "BTC-USD": "Bitcoin", "EURUSD=X": "Euro-dollar"}
MATIERE_DE = {"GC=F": "or", "CL=F": "wti"}


def i_marches(s: Donnees) -> list[dict]:
    res = []
    scores = [(j, x["mondial"]["score"]) for j, x in s.historique("risque") if (x.get("mondial") or {}).get("score") is not None]
    avant = next((v for j, v in reversed(scores) if jours(j, s.jour) >= 7), None)
    stress = (1 if scores[-1][1] - avant >= 1 else -1 if avant - scores[-1][1] >= 1 else 0) if scores and avant is not None else None
    for symbole, nom in NOMS_COURS.items():
        serie = [(j, v) for j, v in s.lire("cours/marches.json").get(symbole) or [] if j <= s.jour and v]
        if len(serie) < 30 or not s.frais(serie[-1][0], 5):
            continue
        if MATIERE_DE.get(symbole):
            autres = avis(s.chef("matieres", MATIERE_DE[symbole]), sauf=("marches", "matieres_premieres"))
        else:
            autres = {"risque": -stress} if stress is not None and symbole.startswith("^") else {}
        for cle, n, libelle in (("seance", 1, "à la dernière séance"), ("semaine", 5, "en 5 séances")):
            r = [(serie[i][1] / serie[i - n][1] - 1) * 100 for i in range(n, len(serie))]
            if abs(r[-1]) < 0.05:
                continue
            res.append(info(f"marches:{symbole}:{cle}:{serie[-1][0]}", [f"{nom}, {'séance' if n == 1 else '5 séances'}", {"texte": pct(r[-1]), "sens": 1 if r[-1] > 0 else -1}],
                            f"{nom} : {pct(r[-1])} {libelle}, au {B.jour_fr(serie[-1][0])}.", serie[-1][0], 5, "Agent marchés", depuis=serie[-1][0], sens=1 if r[-1] > 0 else -1, autres=autres,
                            rarete=part_moins_marquee(r[-1], r[:-1]), rarete_texte=f"mouvement plus fort que {round((part_moins_marquee(r[-1], r[:-1]) or 0) * 100)} % de ceux de l'année"))
    return res


STRESS = {"hy_us": "Crédit fragile aux États-Unis", "hy_eu": "Crédit fragile en Europe", "ig_us": "Crédit des grands groupes américains", "vix": "Nervosité de Wall Street", "vstoxx": "Nervosité des Bourses européennes",
          "move": "Nervosité des taux américains", "stlfsi": "Stress financier américain", "nfci": "Conditions financières américaines", "ciss": "Stress financier en Europe", "spread_it": "Écart de taux Italie-Allemagne", "dollar_3m": "Hausse du dollar"}
RANG_PALIER = {"Calme": 0, "Vigilance": 1, "Tension": 2, "Crise": 3}


def i_risque(s: Donnees) -> list[dict]:
    d, h, res = s.lire("risque.json"), s.historique("risque"), []
    m = d.get("mondial") or {}
    sp = [v for j, v in s.lire("cours/marches.json").get("^GSPC") or [] if j <= s.jour]
    mois = sp[-1] / sp[-21] - 1 if len(sp) > 21 else None
    autres = {"marches": 1 if mois < -0.01 else -1 if mois > 0.01 else 0} if mois is not None else {}  # Bourse en baisse : le stress est confirmé
    paliers = [(j, (x.get("mondial") or {}).get("palier")) for j, x in h if (x.get("mondial") or {}).get("palier")]
    c = dernier_changement(paliers)
    if c and s.frais(m.get("date_donnees"), 7) and m.get("palier") == paliers[-1][1]:
        changes = {paliers[i][0] for i in range(1, len(paliers)) if paliers[i][1] != paliers[i - 1][1]}
        sens = 1 if RANG_PALIER.get(m["palier"], 0) > RANG_PALIER.get(c[1], 0) else -1
        res.append(info(f"risque:palier:{c[0]}", [f"{c[1]} → {m['palier']}"], f"Le risque financier mondial est passé de « {c[1]} » à « {m['palier']} » le {B.jour_fr(c[0])}.", m["date_donnees"], 14, "Agent risque",
                        depuis=c[0], sens=sens, autres=autres, rarete=part_jours_sans(changes, paliers), rarete_texte=f"{len(changes)} changement{'s' if len(changes) > 1 else ''} en {len(paliers)} jours suivis"))
    for x in d.get("indicateurs") or []:
        p = x.get("percentile")
        if x.get("disponible") is False or p is None or 10 < p < 90 or not s.frais(x.get("date"), 14):
            continue
        haut = p >= 90
        suite = [(j, ((y.get("indicateurs") or {}).get(x["cle"]) or {}).get("percentile")) for j, y in h]
        depuis = debut(suite, (lambda v: v >= 90) if haut else (lambda v: v <= 10)) or jour_de(x["date"])
        nom = STRESS.get(x["cle"], x["nom"])
        res.append(info(f"risque:{x['cle']}:{depuis}", [nom if haut else f"{x['nom'].split(' (')[0]} très bas"], f"{x['nom']} : plus tendu que {B.nombre(p, 0)} % du temps sur {B.nombre(x.get('historique_annees') or 0, 0)} ans, au {B.jour_fr(x['date'])}.",
                        jour_de(x["date"]), 14, "Agent risque", depuis=depuis, sens=1 if haut else -1, autres=autres, rarete=abs(p - 50) / 50))
    return res


SENS_PHASE = {"Reprise": 1, "Expansion sans inflation": 1, "Surchauffe": 1, "Ralentissement inflationniste": -1, "Récession": -1, "Ralentissement": -1, "Contraction": -1}
NIVEAUX = {"vert": 0, "orange": 1, "rouge": 2}


def i_macro(s: Donnees) -> list[dict]:
    d, h, res = s.lire("macro.json"), s.historique("macro"), []
    if not s.frais(d.get("date"), 7):
        return []
    us = next((p for p in s.lire("donnees_alternatives.json").get("pays") or [] if p.get("code") == "US"), {})
    alt = {"donnees_alternatives": 1 if us["score"] >= 55 else -1 if us["score"] <= 45 else 0} if us.get("score") is not None else {}
    zones = (d.get("cycle") or {}).get("zones") or []
    tous = {z.get("cle"): [(j, ((x.get("phases") or {}).get(z.get("cle")) or {}).get("phase")) for j, x in h] for z in zones}
    jours_chg = {v[i][0] for v in tous.values() for i in range(1, len(v)) if v[i][1] != v[i - 1][1]}
    for z in zones:
        depuis = jour_de(z.get("depuis"))
        if not depuis or not z.get("phase_precedente"):
            continue
        res.append(info(f"macro:phase:{z['cle']}:{depuis}", [f"{z['nom']} : {z['phase'].lower()}"], f"{z['nom']} : l'économie est passée de « {z['phase_precedente'].lower()} » à « {z['phase'].lower()} » le {B.jour_fr(depuis)}.",
                        d["date"], 30, "Agent macro", depuis=depuis, sens=SENS_PHASE.get(z["phase"]), autres=alt if z["cle"] == "etats_unis" else {}, rarete=part_jours_sans(jours_chg, h),
                        rarete_texte=f"{len(jours_chg)} jour{'s' if len(jours_chg) > 1 else ''} de changement de phase sur {len(h)} suivis"))
    taux = [(j, x.get("taux") or {}) for j, x in h]
    bouge = {taux[i][0] for i in range(1, len(taux)) if any(k in taux[i - 1][1] and taux[i - 1][1][k] != v for k, v in taux[i][1].items())}
    for b in d.get("banques_centrales") or []:
        m = b.get("dernier_mouvement") or {}
        if not s.frais(m.get("date"), 30) or not isinstance(m.get("apres"), (int, float)):
            continue
        res.append(info(f"macro:taux:{b['cle']}:{m['date']}", [f"{b['nom']} : taux à {B.nombre(m['apres'], 2)} %"], f"{b['nom']} : taux directeur passé de {B.nombre(m['avant'], 2)} à {B.nombre(m['apres'], 2)} % le {B.jour_fr(m['date'])}.",
                        m["date"], 45, "Agent macro", depuis=m["date"], sens=None, rarete=part_jours_sans(bouge, taux), rarete_texte=f"{len(bouge)} jours avec une décision de taux sur {len(taux)} suivis"))
    for x in (d.get("recession") or {}).get("signaux") or []:
        suite = [(j, ((y.get("recession") or {}).get(x.get("cle")) or {}).get("niveau")) for j, y in h]
        c = dernier_changement([p for p in suite if p[1]])
        if not c or suite[-1][1] != x.get("niveau") or not s.frais(x.get("date"), 75):
            continue
        sens = 1 if NIVEAUX.get(x["niveau"], 0) > NIVEAUX.get(c[1], 0) else -1
        res.append(info(f"macro:recession:{x['cle']}:{c[0]}", [f"{x['libelle']} : {x['niveau']}"], f"Signal de récession « {x['libelle']} » passé {'au' if x['niveau'] != 'orange' else 'à l’'}{' ' if x['niveau'] != 'orange' else ''}{x['niveau']} le {B.jour_fr(c[0])} : {x.get('texte')}.",
                        d["date"], 30, "Agent macro", depuis=c[0], sens=sens, autres={k: -v for k, v in alt.items()} if "us" in x["cle"] or "etats" in x["cle"] else {},
                        rarete=part_jours_sans({suite[i][0] for i in range(1, len(suite)) if suite[i][1] != suite[i - 1][1]}, suite), rarete_texte=f"changement rare en {len(suite)} jours suivis"))
    return res


ACTIFS_COURS = {"pétrole": "CL=F", "or": "GC=F", "bitcoin": "BTC-USD"}


def i_geopolitique(s: Donnees) -> list[dict]:
    d, h, res = s.lire("geopolitique.json"), s.historique("geopolitique"), []
    vus, nouveaux = set(), {}
    for i, (j, x) in enumerate(h):
        for e in x.get("evenements") or []:
            if e.get("id") not in vus:
                vus.add(e.get("id"))
                if i:
                    nouveaux[j] = max(nouveaux.get(j, 0), e.get("gravite") or 0)
    for e in d.get("evenements") or []:
        premier, g = jour_de(e.get("premier")), e.get("gravite") or 0
        if g < 4 or not premier or not s.frais(e.get("dernier"), 3):
            continue
        autres, sens = {}, None
        for a in e.get("actifs") or []:
            symbole, attendu = ACTIFS_COURS.get(str(a.get("actif")).lower()), {"hausse": 1, "baisse": -1}.get(a.get("sens"))
            serie = [p for p in s.lire("cours/marches.json").get(symbole) or [] if p[0] <= s.jour] if symbole and attendu else []
            base = next((v for j, v in reversed(serie) if j < premier), None)
            if base and serie[-1][0] >= premier:
                m = serie[-1][1] / base - 1
                sens, autres = attendu, {"marches": 1 if m > 0.005 else -1 if m < -0.005 else 0}
                break
        jours_g = {j for j, v in nouveaux.items() if v >= g}
        res.append(info(f"geopolitique:{e['id']}", [e["titre"]], f"{e['titre']} (gravité {g} sur 5, {e.get('sources_independantes') or 0} sources indépendantes).", jour_de(e["dernier"]), 7, "Agent géopolitique",
                        depuis=premier, sens=sens, autres=autres, rarete=part_jours_sans(jours_g, h[1:]), rarete_texte=f"un nouvel événement de cette gravité apparaît {len(jours_g)} jours sur {max(0, len(h) - 1)}"))
    return res


def _mouvement(s: Donnees, x: dict, depuis: str, sens: int, cours: list[tuple[str, float]]) -> float | None:
    """Part du mouvement habituel d'un mois déjà faite, dans le sens annoncé, depuis le jour du fait."""
    vol = ((x or {}).get("suivi_tendance") or {}).get("vol_mensuelle")
    base = next((v for j, v in reversed(cours) if j <= depuis), None)
    return (cours[-1][1] / base - 1) * 100 * sens / vol if vol and base and cours else None


def _geo_matiere(s: Donnees, cle: str) -> dict:
    """Sens que les événements graves et récents donnent au pétrole ou à l'or."""
    actif = {"wti": "pétrole", "brent": "pétrole", "or": "or"}.get(cle)
    sens = [{"hausse": 1, "baisse": -1}.get(a.get("sens"), 0) for e in s.lire("geopolitique.json").get("evenements") or [] if (e.get("gravite") or 0) >= 4 and s.frais(e.get("dernier"), 3)
            for a in e.get("actifs") or [] if actif and str(a.get("actif")).lower() == actif]
    return {"geopolitique": (sum(sens) > 0) - (sum(sens) < 0)} if sens else {}


SENS_VERDICT = {"Surpondérer": 2, "Neutre (biais positif)": 1, "Neutre": 0, "Neutre (biais négatif)": -1, "Sous-pondérer": -2}


def i_matieres(s: Donnees) -> list[dict]:
    d, h, res = s.lire("matieres_premieres.json"), s.historique("matieres_premieres"), []
    suites = {m["cle"]: [(j, n) for j, x in h if (n := (x.get("notes") or {}).get(m["cle"]))] for m in d.get("matieres") or []}
    chg = {v[i][0] for v in suites.values() for i in range(1, len(v)) if v[i][1].get("verdict") != v[i - 1][1].get("verdict")}
    for m in d.get("matieres") or []:
        if not s.frais(m.get("date_cours"), 5):
            continue
        cle, nom, suite, q = m["cle"], m["nom"], suites[m["cle"]], m.get("sous_notes") or {}
        ch = s.chef("matieres", cle)
        autres = {**avis(ch, sauf=("matieres_premieres",)), **_geo_matiere(s, cle)}
        cours = [(j, n["cours"]) for j, n in suite if n.get("cours")]
        semaines = [(j, v) for j, v in m.get("serie") or [] if j <= s.jour and v]
        carte = {"chiffre": B.nombre(m["cours"], 2 if m["cours"] < 1000 else 0), "unite": m.get("unite") or "", "legende": f"{nom}, dernier cours", "serie": semaines, "decimales": 2 if m["cours"] < 1000 else 0,
                 "libelle_serie": f"{nom}, {m.get('unite') or 'cours'}, une valeur par semaine", "date_cours": jour_de(m["date_cours"]), "variation_1m": m.get("variation_1m")}

        def ajouter(type_, depuis, court, texte, sens, rarete, rarete_texte, date_, validite, mouvement="oui"):
            f = _mouvement(s, ch, depuis, sens, cours) if mouvement == "oui" and depuis else None if mouvement == "oui" else mouvement
            res.append(info(f"matieres:{cle}:{type_}:{depuis}", [court], texte, date_, validite, "Agent matières premières", depuis=depuis, sens=sens, autres=autres, rarete=rarete, rarete_texte=rarete_texte, fait_du_mouvement=f, carte=carte))

        c = dernier_changement([(j, n.get("verdict")) for j, n in suite])
        if c and suite[-1][1].get("verdict") == m.get("verdict"):
            sens = 1 if SENS_VERDICT.get(m["verdict"], 0) > SENS_VERDICT.get(c[1], 0) else -1
            ajouter("verdict", c[0], f"{nom} : {m['verdict'].lower()}", f"{nom} : verdict de l'agent passé de « {c[1]} » à « {m['verdict']} » le {B.jour_fr(c[0])}.", sens, part_jours_sans(chg, h), f"un verdict change {len(chg)} jours sur {len(h)}", m["date_cours"], 14)
        p = q.get("positionnement") or {}
        if p.get("percentile") is not None and (p["percentile"] <= 15 or p["percentile"] >= 85) and s.frais(p.get("date"), 14):
            bas = p["percentile"] <= 15
            depuis = debut([(j, (n.get("sous_notes") or {}).get("positionnement")) for j, n in suite], (lambda v: v >= 65) if bas else (lambda v: v <= 35))
            ajouter("cftc", depuis, f"{nom} : paris {'à la baisse' if bas else 'à la hausse'} extrêmes", f"{nom} : les fonds sont {'plus vendeurs' if bas else 'plus acheteurs'} que {B.nombre(100 - p['percentile'] if bas else p['percentile'], 0)} % du temps sur 3 ans (CFTC, {B.jour_fr(p['date'])}).",
                    1 if bas else -1, abs(p["percentile"] - 50) / 50, None, jour_de(p["date"]), 14)
        for x in (q.get("stocks") or {}).get("series") or []:
            v = [(j, n) for j, n in x.get("historique") or [] if j <= s.jour and n]
            if len(v) < HISTORIQUE_MIN + 2 or not s.frais(v[-1][0], 14):
                continue
            r = [(v[i][1] / v[i - 1][1] - 1) * 100 for i in range(1, len(v))]
            rare = part_moins_marquee(r[-1], r[:-1])
            if rare is None or rare < 0.7:
                continue
            court = re.sub(r"\s*\(.*?\)|\b(commerciaux|américains|américain)\b", "", x["libelle"])
            ajouter(f"stocks-{x.get('cle')}", v[-1][0], f"{' '.join(court.split()).capitalize()} {pct(r[-1])}", f"{x['libelle'][0].upper() + x['libelle'][1:]} : {pct(r[-1])} en une semaine, au {B.jour_fr(v[-1][0])}.", -1 if r[-1] > 0 else 1, rare,
                    f"variation plus forte que {round(rare * 100)} % de celles de l'année", v[-1][0], 14)
        if len(semaines) >= HISTORIQUE_MIN + 17:
            r4 = [(semaines[i][1] / semaines[i - 4][1] - 1) * 100 for i in range(4, len(semaines))]
            avant = (semaines[-5][1] / semaines[-17][1] - 1) * 100
            habituel = sorted(abs(x) for x in r4)[len(r4) // 2]
            if r4[-1] * avant < 0 and min(abs(r4[-1]), abs(avant)) >= habituel:
                monte = r4[-1] > 0
                pivot = (min if monte else max)(semaines[-8:-1], key=lambda x: x[1])
                total = (semaines[-1][1] / pivot[1] - 1) * 100
                rare = part_moins_marquee(r4[-1], r4[:-1])
                vol = ((ch or {}).get("suivi_tendance") or {}).get("vol_mensuelle")
                ajouter("retournement", pivot[0], f"{nom} : {'rebond' if monte else 'repli'} de {B.nombre(abs(total), 0)} %", f"{nom} : {pct(total)} depuis le {'plus bas' if monte else 'plus haut'} du {B.jour_fr(pivot[0])}, après {pct(avant)} sur les 3 mois d'avant.",
                        1 if monte else -1, rare, f"mouvement plus fort que {round((rare or 0) * 100)} % de ceux de l'année", semaines[-1][0], 14, abs(total) / vol if vol else None)
    return res + _liste(s, "matieres")


def _liste(s: Donnees, categorie: str) -> list[dict]:
    """Entrées et sorties de la liste du chef d'orchestre."""
    d, res = s.lire("chef.json"), []
    famille = {"matieres": "matieres", "pays": "pays", "entreprises": "entreprises"}[categorie]
    if not s.frais(d.get("date"), 3):
        return []
    for m in (d.get("liste") or {}).get("mouvements") or []:
        if m.get("categorie") != categorie or not s.frais(m.get("date"), 31):
            continue
        cle, entre = m["id"].split("-", 1)[-1], m.get("sens") == "entrée"
        sens = 1 if entre else -1
        x = s.chef(famille, cle)
        res.append(info(f"{categorie}:liste:{m['id']}:{m['sens']}:{m['date']}", [f"{nom_court(m['nom'])} {'entre dans' if entre else 'sort de'} la liste"], f"{nom_court(m['nom'])} {'entre dans' if entre else 'sort de'} la liste d'investissement le {B.jour_fr(m['date'])}.",
                        m["date"], 31, "Chef d'orchestre", depuis=m["date"], sens=sens, autres=avis(x) or _societe(s, cle) if categorie == "entreprises" else avis(x), rarete=None,
                        hors_panneau=categorie == "matieres"))  # panneau des matières : retournement, stocks, CFTC ou verdict modifié seulement
    return res


def _societe(s: Donnees, ticker: str, sauf: tuple = ()) -> dict:
    """Ce que les autres agents disent d'une société : comptes, dirigeants, synthèse."""
    if "_societes" not in s._lus:
        e = s.lire("entreprises.json")
        s._lus["_societes"] = {x["ticker"]: x for x in e} if isinstance(e, list) else {}
    r, e = {}, s._lus["_societes"].get(ticker)
    if e and e.get("note") is not None:
        r["entreprises"] = 1 if e["note"] >= 60 else -1 if e["note"] <= 40 else 0
    i = (s.lire("inities.json").get("societes") or {}).get(ticker) or {}
    if i.get("score_achats") is not None or i.get("ventes_massives"):
        r["inities"] = -1 if i.get("ventes_massives") else 1 if i["score_achats"] >= 60 else 0
    r.update({a: v for a, v in avis(s.chef("entreprises", ticker)).items() if a not in r})
    return {a: v for a, v in r.items() if a not in sauf}


def i_entreprises(s: Donnees) -> list[dict]:
    res = _liste(s, "entreprises")
    _societe(s, "")  # index des sociétés
    revisions = [(x, float(m.group(1).replace(" ", "").replace(",", ".").replace("−", "-"))) for x in s.lire("observation.json").get("signaux") or []
                 if x.get("type") == "revision_analystes" and (x.get("date_signal") or "9") <= s.jour and (m := re.search(r"relevé de \+?([\d  ]+(?:,\d+)?) %", x.get("texte") or ""))]
    tailles = [v for _, v in revisions]
    for x, v in revisions:
        e = s._lus["_societes"].get(x["symbole"])
        # Au-delà de 100 %, le bénéfice de départ était presque nul : le pourcentage ne veut plus rien dire
        if not e or v > 100 or (e.get("capitalisation_md") or 0) < 2 or not s.frais(x["date_signal"], 14):
            continue
        n = nom_court(e["nom"])
        res.append(info(f"entreprises:revision:{x['symbole']}:{x['date_signal']}", [n, "bénéfice attendu", {"texte": pct(v), "sens": 1}], f"{n} : bénéfice attendu relevé de {B.nombre(v)} % en 30 jours par les analystes ({B.jour_fr(x['date_signal'])}).",
                        x["date_signal"], 30, "Agent entreprises", depuis=x["date_signal"], sens=1, autres=_societe(s, x["symbole"], sauf=("entreprises",)), rarete=part_moins_marquee(v, tailles),
                        rarete_texte=f"plus forte que {round((part_moins_marquee(v, tailles) or 0) * 100)} % des {len(tailles)} révisions suivies"))
    forts = s.lire("signaux_forts.json")
    entrees = {}
    for x in s.lire("chef/suivi_signaux_forts.json") or []:
        if x.get("date") and x["date"] <= s.jour:
            entrees[x["cle"]] = max(x["date"], entrees.get(x["cle"], ""))
    for x in (forts.get("lignes") or []) if s.frais(forts.get("date"), 3) else []:
        if x.get("type") == "entreprise" and s.frais(entrees.get(x["cle"]), 31):
            j = entrees[x["cle"]]
            res.append(info(f"entreprises:fort:{x['cle']}:{j}", [f"{nom_court(x['nom'])} : signal d'achat fort"], f"{nom_court(x['nom'])} : signal d'achat fort depuis le {B.jour_fr(j)} ({x.get('nombre_signaux')} signaux concordants).", forts["date"], 14, "Chef d'orchestre",
                            depuis=j, sens=1, autres=_societe(s, x["cle"]), rarete=None))
    return res


def i_pays(s: Donnees) -> list[dict]:
    d, h, res = s.lire("chef.json"), s.historique("chef"), _liste(s, "pays")
    if not s.frais(d.get("date"), 3):
        return []
    suites = {x["id"]: [(j, y["lignes"][x["id"]].get("verdict")) for j, y in h if x["id"] in (y.get("lignes") or {})] for x in d.get("pays") or []}
    chg = {v[i][0] for v in suites.values() for i in range(1, len(v)) if v[i][1] != v[i - 1][1]}
    rang = {"Éviter": -2, "Alléger": -1, "Neutre": 0, "Renforcer": 1, "Acheter": 2}
    for x in d.get("pays") or []:
        c = dernier_changement(suites[x["id"]])
        if not c or suites[x["id"]][-1][1] != x.get("verdict"):
            continue
        sens = 1 if rang.get(x["verdict"], 0) > rang.get(c[1], 0) else -1
        t = x.get("suivi_tendance") or {}
        mvt = t["perf_1m"] * sens / t["vol_mensuelle"] if t.get("vol_mensuelle") and t.get("perf_1m") is not None else None
        res.append(info(f"pays:verdict:{x['cle']}:{c[0]}", [f"{x['nom']} : {x['verdict'].lower()}"], f"{x['nom']} : avis de synthèse passé de « {c[1]} » à « {x['verdict']} » le {B.jour_fr(c[0])}.", d["date"], 14, "Chef d'orchestre",
                        depuis=c[0], sens=sens, autres=avis(x), rarete=part_jours_sans(chg, h), rarete_texte=f"un avis pays change {len(chg)} jours sur {len(h)}", fait_du_mouvement=mvt))
    return res


def i_inities(s: Donnees) -> list[dict]:
    """Le meilleur score d'achats, et lui seul (à égalité : l'achat le plus récent)."""
    d = s.lire("inities.json")
    bons = [x for x in (d.get("dirigeants") or {}).get("societes") or [] if x.get("score") is not None and s.frais(x.get("dernier_achat"), 30)]
    if not bons or not s.frais(d.get("date"), 5):
        return []
    x = max(bons, key=lambda y: (y["score"], y["dernier_achat"], y["cle"]))
    passes = [v for _, y in s.historique("inities") for v in (y.get("achats") or {}).values()]
    n = nom_court(x["nom"])
    rare = part_moins_marquee(x["score"], passes)
    return [info(f"inities:{x['cle']}:{x['dernier_achat']}", [f"{n} {B.nombre(x['score'], 0)}/100"], f"{n} : meilleur score d'achats de dirigeants, {B.nombre(x['score'], 0)}/100 ({x.get('acheteurs_30j') or 0} acheteurs en 30 jours, dernier achat le {B.jour_fr(x['dernier_achat'])}).",
                 x["dernier_achat"], 60, "Agent initiés", depuis=x["dernier_achat"], sens=1, autres=_societe(s, x.get("ticker") or x["cle"], sauf=("inities",)), rarete=rare, rarete_texte=f"score plus haut que {round((rare or 0) * 100)} % de ceux relevés depuis deux mois")]


def i_anticipation(s: Donnees) -> list[dict]:
    d, res = s.lire("anticipation.json"), []
    if not s.frais(d.get("date"), 5):
        return []
    for x in d.get("retenus") or []:
        m = re.search(r"il y a (\d+) séance", x.get("raison") or "")
        id_ = f"anticipation:{x['categorie']}:{x['cle']}"
        depuis = (date.fromisoformat(d["date"]) - timedelta(days=round(int(m.group(1)) * 7 / 5))).isoformat() if m else s.premiere_vue(id_)
        autres = _societe(s, x["cle"], sauf=("anticipation",)) if x["categorie"] == "entreprises" else avis(s.chef(x["categorie"], x["cle"]), sauf=("anticipation",))
        res.append(info(id_, [f"{nom_court(x['nom'])} : point d'entrée"], f"{nom_court(x['nom'])} : bon point d'entrée ({x['raison'].split(' ; ')[0].replace('sa MM200', 'sa moyenne de 200 jours').replace('séance(s)', 'séances')}).", d["date"], 14, "Agent anticipation", depuis=depuis, sens=1, autres=autres, rarete=None))
    return res


COURTS_ALT = {"mises_en_chantier_us": "logements neufs", "electricite_us": "électricité", "tsa_us": "passagers aériens", "camions_us": "transport routier", "ciment_us": "ciment", "camions_de": "poids lourds", "exportations_kr": "exportations",
              "exportations_tw": "exportations", "fret_vrac": "Fret maritime en vrac", "fret_conteneurs": "Fret par conteneurs", "ciment_cn": "ciment", "electricite_cn": "électricité"}


def i_alternatives(s: Donnees) -> list[dict]:
    """Tous les pays : d'abord les écarts avec les chiffres officiels ; les indicateurs mondiaux n'ont pas d'équivalent officiel."""
    d, h, res = s.lire("donnees_alternatives.json"), s.historique("donnees_alternatives"), []
    if not s.frais(d.get("date"), 5):
        return []
    pays = {p["code"]: p for p in d.get("pays") or []}
    for i in d.get("indicateurs") or []:
        if i.get("perimee") or i.get("note") is None or not jour_de(i.get("date")):
            continue
        p = pays.get(i["pays"])
        officiel = ((p or {}).get("officiel") or {}).get("note")
        sens = 1 if i["note"] > 50 else -1
        if p and (officiel is None or abs(i["note"] - officiel) < 10):
            continue
        suite = [(j, ((x.get("indicateurs") or {}).get(i["cle"]) or {}).get("date")) for j, x in h]
        depuis = debut(suite, lambda v: v == i["date"])
        if depuis == (suite[0][0] if suite else None):
            depuis = jour_de(i["date"])  # publiée avant le début du suivi
        rare = abs(i["percentile_12m"] - 50) / 50 if i.get("percentile_12m") is not None else None
        v = i.get("variation_12m") if i.get("variation_12m") is not None else i.get("variation_1m")
        duree = "12 mois" if i.get("variation_12m") is not None else "1 mois"
        dit = lambda x: pct(x, 0 if abs(x) >= 1 else 1)
        nom = COURTS_ALT.get(i["cle"], "offres d'emploi" if i["cle"].startswith("offres") else i["nom"])
        ecart = f" Les chiffres officiels disent {'moins bien' if i['note'] > officiel else 'mieux'} : {B.nombre(officiel, 0)}/100 contre {B.nombre(i['note'], 0)}/100." if p else ""
        res.append(info(f"alternatives:{i['cle']}:{i['date']}", [f"{p['nom']} : {nom}" if p else nom, *([{"texte": dit(v), "sens": 1 if v > 0 else -1}] if v is not None else [])],
                        f"{p['nom'] + ' : ' if p else ''}{i['nom'][0].lower() + i['nom'][1:] if p else i['nom']}{f', {dit(v)} sur {duree}' if v is not None else ''} ({B.jour_fr(i['date'])}).{ecart}",
                        depuis if depuis and depuis > i["date"] else i["date"], {"quotidienne": 21, "hebdomadaire": 21}.get(i.get("frequence"), 45), "Agent données alternatives", depuis=depuis, sens=sens,
                        autres=avis(next((x for x in s.lire("chef.json").get("pays") or [] if x.get("cle") == i["pays"]), None), sauf=("donnees_alternatives",)) if p else {},
                        prioritaire=bool(p), rarete=rare, rarete_texte=f"niveau plus inhabituel que {round((rare or 0) * 100)} % de l'année"))
    return res


def i_trader(s: Donnees) -> list[dict]:
    d = s.lire("portefeuille.json")
    ops = [x for x in d.get("operations") or [] if (jour_de(x.get("date")) or "9") <= s.jour]
    if not ops:
        return []
    j = max(jour_de(x["date"]) for x in ops)
    du_jour = [x for x in ops if jour_de(x["date"]) == j]
    total = jours(jour_de(d.get("date_debut")), s.jour) or 0
    actifs = {jour_de(x["date"]) for x in ops}
    dire = lambda l, m: f"{len(l)} {m}{'s' if len(l) > 1 else ''}" if l else None
    t = " et ".join(x for x in (dire([x for x in du_jour if x["sens"] == "achat"], "achat"), dire([x for x in du_jour if x["sens"] != "achat"], "vente")) if x)
    return [info(f"trader:operations:{j}", [f"{t} le {B.jour_fr(j)}"], f"Portefeuille fictif : {t} le {B.jour_fr(j)}.", j, 14, "Agent trader (démonstration)", depuis=j, sens=None,
                 rarete=1 - len(actifs) / total if total >= HISTORIQUE_MIN else None, rarete_texte=f"des opérations {len(actifs)} jours sur {total}")]


def i_backtest(s: Donnees) -> list[dict]:
    """Verdicts qui ont changé entre les deux derniers rapports mensuels."""
    h = [x for x in s.lire("backtest/recalibrages.json").get("historique") or [] if (x.get("jour") or "9") <= s.jour]
    if len(h) < 2:
        return []
    avant, apres, res = h[-2].get("verdicts") or {}, h[-1].get("verdicts") or {}, []
    for famille, v in apres.items():
        for cle, verdict in v.items():
            a = (avant.get(famille) or {}).get(cle)
            if a and a != verdict:
                res.append(info(f"backtest:{famille}:{cle}:{h[-1]['jour']}", [f"{cle} : {verdict.lower()}"], f"Backtest : « {cle} » passe de « {a} » à « {verdict} ».", h[-1]["jour"], 35, "Agent backtest", depuis=h[-1]["jour"], sens=None, rarete=None))
    return res


CANDIDATS = {"marches": i_marches, "risque": i_risque, "macro": i_macro, "geopolitique": i_geopolitique, "matieres": i_matieres, "trader": i_trader, "entreprises": i_entreprises, "pays": i_pays,
             "inities": i_inities, "anticipation": i_anticipation, "alternatives": i_alternatives, "backtest": i_backtest}
INTERNES = ("validite", "autres", "sens", "rarete", "rarete_texte", "fait_du_mouvement", "mesurables", "hors_panneau", "prioritaire")


def calculer(data: Path, maintenant: datetime, jour: str) -> dict:
    """Contenu de data/pertinence.json : l'information de chaque panneau et la liste commune, de la mieux notée à la moins bien notée."""
    s = Donnees(data, jour)
    ancien = s.lire("pertinence.json")
    panneaux, tous, erreurs = {}, [], []
    for agent, f in CANDIDATS.items():
        try:
            candidats = f(s)
        except Exception as e:  # un fichier d'agent au format inattendu ne prive pas les autres panneaux
            LOG.exception("Pertinence : agent %s illisible", agent)
            erreurs.append({"agent": agent, "erreur": type(e).__name__})
            continue
        for c in candidats:
            c.update(noter(c, jour), agent=agent, perime_le=(date.fromisoformat(jour_de(c["date"])) + timedelta(days=c["validite"])).isoformat())
        candidats = [c for c in candidats if c["perime_le"] >= jour]
        panneaux[agent] = choisir(candidats, ((ancien.get("panneaux") or {}).get(agent) or {}).get("id"))
        tous += candidats
    vus, uniques = set(), []
    for c in tous:  # les mêmes stocks servent au WTI et au Brent : une seule fois
        if c["texte"] not in vus:
            vus.add(c["texte"])
            uniques.append(c)
    tous = uniques
    retenus = sorted((c for c in tous if c["note"] is not None and c["note"] > SEUIL and c["mesurables"] >= CRITERES_MIN), key=lambda c: (-c["note"], c["id"]))
    vues = ancien.get("premieres_vues") or {}
    # Au tout premier calcul, on ignore depuis quand une information existe : elle est marquée None, jamais « nouvelle »
    premieres = {c["id"]: vues.get(c["id"], jour if ancien else None) for c in tous if c["agent"] == "anticipation"}
    net = lambda c, carte: {k: v for k, v in c.items() if k not in INTERNES and (carte or k != "carte")} if c else None
    return {"date": jour, "seuil": SEUIL, "ecart": ECART, "panneaux": {a: net(c, True) for a, c in panneaux.items()}, "faits": [net(c, False) for c in retenus[:120]],
            "examinees": len(tous), "retenues": len(retenus), "erreurs": erreurs, "premieres_vues": premieres,
            "methode": "Note sur 100 : nouveauté 30, rareté face à son historique 25, confirmation par un autre agent 25, encore exploitable 20. Un critère non mesurable est exclu et son poids réparti ; il en faut 3 au moins. Sous 50 : rien de notable."}
