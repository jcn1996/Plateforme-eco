"""
Sources propres à l'agent anticipation (toutes gratuites). Le reste est lu, sans nouvelle collecte, dans les fichiers
des autres agents (data/matieres_premieres.json, data/inities.json, data/entreprises.json, data/entreprises/dynamique.json,
data/entreprises/comptes.json, data/donnees_alternatives.json, data/macro.json, data/pays.json).

- FMI (API SDMX 2.1 de api.imf.org, jeu « IL » International Liquidity, indicateur RGV_REVS : réserves d'or en onces
  fines, mensuel) : agrégat mondial G001 et Chine (CHN, réserves déclarées par la PBoC). Décalage de 1 à 2 mois.
- World Gold Council : page « Monthly central bank statistics » (fichier des variations mensuelles, construit à partir
  des statistiques du FMI) ; vérification croisée facultative : le fichier est souvent refusé aux robots, son absence
  n'est qu'une information.
- Émetteurs des ETF or (Yahoo Finance ne renvoie pas d'historique de parts pour GLD et IAU) : SSGA, fichier des VL
  quotidiennes de GLD (parts en circulation depuis 2004) ; iShares, page du fonds IAU (parts du jour, historique
  accumulé par l'agent et complété par les relevés quotidiens de l'agent matières premières).
- Yahoo Finance (yfinance) : cours quotidiens sur 6 ans des actifs suivis (point d'entrée, compression, suivi des
  signaux) ; rachats d'actions, cash-flow disponible (4 derniers trimestres) et nombre d'actions ordinaires (bilans
  trimestriels) ; à défaut, comptes annuels de l'agent entreprises.

Mode test : FournisseurTest relit agents/anticipation/tests/donnees/ (données figées).
"""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

from ..commun.journal import journal
from ..commun.telechargement import ErreurSource, Telechargeur

LOG = journal("agent-anticipation")
Serie = list[tuple[str, float]]

_SERIE = re.compile(r'<Series [^>]*>(.*?)</Series>', re.S)
_OBS = re.compile(r'TIME_PERIOD="(\d{4})-M(\d{2})"[^>]*OBS_VALUE="([-0-9.eE]+)"|OBS_VALUE="([-0-9.eE]+)"[^>]*TIME_PERIOD="(\d{4})-M(\d{2})"')


def lire_sdmx_mensuel(xml: str) -> Serie:
    """Réponse SDMX 2.1 (structure specific) du FMI → [(« AAAA-MM », valeur)] de la première série."""
    m = _SERIE.search(xml or "")
    if not m:
        return []
    res = []
    for o in _OBS.finditer(m.group(1)):
        a, mo, v = (o.group(1), o.group(2), o.group(3)) if o.group(1) else (o.group(5), o.group(6), o.group(4))
        res.append((f"{a}-{mo}", float(v)))
    return sorted(res)


def lien_wgc(html: str) -> str | None:
    """Lien du fichier des variations mensuelles sur la page du World Gold Council."""
    m = re.search(r'(/download/file/\d+/Changes_latest_as_of_[A-Za-z]+\d{4}[^"\'\s]*\.xlsx)', html or "")
    return m.group(1) if m else None


