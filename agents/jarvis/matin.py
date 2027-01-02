"""
Brief du matin (data/jarvis_matin.json, brief/dernier.md) : du lundi au vendredi avant 7 h 30 à Paris, bilan le samedi. Rédigé une fois, puis gardé tel quel.

1. Des scripts choisissent et chiffrent le contenu de chaque partie (ici, economie.py, pistes.py) ; chaque partie a un texte de secours écrit par règles.
2. Le relais (relais/worker.js, « /briefing ») fait rédiger les textes lus à voix haute par Claude, en un seul appel, dans son plafond du jour.
3. Chaque texte est vérifié ici : chiffres présents dans les données et dans le bon sens, pas de jargon, longueur.
   Un texte refusé est remplacé par celui des règles. Sans relais : tout est écrit par les règles.
4. La version écrite complète vient des données, sans IA, avec dates et sources.

Lecture seule, données publiques seulement : ni portefeuille, ni fiche de profil (ces fichiers sont publics).
"""
from __future__ import annotations

import json
import os
import re
import time
import tomllib
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from agents.commun.journal import journal
from agents.commun.sortie import lire_json

from . import briefing as B
from . import economie as E
from . import pistes as L
from . import registre as G

LOG = journal("agent-jarvis")
RACINE = Path(__file__).resolve().parents[2]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
CIBLES = {"verdict": 28, "hier": 80, "aujourdhui": 70, "signaux": 70, "pistes": 60, "alertes": 40, "semaine": 60, "performance": 60}  # mots demandés par texte ; toléré : 8 de plus
SIGNES_SECONDE = 14.6  # débit mesuré de la voix de Jarvis
SIGNES_MAX = 2450  # 2 min 50 ; visé : 2 min
MEMOIRE = 180  # anecdotes déjà citées : trois mois sans répétition
MATIN_SAMEDI = 8  # le bilan du samedi attend les agents du matin (heure de Paris)

PALIERS = {"Calme": "les marchés sont calmes", "Vigilance": "les marchés incitent à la prudence", "Tension": "les marchés sont tendus", "Crise": "les marchés sont en crise"}
JARGON = re.compile(r"\b(scores?|momentum|PER|EBITDA|ROIC|ROE|percentiles?|médianes?|convictions?|spreads?|volatilité|fondamentaux|valorisations?|paliers?|ETF|stress|capitalisation)\b|/\s*100|sur 100\b|[*#_]|https?:", re.I)
ORDRE = re.compile(r"\b(achetez|vendez|investissez|foncez)\b", re.I)
NOMBRE = re.compile(r"([−+-]?)\s?(\d{1,3}(?:[ \u202f\u00a0]\d{3})+|\d+)(?:[.,](\d+))?")
HAUSSE = re.compile(r"\b(hausse|progress\w*|gagn\w*|mont[ée]\w*|monte\w*|grimp\w*|bond\w*|augment\w*|pris|prend)\b", re.I)
BAISSE = re.compile(r"\b(baiss\w*|recul\w*|perd\w*|chut\w*|repli\w*|cèd\w*|cédé\w*|diminu\w*|tomb\w*)\b", re.I)


def _d(x) -> dict:
    return (x or {}).get("donnees") or {}


def nom_court(nom: str) -> str:
    return re.sub(r",? (?:Inc\.?|Corp\.?|Corporation|Company|Co\., Ltd\.?|Ltd\.?|Limited|PLC|plc|N\.V\.|S\.A\.|SA|SE|AG|ASA|AB|Group Limited|Tbk|Holdings?|Société Européenne|S\.p\.A\.?)(?=$|,| )", "", re.sub(r"\s*\([^)]*\)|^PT ", "", nom)).split(" - ")[0].strip(" ,.")


def sujet(id_: str, type_: str, titre: str, faits: list, secours: str, **carte) -> dict:
    return {"id": id_, "type": type_, "titre": titre, "faits": [str(f) for f in faits if f], "secours": secours, "carte": carte}


# ------------------------------------------------------------------ parties du brief

def ligne(titre: str, texte: str = "", details=(), **k) -> dict:
    """Une ligne de la version écrite. Options : source, date, url, statut, symbole, nom."""
    return {"titre": titre, "texte": texte, "details": [B.phrase(d) for d in details if d], **{a: b for a, b in k.items() if b is not None}}


def partie(id_: str, titre: str, faits: list, secours: str, lignes: list, voix: bool = True, **carte) -> dict:
    return {**sujet(id_, id_, titre, faits, secours, **carte), "lignes": lignes, "lue": voix}


def dicible(t) -> str | None:
    """Texte d'un agent s'il peut être lu à voix haute tel quel : court, sans jargon ni ordre."""
    return str(t) if t and len(str(t).split()) <= 22 and not JARGON.search(str(t)) and not ORDRE.search(str(t)) else None


def minuscule(t: str) -> str:
    return t[0].lower() + t[1:] if t[1:2].islower() else t


def signe(x: float, dec: int = 1) -> str:
    return f"{'+' if round(x, dec) > 0 else ''}{B.nombre(x, dec)}"


def veille(jour: str) -> str:
    """Jour de semaine précédent : le lundi, le brief couvre depuis le vendredi."""
    d = date.fromisoformat(jour) - timedelta(days=1)
    while d.weekday() > 4:
        d -= timedelta(days=1)
    return d.isoformat()


def seance(serie: list, jour: str) -> float | None:
    """Variation en % de la séance de ce jour-là ; None s'il n'y en a pas eu."""
    i = next((i for i, x in enumerate(serie or []) if x[0] == jour), 0)
    return (serie[i][1] / serie[i - 1][1] - 1) * 100 if i else None


