"""
Registre des sociétés proposées à l'achat (data/registre.json), sans IA. Lecture seule : ne change ni les signaux, ni les sélections, ni le trader démo.

- Entrent : les actions que Jarvis recommande (« Achat envisageable », « Piste à étudier ») et les sociétés de l'écran « Signaux d'achat forts ».
  « Attendre un repli » n'est pas une proposition d'achat.
- Une ligne par société, datée du premier jour. Jamais effacée : une société retirée reste, et sa performance continue d'être mesurée.
  Reproposée moins de REPRISE_J jours après son retrait : même ligne ; au-delà : nouvelle ligne.
- Départ : clôture de la première séance APRÈS la détection (un cours qu'on pouvait obtenir). Dernier cours : dernière séance terminée.
- Performance en euros, dividendes compris, face au S&P 500 (fonds SPY) mesuré en euros aux mêmes dates. Ni frais, ni impôt.
- Cours introuvable : la dernière mesure est gardée avec sa date ; jamais mesurée : « pas encore de cours ».
"""
from __future__ import annotations

from datetime import date, timedelta

from .conseils import OUVERTS

INDICE, INDICE_NOM = "SPY", "S&P 500 (fonds SPY)"
REPRISE_J = 30
ECRAN_FRAIS_J = 4  # un écran « Signaux d'achat forts » plus ancien ne fait ni entrer ni sortir personne
RECUL_MIN = {"n": 20, "jours": 90}  # en dessous : trop tôt pour juger
CENTIEMES = {(".L", "GBP"), (".JO", "ZAR"), (".TA", "ILS")}  # Yahoo cote ces places en centièmes de la monnaie


def cours_yahoo(symboles: list[str]) -> dict:
    from agents.entreprises.comptes import Yahoo
    return Yahoo().cours_groupes(sorted(set(symboles)), periode="5y")


def proposees(conseils: dict, ecran: dict, lire_fiche, jour: str) -> tuple[dict, set]:
    """Sociétés proposées aujourd'hui {symbole: …} et origines lisibles (une origine illisible ne retire personne)."""
    res, lisibles = {}, set()

    def ajouter(symbole, origine, nom, motif, **k):
        x = res.setdefault(symbole, {"nom": nom, "origines": [], "motif": motif, **k})
        x["origines"].append(origine)

    if isinstance(conseils.get("actions"), list):
        lisibles.add("jarvis")
        for a in conseils["actions"]:
            if a.get("action") in OUVERTS and a.get("symbole"):
                ajouter(a["symbole"], "jarvis", a["nom"], (a.get("pour") or [""])[0], devise=a.get("devise"), avis=f"{a['action']}, confiance {a.get('confiance')}")
    if ecran.get("date") and 0 <= (date.fromisoformat(jour) - date.fromisoformat(ecran["date"])).days <= ECRAN_FRAIS_J:
        lisibles.add("signaux-forts")
        for l in ecran.get("lignes") or []:
            if l.get("type") == "entreprise" and l.get("symbole"):
                ajouter(l["symbole"], "signaux-forts", l["nom"], l.get("verdict") or "", devise=(lire_fiche(l.get("ticker") or l["symbole"]) or {}).get("devise_cours"))
    return res, lisibles


def inscrire(lignes: list[dict], du_jour: dict, lisibles: set, jour: str) -> int:
    """Entrées, retraits et retours du jour. Modifie `lignes` ; renvoie le nombre d'entrées."""
    derniere = {l["symbole"]: l for l in lignes}
    n = 0
    for symbole, x in du_jour.items():
        l = derniere.get(symbole)
        if l is None or (l["retrait"] and (date.fromisoformat(jour) - date.fromisoformat(l["retrait"])).days > REPRISE_J):
            lignes.append({"id": f"{symbole}:{jour}", "symbole": symbole, "detection": jour, "retrait": None, "retours": 0, "mesure": None, "au_retrait": None, **x})
            n += 1
            continue
        if l["retrait"]:
            l["retours"] += l["retrait"] != jour  # retirée puis reproposée le même jour : rien ne s'est passé
            l["retrait"] = l["au_retrait"] = None
        l["origines"] = sorted({*l["origines"], *x["origines"]})
        l["devise"] = l.get("devise") or x.get("devise")
        if x.get("avis"):
            l["avis"] = x["avis"]
    for l in lignes:
        if not l["retrait"] and l["symbole"] not in du_jour and set(l["origines"]) <= lisibles:
            l["retrait"] = jour
    return n


def _le(serie: list, jour: str) -> float | None:
    """Dernier cours connu ce jour-là (7 jours au plus)."""
    p = [x for x in serie if x[0] <= jour][-1:]
    return p[0][1] if p and (date.fromisoformat(jour) - date.fromisoformat(p[0][0])).days <= 7 else None


