"""
Taux directeurs de la BRI (WS_CBPOL) : l'API d'abord ; si elle ne répond pas, le fichier complet que la BRI publie
elle-même (mêmes données, autre adresse). Renvoie du CSV au format de l'API (REF_AREA, TIME_PERIOD, OBS_VALUE).
"""
from __future__ import annotations

import csv
import io
import logging
import zipfile

from .telechargement import ErreurSource

LOG = logging.getLogger("bri")
API = "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/{cle}"
FICHIER = "https://data.bis.org/static/bulk/WS_CBPOL_csv_flat.zip"


def extraire(archive: bytes, frequence: str, codes: list[str], debut: str) -> str:
    """Lignes utiles du fichier complet (« D: Daily », « US: United States »…), au format de l'API."""
    voulus, sortie = set(codes), io.StringIO()
    w = csv.writer(sortie)
    w.writerow(["REF_AREA", "TIME_PERIOD", "OBS_VALUE"])
    with zipfile.ZipFile(io.BytesIO(archive)) as z, z.open(z.namelist()[0]) as f:
        lecteur = csv.reader(io.TextIOWrapper(f, "utf-8"))
        rang = {titre.split(":")[0]: i for i, titre in enumerate(next(lecteur))}
        freq, zone, periode, valeur = (rang[c] for c in ("FREQ", "REF_AREA", "TIME_PERIOD", "OBS_VALUE"))
        n = 0
        for l in lecteur:
            if l[freq].split(":")[0] == frequence and l[periode] >= debut and l[zone].split(":")[0] in voulus and l[valeur] not in ("", "NaN"):
                w.writerow([l[zone].split(":")[0], l[periode], l[valeur]])
                n += 1
    if not n:
        raise ErreurSource("BRI, fichier complet : aucune donnée pour les pays demandés")
    return sortie.getvalue()


def taux_directeurs(t, frequence: str, codes: list[str], debut: str) -> str:
    """`t` : Telechargeur ; `frequence` : D (quotidien) ou M (mensuel) ; `debut` : AAAA-MM ou AAAA-MM-JJ."""
    try:
        return t.texte(API.format(cle=f"{frequence}." + "+".join(codes)), params={"startPeriod": debut, "format": "csv"})
    except Exception as e:  # noqa: BLE001
        LOG.warning("API de la BRI indisponible (%s) : lecture du fichier complet", str(e)[-60:])
        try:
            return extraire(t.octets(FICHIER), frequence, codes, debut)
        except Exception as e2:  # noqa: BLE001
            raise ErreurSource(f"{e} ; fichier complet : {e2}") from e2