def reaction(serie: list, jour: str) -> str:
    v = seance(serie, jour)
    return "réaction de la Bourse américaine : pas de séance connue ce jour-là" if v is None else f"Bourse américaine ce jour-là : {signe(v)} %"


def unite(x: dict, v: float) -> str:
    return f"{B.nombre(v, x['decimales'])}{' ' + x['unite'] if x['unite'] else ''}"


def frais(objet, maintenant: datetime, heures: int) -> bool:
    age = B._age_h(((objet or {}).get("meta") or {}).get("genere_le"), maintenant)
    return age is not None and age <= heures


def signaux_du_jour(c: dict) -> list[dict]:
    """Signaux d'achat forts (5 au plus), avec leur ancienneté (registre) ; écran de plus de 4 jours : aucun."""
    ecran = _d(c["lus"].get("signaux_forts"))
    if not ecran.get("date") or (date.fromisoformat(c["jour"]) - date.fromisoformat(ecran["date"])).days > G.ECRAN_FRAIS_J:
        return []
    debut = {l["symbole"]: l["detection"] for l in reversed(c["registre"].get("lignes") or []) if not l["retrait"]}
    avis = {a["symbole"]: a for a in c["conseils"].get("actions") or []}
    res = []
    for l in (ecran.get("lignes") or [])[:5]:
        s = l.get("symbole") or l.get("ticker") or l.get("cle")
        fiche, a = (c["lire_fiche"](l["ticker"]) if l.get("ticker") else None) or {}, avis.get(s) or {}
        raisons = [RAISONS[k] for k in (l.get("moteurs") or []) + (l.get("confirmations") or []) if k in RAISONS]
        contre = [*(a.get("contre") or []), *(fiche.get("contre_scenario") or []), *(m.get("texte") for m in l.get("manquants") or [])]
        if (l.get("valorisation") or {}).get("statut") == "tendue":
            contre.insert(0, "Son prix est déjà élevé")
        depuis = debut.get(s) or ecran["date"]
        res.append({"symbole": s, "nom": nom_court(l["nom"]), "depuis": depuis, "jours": (date.fromisoformat(c["jour"]) - date.fromisoformat(depuis)).days, "raisons": raisons, "nombre": l.get("nombre_signaux") or len(raisons),
                    "entree": minuscule(a["entree"]) if a.get("entree") else L.entree(L.reperes(c["series"].get(s), (date.fromisoformat(c["jour"]) - timedelta(days=1)).isoformat())),
                    "contre": contre, "objection": next((t for x in contre if (t := dicible(x))), "aucune objection simple publiée"), "verdict": l.get("verdict"), "pays": l.get("pays"), "route": {"type": "entreprise", "id": l["ticker"]} if l.get("ticker") else {"type": "signaux-forts"}})
    return res


RAISONS = {"momentum": "cours en hausse depuis un an", "revisions": "prévisions de bénéfice relevées", "surprise": "résultats meilleurs que prévu", "achats_groupes": "dirigeants acheteurs",
           "rachats": "rachats de ses propres actions", "plus_haut_52s": "cours proche de son plus haut d'un an"}


def p_verdict(c: dict, signaux: list) -> dict:
    """Agir, patienter ou alléger : règle fixe, d'après le risque et l'existence d'un signal récent."""
    m = _d(c["lus"].get("risque")).get("mondial") or {}
    palier, nouveaux = m.get("palier") if frais(c["lus"].get("risque"), c["maintenant"], 96) else None, [s for s in signaux if s["jours"] <= 7]
    if palier not in PALIERS:
        geste, raison = "patienter", "la mesure du risque manque ou date trop"
    elif palier in ("Tension", "Crise"):
        geste, raison = "alléger", PALIERS[palier]
    elif nouveaux:
        geste, raison = "agir", f"{nouveaux[0]['nom']} réunit {nouveaux[0]['nombre']} signes favorables depuis peu" + (f", mais {PALIERS[palier]} : par petites lignes" if palier == "Vigilance" else f", et {PALIERS[palier]}")
    else:
        geste, raison = "patienter", f"aucun signal nouveau depuis une semaine, et {PALIERS[palier]}"
    return partie("verdict", "Verdict", [f"Geste : {geste}", f"Raison : {raison}"], f"Verdict du jour : {geste}. {raison[0].upper() + raison[1:]}.",
                  [ligne(geste.capitalize(), f"{raison[0].upper() + raison[1:]}.", [m.get("explication"), "Règle : alléger si le risque mondial est tendu ou en crise ; agir si un signal d'achat fort a moins de 7 jours ; sinon patienter"], source="Agent risque, signaux d'achat forts", date=m.get("date_donnees"))],
                  agent="risque", date_donnee=m.get("date_donnees"), source="Agent risque", disponible=palier in PALIERS)


def resultats(c: dict, debut: str, fin: str) -> list[dict]:
    """Résultats de grandes sociétés publiés depuis le dernier brief, loin de ce qu'attendaient les analystes."""
    res = []
    for x in (lire_json(c["data"] / "entreprises.json") or {}).get("donnees") or []:
        if (x.get("capitalisation_md") or 0) < 20:
            continue
        s = (((c["lire_fiche"](x["ticker"]) or {}).get("signaux_achat") or {}).get("signaux") or {}).get("surprise") or {}
        t = (s.get("trimestres") or [{}])[-1]
        if debut <= str(s.get("publie_le")) <= fin and (s.get("analystes") or 0) >= 5 and abs(s.get("derniere_pct") or 0) >= 10 and t.get("estime") and t.get("publie_le") == s["publie_le"]:
            res.append({"symbole": x["ticker"], "nom": nom_court(x["nom"]), "date": s["publie_le"], "pct": s["derniere_pct"], "reel": t["publie"], "attendu": t["estime"], "taille": x["capitalisation_md"], "pays": x.get("pays")})
    return sorted(res, key=lambda r: -r["taille"])[:2]


