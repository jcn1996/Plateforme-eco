"""
Briefing du matin (data/jarvis_matin.json) : rédigé une fois par jour de semaine, puis gardé tel quel jusqu'au suivant.

1. Ce script choisit les sujets et écrit, par règles, un texte de secours pour chacun.
2. Le relais (relais/worker.js, « /briefing ») fait rédiger les mêmes sujets par Claude, dans son plafond du jour.
3. Chaque texte est vérifié ici : chiffres présents dans les données et dans le bon sens, pas de jargon, longueur.
   Un texte refusé est remplacé par celui des règles. Sans relais : tout est écrit par les règles.

Lecture seule, données publiques seulement : ni portefeuille, ni fiche de profil (ce fichier est public).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import tomllib
import urllib.request
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from agents.commun.journal import journal
from agents.commun.sortie import lire_json

from . import briefing as B
from .conseils import ACHAT, OUVERTS, SENS, _avis_familles

LOG = journal("agent-jarvis")
RACINE = Path(__file__).resolve().parents[2]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
RIEN = "Rien à faire aujourd'hui."
CIBLES = {"matin": 28, "piste": 19, "entreprise": 21, "anecdote": 18, "risque": 20}  # mots demandés par texte ; toléré : 8 de plus
SIGNES_SECONDE = 14.6  # débit mesuré de la voix de Jarvis
SIGNES_MAX = 1200  # 82 s : avec l'introduction et la phrase sur les portefeuilles, 1 min 30 au plus
MEMOIRE = 180  # entreprises et anecdotes déjà citées : trois mois sans répétition

# Raison ou objection en langage courant, selon l'agent qui la donne : (favorable, défavorable)
SIMPLE = {
    "Fondamentaux": ("les bases économiques sont solides", "les bases économiques sont fragiles"),
    "Valorisation": ("les prix restent raisonnables", "les prix sont déjà élevés"),
    "Tendance et momentum": ("les cours montent depuis plusieurs mois", "les cours baissent depuis plusieurs mois"),
    "Flux d'investissement": ("les investisseurs y reviennent", "les investisseurs s'en vont"),
    "Adéquation au cycle": ("la période économique lui est favorable", "ce type de période économique lui réussit rarement"),
    "Macro": ("la période économique lui est favorable", "ce type de période économique lui réussit rarement"),
    "Risque": ("le risque financier y est contenu", "le risque financier y est élevé"),
    "Géopolitique": ("la situation politique y est calme", "la situation politique y est tendue"),
    "Dynamique des résultats": ("les résultats des entreprises s'améliorent", "les résultats des entreprises se dégradent"),
    "Entreprises": ("ses comptes sont bons", "ses comptes inquiètent"),
    "Initiés": ("ses dirigeants achètent des actions", "ses dirigeants vendent des actions"),
    "Secteur": ("son secteur se porte bien", "son secteur va mal"),
    "Pays": ("son pays se porte bien", "son pays va mal"),
}
PALIERS = {"Calme": "les marchés sont calmes", "Vigilance": "les marchés incitent à la prudence", "Tension": "les marchés sont tendus", "Crise": "les marchés sont en crise"}
SECTEURS = {"Energy": "énergie", "Materials": "mines et matériaux", "Industrials": "industrie", "Consumer Discretionary": "loisirs et équipement", "Consumer Staples": "produits du quotidien", "Health Care": "santé",
            "Financials": "banque et finance", "Information Technology": "technologie", "Communication": "médias et télécoms", "Utilities": "eau, gaz et électricité", "Real Estate": "immobilier"}
# Indicateurs d'une société dits simplement : (force, vigilance) ; {v} : valeur absolue
MESURES = {
    "croissance_ca": ("ses ventes ont progressé de {v} % en un an", "ses ventes ont reculé de {v} % en un an"),
    "croissance_benefice": ("son bénéfice a progressé de {v} % en un an", "son bénéfice a reculé de {v} % en un an"),
    "momentum_12m": ("son cours a monté de {v} % en un an", "son cours a baissé de {v} % en un an"),
}
JARGON = re.compile(r"\b(scores?|momentum|PER|EBITDA|ROIC|ROE|percentiles?|médianes?|convictions?|spreads?|volatilité|fondamentaux|valorisations?|paliers?|ETF|stress|capitalisation)\b|/\s*100|sur 100\b|[*#_]|https?:", re.I)
ORDRE = re.compile(r"\b(achetez|vendez|investissez|foncez)\b", re.I)
NOMBRE = re.compile(r"([−+-]?)\s?(\d{1,3}(?:[ \u202f\u00a0]\d{3})+|\d+)(?:[.,](\d+))?")
HAUSSE = re.compile(r"\b(hausse|progress\w*|gagn\w*|mont[ée]\w*|monte\w*|grimp\w*|bond\w*|augment\w*|pris|prend)\b", re.I)
BAISSE = re.compile(r"\b(baiss\w*|recul\w*|perd\w*|chut\w*|repli\w*|cèd\w*|cédé\w*|diminu\w*|tomb\w*)\b", re.I)


def _d(x) -> dict:
    return (x or {}).get("donnees") or {}


def _rang(jour: str, cle: str) -> str:
    """Ordre au hasard, mais le même pour un jour donné."""
    return hashlib.sha256(f"{jour}|{cle}".encode()).hexdigest()


def nom_court(nom: str) -> str:
    return re.sub(r",? (?:Inc\.?|Corp\.?|Corporation|Company|Co\., Ltd\.?|Ltd\.?|Limited|PLC|plc|N\.V\.|S\.A\.|SA|SE|AG|ASA|AB|Group Limited|Tbk|Holdings?|Société Européenne|S\.p\.A\.?)(?=$|,| )", "", re.sub(r"\s*\([^)]*\)|^PT ", "", nom)).split(" - ")[0].strip(" ,.")


def sujet(id_: str, type_: str, titre: str, faits: list, secours: str, **carte) -> dict:
    return {"id": id_, "type": type_, "titre": titre, "faits": [str(f) for f in faits if f], "secours": secours, "carte": carte}


# ------------------------------------------------------------------ choix des sujets

def s_matin(marches, geo: list, maintenant: datetime) -> dict:
    m = {x["symbole"]: x for x in (marches or {}).get("donnees") or [] if x.get("variation") is not None and x.get("heure") and not x.get("ancienne")}
    dire = lambda x, nom: f"{nom} a {'gagné' if x['variation'] >= 0 else 'perdu'} {B.nombre(abs(x['variation']))} %"
    noms = [("^GSPC", "la Bourse américaine"), ("CL=F", "le pétrole"), ("GC=F", "l'or")]
    lus = [(m[s], n) for s, n in noms if s in m]
    if not lus:
        return sujet("matin", "matin", "Ce matin", [], "Ce matin, les cours des marchés ne sont pas disponibles.", agent="marches", disponible=False, source="Agent marchés")
    jour = min(x["heure"][:10] for x, _ in lus)
    p = [dire(x, n) for x, n in lus]
    secours = f"À la séance du {B.jour_fr(jour)}, {p[0]}." + (f" {(' et '.join(p[1:]))[0].upper()}{' et '.join(p[1:])[1:]}." if p[1:] else "")
    return sujet("matin", "matin", "Ce matin", [f"{n} : {'+' if x['variation'] >= 0 else '−'}{B.nombre(abs(x['variation']))} % à la séance du {B.jour_fr(x['heure'])}" for x, n in lus] + [f"Actualité : {e['titre']}" for e in geo[:1]],
                 secours, agent="marches", date_donnee=jour, source="Agent marchés", route=None)


def s_essentiel(pertinence: dict, jour: str) -> list[dict]:
    """L'information la mieux notée du jour (pertinence.py), hors cours de Bourse, déjà dits. Écrite par les règles, sans IA."""
    if pertinence.get("date") != jour:
        return []
    f = next((x for x in pertinence.get("faits") or [] if x["agent"] not in ("marches", "trader", "backtest") and x["perime_le"] >= jour and not JARGON.search(x["texte"]) and not ORDRE.search(x["texte"])), None)
    return [sujet("essentiel", "essentiel", "À retenir", [], f"L'information du jour. {f['texte']}", agent=f["agent"], date_donnee=f["date"], source=f["source"])] if f else []


