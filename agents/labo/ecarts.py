"""Détecteur d'écarts (regles.md) : ce que dit un modèle simple, ce que dit le marché, ce qui a suivi les écarts semblables. Aucun conseil, aucune IA.

Chaque écart est jugé face à son propre passé, connu à cette date. Alerte dans les 5 % extrêmes seulement, 2 au plus.
"""
from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from agents.commun.journal import journal

from . import modeles as M
from .calculs import MOIS, SEANCES_AN

LOG = journal("agent-labo")
DEPUIS = "2004-01-01"
SYMBOLES = ["^GSPC", "^NDX", "^VIX", "^VXN", "SPY", "RSP", "HYG", "IEF", "GC=F", "DX-Y.NYB"]
TAUX_REEL, BENEFICES = "DFII10", "CP"   # FRED : taux réel à 10 ans ; bénéfices des entreprises américaines après impôts (trimestriel)
GEANTS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META"]
TRIMESTRE = 63
FENETRE = 756        # relation habituelle : 3 ans, terminés un trimestre avant la date jugée
MINIMUM = 1260       # 5 ans d'écarts avant de pouvoir dire « inhabituel »
EXTREME = 5
ALERTES = 2
CAS_MIN = 5
FRAIS_J, FRAIS_TRIMESTRE_J = 7, 230
PUBLICATION_J = 90   # les bénéfices d'un trimestre sont supposés connus 90 jours après sa fin
IMMINENT_J = 7


class NonFiable(ValueError):
    """Pas d'écart publié : la raison est affichée."""


def _n(x: float, d: int = 0) -> str:
    return f"{x:.{d}f}".replace(".", ",").replace("-", "−")


def _pct(x: float, d: int = 0) -> str:
    return ("+" if round(x, d) > 0 else "") + _n(x, d) + " %"


def _serie(cours, s: str) -> pd.Series:
    if s not in cours or not len(cours[s].dropna()):
        raise NonFiable("donnée absente")
    return cours[s].dropna()


def _table(cours, jour: str, *symboles: str) -> pd.DataFrame:
    """Séances communes ; une seule série en retard suffit à rendre l'écart non fiable."""
    t = pd.concat([_serie(cours, s) for s in symboles], axis=1, keys=symboles)
    retard = max((date.fromisoformat(jour) - t[s].dropna().index[-1].date()).days for s in symboles)
    if retard > FRAIS_J:
        raise NonFiable(f"données trop anciennes ({retard} jours)")
    return t.dropna()


def rangs(ecart: pd.Series) -> pd.Series:
    """Rang (0 à 100) de chaque écart parmi ceux connus à sa date."""
    return ecart.expanding(MINIMUM).rank(pct=True) * 100


def relation(y: np.ndarray, X: np.ndarray, pas: int = MOIS) -> np.ndarray:
    """Valeur habituelle de y vu X : moindres carrés sur 3 ans, terminés un trimestre avant."""
    res, Z = np.full(len(y), np.nan), np.column_stack([np.ones(len(y)), X])
    for k in range(FENETRE + TRIMESTRE, len(y), pas):
        i = slice(k - TRIMESTRE - FENETRE, k - TRIMESTRE)
        b, *_ = np.linalg.lstsq(Z[i], y[i], rcond=None)
        res[k:k + pas] = Z[k:k + pas] @ b
    return res


def suite(rang: pd.Series, apres: pd.Series, haut: bool, phrase: str) -> dict:
    """Ce qui a suivi les écarts semblables. `apres` : 1 si le fait s'est produit, NaN si trop récent. Cas espacés d'un trimestre."""
    vrai = (rang >= 100 - EXTREME) if haut else (rang <= EXTREME)
    cas, dernier = [], -TRIMESTRE
    for i in np.flatnonzero((vrai & apres.notna()).to_numpy()):
        if i - dernier >= TRIMESTRE:
            cas.append(i)
            dernier = i
    if len(cas) < CAS_MIN:
        return {"cas": len(cas), "texte": f"Trop peu de cas semblables ({len(cas)}) pour dire ce qui suit."}
    part, usuel = apres.iloc[cas].mean() * 100, apres[rang.notna()].mean() * 100
    return {"cas": len(cas), "part_pct": round(float(part)), "habituel_pct": round(float(usuel)), "texte": f"{len(cas)} cas semblables : {phrase} dans {part:.0f} % des cas, contre {usuel:.0f} % d'habitude."}