def p_hier(c: dict, graves: list) -> dict:
    """Trois à cinq faits depuis le dernier brief : attendu, réel, réaction, conséquence. Attendu introuvable : chiffre précédent."""
    jour, debut = c["jour"], veille(c["jour"])
    fin, sp = (date.fromisoformat(jour) - timedelta(days=1)).isoformat(), c["cours"].get("^GSPC") or []
    lignes, faits, phrases = [], [], []
    for b in (c["calendrier"].get("banques") or {}).items():
        cle, k = b
        d = next((d for d in k.get("dates") or [] if debut <= d <= fin), None)
        x = next((x for x in _d(c["lus"].get("macro")).get("banques_centrales") or [] if x["cle"] == cle), None)
        if not d or not x:
            continue
        m, nom = x.get("dernier_mouvement") or {}, x["nom"]
        if str(m.get("date")) >= d:
            fait = f"{nom} : taux {'relevé' if m['sens'] == 'hausse' else 'baissé'} à {B.nombre(m['apres'], 2)} %, contre {B.nombre(m['avant'], 2)} % avant"
            suite = E.TAUX_HAUT if m["sens"] == "hausse" else E.TAUX_BAS
        elif str(x.get("date")) > d:
            fait, suite = f"{nom} : taux inchangé à {B.nombre(x['taux'], 2)} %", "pas de changement pour le crédit"
        else:
            fait, suite = f"{nom} : décision du {B.jour_fr(d)} pas encore dans nos données", None
        lignes.append(ligne(fait, "", ["Attendu : pas de prévision gratuite fiable, comparé au taux précédent", reaction(sp, d), f"Conséquence : {suite}" if suite else None], source=x.get("source"), date=d, url=k.get("source")))
        faits.append(fait), phrases.append(fait)
    for x in sorted((c["eco"] or {}).get("publies") or [], key=lambda x: list(E.SERIES).index(x["serie"])):
        if not debut <= x["date"] <= fin:
            continue
        haut = x["reel"] > x["precedent"]
        sens = "stable" if x["reel"] == x["precedent"] else "en hausse" if haut else "en baisse"
        fait = f"{x['nom'][0].upper() + x['nom'][1:]} : {unite(x, x['reel'])}, {sens}, contre {unite(x, x['precedent'])} la fois d'avant"
        suite = None if sens == "stable" else x["haut" if haut else "bas"]
        lignes.append(ligne(fait, "", ["Attendu : pas de prévision gratuite fiable, comparé au chiffre précédent", reaction(sp, x["date"]), f"Conséquence possible : {suite}" if suite else None], source=x["source"], date=x["date"], url=x["url"]))
        faits.append(f"{fait}. {'Conséquence possible : ' + suite if suite else ''}"), phrases.append(fait + (f" ; {suite}" if suite and not any(suite in p for p in phrases) else ""))
    for r in c["resultats"]:
        v = next(((s, seance(c["series"].get(r["symbole"]), s)) for s in sorted({x[0] for x in c["series"].get(r["symbole"]) or []}) if r["date"] <= s <= fin), None)
        fait = f"{r['nom']} : bénéfice par action {B.nombre(abs(r['pct']), 0)} % {'au-dessus' if r['pct'] > 0 else 'au-dessous'} de ce qui était attendu"
        lignes.append(ligne(fait, "", [f"Attendu : {B.nombre(r['attendu'], 2)} ; réel : {B.nombre(r['reel'], 2)}", f"Cours à la séance du {B.jour_fr(v[0])} : {signe(v[1])} %" if v and v[1] is not None else "Réaction du cours : pas encore connue",
                                       "Conséquence possible : des prévisions de bénéfice " + ("relevées" if r["pct"] > 0 else "abaissées")], source="Yahoo Finance (estimations des analystes)", date=r["date"], symbole=r["symbole"], nom=r["nom"]))
        faits.append(fait), phrases.append(fait)
    for e in [e for e in graves if str(e.get("premier") or "")[:10] >= debut][:2]:
        effet = next((a for a in e.get("actifs") or [] if a.get("actif")), None)
        lignes.append(ligne(e["titre"], B._premier_texte(e.get("resume")) or "", ["Attendu : sans objet, événement politique", reaction(sp, e["premier"][:10]), f"Conséquence possible : {effet['actif']} en {effet['sens']}" if effet and effet.get("sens") else None], source=f"Agent géopolitique, {e.get('sources_independantes') or 1} source(s)", date=e["premier"][:10], url=(_lien(e) or {}).get("url")))
        faits.append(f"Politique : {e['titre']}. {B._premier_texte(e.get('resume')) or ''}"), phrases.append(f"Politique : {minuscule(e['titre'])}")
    lignes, faits, phrases = lignes[:5], faits[:5], phrases[:5]
    derniere = sp[-1][0] if sp and sp[-1][0] >= debut else None
    marche = f"Bourse américaine : {signe(seance(sp, derniere))} % à la séance du {B.jour_fr(derniere)}" if derniere else None
    if marche:
        lignes.append(ligne(marche, "", source="Agent marchés", date=derniere))
    if c["eco"] is None:
        lignes.append(ligne("Chiffres économiques américains : source non disponible ce matin."))
    quand = "Hier" if (date.fromisoformat(jour) - date.fromisoformat(debut)).days == 1 else f"Depuis le {B.jour_fr(debut)}"
    v = seance(sp, derniere) if derniere else None
    fin_voix = f" La Bourse américaine a {'gagné' if v >= 0 else 'perdu'} {B.nombre(abs(v))} % à la séance du {B.jour_fr(derniere)}." if v is not None else ""
    secours = f"{quand}. {'. '.join(phrases[:3])}.{fin_voix}" if phrases else f"{quand}, rien de notable dans nos sources.{fin_voix}"
    return partie("hier", quand, [*faits, marche], secours, lignes or [ligne("Rien de notable dans nos sources.")], agent="macro", date_donnee=fin, source="FRED, banques centrales, Yahoo Finance, agent géopolitique")