class FournisseurReel:
    def __init__(self, dossier_cache: Path):
        self.t = Telechargeur(dossier_cache, duree_cache_h=6)

    # --- FMI ---
    def fmi_or(self, zones: dict, url: str, depuis: str) -> dict[str, Serie]:
        res = {}
        for cle, z in zones.items():
            xml = self.t.texte(url.format(pays=z["code"]), params={"startPeriod": depuis})
            serie = lire_sdmx_mensuel(xml)
            if serie:
                res[cle] = serie
        if not res:
            raise ErreurSource("FMI : aucune réserve d'or reçue")
        return res

    # --- World Gold Council (vérification croisée) ---
    def wgc(self, page: str) -> dict:
        lien = lien_wgc(self.t.texte(page))
        if not lien:
            raise ErreurSource("World Gold Council : lien du fichier mensuel introuvable sur la page")
        fichier = "https://www.gold.org" + lien
        contenu = self.t.octets(fichier)
        if not contenu.startswith(b"PK"):
            raise ErreurSource("World Gold Council : fichier refusé (page HTML reçue à la place du xlsx)")
        mois = re.search(r"as_of_([A-Za-z]+\d{4})", lien).group(1)
        return {"fichier": fichier, "publication": mois, "taille": len(contenu)}

    # --- Yahoo Finance ---
    def etf_parts(self, emetteurs: dict, depuis: str) -> dict:
        """Parts en circulation de GLD et IAU chez les émetteurs : {etf: {"serie": [(date, parts)], "source": …}}.
        SSGA (GLD) : fichier des VL quotidiennes, historique complet ; iShares (IAU) : parts du jour (l'historique est
        accumulé par l'agent). Yahoo Finance ne renvoie pas d'historique de parts pour ces deux fonds."""
        from ..pays.sources_flux import ISHARES, NAVIGATEUR, SSGA, lire_ishares, lire_ssga
        res, erreurs = {}, []
        for etf, em in emetteurs.items():
            try:
                if em["emetteur"] == "ssga":
                    r = lire_ssga(self.t.octets(SSGA + em["fichier"], entetes={"User-Agent": NAVIGATEUR}))
                    serie = [(h[0], float(h[1])) for h in r.get("historique") or [] if h[0] >= depuis and h[1]]
                    res[etf] = {"serie": serie or [(r["date"], r["parts"])], "source": "SSGA, fichier des VL quotidiennes"}
                elif em["emetteur"] == "ishares":
                    r = lire_ishares(self.t.texte(ISHARES + em["page"], entetes={"User-Agent": NAVIGATEUR}))
                    res[etf] = {"serie": [(r["date"], r["parts"])], "source": "iShares, page du fonds (parts du jour)"}
            except Exception as e:  # noqa: BLE001 — un émetteur en échec n'empêche pas l'autre
                erreurs.append(f"{etf} : {str(e)[:100]}")
                LOG.warning("Parts de %s indisponibles chez l'émetteur : %s", etf, str(e)[:120])
        if not res:
            raise ErreurSource("Émetteurs : aucune part d'ETF or reçue (" + " ; ".join(erreurs) + ")")
        return res

    def cours(self, symboles: list[str], aujourdhui: date) -> dict[str, Serie]:
        """Clôtures quotidiennes sur 6 ans, par lots de 50 symboles."""
        import time
        import warnings
        import yfinance as yf
        warnings.filterwarnings("ignore")
        res = {}
        for k in range(0, len(symboles), 50):
            lot = symboles[k:k + 50]
            try:
                brut = yf.download(lot, period="6y", interval="1d", progress=False, auto_adjust=True, threads=False)
                cl = brut["Close"]
                for s in lot:
                    col = cl[s] if hasattr(cl, "columns") and s in cl else (cl if len(lot) == 1 else None)
                    if col is None:
                        continue
                    col = col.dropna()
                    if len(col):
                        res[s] = [(d.strftime("%Y-%m-%d"), round(float(v), 4)) for d, v in col.items()]
            except Exception as e:  # noqa: BLE001
                LOG.warning("Cours Yahoo (lot %d) : %s", k // 50 + 1, str(e)[:160])
            time.sleep(1.0)
        if not res:
            raise ErreurSource("Yahoo Finance : aucun cours reçu")
        return res

    def rachats(self, tickers: list[str]) -> dict[str, dict]:
        """Sur les 4 derniers trimestres publiés : rachats d'actions (montant positif) et cash-flow disponible (devise des
        comptes) ; nombre d'actions ordinaires à la dernière date de bilan et un an plus tôt."""
        import time
        import yfinance as yf
        res = {}
        for t in tickers:
            try:
                tk = yf.Ticker(t)
                cf = tk.quarterly_cashflow
                if cf is None or cf.empty or "Repurchase Of Capital Stock" not in cf.index:
                    continue
                ligne = cf.loc["Repurchase Of Capital Stock"].dropna().sort_index(ascending=False)[:4]
                if len(ligne) < 2:
                    continue
                k = 4 / len(ligne)
                r = {"date": ligne.index[0].strftime("%Y-%m-%d"), "trimestres": int(len(ligne)),
                     "rachats_12m": round(-float(ligne.sum()) * k, 0)}
                if "Free Cash Flow" in cf.index:
                    fcf = cf.loc["Free Cash Flow"].dropna().sort_index(ascending=False)[:4]
                    if len(fcf) >= 2:
                        r["fcf_12m"] = round(float(fcf.sum()) * 4 / len(fcf), 0)
                bs = tk.quarterly_balance_sheet
                for nom in ("Ordinary Shares Number", "Share Issued"):
                    if bs is not None and not bs.empty and nom in bs.index:
                        a = bs.loc[nom].dropna().sort_index(ascending=False)
                        if len(a) >= 5 and float(a.iloc[4]) > 0:
                            r.update({"actions": float(a.iloc[0]), "actions_1an": float(a.iloc[4]), "date_actions": a.index[0].strftime("%Y-%m-%d")})
                            break
                res[t] = r
            except Exception as e:  # noqa: BLE001
                LOG.warning("Flux de trésorerie de %s indisponibles : %s", t, str(e)[:100])
            time.sleep(0.4)
        if not res and tickers:
            raise ErreurSource("Yahoo Finance : aucun rachat d'actions reçu")
        return res


class FournisseurTest:
    """Relit agents/anticipation/tests/donnees/ (données figées)."""

    def __init__(self, dossier: Path):
        self.dossier = Path(dossier)

    def _lire(self, nom: str):
        chemin = self.dossier / f"{nom}.json"
        if not chemin.exists():
            raise FileNotFoundError(f"Donnée de test absente : {chemin.name} (simulation d'une source en panne)")
        return json.loads(chemin.read_text(encoding="utf-8"))

    def fmi_or(self, zones, url, depuis):
        d = self._lire("fmi_or")
        return {k: [tuple(p) for p in d[k]] for k in zones if k in d}

    def wgc(self, page):
        return self._lire("wgc")

    def etf_parts(self, emetteurs, depuis):
        d = self._lire("etf_parts")
        return {s: {"serie": [tuple(p) for p in d[s]["serie"]], "source": d[s]["source"]} for s in emetteurs if s in d}

    def cours(self, symboles, aujourdhui):
        d = self._lire("cours")
        return {s: [tuple(p) for p in d[s]] for s in symboles if s in d}

    def rachats(self, tickers):
        d = self._lire("rachats")
        return {t: d[t] for t in tickers if t in d}


class Capture:
    """Enveloppe le fournisseur réel et enregistre chaque réponse (python -m agents.anticipation --capturer)."""

    def __init__(self, reel, dossier: Path):
        self.reel, self.dossier = reel, Path(dossier)
        self.dossier.mkdir(parents=True, exist_ok=True)

    def __getattr__(self, nom):
        methode = getattr(self.reel, nom)

        def appel(*args):
            res = methode(*args)
            (self.dossier / f"{nom}.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            return res
        return appel


def depuis_mois(aujourdhui: date, annees: int) -> str:
    return f"{aujourdhui.year - annees}-{aujourdhui.month:02d}"


def depuis_jour(aujourdhui: date, jours: int) -> str:
    return (aujourdhui - timedelta(days=jours)).isoformat()