def _apres(ecart: pd.Series, base: pd.Series, duree: int) -> pd.Series:
    """1 si `base` a monté `duree` séances plus tard."""
    futur = base.shift(-duree)
    return (futur > base).astype(float).where(futur.notna()).reindex(ecart.index)


# ------------------------------------------------------------------ les écarts

def options(indice: str, vol: str, nom: str, sigle: str):
    def f(cours, c):
        t = _table(cours, c["jour"], indice, vol)
        r = np.diff(np.log(t[indice].to_numpy()))
        simple = M.variance_simple(r)
        prevue = (M.garch(r)[1] / MOIS if c["garch"] else simple)
        prevue = pd.Series(np.sqrt(prevue * SEANCES_AN) * 100, t.index)
        ecart = np.log(t[vol] / prevue).dropna()
        reelle = np.sqrt(pd.Series(np.concatenate([[np.nan], r ** 2]), t.index).rolling(MOIS).mean().shift(-MOIS) * SEANCES_AN) * 100
        apres = (reelle < t[vol]).astype(float).where(reelle.notna()).reindex(ecart.index)
        return {"ecart": ecart, "apres": apres, "suivi": "la Bourse a moins bougé que les options ne l'attendaient, le mois suivant,",
                "modele": f"Volatilité prévue pour le {nom} : {_n(prevue.iloc[-1])} % par an.", "marche": f"Les options comptent sur {_n(t[vol].iloc[-1])} % par an ({sigle})."}
    return f


def largeur(cours, c):
    t = _table(cours, c["jour"], "SPY", "RSP")
    g = (t / t.shift(TRIMESTRE) - 1) * 100
    ecart = (g["SPY"] - g["RSP"]).dropna()
    bas, haut = ecart.iloc[:-1].quantile([0.1, 0.9])
    return {"ecart": ecart, "apres": _apres(ecart, t["SPY"] / t["RSP"], TRIMESTRE), "suivi": "les très grandes sociétés ont encore fait mieux que la moyenne, trois mois plus tard,",
            "modele": f"D'habitude, l'indice fait de {_n(bas)} à {_n(haut)} points d'écart avec la moyenne de ses actions en 3 mois.",
            "marche": f"En 3 mois : S&P 500 {_pct(g['SPY'].iloc[-1], 1)}, moyenne de ses actions {_pct(g['RSP'].iloc[-1], 1)}."}


def credit(cours, c):
    t = _table(cours, c["jour"], "^GSPC", "HYG", "IEF")
    g = (t / t.shift(TRIMESTRE) - 1).dropna() * 100
    attendu = pd.Series(relation(g["^GSPC"].to_numpy(), (g["HYG"] - g["IEF"]).to_numpy()), g.index)
    ecart = (g["^GSPC"] - attendu).dropna()
    if ecart.empty:
        raise NonFiable("historique trop court")
    return {"ecart": ecart, "apres": _apres(ecart, t["^GSPC"], TRIMESTRE), "suivi": "le S&P 500 était plus haut trois mois plus tard",
            "modele": f"Vu les obligations risquées, le S&P 500 aurait dû faire {_pct(attendu.iloc[-1], 1)} en 3 mois.", "marche": f"Il a fait {_pct(g['^GSPC'].iloc[-1], 1)}."}