def _simple(avis: list[dict], sens: int) -> str | None:
    return next((SIMPLE[a["nom"]][0 if sens > 0 else 1] for a in avis if a["sens"] == sens and a["nom"] in SIMPLE), None)


def s_pistes(conseils: dict, chef, maintenant: datetime) -> list[dict]:
    """Une ou deux choses à regarder, une à attendre, une à alléger. Liste vide : rien de solide."""
    tous = [x for k in ("actions", "indices", "themes") for x in conseils.get(k) or []]
    choix = []
    for famille in ("indices", "themes", "actions"):
        x = next((x for x in conseils.get(famille) or [] if x["action"] == ACHAT and x["confiance"] == "moyenne"), None)
        if x and len(choix) < 2:
            choix.append(("regarder", x, x["avis"], x.get("date_cours")))
    c = _d(chef) if conseils.get("disponible", True) else {}
    lourds = [x for k in ("pays", "matieres") for x in c.get(k) or [] if SENS.get(x.get("verdict")) == -1 and x.get("conviction") in ("moyenne", "forte")]
    lourds.sort(key=lambda x: x.get("score") or 0)
    alleger = [("alléger", x, _avis_familles(x), (x.get("suivi_tendance") or {}).get("date") or c.get("date")) for x in lourds[:1]]
    attente = next((x for x in tous if x["action"] not in OUVERTS), None)
    if choix or alleger:
        choix += ([("patienter", attente, attente["avis"], attente.get("date_cours"))] if attente else []) + alleger
    res = []
    for geste, x, avis, jour in choix:
        sens = -1 if geste == "alléger" else 1
        raison, objection = _simple(avis, sens), _simple(avis, -sens)
        if geste == "patienter":  # la raison d'attendre est le prix ou la tendance ; l'objection, ce qui plaît déjà
            raison = "il a déjà beaucoup monté" if "au-dessus" in x["entree"] and "repasse" not in x["entree"] else "la tendance est encore à la baisse"
            objection = _simple(avis, 1)
        if not raison:
            continue
        nom = nom_court(x["nom"]).replace(" — ", ", ")
        debut = {"regarder": "À regarder", "patienter": "Patience", "alléger": "À alléger si vous en avez"}[geste]
        fin = f"Mais {objection}." if objection else "Objection : aucune connue."
        if geste == "patienter" and objection:
            fin = f"Pourtant, {objection}."
        res.append(sujet(f"piste-{len(res) + 1}", "piste", f"{geste.capitalize()} · {nom}", [f"Geste : {geste}", f"Nom : {nom}", f"Raison : {raison}", f"Objection : {objection or 'aucune publiée'}"],
                         f"{debut} : {nom}. {raison[0].upper() + raison[1:]}. {fin}", agent="chef", date_donnee=jour, source="Synthèse des agents", route={"type": "conseils"}))
    return res