def scenarios(c: dict, prevus: list) -> list[str]:
    """Un ou deux « si… alors… », à partir du chiffre attendu aujourd'hui, puis de la tendance de la Bourse américaine."""
    res = [f"Si {x['nom']} dépasse {unite(x, x['precedent'])}, alors {x['haut']} ; sinon, {x['bas']}" for x in prevus[:1]]
    sp = c["cours"].get("^GSPC") or []
    if len(sp) >= 200:
        moyenne, cours = sum(x[1] for x in sp[-200:]) / 200, sp[-1][1]
        res.append(f"Si la Bourse américaine, à {B.nombre(cours, 0)} points, {'passe sous' if cours > moyenne else 'repasse au-dessus de'} {B.nombre(moyenne, 0)}, sa moyenne de 200 séances, alors {'la prudence s’impose' if cours > moyenne else 'le climat redevient favorable'}".replace("’", "'"))
    return res


def p_aujourdhui(c: dict, graves: list) -> dict:
    jour, m = c["jour"], _d(c["lus"].get("risque")).get("mondial") or {}
    prevus = sorted((c["eco"] or {}).get("prevus") or [], key=lambda x: list(E.SERIES).index(x["serie"]))
    agenda = [(x["heure"], x["nom"][0].upper() + x["nom"][1:], f"Dernier chiffre : {unite(x, x['precedent'] if x['periode'] == '' else x['reel'])}", x["source"]) for x in prevus]
    for cle, k in (c["calendrier"].get("banques") or {}).items():
        if jour in (k.get("dates") or []):
            heure = E.heure_paris(jour, (14, 0)) if cle == "fed" else "14 h 15" if cle == "bce" else "heure non publiée ici"
            agenda.append((heure, f"Décision de taux : {k['nom']}", "", k.get("source")))
    nom_brief = (_d(c["lus"].get("chef")).get("synthese") or {}).get("briefing")
    for x in _d(lire_json(c["data"].parent / nom_brief) if nom_brief else None).get("agenda") or []:
        if x.get("date") == jour and x.get("categorie") not in ("banque centrale", "statistique macro"):
            agenda.append(("dans la journée", x["libelle"], "Date indicative" if x.get("indicative") else "", x.get("source")))
    for x in prevus:  # le chiffre à battre est le dernier publié
        x["precedent"] = x["reel"]
    etat = PALIERS.get(m.get("palier")) if frais(c["lus"].get("risque"), c["maintenant"], 96) else None
    tension = f"à surveiller : {minuscule(graves[0]['titre'])}" if graves else None
    ambiance = " ; ".join(t for t in (etat, tension) if t) or "ambiance non mesurable, donnée de risque absente ou ancienne"
    si = scenarios(c, prevus)
    lignes = [ligne("Ambiance", f"{ambiance[0].upper() + ambiance[1:]}.", source="Agents risque et géopolitique", date=m.get("date_donnees"))]
    lignes += [ligne(f"{h} · {t}", d, source=s) for h, t, d, s in agenda] or [ligne("Agenda", "Rien de prévu dans les sources suivies." if c["eco"] is not None else "Calendrier économique non disponible ce matin.")]
    lignes += [ligne(f"Scénario {i + 1}", f"{t}.") for i, t in enumerate(si)]
    dits = [f"{minuscule(t)}, {h}" for h, t, *_ in agenda if dicible(t)][:2]
    secours = f"Aujourd'hui, {etat or 'le risque n’est pas mesurable'}.".replace("’", "'") + (f" Au programme : {' ; '.join(dits)}." if dits else " Rien de prévu à l'agenda.") + (f" {si[0]}." if si else "")
    return partie("aujourdhui", "Aujourd'hui", [f"Ambiance : {ambiance}", *[f"Agenda : {t}, {h}, heure de Paris" for h, t, *_ in agenda[:4]], *[f"Scénario : {t}" for t in si]], secours, lignes, agent="risque", date_donnee=jour, source="Calendriers officiels, agents risque et géopolitique")


def age(j: int) -> str:
    return "nouveau" if j <= 1 else f"depuis {j} jours"


def p_signaux(c: dict, signaux: list) -> dict:
    """Écrit : tous. Voix : les nouveaux et le plus solide."""
    b = c["registre"].get("bilan") or {}
    fiable = f"Fiabilité : {b['battent_indice']} sociétés proposées sur {b['mesurees']} font mieux que le S&P 500 depuis leur détection{', trop tôt pour juger' if b.get('trop_tot') else ''}" if b.get("mesurees") else "Fiabilité : aucune performance mesurée pour l'instant"
    lignes = [ligne(s["nom"], f"{s['nombre']} signes favorables, {age(s['jours'])} (détecté le {B.jour_fr(s['depuis'])}).", [f"Pourquoi : {', '.join(s['raisons'])}", f"Entrée : {s['entree']}", *[f"Objection : {minuscule(x)}" for x in s["contre"][:2]]],
                    source="Signaux d'achat forts, agent entreprises", symbole=s["symbole"], nom=s["nom"], route=s["route"]) for s in signaux]
    lus = list({s["symbole"]: s for s in [*[s for s in signaux if s["jours"] <= 1][:2], *signaux[:1]]}.values())
    faits = [f"Nom : {s['nom']} ; {'nouveau signal' if s['jours'] <= 1 else 'le plus solide, ' + age(s['jours'])} ; {s['nombre']} signes favorables : {', '.join(s['raisons'][:3])} ; objection : {minuscule(s['objection'])}" for s in lus]
    secours = " ".join(f"{'Nouveau signal' if s['jours'] <= 1 else 'Le plus solide'} : {s['nom']}{'' if s['jours'] <= 1 else ', ' + age(s['jours'])}. {' et '.join(s['raisons'][:2]).capitalize()}. Objection : {minuscule(s['objection']).rstrip('.')}." for s in lus)
    return partie("signaux", "Signaux d'achat forts", faits, secours or "Aucun signal d'achat fort aujourd'hui.", [*lignes, ligne(fiable + ".")] if lignes else [ligne("Aucun signal d'achat fort aujourd'hui."), ligne(fiable + ".")],
                  agent="entreprises", date_donnee=_d(c["lus"].get("signaux_forts")).get("date"), source="Signaux d'achat forts", route={"type": "signaux-forts"})