def metal(cours, c):
    t = _table(cours, c["jour"], "GC=F", "DX-Y.NYB", TAUX_REEL)
    g = pd.DataFrame({"or": (t["GC=F"] / t["GC=F"].shift(TRIMESTRE) - 1) * 100, "dollar": (t["DX-Y.NYB"] / t["DX-Y.NYB"].shift(TRIMESTRE) - 1) * 100, "taux": t[TAUX_REEL] - t[TAUX_REEL].shift(TRIMESTRE)}).dropna()
    attendu = pd.Series(relation(g["or"].to_numpy(), g[["dollar", "taux"]].to_numpy()), g.index)
    ecart = (g["or"] - attendu).dropna()
    if ecart.empty:
        raise NonFiable("historique trop court")
    return {"ecart": ecart, "apres": _apres(ecart, t["GC=F"], TRIMESTRE), "suivi": "l'or était plus haut trois mois plus tard",
            "modele": f"Vu les taux réels et le dollar, l'or aurait dû faire {_pct(attendu.iloc[-1], 1)} en 3 mois.", "marche": f"Il a fait {_pct(g['or'].iloc[-1], 1)}."}


def benefices(cours, c):
    t = _table(cours, c["jour"], "^GSPC")["^GSPC"]
    b = _serie(cours, BENEFICES)
    fin = b.index + pd.offsets.QuarterEnd(0)
    if (date.fromisoformat(c["jour"]) - fin[-1].date()).days > FRAIS_TRIMESTRE_J:
        raise NonFiable("bénéfices trop anciens")
    croissance = pd.Series(((b / b.shift(4) - 1) * 100).to_numpy(), fin + pd.Timedelta(days=PUBLICATION_J)).dropna()
    connue = croissance.reindex(t.index, method="ffill")
    g = (t / t.shift(SEANCES_AN) - 1) * 100
    ecart = (g - connue).dropna()
    if ecart.empty:
        raise NonFiable("historique trop court")
    k = int((croissance.index <= t.index[-1]).sum()) - 1
    f = (croissance.index[k] - pd.Timedelta(days=PUBLICATION_J))
    return {"ecart": ecart, "apres": _apres(ecart, t, TRIMESTRE), "suivi": "le S&P 500 était plus haut trois mois plus tard",
            "modele": f"Bénéfices des entreprises américaines : {_pct(connue.iloc[-1])} en un an (trimestre {(f.month - 1) // 3 + 1} de {f.year}).", "marche": f"S&P 500 : {_pct(g.iloc[-1])} en un an."}


DETECTEURS = [
    {"cle": "options_sp500", "titre": "Options du S&P 500", "calcul": options("^GSPC", "^VIX", "S&P 500", "VIX"), "options": True, "resultats": True,
     "haut": ["un événement attendu (banque centrale, élection, résultats)", "une demande de protection inhabituelle"], "bas": ["un marché confiant, peut-être trop", "une agitation récente que les options jugent terminée"]},
    {"cle": "options_nasdaq", "titre": "Options du Nasdaq 100", "calcul": options("^NDX", "^VXN", "Nasdaq 100", "VXN"), "options": True, "resultats": True,
     "haut": ["des résultats ou annonces attendus chez les géants de la tech", "une demande de protection inhabituelle"], "bas": ["un marché confiant, peut-être trop", "une agitation récente que les options jugent terminée"]},
    {"cle": "largeur", "titre": "Indice contre moyenne de ses actions", "calcul": largeur,
     "haut": ["la hausse repose sur quelques très grandes sociétés", "leurs bénéfices progressent plus vite que ceux des autres"], "bas": ["les très grandes sociétés marquent le pas", "l'argent se répartit sur davantage d'actions"]},
    {"cle": "credit", "titre": "Actions contre crédit", "calcul": credit,
     "haut": ["les actions sont plus optimistes que les prêteurs", "les bénéfices montent sans effet sur le risque de défaut"], "bas": ["les actions sont plus inquiètes que les prêteurs", "la baisse touche surtout les valeurs chères"]},
    {"cle": "or", "titre": "Or contre taux réels et dollar", "calcul": metal,
     "haut": ["des achats de banques centrales", "une recherche d'abri face à un risque politique"], "bas": ["des ventes forcées ou des prises de bénéfice", "moins de recherche d'abri"]},
    {"cle": "benefices", "titre": "Cours contre bénéfices", "calcul": benefices, "resultats": True,
     "haut": ["le marché anticipe une forte hausse des bénéfices", "les investisseurs acceptent de payer plus cher"], "bas": ["le marché craint une baisse des bénéfices", "des taux plus hauts réduisent le prix accepté"]},
]


