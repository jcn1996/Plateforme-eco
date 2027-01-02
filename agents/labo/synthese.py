"""Page « Labo maths » : jauges des 5 grands actifs, phrase de synthèse, actifs les plus tendus, index de recherche (regles.md). Aucune IA."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from agents.commun.sortie import ecrire_json, enveloppe, lire_json

PRINCIPAUX = [("^GSPC", "S&P 500"), ("^NDX", "Nasdaq 100"), ("GC=F", "Or"), ("CL=F", "Pétrole"), ("BTC-USD", "Bitcoin")]
CALME, NORMAL, TENDU = "calme", "normal", "tendu"
FRAIS_J = 5        # grands actifs : mesurés chaque jour de Bourse
FRAIS_LISTE_J = 10  # entreprises : mesurées chaque semaine
TENDUS = 5


def etats(m: dict) -> dict:
    """État de chaque jauge. None : non mesurable."""
    t, v, e = m.get("tendance") or {}, (m.get("volatilite") or {}).get("rang_pct"), (m.get("exces") or {}).get("ecart_rang_pct")
    f = (t.get("6") or {}).get("force")
    return {"tendance": None if f is None else CALME if abs(f) < 0.5 else TENDU if abs(f) > 1.5 else NORMAL,
            "volatilite": None if v is None else CALME if v < 33 else TENDU if v > 80 else NORMAL,
            "exces": None if e is None else TENDU if e >= 95 or e <= 5 else CALME if 20 <= e <= 80 else NORMAL}


def _frais(m: dict, jour: str, limite: int) -> bool:
    return bool(m.get("date")) and 0 <= (date.fromisoformat(jour) - date.fromisoformat(m["date"])).days <= limite


def _raison(m: dict, e: dict) -> str | None:
    if e["volatilite"] == TENDU:
        return f"plus agité que {m['volatilite']['rang_pct']:.0f} % du temps"
    if e["exces"] == TENDU:
        return f"inhabituellement {'haut' if m['exces']['ecart_rang_pct'] >= 95 else 'bas'} face à sa moyenne"
    return None


def phrase(grands: list[dict]) -> tuple[str | None, str]:
    """État d'ensemble et phrase. La tendance seule ne rend pas un actif « tendu » : une hausse longue peut être tranquille."""
    mesures = [g for g in grands if g["mesure"]]
    if len(mesures) < 3:
        return None, "Mesures trop anciennes ou absentes : pas de synthèse aujourd'hui."
    tendus = [(g["nom"], r) for g in mesures if (r := _raison(g["mesure"], g["etats"]))]
    n = len(mesures)
    if len(tendus) * 2 > n:
        etat = TENDU
    elif not tendus and sum(g["etats"]["volatilite"] == CALME for g in mesures) * 2 > n:
        etat = CALME
    else:
        etat = NORMAL
    if not tendus:
        return etat, f"Marchés {'calmes' if etat == CALME else 'normaux'} : aucun des {n} grands actifs n'est tendu."
    detail = ", ".join(f"{nom} ({r})" for nom, r in tendus[:2]) + (f" et {len(tendus) - 2} autre{'s' if len(tendus) > 3 else ''}" if len(tendus) > 2 else "")
    return etat, f"Marchés {'tendus' if etat == TENDU else 'normaux'} : {len(tendus)} actif{'s' if len(tendus) > 1 else ''} tendu{'s' if len(tendus) > 1 else ''} sur {n}, {detail}."


def noms(data: Path) -> dict[str, tuple[str, str]]:
    """Symbole → (nom, type) de tout ce que le labo mesure."""
    d = lambda f: (lire_json(data / f) or {}).get("donnees")
    res = {e["ticker"]: (e.get("nom") or e["ticker"], "entreprise") for e in d("entreprises.json") or []}
    res |= {m["symbole"]: (m.get("nom") or m["symbole"], "matière première") for m in (d("matieres_premieres.json") or {}).get("matieres") or [] if m.get("symbole")}
    res |= {p["etf"]: (p.get("nom") or p["etf"], "pays") for p in d("pays.json") or [] if p.get("etf")}
    return res | {s: (n, "grand actif") for s, n in PRINCIPAUX}


def composer(data: Path, jour: str) -> tuple[dict, list]:
    tout = {}
    for f in sorted((data / "labo").glob("*.json")):
        if f.stem not in ("synthese", "index"):
            tout |= {s: (f.stem, m) for s, m in ((lire_json(f) or {}).get("donnees") or {}).items()}
    nom = noms(data)
    grands = []
    for s, n in PRINCIPAUX:
        m = tout.get(s, ("", {}))[1]
        m = m if _frais(m, jour, FRAIS_J) else None
        grands.append({"symbole": s, "nom": n, "mesure": m, "etats": etats(m) if m else None})
    etat, texte = phrase(grands)
    # Écart à la moyenne 200 jours dans les 5 % extrêmes de l'historique, classé par écart rapporté à l'agitation habituelle
    rangs = []
    for s, (fichier, m) in tout.items():
        e = m.get("exces") or {}
        if s in nom and _frais(m, jour, FRAIS_LISTE_J) and (m.get("fourchette") or {}).get("fiable") and e.get("ecart_rang_pct") is not None and e.get("ecart_force") is not None:
            rangs.append({"symbole": s, "nom": nom[s][0], "type": nom[s][1], "fichier": fichier, "date": m["date"], "ecart_pct": e["ecart_mm200_pct"], "rang_pct": e["ecart_rang_pct"], "force": e["ecart_force"]})

    def premiers(garde, sens):
        vus, res = set(), []
        for x in sorted((x for x in rangs if garde(x)), key=lambda x: (-sens * x["force"], x["symbole"])):
            if x["nom"] not in vus:  # une société cotée sur deux places ne compte qu'une fois
                vus.add(x["nom"])
                res.append(x)
        return res[:TENDUS]
    return ({"date": jour, "etat": etat, "phrase": texte, "grands": grands, "hausse": premiers(lambda x: x["rang_pct"] >= 95 and x["force"] > 0, 1),
             "baisse": premiers(lambda x: x["rang_pct"] <= 5 and x["force"] < 0, -1), "compares": len(rangs)},
            [[s, *nom[s], tout[s][0]] for s in sorted(tout) if s in nom])


def ecrire(data: Path, jour: str, version: str, modeles: dict | None = None, ecarts: dict | None = None) -> dict:
    synthese, index = composer(data, jour)
    # Modèles en échec : les derniers calculs restent, avec leur date (la page dit quand ils sont anciens)
    avant = (lire_json(data / "labo" / "synthese.json") or {}).get("donnees") or {}
    synthese["modeles"], synthese["ecarts"] = modeles or avant.get("modeles"), ecarts or avant.get("ecarts")
    for f, contenu in (("synthese", synthese), ("index", index)):
        chemin = data / "labo" / f"{f}.json"
        if (lire_json(chemin) or {}).get("donnees") != contenu:
            ecrire_json(chemin, enveloppe(contenu, "Yahoo Finance", version_agent=version, producteur="agent-labo"), compact=True)
    return synthese