def p_pistes(c: dict) -> dict:
    jour, lignes, tout = c["jour"], [], c["pistes"].get("lignes") or []
    actives, change = [p for p in tout if not p["retrait"]], [p for p in tout if p["statut_le"] == jour and p["statut"] != "maintenue"]
    for p in sorted(actives, key=lambda p: (-p["force"], p["nom"])) + [p for p in change if p["retrait"]]:
        m = p.get("mesure")
        lignes.append(ligne(p["nom"], f"{p['statut'].capitalize()}{f' le {B.jour_fr(jour)} : ' + p['motif'] if p.get('motif') and p['statut_le'] == jour else ''}. Suivie depuis le {B.jour_fr(p['detection'])}.", [
            f"Pourquoi : {' '.join(B.phrase(x) for x in p['pourquoi'])}" if p["pourquoi"] else None, f"Pourquoi pas : {' '.join(B.phrase(x) for x in p['pourquoi_pas'])}" if p["pourquoi_pas"] else None,
            None if p["retrait"] else f"Entrée : {p.get('entree')}", None if p["retrait"] else f"Invalidation : sous {B.nombre(p['niveau'], 2)} {p['devise']}, {p['invalidation']['regle']}" if p.get("niveau") and p.get("invalidation") else "Invalidation : pas encore calculée, cours absent",
            f"Depuis son entrée : {signe(m['perf_eur'])} % en euros, {signe(m['ecart'])} point(s) face au S&P 500" if m and m["date"] > m["depart"] else None], statut=p["statut"], symbole=p["symbole"], nom=nom_court(p["nom"]), route=p["route"], source="Sélections du chef d'orchestre et de Jarvis", date=p.get("date_cours")))
    nom = lambda p: nom_court(p["nom"]).replace(" — ", ", ")
    premiere = bool(change) and all(p["detection"] == jour for p in tout)
    if premiere:
        faits = [f"Première liste de {len(actives)} pistes : {', '.join(nom(p) for p in actives)}"]
        secours = f"Première liste de pistes : {', '.join(nom(p) for p in actives[:4])}{f' et {len(actives) - 4} autre' + 's' * (len(actives) > 5) if len(actives) > 4 else ''}. Le détail est à l'écrit."
    else:
        faits = [f"{p['statut'].capitalize()} : {nom(p)} ; raison : {dicible(p['motif']) or 'voir le détail écrit'}" for p in change] + [f"{len(actives)} pistes en tout"]
        secours = (" ".join(f"Piste {p['statut']} : {nom(p)}, {dicible(p['motif']) or 'détail à l’écrit'}.".replace("’", "'") for p in change[:3]) or "Aucun changement dans les pistes.") + f" {len(actives)} pistes suivies."
    return partie("pistes", "Pistes", faits if actives or change else [], secours if actives or change else "Aucune piste solide aujourd'hui.", lignes or [ligne("Aucune piste solide aujourd'hui.")], agent="chef", date_donnee=jour, source="Liste d'investissement et recommandations", route={"type": "conseils"})


def autres(c: dict, vus: dict, cites: set) -> tuple[list[dict], dict]:
    """Alertes, précédent historique et labo : développés seulement si la note dépasse 50 ou si l'état a changé ; sinon une ligne à l'écrit."""
    jour, pert = c["jour"], _d(lire_json(c["data"] / "pertinence.json"))
    res, memoire = [], {}
    faits, agents = [], set()
    for f in pert.get("faits") or [] if pert.get("date") == jour else []:
        if f["note"] > 50 and f["perime_le"] >= jour and f["agent"] not in agents | {"marches", "trader", "backtest"} and not any(n and n.lower() in f["texte"].lower() for n in cites) and f["id"] not in (vus.get("alertes") or []):
            agents.add(f["agent"])
            faits.append(f)
    faits = faits[:3]
    memoire["alertes"] = ((vus.get("alertes") or []) + [f["id"] for f in faits])[-MEMOIRE:]
    dits = [t for f in faits if (t := dicible(f["texte"]))][:2]
    res.append(partie("alertes", "Alertes des agents", dits, "À retenir aussi. " + " ".join(B.phrase(t) for t in dits), [ligne(f["texte"], "", [f"Note de pertinence : {f['note']} sur 100"], source=f["source"], date=f["date"]) for f in faits] or [ligne("Rien de nouveau au-dessus du seuil.")],
                      bool(dits), agent=faits[0]["agent"] if faits else None, date_donnee=faits[0]["date"] if faits else jour, source=faits[0]["source"] if faits else "Pertinence"))
    pre = _d(lire_json(c["data"] / "precedents.json"))
    actives = pre.get("actives") or []
    memoire["precedents"] = actives
    nouveaux = [s for s in pre.get("situations") or [] if s["cle"] in actives and (c["samedi"] or s["cle"] not in (vus.get("precedents") if vus.get("precedents") is not None else actives))]
    l = [x for s in nouveaux[:2] if (x := precedent(s, pre.get("date")))]
    res.append(partie("precedents", "Précédents historiques", [], "", l or [ligne(f"{len(actives)} situation(s) en cours, sans changement depuis le dernier brief." if pre else "Donnée non disponible.")], False, date_donnee=pre.get("date"), source="Agent précédents"))
    lab = _d(lire_json(c["data"] / "labo" / "synthese.json"))
    memoire["labo"] = lab.get("etat")
    change = lab.get("etat") and (c["samedi"] or vus.get("labo") not in (None, lab["etat"]))
    res.append(partie("labo", "Labo maths", [], "", [ligne(lab["phrase"] if change else f"État inchangé : {lab['etat']}." if lab.get("etat") else "Mesures non disponibles.", source="Labo maths : probabilité, pas prévision" if change else None, date=lab.get("date"))], False, date_donnee=lab.get("date"), source="Labo maths"))
    return res, memoire


