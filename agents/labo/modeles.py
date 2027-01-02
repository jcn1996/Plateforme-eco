"""Modèles avancés du labo maths (regles.md) : GARCH(1,1), régimes de Hamilton, Expected Shortfall, Black-Scholes, Kelly, Sharpe dégonflé.

Chaque prévision est rejouée dans le passé avec les seules données connues alors, face à une méthode simple. Pas nettement meilleure : masquée.
"""
from __future__ import annotations

import warnings
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.signal import lfilter
from scipy.stats import norm

from agents.commun.journal import journal

from .calculs import MOIS, SEANCES_AN, _a, preparer

LOG = journal("agent-labo")
DEBUT = 756          # 3 ans de cours avant la première prévision
REGLAGE_GARCH = 126  # réglages recalculés tous les 6 mois
REGLAGE_REGIMES = 252
FENETRE_ES = 504
ALPHA = 0.05
LISSAGE = 0.94       # méthode simple : moyenne mobile pondérée des variations au carré (RiskMetrics)
T_MIN = 1.28         # gain net : moins de 10 % de chances d'être dû au hasard
ESSAIS_MIN = 24
OPTIONS = {"^GSPC": "SPY", "^NDX": "QQQ", "GC=F": "GLD", "CL=F": "USO", "BTC-USD": "IBIT"}
NOMS = {"garch": "Volatilité prévue (GARCH)", "regimes": "Régimes calme / agité (Hamilton)", "es": "Perte des pires séances, version GARCH", "kelly": "Part maximale (Kelly)"}


# ------------------------------------------------------------------ prévisions, sans donnée future

def variance_simple(r: np.ndarray) -> np.ndarray:
    """v[i] : variance prévue pour la séance i, avec r[:i]."""
    depart = float(np.mean(r[:60] ** 2))
    suite, _ = lfilter([1 - LISSAGE], [1, -LISSAGE], r ** 2, zi=[LISSAGE * depart])
    return np.concatenate([[depart], suite])


def _regler_garch(r: np.ndarray):
    from arch import arch_model
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = arch_model(r * 100, mean="Zero", vol="GARCH", p=1, q=1, rescale=False).fit(disp="off", show_warning=False)
    o, a, b = (float(f.params[k]) for k in ("omega", "alpha[1]", "beta[1]"))
    return (o / 1e4, a, b) if f.convergence_flag == 0 and a + b < 0.9999 else None


def garch(r: np.ndarray, debut: int = DEBUT, pas: int = REGLAGE_GARCH) -> tuple[np.ndarray, np.ndarray]:
    """(variance de la séance suivante, variance cumulée des 21 suivantes), à chaque position ≥ debut."""
    n = len(r)
    un, mois, p = np.full(n + 1, np.nan), np.full(n + 1, np.nan), None
    for k in range(debut, n + 1, pas):
        p = _regler_garch(r[:k]) or p
        if p is None:
            continue
        o, a, b = p
        depart, fin = float(np.mean(r[:k] ** 2)), min(k + pas, n + 1)
        v = np.concatenate([[depart], lfilter([1.0], [1, -b], o + a * r[:fin - 1] ** 2, zi=[b * depart])[0]])
        un[k:fin] = v[k:fin]
        longue, c = o / (1 - a - b), a + b
        mois[k:fin] = MOIS * longue + (v[k:fin] - longue) * (1 - c ** MOIS) / (1 - c)
    return un, mois


def _regler_regimes(r: np.ndarray):
    from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = MarkovRegression(r * 100, k_regimes=2, trend="c", switching_trend=False, switching_variance=True)
        f = m.fit(disp=False)
    q = dict(zip(m.param_names, np.asarray(f.params, float)))
    s = np.array([q["sigma2[0]"], q["sigma2[1]"]]) / 1e4
    P = np.array([[q["p[0->0]"], 1 - q["p[0->0]"]], [q["p[1->0]"], 1 - q["p[1->0]"]]])
    if not (np.isfinite(s).all() and np.isfinite(P).all() and s.min() > 0):
        return None
    o = np.argsort(s)  # 0 : calme, 1 : agité
    return q["const"] / 100, s[o], P[np.ix_(o, o)]