def s_entreprises(entreprises, pays_noms: dict, lire_fiche, vues: list[str], jour: str) -> list[dict]:
    """Trois sociétés solides, de pays, de régions et de secteurs différents, jamais citées récemment."""
    bonnes = [x for x in (entreprises or {}).get("donnees") or [] if (x.get("note") or 0) >= 65 and (x.get("capitalisation_md") or 0) >= 2 and not x.get("holding")
              and (x.get("confiance") or {}).get("niveau") != "faible" and x["ticker"] not in vues and x.get("pays") in pays_noms and x.get("secteur_gics") in SECTEURS]
    # Un pays au hasard, puis une société : sinon les États-Unis, les plus nombreux, reviendraient chaque jour
    bonnes.sort(key=lambda x: (_rang(jour, x["pays"]), _rang(jour, x["ticker"])))
    res, pays, secteurs, regions = [], set(), set(), set()
    for x in bonnes:
        if x["pays"] in pays or x.get("secteur_gics") in secteurs or (x.get("region") and x["region"] in regions):
            continue
        f = lire_fiche(x["ticker"]) or {}
        reco, ind = f.get("recommandation") or {}, f.get("indicateurs") or {}
        if f.get("alertes") or reco.get("si_non_detenu") in (None, "Éviter") or not reco.get("date_cours") or (date.fromisoformat(jour) - date.fromisoformat(reco["date_cours"][:10])).days > 7:
            continue
        val = {k: ind[k]["valeur"] for k in MESURES if (ind.get(k) or {}).get("valeur") is not None and 1 <= abs(ind[k]["valeur"]) <= 300}
        forces, faiblesses = [k for k in val if val[k] > 0], [k for k in val if val[k] < 0]
        ecart = (reco.get("valeur") or {}).get("ecart_pct") if (reco.get("valeur") or {}).get("fiable") else None
        if not forces or val.get("croissance_benefice", 0) < -20 or val.get("croissance_ca", 0) < -10 or val.get("momentum_12m", 0) < -30:  # trop abîmée pour être proposée
            continue
        force = MESURES[forces[0]][0].format(v=B.nombre(val[forces[0]], 0))
        if faiblesses:
            vigilance = MESURES[faiblesses[0]][1].format(v=B.nombre(abs(val[faiblesses[0]]), 0))
        elif ecart is not None and ecart < 0:
            vigilance = "son prix semble déjà élevé"
        elif val.get("momentum_12m", 0) > 40:
            vigilance = f"son cours a déjà monté de {B.nombre(val['momentum_12m'], 0)} % en un an, une pause est possible"
        else:
            vigilance = "ces chiffres datent des derniers comptes annuels"
        nom, secteur = nom_court(x["nom"]), SECTEURS[x["secteur_gics"]]
        regions.add(x.get("region"))
        pays.add(x["pays"])
        secteurs.add(x.get("secteur_gics"))
        n = len(res) + 1
        res.append(sujet(f"entreprise-{n}", "entreprise", f"{nom} · {pays_noms[x['pays']]}", [f"Nom : {nom}", f"Pays : {pays_noms[x['pays']]}", f"Secteur : {secteur}", f"Activité (en anglais) : {f.get('industrie')}" if f.get("industrie") else None, f"Point fort : {force}", f"Vigilance : {vigilance}"],
                         f"{nom}, {pays_noms[x['pays']]}, {secteur} : {force}. Vigilance : {vigilance}.",
                         agent="entreprises", date_donnee=reco["date_cours"][:10], source="Agent entreprises", route={"type": "entreprise", "id": x["ticker"]}, cle=x["ticker"]))
        if len(res) == 3:
            break
    return res


