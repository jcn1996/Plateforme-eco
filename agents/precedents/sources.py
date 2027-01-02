"""Données gratuites : Yahoo Finance (yfinance), FRED (fournisseur de l'agent macro), composition du S&P 500 (agent entreprises)."""
from __future__ import annotations

import json
import warnings
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from ..commun.telechargement import ErreurSource

NEW_YORK = ZoneInfo("America/New_York")
RACINE = Path(__file__).resolve().parents[2]


def seances_finies(s, maintenant: datetime):
    """Retire la séance en cours à New York : son cours n'est pas une clôture."""
    ny = maintenant.astimezone(NEW_YORK)
    fin = pd.Timestamp(ny.date())
    return s[s.index <= fin] if ny.time() >= time(16, 30) else s[s.index < fin]


class FournisseurReel:
    def __init__(self, cache: Path, maintenant: datetime):
        from ..macro.sources import FournisseurReel as Macro
        self.macro = Macro(cache)
        self.maintenant = maintenant
        warnings.filterwarnings("ignore")

    def indice(self, symbole: str, minimum: int) -> pd.Series:
        import yfinance as yf
        s = yf.Ticker(symbole).history(start="1900-01-01", auto_adjust=False)["Close"].dropna()
        s.index = pd.DatetimeIndex([d.date() for d in s.index])
        s = seances_finies(s[~s.index.duplicated(keep="last")], self.maintenant)
        if len(s) < minimum:  # un historique tronqué fausserait les comptages
            raise ErreurSource(f"{symbole} : historique trop court ({len(s)} séances)")
        return s

    def panier(self, symboles: list[str], depuis: str, ajuste: bool) -> pd.DataFrame:
        """Clôtures de plusieurs titres, par lots."""
        import yfinance as yf
        lots = []
        for k in range(0, len(symboles), 100):
            d = yf.download(symboles[k:k + 100], start=depuis, auto_adjust=ajuste, progress=False, threads=True, group_by="column")
            if len(d):
                lots.append(d["Close"])
        if not lots:
            raise ErreurSource("Yahoo Finance : aucun cours")
        t = pd.concat(lots, axis=1).dropna(axis=1, how="all")
        t.index = pd.DatetimeIndex(t.index).tz_localize(None).normalize()
        return seances_finies(t.sort_index(), self.maintenant)

    def membres_sp500(self) -> list[str]:
        from ..entreprises.univers import Composition
        config = json.loads((RACINE / "agents" / "entreprises" / "config.json").read_text(encoding="utf-8"))
        res = sorted({x["ticker"] for x in Composition(self.macro.t, config).etf_ishares("IVV", "US")})
        if not 450 <= len(res) <= 550:
            raise ErreurSource(f"composition du S&P 500 : {len(res)} titres")
        return res

    def fred(self, serie: str, depuis: str = "1900-01-01") -> pd.Series:
        points, _ = self.macro.fred(serie, depuis)
        return pd.Series([v for _, v in points], index=pd.DatetimeIndex([d for d, _ in points]), dtype=float)