def _filtrer(r: np.ndarray, mu: float, s: np.ndarray, P: np.ndarray) -> np.ndarray:
    """Probabilité filtrée d'être « agité » après chaque séance : elle n'utilise que les séances déjà passées."""
    dens = np.exp(-((r - mu) ** 2)[:, None] / (2 * s)) / np.sqrt(2 * np.pi * s) + 1e-300
    c, a = P[0, 1], P[1, 1]
    x = P[0, 1] / (P[0, 1] + P[1, 0]) if P[0, 1] + P[1, 0] > 0 else 0.5
    res = np.empty(len(r))
    for i, (d0, d1) in enumerate(dens.tolist()):
        avant = (1 - x) * c + x * a
        x = avant * d1 / (avant * d1 + (1 - avant) * d0)
        res[i] = x
    return res


def regimes(r: np.ndarray, debut: int = DEBUT, pas: int = REGLAGE_REGIMES) -> tuple[np.ndarray, np.ndarray]:
    """(probabilité filtrée « agité », variance cumulée des 21 séances suivantes), à chaque position ≥ debut."""
    n = len(r)
    proba, mois, p = np.full(n + 1, np.nan), np.full(n + 1, np.nan), None
    for k in range(debut, n + 1, pas):
        try:
            p = _regler_regimes(r[:k]) or p
        except (np.linalg.LinAlgError, ValueError) as e:
            LOG.info("Régimes : réglage précédent conservé (%s)", str(e)[:80])
        if p is None:
            continue
        mu, s, P = p
        fin = min(k + pas, n + 1)
        x = _filtrer(r[:fin - 1], mu, s, P)[k - 1:fin - 1]
        proba[k:fin] = x
        etat, total = np.column_stack([1 - x, x]), 0.0
        for _ in range(MOIS):
            etat = etat @ P
            total = total + etat @ s
        mois[k:fin] = total
    return proba, mois