def precedent(s: dict, jour: str | None) -> dict | None:
    """Ce qui a suivi, à 3 mois, avec le nombre de cas."""
    for k, nom in (("sp500", "S&P 500"), ("nasdaq", "Nasdaq")):
        i = (s.get("indices") or {}).get(k) or {}
        h = (i.get("horizons") or {}).get("3")
        if i.get("active") and h and h.get("cas"):
            return ligne(f"{s['nom']} ({nom})", f"Trois mois après, hausse dans {B.nombre(h['hausses_pct'], 0)} % des {h['cas']} cas, contre {B.nombre(h['quelconque']['hausses_pct'], 0)} % en temps normal.", [s.get("regle"), None if h.get("fiable") else "Peu de cas, donc peu fiable"], source="Agent précédents", date=jour)
    return None


def p_semaine(c: dict) -> dict:
    """Samedi : variation sur 5 séances des grands marchés."""
    lignes, dits = [], []
    for s, nom in (("^GSPC", "la Bourse américaine"), ("^FCHI", "la Bourse de Paris"), ("GC=F", "l'or"), ("CL=F", "le pétrole"), ("BTC-USD", "le bitcoin")):
        p = [x for x in c["cours"].get(s) or [] if date.fromisoformat(x[0]).weekday() < 5]
        if len(p) < 6 or (date.fromisoformat(c["jour"]) - date.fromisoformat(p[-1][0])).days > 4:
            continue
        v = (p[-1][1] / p[-6][1] - 1) * 100
        lignes.append(ligne(nom[0].upper() + nom[1:], f"{signe(v)} % en 5 séances.", source="Agent marchés", date=p[-1][0]))
        dits.append((nom, v))
    dire = lambda n, v: f"{n} a {'gagné' if v >= 0 else 'perdu'} {B.nombre(abs(v))} %"
    return partie("semaine", "La semaine", [f"{n} : {signe(v)} % sur la semaine" for n, v in dits], f"Cette semaine, {', '.join(dire(*x) for x in dits[:4])}." if dits else "Les cours de la semaine ne sont pas disponibles.", lignes or [ligne("Cours non disponibles.")],
                  agent="marches", date_donnee=lignes[0]["date"] if lignes else None, source="Agent marchés", disponible=bool(lignes))


def p_performance(c: dict) -> dict:
    """Samedi : chaque piste face au S&P 500, retirées comprises, puis le registre des sociétés proposées."""
    tout = c["pistes"].get("lignes") or []
    mes = [p for p in tout if p.get("mesure") and p["mesure"]["date"] > p["mesure"]["depart"]]
    lignes = [ligne(p["nom"], f"{signe(p['mesure']['perf_eur'])} % en euros, S&P 500 {signe(p['mesure']['sp500'])} %, écart {signe(p['mesure']['ecart'])} point(s), depuis le {B.jour_fr(p['mesure']['depart'])}.", statut="retirée" if p["retrait"] else None, symbole=p["symbole"], nom=nom_court(p["nom"]), date=p["mesure"]["date"]) for p in sorted(mes, key=lambda p: -p["mesure"]["ecart"])]
    b, r = c["pistes"].get("bilan") or {}, c["registre"].get("bilan") or {}
    textes = [f"{x['battent_indice']} {nom} sur {x['mesurees']} font mieux que la Bourse américaine ; écart moyen {signe(x['ecart_moyen'])} point{' ; trop tôt pour juger' if x.get('trop_tot') else ''}" for x, nom in ((b, "pistes"), (r, "sociétés proposées")) if x.get("mesurees")]
    attente = len(tout) - len(mes)
    lignes += [ligne("Bilan", f"{t}.", source="Registre et pistes, retirées comprises") for t in textes] + ([ligne(f"{attente} piste(s) pas encore mesurée(s) : il faut deux clôtures après l'entrée.")] if attente else [])
    return partie("performance", "Performance des pistes", textes, " ".join(f"{t}." for t in textes) or "Aucune piste mesurée pour l'instant.", lignes or [ligne("Aucune piste pour l'instant.")], agent="chef", date_donnee=c["jour"], source="Cours Yahoo Finance, en euros, dividendes compris", route={"type": "registre"})


def _lien(e: dict) -> dict | None:
    """Article d'origine de préférence ; à défaut, le lien de Google Actualités."""
    l = sorted((s for s in e.get("sources") or [] if str(s.get("url", "")).startswith("https://")), key=lambda s: "news.google." in s["url"])
    if not l:
        return None
    journal_ = (re.search(r" [-–|] ([^-–|]{2,40})$", str(l[0].get("titre") or "")) or ["", ""])[1].strip()  # le titre d'origine est souvent en anglais
    return {"titre": f"Lire l'article{f' ({journal_})' if journal_ else ''}", "url": l[0]["url"]}