def _lien(e: dict) -> dict | None:
    """Article d'origine de préférence ; à défaut, le lien de Google Actualités."""
    l = sorted((s for s in e.get("sources") or [] if str(s.get("url", "")).startswith("https://")), key=lambda s: "news.google." in s["url"])
    if not l:
        return None
    journal_ = (re.search(r" [-–|] ([^-–|]{2,40})$", str(l[0].get("titre") or "")) or ["", ""])[1].strip()  # le titre d'origine est souvent en anglais
    return {"titre": f"Lire l'article{f' ({journal_})' if journal_ else ''}", "url": l[0]["url"]}


def s_anecdotes(geo: list, vues: list[str], maintenant: datetime) -> list[dict]:
    """Deux nouvelles légères, récentes et recoupées : ni guerre, ni sujet grave."""
    bons = []
    for e in geo:
        age, texte = B._age_h(e.get("dernier"), maintenant), B._premier_texte(e.get("resume"))
        if age is None or age > 120 or (e.get("gravite") or 9) > 2 or e.get("categorie") in ("conflit", "terrorisme") or e.get("confiance") == "faible" or not e.get("ia") or not texte or e.get("id") in vues or not _lien(e):
            continue
        if re.search(r"\b(frappes?|morts?|tué\w*|guerre|militaires?|missiles?|attaques?|Actualités)\b", f"{e['titre']} {texte}", re.I) or len(texte.split()) > 45:
            continue
        bons.append((e, texte))
    bons.sort(key=lambda p: (p[0]["gravite"], "news.google." in _lien(p[0])["url"], -(p[0].get("sources_independantes") or 0)))
    res, vus = [], []
    for e, texte in bons:
        if any(e["categorie"] == v["categorie"] and set(e.get("pays") or []) & set(v.get("pays") or []) for v in vus):
            continue
        vus.append(e)
        res.append(sujet(f"anecdote-{len(res) + 1}", "anecdote", e["titre"][:90], [f"Titre : {e['titre']}", f"Résumé : {texte}"], B.phrase(texte if len(texte.split()) <= 20 else e["titre"]),
                         agent="geopolitique", date_donnee=e["dernier"][:10], source="Agent géopolitique", route={"type": "geopolitique"}, liens=[_lien(e)], cle=e.get("id")))
        if len(res) == 2:
            break
    return res