def pertes_extremes(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Seuil des 5 % pires valeurs et leur moyenne sur les FENETRE_ES précédentes ; position i : x[i-FENETRE_ES:i]."""
    k = int(ALPHA * FENETRE_ES)
    bas = np.sort(np.partition(np.lib.stride_tricks.sliding_window_view(x, FENETRE_ES), k, axis=1)[:, :k], axis=1)
    vide = np.full(FENETRE_ES, np.nan)
    return np.concatenate([vide, bas[:, -1]]), np.concatenate([vide, bas.mean(axis=1)])


# ------------------------------------------------------------------ comparaison hors échantillon

def qlike(reel, prevu):
    """Erreur d'une prévision de variance (0 : parfaite) ; peu sensible au bruit de la mesure."""
    q = reel / prevu
    return q - np.log(q) - 1


def perte_es(r, seuil, es):
    """Erreur conjointe du seuil et de la perte moyenne au-delà (Patton, Ziegel et Chen, 2019)."""
    return -((r <= seuil) * (seuil - r)) / (ALPHA * es) + seuil / es + np.log(-es) - 1


def juger(ecarts: pd.Series, retard: int = 0) -> dict:
    """`ecarts` : erreur de la méthode simple moins celle du modèle. Gardé seulement si le gain est net (t de Diebold et Mariano)."""
    d = ecarts.dropna().to_numpy()
    n = len(d)
    if n < ESSAIS_MIN:
        return {"garde": False, "essais": n, "t": None}
    c = d - d.mean()
    v = c @ c / n + 2 * sum((1 - j / (retard + 1)) * (c[j:] @ c[:-j]) / n for j in range(1, retard + 1))
    t = float(d.mean() / np.sqrt(v / n)) if v > 0 else 0.0
    return {"garde": t > T_MIN, "essais": n, "t": _a(t, 2)}


def etudier(cours: pd.Series, taux: pd.Series | None) -> dict:
    """Prévisions d'aujourd'hui et écarts d'erreur passés d'un actif."""
    s = preparer(cours)
    r = np.diff(np.log(s.to_numpy()))
    n, jours = len(r), s.index
    if n < DEBUT + MOIS * ESSAIS_MIN:
        raise ValueError(f"historique trop court pour comparer ({n} séances)")
    simple, (g1, gm), (proba, hm) = variance_simple(r), garch(r), regimes(r)
    cumul = np.concatenate([[0.0], np.cumsum(r ** 2)])
    fins = np.arange(n - MOIS, DEBUT - 1, -MOIS)[::-1]
    reel = np.maximum(cumul[fins + MOIS] - cumul[fins], 1e-8)
    rang = -np.arange(len(fins))[::-1]  # même mois pour tous les actifs : 0 = le dernier mois complet
    # Deux méthodes simples : volatilité récente, et moyenne de tout le passé (sinon un modèle gagne sans rien détecter)
    bases = [qlike(reel, MOIS * simple[fins]), qlike(reel, MOIS * cumul[fins] / fins)]
    ecarts = {k: pd.DataFrame({j: b - qlike(reel, m[fins]) for j, b in enumerate(bases)}, rang) for k, m in (("garch", gm), ("regimes", hm))}
    # Pires séances : historique brut, ou historique remis à l'échelle de la volatilité prévue
    v0, e0 = pertes_extremes(r)
    echelle = np.sqrt(np.where(np.isfinite(g1[:n]), g1[:n], simple[:n]))
    vz, ez = pertes_extremes(r / echelle)
    sg = np.sqrt(g1)
    v1, e1 = vz * sg, ez * sg
    i = np.arange(DEBUT, n)
    i = i[(e0[i] < 0) & (e1[i] < 0)]
    ecarts["es"] = pd.DataFrame({0: perte_es(r[i], v0[i], e0[i]) - perte_es(r[i], v1[i], e1[i])}, jours[i + 1])
    res = {"date": jours[-1].date().isoformat(), "volatilite": {"garch": float(np.sqrt(gm[n] / MOIS * SEANCES_AN)), "simple": float(np.sqrt(simple[n] * SEANCES_AN))},
           "agite": float(proba[n]), "es": {"garch": float(np.expm1(e1[n])), "simple": float(np.expm1(e0[n]))}, "kelly": None, "ecarts": ecarts}
    if taux is not None and len(taux.dropna()):
        tx = taux.dropna().reindex(jours, method="ffill").bfill().to_numpy() / 100
        f = np.array([part_kelly(r[:k], simple[k], tx[k]) for k in fins])
        rm, sans = np.exp(np.array([r[k:k + MOIS].sum() for k in fins])) - 1, tx[fins] * MOIS / SEANCES_AN
        gain = lambda p: np.log1p(sans + p * (rm - sans))
        ecarts["kelly"] = pd.DataFrame({0: gain(f) - gain(f.mean())}, rang)
        res["kelly"] = part_kelly(r, simple[n], tx[n])
    return res


def part_kelly(r: np.ndarray, variance: float, taux: float) -> float:
    """Un quart de Kelly, entre 0 et 100 % : (gain annuel moyen passé − taux sans risque) ÷ variance annuelle ÷ 4."""
    v = variance * SEANCES_AN
    return float(np.clip((np.mean(r) * SEANCES_AN + v / 2 - taux) / v / 4, 0, 1))


# ------------------------------------------------------------------ options

def black_scholes(terme: float, exercice: float, duree: float, taux: float, vol: float, achat: bool = True) -> float:
    """Prix d'une option européenne, `terme` : prix à terme du sous-jacent (il contient déjà les dividendes)."""
    e = vol * np.sqrt(duree)
    d1 = np.log(terme / exercice) / e + e / 2
    k = 1 if achat else -1
    return float(np.exp(-taux * duree) * k * (terme * norm.cdf(k * d1) - exercice * norm.cdf(k * (d1 - e))))


def volatilite_implicite(prix: float, terme: float, exercice: float, duree: float, taux: float, achat: bool = True) -> float | None:
    f = lambda v: black_scholes(terme, exercice, duree, taux, v, achat) - prix
    return float(brentq(f, 0.005, 5.0)) if f(0.005) < 0 < f(5.0) else None


def _prix(o: pd.DataFrame) -> pd.Series:
    """Milieu achat-vente si l'écart est faible, sinon dernier échange s'il date de la dernière séance."""
    milieu = (o["bid"] + o["ask"]) / 2
    bon = (o["bid"] > 0) & (o["ask"] >= o["bid"]) & (o["ask"] - o["bid"] <= 0.2 * milieu)
    j = pd.to_datetime(o["lastTradeDate"], utc=True).dt.date
    return milieu.where(bon, o["lastPrice"].where((j == j.max()) & (o["lastPrice"] > 0)))


def option(chaine: dict, taux: float) -> dict | None:
    """Option d'achat la plus proche du prix à terme. `chaine` : {echeance, calls, puts}."""
    c, p = (chaine[k].assign(prix=_prix(chaine[k])).set_index("strike")["prix"] for k in ("calls", "puts"))
    paire = pd.concat([c, p], axis=1, keys=["c", "p"]).dropna()
    if paire.empty:
        return None
    jour = pd.to_datetime(pd.concat([chaine["calls"], chaine["puts"]])["lastTradeDate"], utc=True).max().date()
    duree = (date.fromisoformat(chaine["echeance"]) - jour).days / 365
    if duree <= 0:
        return None
    k = float((paire["c"] - paire["p"]).abs().idxmin())
    x = paire.loc[k]
    terme = k + float(x["c"] - x["p"]) * np.exp(taux * duree)
    vol = volatilite_implicite(float(x["c"]), terme, k, duree, taux)
    return None if vol is None else {"date": jour.isoformat(), "echeance": chaine["echeance"], "exercice": k, "terme": terme, "duree": duree, "prix": float(x["c"]), "volatilite": vol}


# ------------------------------------------------------------------ Sharpe dégonflé

def sharpe_degonfle(sharpes: list[float], mois: list[int]) -> dict | None:
    """Bailey et López de Prado (2014). Meilleur Sharpe annuel parmi N essais : probabilité qu'il dépasse ce que la chance seule aurait donné.
    Asymétrie et queues inconnues dans le backtest : supposées normales."""
    n = len(sharpes)
    if n < 5:
        return None
    m = np.array(sharpes) / np.sqrt(12)
    k, euler = int(np.argmax(m)), 0.5772156649
    chance = m.std(ddof=1) * ((1 - euler) * norm.ppf(1 - 1 / n) + euler * norm.ppf(1 - 1 / (n * np.e)))
    z = (m[k] - chance) * np.sqrt(mois[k] - 1) / np.sqrt(1 + m[k] ** 2 / 2)
    return {"rang": k, "essais": n, "sharpe": _a(sharpes[k], 2), "chance": _a(chance * np.sqrt(12), 2), "probabilite_pct": _a(norm.cdf(z) * 100, 0), "mois": int(mois[k])}


def sharpe_du_backtest(resultats: dict | None) -> dict | None:
    """Tous les portefeuilles essayés par le backtest, sur toute leur durée."""
    essais = []
    for famille, sec in ((resultats or {}).get("sections") or {}).items():
        for cle, x in ((sec or {}).get("signaux") or {}).items():
            t = ((x or {}).get("portefeuille") or {}).get("total") or {}
            if t.get("sharpe") is not None and (t.get("mois") or 0) >= 60:
                essais.append((famille, x.get("libelle") or cle, t["sharpe"], t["mois"]))
    d = sharpe_degonfle([e[2] for e in essais], [e[3] for e in essais])
    return d and {**{k: v for k, v in d.items() if k != "rang"}, "famille": essais[d["rang"]][0], "nom": essais[d["rang"]][1], "backtest_du": resultats.get("jour")}


# ------------------------------------------------------------------ assemblage

def phrase(actifs: list[dict], essais: dict) -> str:
    masques = [k for k, e in essais.items() if not e["garde"]]
    ref = next((a for a in actifs if a["symbole"] == "^GSPC"), None)
    bouts = []
    if ref and ref.get("agite_pct") is not None:
        p = ref["agite_pct"]
        bouts.append(f"marché {'agité' if p >= 50 else 'calme'} ({max(p, 100 - p):.0f} % de probabilité)")
    if ref:
        bouts.append(f"±{ref['mois_pct']:.0f} % attendus en un mois, deux fois sur trois".replace(".", ","))
    tete = f"S&P 500 : {', '.join(bouts)}." if bouts else "Pas de prévision récente pour le S&P 500."
    n = len(masques)
    return f"{tete} {'Tous les modèles font mieux que la méthode simple.' if not n else 'Aucun modèle ne fait mieux que la méthode simple : tous sont masqués.' if n == len(essais) else f'{n} modèle' + ('s' if n > 1 else '') + f' sur {len(essais)} masqué' + ('s' if n > 1 else '') + ' : pas meilleur' + ('s' if n > 1 else '') + ' que la méthode simple.'}"


def composer(cours, taux: pd.Series | None, chaines, principaux: list[tuple[str, str]], resultats: dict | None, jour: str) -> dict | None:
    """`cours[s]` : cours quotidiens ; `chaines(fonds)` : options du fonds, ou erreur."""
    etudes = {}
    for s, nom in principaux:
        try:
            etudes[s] = etudier(cours[s], taux)
        except (KeyError, ValueError) as e:
            LOG.warning("Modèles, %s : %s", nom, str(e)[:120])
    if not etudes:
        return None
    essais = {}
    for k, retard in (("garch", 0), ("regimes", 0), ("es", 5), ("kelly", 0)):
        t = [e["ecarts"][k] for e in etudes.values() if k in e["ecarts"]]
        # Moyenne des actifs à chaque date, face à chaque méthode simple : on garde le verdict le plus sévère
        verdicts = [juger(pd.concat([x[j] for x in t], axis=1).mean(axis=1).sort_index(), retard) for j in (t[0].columns if t else [])]
        essais[k] = {"nom": NOMS[k], **min(verdicts, key=lambda v: -np.inf if v["t"] is None else v["t"], default={"garde": False, "essais": 0, "t": None})}
    sans = float(taux.dropna().iloc[-1]) / 100 if taux is not None and len(taux.dropna()) else 0.0
    actifs = []
    for s, nom in principaux:
        if s not in etudes:
            continue
        e = etudes[s]
        methode = "garch" if essais["garch"]["garde"] else "simple"
        vol, m_es = e["volatilite"][methode], "garch" if essais["es"]["garde"] else "simple"
        a = {"symbole": s, "nom": nom, "date": e["date"], "volatilite_pct": _a(vol * 100), "methode": methode, "mois_pct": _a(vol * np.sqrt(MOIS / SEANCES_AN) * 100),
             "es_pct": _a(e["es"][m_es] * 100), "es_methode": m_es}
        if essais["regimes"]["garde"]:
            a["agite_pct"] = _a(e["agite"] * 100, 0)
        if essais["kelly"]["garde"] and e["kelly"] is not None:
            a["kelly_pct"] = _a(e["kelly"] * 100, 0)
        try:
            o = option(chaines(OPTIONS[s]), sans)
        except Exception as x:  # options : source fragile, jamais bloquante
            LOG.warning("Options %s indisponibles : %s", OPTIONS[s], str(x)[:120])
            o = None
        a["option"] = o and {"fonds": OPTIONS[s], "date": o["date"], "echeance": o["echeance"], "exercice": _a(o["exercice"], 2), "prix": _a(o["prix"], 2), "implicite_pct": _a(o["volatilite"] * 100),
                             "prix_modele": _a(black_scholes(o["terme"], o["exercice"], o["duree"], sans, vol), 2)}
        actifs.append(a)
    return {"date": jour, "phrase": phrase(actifs, essais), "essais": essais, "actifs": actifs, "sharpe": sharpe_du_backtest(resultats)}
