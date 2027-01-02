"""Texte prêt à être dit par la voix de Jarvis : nombres, signes et abréviations en toutes lettres (fonctions pures)."""
from __future__ import annotations

import re
import unicodedata

UNITES = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf"]
DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def entier(n: int) -> str:
    """Nombre entier en lettres (jusqu'aux milliards)."""
    if n < 20:
        return UNITES[n]
    if n < 70:
        d, u = divmod(n, 10)
        return DIZAINES[d] + ("" if not u else " et un" if u == 1 else f"-{UNITES[u]}")
    if n < 80:
        return "soixante et onze" if n == 71 else f"soixante-{UNITES[n - 60]}"
    if n < 100:
        return "quatre-vingts" if n == 80 else f"quatre-vingt-{UNITES[n - 80]}"
    if n < 1000:
        c, r = divmod(n, 100)
        return ("cent" if c == 1 else f"{UNITES[c]} cent" + ("" if r else "s")) + (f" {entier(r)}" if r else "")
    for base, nom in ((10 ** 9, "milliard"), (10 ** 6, "million")):
        if n >= base:
            q, r = divmod(n, base)
            return f"{entier(q)} {nom}{'s' if q > 1 else ''}" + (f" {entier(r)}" if r else "")
    q, r = divmod(n, 1000)
    tete = "mille" if q == 1 else f"{re.sub(r'(cent|vingt)s$', r'\1', entier(q))} mille"
    return tete + (f" {entier(r)}" if r else "")


def _nombre(m: re.Match) -> str:
    ent, dec = m.group(1).replace(" ", ""), m.group(2)
    if not dec or not dec.strip("0"):
        return entier(int(ent))
    zeros = len(dec) - len(dec.lstrip("0"))
    return f"{entier(int(ent))} virgule {'zéro ' * zeros}{entier(int(dec.lstrip('0')))}"


def a_dire(texte: str) -> str:
    t = unicodedata.normalize("NFC", texte).replace("\u202f", " ").replace("\u00a0", " ")
    for a, b in ((r"S&P", "S et P"), (r"\b1er\b", "premier"), (r"[−-](?=\d)", "moins "), (r"\+(?=\d)", "plus "), (r"(\d)\s*/\s*(?=\d)", r"\1 sur "), (r"\s*%", " pour cent"),
                 (r"\s*\(([^)]*)\)", r", \1,"), (r"[«»\"]", ""), (r"\s—\s", ", ")):
        t = re.sub(a, b, t)
    t = re.sub(r"(?<!\w)(\d{1,3}(?: \d{3})+|\d+)(?:,(\d+))?(?!\w)", _nombre, t)
    t = re.sub(r",\s*([,.;!?])", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


def mots(texte: str) -> list[str]:
    """Mots comparables (sans accents, nombres en lettres), pour vérifier ce que la voix a réellement dit."""
    t = unicodedata.normalize("NFD", a_dire(texte).lower())
    return re.findall(r"[a-z]+", "".join(c for c in t if not unicodedata.combining(c)))