def s_risque(risque, geo: list, maintenant: datetime) -> dict:
    m = _d(risque).get("mondial") or {}
    age = B._age_h(((risque or {}).get("meta") or {}).get("genere_le"), maintenant)
    etat = PALIERS.get(m.get("palier")) if age is not None and age <= 96 else None
    e = geo[0] if geo else None
    if not etat and not e:
        return sujet("risque", "risque", "Risque du jour", [], "Risque du jour : donnée indisponible.", agent="risque", disponible=False, source="Agent risque")
    texte = " ".join(t for t in (f"Le risque du jour : {e['titre'][0].lower() + e['titre'][1:]}." if e else "Pas d'événement grave récent.", f"Côté finance, {etat}." if etat else "") if t)
    return sujet("risque", "risque", "Risque du jour", [f"Événement : {e['titre']}" if e else None, f"Détail : {B._premier_texte(e.get('resume'))}" if e else None, f"État des marchés : {etat}" if etat else None], texte,
                 agent="risque", date_donnee=(e["dernier"][:10] if e else m.get("date_donnees")), source="Agents géopolitique et risque", route={"type": "risque"}, liens=[_lien(e)] if e and _lien(e) else [])


def sujets(data: Path, lus: dict, conseils: dict, lire_fiche, vus: dict, jour: str, maintenant: datetime) -> list[dict]:
    evts = _d(lus.get("geopolitique")).get("evenements") or []
    graves = [e for e in evts if (e.get("gravite") or 0) >= 4 and e.get("confiance") != "faible" and (a := B._age_h(e.get("dernier"), maintenant)) is not None and a <= 72]
    graves.sort(key=lambda e: (-e["gravite"], str(e.get("id"))))
    noms = {p["cle"]: p["nom"] for p in _d(lus.get("chef")).get("pays") or [] if p.get("cle")}
    pistes = s_pistes(conseils, lus.get("chef"), maintenant)
    if not pistes:
        pistes = [sujet("rien", "rien", RIEN, [], f"{RIEN} Aucune piste n'est assez solide.", agent="chef", date_donnee=_d(lus.get("chef")).get("date"), source="Synthèse des agents", route={"type": "conseils"})]
    return [s_matin(lus.get("marches"), graves, maintenant), *s_essentiel(_d(lire_json(data / "pertinence.json")), jour), *pistes, *s_entreprises(lire_json(data / "entreprises.json"), noms, lire_fiche, vus.get("entreprises") or [], jour),
            *s_anecdotes(evts, vus.get("anecdotes") or [], maintenant), s_risque(lus.get("risque"), graves, maintenant)]


# ------------------------------------------------------------------ vérification des textes rédigés

# De quoi parle un chiffre : deux textes qui citent le même chiffre doivent parler de la même chose
THEMES = {"pétrole": r"pétrole|brut\b|baril", "or": r"\bor\b|once", "bourse": r"bourse|wall street|actions", "ventes": r"vente|vend|chiffre d'affaires", "bénéfice": r"bénéfice|profit", "cours": r"\bcours\b|\baction\b"}
COUPE = re.compile(r"(?<!\d),|,(?!\d)|[;:]|\.(?!\d)|\b(?:et|mais|tandis|alors|quand|contre|malgré)\b", re.I)


def _nombres(t: str) -> list[tuple[str, float, int]]:
    return [(s.replace("-", "−"), float(f"{re.sub(r'\D', '', e)}.{d or 0}"), len(d)) for s, e, d in NOMBRE.findall(t)]


def _themes(t: str) -> set[str]:
    return {k for k, r in THEMES.items() if re.search(r, t, re.I)}


def _sens(t: str) -> int:
    """1 : hausse ; −1 : baisse ; 0 : non dit, ou les deux."""
    return bool(HAUSSE.search(t) or re.search(r"\+\s?\d", t)) - bool(BAISSE.search(t) or re.search(r"[−-]\s?\d", t))