def _lien_phrase(e: dict) -> str | None:
    """Article dont vient la première phrase du résumé (direct de préférence)."""
    l = sorted((u for u in ((e.get("resume") or [{}])[0] or {}).get("sources") or [] if str(u).startswith("https://")), key=lambda u: "news.google." in u)
    return l[0] if l else None


def s_anecdotes(geo: list, vues: list[str], maintenant: datetime) -> list[dict]:
    """Deux nouvelles légères, récentes et recoupées : ni guerre, ni sujet grave."""
    bons = []
    for e in geo:
        age, texte = B._age_h(e.get("dernier"), maintenant), B._premier_texte(e.get("resume"))
        if age is None or age > 120 or (e.get("gravite") or 9) > 2 or e.get("categorie") in ("conflit", "terrorisme") or e.get("confiance") == "faible" or not e.get("ia") or not texte or e.get("id") in vues or not _lien_phrase(e):
            continue
        if re.search(r"\b(frappes?|morts?|tué\w*|guerre|militaires?|missiles?|attaques?|Actualités)\b", f"{e['titre']} {texte}", re.I) or len(texte.split()) > 45:
            continue
        bons.append((e, texte))
    bons.sort(key=lambda p: (p[0]["gravite"], "news.google." in _lien_phrase(p[0]), -(p[0].get("sources_independantes") or 0)))
    res, vus = [], []
    for e, texte in bons:
        if any(e["categorie"] == v["categorie"] and set(e.get("pays") or []) & set(v.get("pays") or []) for v in vus):
            continue
        vus.append(e)
        res.append({"id": e.get("id"), "texte": texte, "date": e["dernier"][:10], "lien": _lien_phrase(e)})
        if len(res) == 2:
            break
    return res


def parties(c: dict, vus: dict) -> tuple[list[dict], dict]:
    """Parties du jour, dans l'ordre, et mémoire pour demain."""
    evts = _d(c["lus"].get("geopolitique")).get("evenements") or []
    graves = [e for e in evts if (e.get("gravite") or 0) >= 4 and e.get("confiance") != "faible" and (a := B._age_h(e.get("dernier"), c["maintenant"])) is not None and a <= 72]
    graves.sort(key=lambda e: (-e["gravite"], str(e.get("id"))))
    signaux = signaux_du_jour(c)
    res = [p_semaine(c), p_performance(c)] if c["samedi"] else [p_verdict(c, signaux), p_hier(c, graves), p_aujourdhui(c, graves)]
    res += [p_signaux(c, signaux), p_pistes(c)]
    if c["samedi"]:
        res[-2]["lue"] = res[-1]["lue"] = False
    cites = {s["nom"] for s in signaux} | {nom_court(p["nom"]) for p in c["pistes"].get("lignes") or [] if not p["retrait"]}
    suite, memoire = autres(c, vus, cites)
    anecdotes = s_anecdotes(evts, vus.get("anecdotes") or [], c["maintenant"])
    memoire["anecdotes"] = ((vus.get("anecdotes") or []) + [a["id"] for a in anecdotes])[-MEMOIRE:]
    res += [*suite, partie("anecdotes", "Deux anecdotes", [], "", [ligne(a["texte"], "", source="Agent géopolitique", date=a["date"], url=a["lien"]) for a in anecdotes] or [ligne("Pas d'anecdote récente et recoupée aujourd'hui.")], False, source="Agent géopolitique")]
    return res, memoire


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
            if s["type"] in ("verdict", "alertes"):
                continue
            ici = _themes(bout)
            if ici and not any(ici & _themes(f) or not _themes(f) for f in sources):
                return "chiffre attribué à autre chose"
            if _sens(bout) and all(_sens(f) == -_sens(bout) for f in sources):
                return "sens contraire aux données"
    geste = next((f[8:] for f in s["faits"] if f.startswith("Geste : ")), None)
    if geste and not re.search({"agir": r"\bagi", "patienter": r"patien|attend|pas encore", "alléger": r"allég|rédui|moins"}[geste], t, re.I):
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

def composer(liste: list[dict], textes: dict) -> tuple[list[dict], list[str], list[str]]:
    """(cartes lues, refus, raccourcis) : texte rédigé s'il est bon, sinon celui des règles ; 3 minutes au plus."""
    cartes, refuses, raccourcis = [], [], []
    for s in (s for s in liste if s["lue"]):
        pourquoi = refus(textes[s["id"]], s) if s["id"] in textes else None
        if pourquoi:
            refuses.append(f"{s['id']} : {pourquoi}")
        bon = s["id"] in textes and not pourquoi
        cartes.append({"id": s["id"], "type": s["type"], "titre": s["titre"], "voix": phrases(textes[s["id"]] if bon else s["secours"]), "developpe": developper(s), "faits": [{"libelle": l["titre"], "texte": l["texte"]} for l in s["lignes"][:6]],
                       "agent": None, "date_donnee": None, "source": "", "route": None, "disponible": True, **s["carte"], "_secours": s["secours"]})
    taille = lambda c: len(" ".join(c["voix"]))
    for c in sorted(cartes, key=lambda c: len(c["_secours"]) - taille(c)):  # le plus long par rapport à sa version courte d'abord
        if sum(map(taille, cartes)) > SIGNES_MAX and taille(c) > len(c["_secours"]):
            c["voix"] = phrases(c["_secours"])
            raccourcis.append(c["titre"])
    while sum(map(taille, cartes)) > SIGNES_MAX and len(max(cartes, key=taille)["voix"]) > 1:
        c = max(cartes, key=taille)
        c["voix"] = c["voix"][:-1]
        raccourcis.append(c["titre"])
    for c in cartes:
        del c["_secours"]
    return cartes, refuses, list(dict.fromkeys(raccourcis))


def phrases(texte: str) -> list[str]:
    return [p for p in re.split(r"(?<=[.!?…])\s+(?=[«A-ZÀ-Ý\d])", str(texte).strip()) if p]