def _change(devise: str | None) -> str | None:
    return None if not devise or devise == "EUR" else f"EUR{devise}=X"


def mesurer(l: dict, series: dict, apres: str, fin: str) -> dict | None:
    """Performance en euros entre la première clôture après `apres` et la dernière jusqu'à `fin`, et celle du S&P 500 aux mêmes dates."""
    s = [x for x in series.get(l["symbole"]) or [] if x[1] and x[0] <= fin]
    # Historique qui ne remonte pas jusqu'au départ : le premier cours serait trop tardif
    if not l.get("devise") or not s or s[0][0] > apres:
        return None
    apres_ = [x for x in s if x[0] > apres]
    if not apres_:
        return None
    (d0, p0), (d1, p1) = apres_[0][:2], apres_[-1][:2]
    change, usd, indice = series.get(_change(l["devise"])) or [], series.get("EURUSD=X") or [], series.get(INDICE) or []
    c0, c1 = (1, 1) if l["devise"] == "EUR" else (_le(change, d0), _le(change, d1))
    i0, i1, u0, u1 = _le(indice, d0), _le(indice, d1), _le(usd, d0), _le(usd, d1)
    if not all((c0, c1, i0, i1, u0, u1)):
        return None
    unite = 100 if ("." + l["symbole"].rpartition(".")[2], l["devise"]) in CENTIEMES else 1
    perf, ref = ((p1 / c1) / (p0 / c0) - 1) * 100, ((i1 / u1) / (i0 / u0) - 1) * 100
    return {"depart": d0, "cours_depart": round(p0 / unite, 4), "date": d1, "cours": round(p1 / unite, 4), "perf_eur": round(perf, 1), "perf_locale": round((p1 / p0 - 1) * 100, 1),
            "sp500": round(ref, 1), "ecart": round(perf - ref, 1)}


def bilan(lignes: list[dict], jour: str) -> dict:
    """Toutes les sociétés mesurées, retirées comprises, même poids pour chacune."""
    m = [l for l in lignes if l["mesure"] and l["mesure"]["date"] > l["mesure"]["depart"]]
    res = {"societes": len(lignes), "en_cours": sum(not l["retrait"] for l in lignes), "mesurees": len(m), "indice": INDICE_NOM}
    if not m:
        return {**res, "trop_tot": True}
    moyenne = lambda k: round(sum(l["mesure"][k] for l in m) / len(m), 1)
    jours = sorted((date.fromisoformat(l["mesure"]["date"]) - date.fromisoformat(l["mesure"]["depart"])).days for l in m)
    return {**res, "perf_moyenne": moyenne("perf_eur"), "sp500_moyen": moyenne("sp500"), "ecart_moyen": moyenne("ecart"), "gagnantes": sum(l["mesure"]["perf_eur"] > 0 for l in m),
            "battent_indice": sum(l["mesure"]["ecart"] > 0 for l in m), "jours_median": jours[len(jours) // 2],
            "trop_tot": len(m) < RECUL_MIN["n"] or jours[len(jours) // 2] < RECUL_MIN["jours"]}


def executer(precedent: dict, conseils: dict, ecran: dict, lire_fiche, jour: str, cours=None) -> tuple[dict, str | None]:
    """Nouveau contenu du registre et erreur éventuelle des cours (le registre est tenu même sans cours)."""
    lignes = [dict(l) for l in precedent.get("lignes") or []]
    inscrire(lignes, *proposees(conseils, ecran, lire_fiche, jour), jour)
    hier, erreur = (date.fromisoformat(jour) - timedelta(days=1)).isoformat(), None  # la séance du jour n'est pas terminée partout
    if cours and lignes:
        try:
            series = cours(sorted({l["symbole"] for l in lignes} | {c for l in lignes if (c := _change(l.get("devise")))} | {INDICE, "EURUSD=X"}))
            for l in lignes:
                l["mesure"] = mesurer(l, series, l["detection"], hier) or l["mesure"]
                if l["retrait"] and not l["au_retrait"] and l["mesure"]:
                    sortie = next((x[0] for x in series.get(l["symbole"]) or [] if l["retrait"] < x[0] <= hier), None)
                    l["au_retrait"] = mesurer(l, series, l["detection"], sortie) if sortie else None
            if not any(series.values()):
                erreur = "aucun cours reçu"
        except Exception as e:  # noqa: BLE001 — Yahoo indisponible : mesures précédentes gardées
            erreur = f"{type(e).__name__} : {str(e)[:120]}"
    lignes.sort(key=lambda l: (l["detection"], l["symbole"]), reverse=True)
    return {"date": jour, "bilan": bilan(lignes, jour), "lignes": lignes,
            "regle": "Départ : clôture de la première séance après la détection. Performance en euros, dividendes compris, sans frais ni impôt. Aucune société n'est effacée."}, erreur