def refus(texte, s: dict) -> str | None:
    """Pourquoi un texte rédigé ne convient pas ; None s'il est bon."""
    t = str(texte or "").strip()
    if not t or not s["faits"]:
        return "vide"
    if len(t.split()) > CIBLES[s["type"]] + 8:
        return "trop long"
    if j := JARGON.search(t) or ORDRE.search(t):
        return f"mot interdit « {j.group(0)} »"
    if re.search(r"\b(?:un|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|vingt|trente|quarante|cinquante|cent|mille)s? (?:pour cent|%|milli\w+)|\b(?:moitié|quarts?|tiers|doubl\w+|tripl\w+)\b", t, re.I):
        return "chiffre en toutes lettres, non vérifiable"
    for bout in COUPE.split(t):
        for _, v, dec in _nombres(bout):
            sources = [f for f in s["faits"] if any(abs(x - v) < 0.5 * 10 ** -dec + 1e-9 for _, x, _ in _nombres(f))]
            if not sources:
                return f"chiffre absent des données : {B.nombre(v, dec)}"
            if s["type"] not in ("matin", "entreprise"):
                continue
            ici = _themes(bout)
            if ici and not any(ici & _themes(f) or not _themes(f) for f in sources):
                return "chiffre attribué à autre chose"
            if _sens(bout) and all(_sens(f) == -_sens(bout) for f in sources):
                return "sens contraire aux données"
    faits = " ".join(s["faits"])
    if s["type"] == "entreprise" and ((HAUSSE.search(t) and not HAUSSE.search(faits)) or (BAISSE.search(t) and not BAISSE.search(faits))):
        return "sens contraire aux données"
    nom = next((f[6:] for f in s["faits"] if f.startswith("Nom : ")), None)
    if nom and nom.split()[0].strip(",").lower() not in t.lower():
        return "nom absent"
    geste = next((f[8:] for f in s["faits"] if f.startswith("Geste : ")), None)
    if geste and not re.search({"regarder": r"regard|étudi|intéress|piste", "patienter": r"patien|attend|pas encore", "alléger": r"allég|rédui|moins"}[geste], t, re.I):
        return "geste absent"
    return None


# ------------------------------------------------------------------ rédaction par le relais

def demander(jour: str, liste: list[dict], code: str | None = None, ouvrir=urllib.request.urlopen, url: str | None = None) -> dict:
    """{textes: {id: texte}, modele, cout} ou {} ; deux essais. Le relais ne rédige qu'une fois par jour : un second appel ne coûte rien."""
    code = code or os.environ.get("JARVIS_CODE")
    url = url or (lire_json(RACINE / "config" / "jarvis_relais.json") or {}).get("url")
    if not code or not url:
        LOG.warning("Relais non configuré : briefing écrit par les règles")
        return {}
    origine = tomllib.loads((RACINE / "relais" / "wrangler.toml").read_text(encoding="utf-8"))["vars"]["ORIGINE"]
    from urllib.parse import quote
    corps = json.dumps({"jour": jour, "sujets": [{"id": s["id"], "type": s["type"], "mots": CIBLES[s["type"]], "faits": s["faits"]} for s in liste if s["faits"]]}).encode()
    for essai in range(2):
        try:
            r = urllib.request.Request(f"{url}/briefing", data=corps, method="POST", headers={"Content-Type": "application/json", "Origin": origine, "X-Jarvis-Code": quote(code, safe="!'()*"), "User-Agent": "agent-jarvis"})
            with ouvrir(r, timeout=90) as rep:
                x = json.loads(rep.read())
            if isinstance(x.get("textes"), dict):
                return x
            LOG.warning("Relais : pas de texte (%s)", str(x.get("signal"))[:40])
            return {}
        except Exception as e:  # réseau, plafond, relais pas encore à jour
            LOG.warning("Relais indisponible (essai %s) : %s", essai + 1, type(e).__name__)
            if essai == 0 and ouvrir is urllib.request.urlopen:
                time.sleep(20)
    return {}


# ------------------------------------------------------------------ assemblage