def resultats_imminents(dates: dict[str, str] | None, jour: str) -> list[str]:
    """Géants qui publient dans les 7 jours ; au moins deux pour peser sur l'indice."""
    j = date.fromisoformat(jour)
    l = [t for t, d in (dates or {}).items() if d and 0 <= (date.fromisoformat(d) - j).days <= IMMINENT_J]
    return l if len(l) >= 2 else []


def juger(x: dict, cours, contexte: dict) -> dict:
    carte = {"cle": x["cle"], "titre": x["titre"], "options": bool(x.get("options"))}
    try:
        m = x["calcul"](cours, contexte)
        rang = rangs(m["ecart"])
        if not np.isfinite(rang.iloc[-1]):
            raise NonFiable(f"historique trop court ({len(m['ecart']) / SEANCES_AN:.0f} ans, 5 au moins)")
        if x.get("resultats") and (l := resultats_imminents(contexte.get("resultats"), contexte["jour"])):
            raise NonFiable(f"résultats imminents ({', '.join(l)})")
    except NonFiable as e:
        return {**carte, "etat": "non fiable", "raison": str(e)}
    r = float(rang.iloc[-1])
    haut = r >= 50
    extreme = r >= 100 - EXTREME or r <= EXTREME
    carte |= {"etat": "inhabituel" if extreme else "habituel", "date": m["ecart"].index[-1].date().isoformat(), "rang_pct": round(r), "annees": round(len(m["ecart"]) / SEANCES_AN), "modele": m["modele"], "marche": m["marche"]}
    if x.get("options"):
        carte["prix"] = ("chères" if haut else "bon marché") if extreme else "normales"
    if extreme:
        carte |= {"sens": "haut" if haut else "bas", "explications": x["haut" if haut else "bas"], "suite": suite(rang, m["apres"], haut, m["suivi"])}
    return carte


def composer(cours, jour: str, garch: bool, resultats: dict[str, str] | None) -> dict:
    """`cours[s]` : séries quotidiennes (Yahoo) et FRED ; `resultats` : prochaine publication de chaque géant."""
    contexte = {"jour": jour, "garch": garch, "resultats": resultats}
    cartes = [juger(x, cours, contexte) for x in DETECTEURS]
    extremes = sorted((c for c in cartes if c["etat"] == "inhabituel"), key=lambda c: -abs(c["rang_pct"] - 50))
    for c in extremes[:ALERTES]:
        c["alerte"] = True
    n, muets = len(extremes), sum(c["etat"] == "non fiable" for c in cartes)
    texte = "Aucun écart jugé : données non fiables aujourd'hui." if muets == len(cartes) else "Aucun écart inhabituel." if not n else f"{n} écart{'s' if n > 1 else ''} inhabituel{'s' if n > 1 else ''}{', dont' if n > ALERTES else ' :'} {', '.join(c['titre'] for c in extremes[:ALERTES])}."
    return {"date": jour, "phrase": texte, "cartes": cartes, "dates_resultats": bool(resultats)}


def lire_sources(panier, fred, jour: str) -> tuple[dict, dict]:
    """Séries utiles et prochaines publications des géants. Une source en panne rend seulement ses cartes « non fiables »."""
    cours = {}
    try:
        t = panier(SYMBOLES)
        cours = {s: t[s].dropna() for s in SYMBOLES if s in t}
    except Exception as e:
        LOG.warning("Écarts, cours indisponibles : %s", str(e)[:150])
    for s, depuis in ((TAUX_REEL, DEPUIS), (BENEFICES, "2002-01-01")):
        try:
            cours[s] = fred(s, depuis)
        except Exception as e:
            LOG.warning("Écarts, FRED %s indisponible : %s", s, type(e).__name__)
    dates = {}
    for t in GEANTS:
        try:
            import yfinance as yf
            l = [d for d in (yf.Ticker(t).calendar or {}).get("Earnings Date") or [] if d.isoformat() >= jour]
            dates[t] = min(l).isoformat() if l else None
        except Exception as e:
            LOG.warning("Date de résultats de %s indisponible : %s", t, type(e).__name__)
    return cours, {k: v for k, v in dates.items() if v}