def developper(s: dict) -> list[str]:
    """« Développe » : la version écrite de la partie, en phrases lisibles à voix haute (sans jargon), 900 signes au plus."""
    res, n = [], 0
    for l in s["lignes"]:
        for t in (f"{l['titre'].rstrip('.')}{' : ' + minuscule(l['texte']) if l['texte'] else '.'}", *l["details"]):
            if not JARGON.search(t) and not ORDRE.search(t) and not t.startswith("Règle") and n + len(t) <= 900:
                res.append(B.phrase(t))
                n += len(t)
    return res


def markdown(d: dict) -> str:
    """Version écrite complète, à l'adresse fixe brief/dernier.md."""
    t = [f"# Brief du {d['titre_jour']}", "", f"Données publiques seulement. Écrit le {d['date']} à {d['heure']} (Paris). Textes lus à voix haute : {'rédigés par Claude, chiffres vérifiés par script' if d['redaction'] == 'claude' else 'écrits par règles, sans IA'}.", ""]
    for p in d["parties"]:
        t += [f"## {p['titre']}", ""]
        if p.get("voix"):
            t += [f"> {p['voix']}", ""]
        for l in p["lignes"]:
            t.append(f"- **{l['titre'].rstrip('.')}**{' : ' + l['texte'] if l['texte'] else ''}")
            t += [f"  - {x}" for x in l["details"]]
            ref = " · ".join(x for x in (l.get("source"), f"données du {B.jour_fr(l['date'], True)}" if l.get("date") else None) if x)
            if ref or l.get("url"):
                t.append(f"  - Source : {f'[{ref or 'lien'}]({l['url']})' if l.get('url') else ref}")
        t.append("")
    return "\n".join(t)


def executer(data: Path, lus: dict, conseils: dict, lire_fiche, maintenant: datetime, demander=demander, forcer: bool = False, cours=None, economie=E.relever, calendrier: dict | None = None) -> dict | None:
    """Nouveau brief, ou None s'il n'y a rien à écrire (dimanche, nuit, samedi trop tôt, ou déjà fait aujourd'hui). `forcer` : essai à la main."""
    ici = maintenant.astimezone(ZoneInfo("Europe/Paris"))
    jour, samedi = ici.date().isoformat(), ici.weekday() == 5
    ancien = _d(lire_json(data / "jarvis_matin.json"))
    if not forcer and (ici.weekday() == 6 or ici.hour < (MATIN_SAMEDI if samedi else 4) or ancien.get("date") == jour):
        return None
    c = {"data": data, "lus": lus, "conseils": conseils, "lire_fiche": lire_fiche, "maintenant": maintenant, "jour": jour, "samedi": samedi, "registre": _d(lire_json(data / "registre.json")), "cours": _d(lire_json(data / "cours" / "marches.json")),
         "calendrier": calendrier if calendrier is not None else lire_json(RACINE / "agents" / "macro" / "calendrier_banques_centrales.json") or {}, "series": {}}
    c["cours"] = {s: [x for x in p if x[0] < jour] for s, p in c["cours"].items() if isinstance(p, list)}  # séances terminées seulement
    c["eco"] = None if samedi else economie(jour, maintenant)
    c["resultats"] = [] if samedi else resultats(c, veille(jour), (ici.date() - timedelta(days=1)).isoformat())
    avant, chef = _d(lire_json(data / "pistes.json")), _d(lus.get("chef")) if frais(lus.get("chef"), maintenant, 96) else {}
    forts = {l.get("symbole") for l in _d(lus.get("signaux_forts")).get("lignes") or []} - {None}
    try:
        c["series"] = cours(sorted(L.symboles(avant, chef, conseils) | forts | {r["symbole"] for r in c["resultats"]})) if cours else {}
    except Exception as e:  # Yahoo indisponible : les mesures précédentes sont gardées
        LOG.warning("Cours des pistes indisponibles : %s", type(e).__name__)
    c["pistes"] = L.suivre(avant, chef, conseils, {s["symbole"] for s in signaux_du_jour(c)}, c["series"], jour)
    liste, memoire = parties(c, ancien.get("vus") or {})
    r = demander(jour, [s for s in liste if s["lue"]])
    cartes, refuses, raccourcis = composer(liste, r.get("textes") or {})
    for x in refuses:
        LOG.warning("Texte refusé, remplacé par celui des règles : %s", x)
    redige = bool(r.get("textes")) and len(refuses) < len(cartes)
    dit = {x["id"]: " ".join(x["voix"]) for x in cartes}
    titre = f"{JOURS[ici.weekday()]} {B.jour_fr(jour, True)}"
    d = {"date": jour, "heure": f"{ici.hour} h {ici.minute:02d}", "titre_jour": titre, "redaction": "claude" if redige else "règles", "modele": r.get("modele") if redige else None, "cout_usd": r.get("cout"),
         "intro": f"{'Bilan' if samedi else 'Brief'} du {JOURS[ici.weekday()]} {B.jour_fr(jour)}.", "cartes": cartes, "retires": [], "raccourcis": raccourcis, "textes_refuses": len(refuses),
         "secondes_estimees": round(sum(len(x) for x in dit.values()) / SIGNES_SECONDE), "vus": memoire, "pistes": c["pistes"],
         "parties": [{"id": s["id"], "titre": s["titre"], "voix": dit.get(s["id"]), "lignes": s["lignes"]} for s in liste]}
    return d


def publier(d: dict, racine: Path) -> None:
    """brief/dernier.md (adresse fixe) et son archive du jour."""
    dossier = racine / "brief"
    dossier.mkdir(exist_ok=True)
    texte = markdown(d)
    for nom in ("dernier", d["date"]):
        (dossier / f"{nom}.md").write_text(texte, encoding="utf-8")