def a_lire(faits: list[str]) -> list[dict]:
    """Sur la carte, pendant la lecture : la raison et l'objection, ou le point fort et la vigilance."""
    return [{"libelle": k, "texte": v[0].upper() + v[1:]} for k, _, v in (f.partition(" : ") for f in faits) if k in ("Raison", "Objection", "Point fort", "Vigilance")]


def composer(liste: list[dict], textes: dict) -> tuple[list[dict], list[str], list[str]]:
    """(cartes, refus, retirés) : texte rédigé s'il est bon, sinon celui des règles ; au plus 1 min 30."""
    cartes, refuses, retires = [], [], []
    for s in liste:
        texte = textes.get(s["id"])
        pourquoi = refus(texte, s) if s["id"] in textes else None
        if pourquoi:
            refuses.append(f"{s['id']} : {pourquoi}")
        bon = s["id"] in textes and not pourquoi
        c = {"agent": None, "date_donnee": None, "source": "", "route": None, "disponible": True, **s["carte"]}
        cartes.append({"id": s["id"], "type": s["type"], "titre": s["titre"], "voix": [p for p in re.split(r"(?<=[.!?…])\s+(?=[«A-ZÀ-Ý\d])", str(texte).strip() if bon else s["secours"]) if p], "faits": a_lire(s["faits"]), **c, "_secours": s["secours"]})
    taille = lambda: sum(len(" ".join(c["voix"])) for c in cartes)
    while taille() > SIGNES_MAX:
        pistes = [c for c in cartes if c["type"] == "piste"]
        long = max(cartes, key=lambda c: len(" ".join(c["voix"])) - len(c["_secours"]))
        if len(pistes) > 3:  # deux fois le même geste : le second part en premier
            retire = pistes[1]
        elif len(" ".join(long["voix"])) > len(long["_secours"]) + 10:
            long["voix"] = [long["_secours"]]
            continue
        elif len(pistes) > 2:
            retire = pistes[1]
        else:
            retire = next((c for t in ("anecdote", "entreprise") for c in reversed(cartes) if c["type"] == t), None)
            if retire is None:
                break
        cartes.remove(retire)
        retires.append(retire["titre"])
    for c in cartes:
        del c["_secours"]
    return cartes, refuses, retires


def executer(data: Path, lus: dict, conseils: dict, lire_fiche, maintenant: datetime, demander=demander, forcer: bool = False) -> dict | None:
    """Nouveau briefing, ou None s'il n'y a rien à écrire (week-end, nuit, ou déjà fait aujourd'hui). `forcer` : essai à la main."""
    ici = maintenant.astimezone(ZoneInfo("Europe/Paris"))
    jour = ici.date().isoformat()
    ancien = _d(lire_json(data / "jarvis_matin.json"))
    if not forcer and (ici.weekday() > 4 or ici.hour < 5 or ancien.get("date") == jour):
        return None
    vus = ancien.get("vus") or {}
    liste = sujets(data, lus, conseils, lire_fiche, vus, jour, maintenant)
    r = demander(jour, liste)
    cartes, refuses, retires = composer(liste, r.get("textes") or {})
    for x in refuses:
        LOG.warning("Texte refusé, remplacé par celui des règles : %s", x)
    cites = lambda t: [s["carte"]["cle"] for s in liste if s["type"] == t and s["carte"].get("cle")]
    redige = bool(r.get("textes")) and len(refuses) < sum(bool(s["faits"]) for s in liste)
    return {"date": jour, "redaction": "claude" if redige else "règles", "modele": r.get("modele") if redige else None, "cout_usd": r.get("cout"),
            "intro": f"Briefing du {JOURS[ici.weekday()]} {B.jour_fr(jour)}.", "cartes": cartes, "retires": retires, "textes_refuses": len(refuses), "secondes_estimees": round(sum(len(" ".join(c["voix"])) for c in cartes) / SIGNES_SECONDE),
            "vus": {k: ((vus.get(k) or []) + cites(t))[-MEMOIRE:] for k, t in (("entreprises", "entreprise"), ("anecdotes", "anecdote"))},
            "mention": "Avis indicatif généré automatiquement, sans prise en compte de votre situation personnelle. Aucun ordre n'est passé."}
