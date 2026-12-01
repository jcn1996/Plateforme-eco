"""Génère les données de test figées de l'agent anticipation (tests/donnees/), déterministes et synthétiques :
python -m agents.anticipation.tests.generer_donnees

Chaque actif est construit pour illustrer un cas :
- AAA : longue baisse puis cours qui repasse au-dessus de sa MM200 (début de retournement), PER bas, BPA relevé → retenu ;
- BBB : forte hausse, note haute, cours plus de 20 % au-dessus de sa MM200 → « Étiré » ;
- CCC : cours environ 10 % sous sa MM200, BPA relevé de 6 % (8 analystes), rachats de plus de 5 % de la capitalisation
  payés par le cash-flow avec un nombre d'actions en baisse, 4 dirigeants distincts acheteurs → signal fort (3 familles) ;
- BBB : rachats et 2 super-investisseurs distincts (Howard Marks présent deux fois) mais cours « Étiré » → à surveiller ;
- ZZZ : 5 déclarations d'achat d'un seul dirigeant (nom écrit de deux façons) et rachats supérieurs au cash-flow
  disponible → aucun signal, deux candidats écartés ;
- SPY (États-Unis) : hausse modérée, note haute → « Bonne thèse, attendre un repli » ;
- EWQ (France) : indicateur avancé qui se retourne depuis un creux, PER sous la médiane ;
- HG=F (cuivre) : commerciaux au percentile 95, volatilité au plus bas et MM200 franchie depuis 3 séances (compression)
  → signal fort (2 familles) ;
- or : banques centrales acheteuses depuis 12 mois (Chine) et accélération (monde) ; ETF GLD et IAU de retour après
  décollecte → un seul signal « Or », isolé (à surveiller).
Le fichier wgc.json est volontairement absent (source refusée : simple information)."""
from __future__ import annotations

import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent / "donnees"
FIN = date(2026, 11, 27)


def jours_ouvres(n: int) -> list[str]:
    res, d = [], FIN
    while len(res) < n:
        if d.weekday() < 5:
            res.append(d.isoformat())
        d -= timedelta(days=1)
    return res[::-1]


def serie(valeurs: list[float]) -> list[list]:
    return [[d, round(v, 4)] for d, v in zip(jours_ouvres(len(valeurs)), valeurs)]


def marche(n: int, depart: float, derive: list[tuple[int, float]], vol: float, graine: int, calme: tuple[int, float] | None = None) -> list[float]:
    """Marche aléatoire : `derive` = [(séances, rendement quotidien moyen)] ; `calme` = (dernières séances, volatilité)."""
    rnd = random.Random(graine)
    v, res, i = depart, [], 0
    pentes = [mu for k, mu in derive for _ in range(k)]
    for i in range(n):
        s = calme[1] if calme and i >= n - calme[0] else vol
        v *= math.exp(pentes[min(i, len(pentes) - 1)] + rnd.gauss(0, s))
        res.append(v)
    return res


def ecrire(nom: str, objet) -> None:
    chemin = DOSSIER / nom
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(objet, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def env(donnees, source):
    return {"meta": {"version": 1, "genere_le": "2026-11-29T22:00:00Z", "source": source, "fictif": False}, "donnees": donnees}


def main() -> None:
    n = 1500
    aaa = marche(n, 100, [(1150, 0.0002), (300, -0.0016), (50, 0.0)], 0.012, 1)
    # Fin : remontée de 6 % sur 15 séances pour franchir la MM200 de peu
    for k in range(15):
        aaa[-15 + k] = aaa[-16] * (1 + 0.004 * (k + 1))
    bbb = marche(n, 50, [(1200, 0.0003), (300, 0.0025)], 0.011, 2)
    ccc = marche(n, 80, [(1300, 0.0003), (200, -0.0012)], 0.012, 3)
    mm_ccc = sum(ccc[-200:]) / 200  # fin : cours ramené à environ 10 % sous la MM200 (retard, pas chute)
    for k in range(20):
        ccc[-20 + k] = ccc[-21] + (0.89 * mm_ccc - ccc[-21]) * (k + 1) / 20
    # Tendance régulière (déterministe) : hausse de 0,12 % par séance sur les 200 dernières séances
    spy = [300 * math.exp(0.0002 * min(i, 1300) + 0.0012 * max(0, i - 1300)) * (1 + 0.005 * math.sin(i / 3)) for i in range(n)]
    ewq = marche(n, 30, [(1500, 0.0)], 0.010, 5)
    cuivre = marche(n, 4.0, [(1390, 0.0), (110, -0.0004)], 0.016, 6, calme=(110, 0.0025))
    for k in range(4):  # franchissement de la MM200 depuis 3 séances
        cuivre[-4 + k] = cuivre[-5] * 1.0
    mm = sum(cuivre[-204:-4]) / 200
    for k in range(4):
        cuivre[-4 + k] = mm * (0.995 if k == 0 else 1.01 + 0.001 * k)
    gc = marche(n, 1800, [(1500, 0.0004)], 0.009, 7)
    cours = {"AAA": serie(aaa), "BBB": serie(bbb), "CCC": serie(ccc), "SPY": serie(spy), "EWQ": serie(ewq), "HG=F": serie(cuivre), "GC=F": serie(gc)}
    ecrire("cours.json", cours)

    otp = 32150.7466
    monde, chine, v1, v2 = [], [], 1.10e9, 7.30e7
    mois = [f"{a}-{m:02d}" for a in (2024, 2025, 2026) for m in range(1, 13) if f"{a}-{m:02d}" <= "2026-10"]
    for i, m in enumerate(mois):
        v1 += (5 if i < len(mois) - 6 else 25) * otp  # accélération sur les 6 derniers mois
        v2 += (2 if i >= len(mois) - 12 else (-1 if i % 2 else 1)) * otp
        monde.append([m, round(v1)])
        chine.append([m, round(v2)])
    ecrire("fmi_or.json", {"monde": monde[:-1], "chine": chine})

    parts = {}
    for s, base in (("GLD", 2.6e8), ("IAU", 9.0e8)):
        pts, v = [], base
        for m in range(1, 36):
            a, mo = 2024 + (m - 1) // 12, (m - 1) % 12 + 1
            if f"{a}-{mo:02d}" > "2026-11":
                break
            v *= 1.01 if f"{a}-{mo:02d}" == "2026-11" else (0.985 if f"{a}-{mo:02d}" >= "2026-06" else 1.004)
            pts.append([f"{a}-{mo:02d}-20", round(v)])
        parts[s] = {"serie": pts, "source": "SSGA, fichier des VL quotidiennes" if s == "GLD" else "iShares, page du fonds (parts du jour)"}
    ecrire("etf_parts.json", parts)
    ecrire("rachats.json", {
        "CCC": {"date": "2026-09-30", "trimestres": 4, "rachats_12m": 3.5e8, "fcf_12m": 5.0e8, "actions": 1.0e8, "actions_1an": 1.05e8,
                "date_actions": "2026-09-30"},
        "BBB": {"date": "2026-09-30", "trimestres": 4, "rachats_12m": 1.2e9, "fcf_12m": 1.5e9, "actions": 1.0e8, "actions_1an": 1.04e8,
                "date_actions": "2026-09-30"}})

    # ---- fichiers des autres agents (dossier data/ de test)
    def pays(code, nom, etf, note, cli, valo, pente):
        return {"code": code, "nom": nom, "etf": etf, "note": note,
                "indicateurs": {"indicateur_avance": {"valeur": cli[-1][1], "date": cli[-1][0], "valeur_3_mois": cli[-4][1], "pente_3_mois": pente,
                                                      "precedent": {"valeur": cli[-2][1], "date": cli[-2][0]}},
                                "valorisation": {"valeur": valo, "per": 14.0 if valo < 0 else 24.0, "note": 70 if valo < 0 else 10}},
                "detail": {"flux_etrangers": {"note": 55}}, "precedent": {"note": note}}
    cli_fr = [["2026-04", 99.8], ["2026-05", 99.5], ["2026-06", 99.2], ["2026-07", 99.0], ["2026-08", 98.9], ["2026-09", 99.0], ["2026-10", 99.2]]
    cli_us = [["2026-04", 100.5], ["2026-05", 100.6], ["2026-06", 100.7], ["2026-07", 100.8], ["2026-08", 100.9], ["2026-09", 101.0], ["2026-10", 101.0]]
    ecrire("data/pays.json", env([pays("US", "États-Unis", "SPY", 70, cli_us, 40.0, 0.2), pays("FR", "France", "EWQ", 50, cli_fr, -12.0, 0.2)], "agent-pays"))

    semaines = [(FIN - timedelta(weeks=155 - k)).isoformat() for k in range(156)]
    hist_comm = [[d, -20000 + 200 * k] for k, d in enumerate(semaines)][-52:]

    def matiere(cle, nom, sym, note, commerciaux):
        return {"cle": cle, "nom": nom, "symbole": sym, "note": note, "famille": "metaux",
                "sous_notes": {"positionnement": {"percentile": 40.0, "commerciaux": commerciaux}, "stocks": {"note": 60}, "courbe": {"note": 50}}}
    ecrire("data/matieres_premieres.json", env({"matieres": [
        matiere("or", "Or", "GC=F", 45, None),
        matiere("cuivre", "Cuivre", "HG=F", 55, {"net": 11000.0, "percentile": 95.0, "date": "2026-11-24", "semaines": 156, "historique": hist_comm})]},
        "agent-matieres-premieres"))

    def ent(t, nom, note, prec):
        return {"ticker": t, "nom": nom, "pays": "US", "note": note, "precedent": {"note": prec}, "capitalisation_md": 4.0, "fiche": f"data/entreprises/fiches/{t}.json"}
    ecrire("data/entreprises.json", env([ent("AAA", "Alpha Industries", 62, 60), ent("BBB", "Bêta Logiciels", 82, 81), ent("CCC", "Gamma Santé", 55, 55),
                                         ent("ZZZ", "Zêta (non suivie)", 40, 40)], "agent-entreprises"))

    def dyn(actuel, j90):
        return {"analystes": {"estimations": {"0y": {"bpa": {"actuel": actuel, "90j": j90, "30j": j90}, "analystes": 8,
                                                     "revisions": {"hausse_30j": 5, "baisse_30j": 1}}}}}
    ecrire("data/entreprises/dynamique.json", {"meta": {}, "societes": {"AAA": dyn(5.25, 5.0), "BBB": dyn(3.0, 3.0), "CCC": dyn(4.25, 4.0), "ZZZ": dyn(1.0, 1.0)}})

    def comptes(t, prix, eps_par_an, actions=1.0e8, rachats=0.0, fcf=None, baisse=0.0):
        n = len(eps_par_an)
        annuel = [{"fin": f"{a}-12-31", "resultat_net": eps * actions, "ca": eps * actions * 8, "rachats": -rachats,
                   "actions": actions * (1 + baisse) ** (n - 1 - i), "fcf": fcf if fcf is not None else eps * actions}
                  for i, (a, eps) in enumerate(eps_par_an)]
        return {"ticker": t, "devise_cours": "USD", "devise_comptes": "USD", "centimes": 1.0, "actions": actions,
                "cours": [[FIN.isoformat(), prix, 0]], "annuel": annuel}
    ecrire("data/entreprises/comptes.json", {"meta": {}, "societes": {
        "AAA": comptes("AAA", aaa[-1], [(2020, 3.0), (2021, 3.3), (2022, 3.6), (2023, 4.0), (2024, 4.4), (2025, 4.9)]),
        "BBB": comptes("BBB", bbb[-1], [(2020, 1.0), (2021, 1.1), (2022, 1.2), (2023, 1.3), (2024, 1.4), (2025, 1.5)]),
        "CCC": comptes("CCC", ccc[-1], [(2020, 2.6), (2021, 2.9), (2022, 3.3), (2023, 3.7), (2024, 4.2), (2025, 4.8)], rachats=1.5e8, baisse=0.05),
        # ZZZ : rachats de 6 % de la capitalisation, mais supérieurs au cash-flow disponible (financés par la dette)
        "ZZZ": comptes("ZZZ", 20.0, [(2023, 1.0), (2024, 1.0), (2025, 1.0)], rachats=1.2e8, fcf=0.5e8, baisse=0.04)}})
    jours = ["2026-11-25", "2026-11-20", "2026-11-18", "2026-11-12", "2026-11-05"]
    achat = lambda t, nom, d: {"ticker": t, "declarant": nom, "date": d, "montant": 100000.0}  # noqa: E731
    ecrire("data/inities.json", env({
        "dirigeants": {"achats": [achat("CCC", "Delta Dora", "2026-11-26"), achat("ZZZ", "Foran Joseph", "2026-11-27"),
                                  achat("ZZZ", "FORAN JOSEPH", "2026-11-26")]},
        "societes": {
            "CCC": {"acheteurs_30j": 4, "score_achats": 80, "texte_achats": "4 achats sur le marché en 60 jours", "super_investisseurs": [],
                    "achats_recents": [achat("CCC", n, d) for n, d in (("Alpha Anne", jours[0]), ("BETA BRUNO", jours[1]), ("Bruno Beta", jours[2]),
                                                                        ("Gamma Gil", jours[3]))]},
            "AAA": {"acheteurs_30j": 0, "conviction": 40, "texte_conviction": "2 super-investisseurs",
                    "super_investisseurs": [{"cle": "a", "nom": "Investisseur A", "mouvement": "nouvelle"},
                                            {"cle": "b", "nom": "Investisseur B", "mouvement": "renforcement"}]},
            "BBB": {"acheteurs_30j": 0, "super_investisseurs": [{"cle": "marks", "nom": "Howard Marks", "mouvement": "nouvelle"},
                                                                {"cle": "marks", "nom": "Howard Marks", "mouvement": "nouvelle"},
                                                                {"cle": "klarman", "nom": "Seth Klarman", "mouvement": "renforcement"}]},
            # ZZZ : 5 déclarations, un seul dirigeant ; Howard Marks présent par deux fonds
            "ZZZ": {"acheteurs_30j": 5, "achats_recents": [achat("ZZZ", "Foran Joseph Wm", d) for d in jours],
                    "super_investisseurs": [{"cle": "marks", "nom": "Howard Marks", "mouvement": "nouvelle"},
                                            {"cle": "marks", "nom": "Howard Marks", "mouvement": "renforcement"}]}}},
        "agent-inities"))
    ecrire("data/donnees_alternatives.json", env({"pays": [{"code": "FR", "score": 58, "lecture": "accélération"}]}, "agent-donnees-alternatives"))
    ecrire("data/macro.json", env({"cycle": {"zones": []}}, "agent-macro"))
    ecrire("data/chef.json", env({"liste": {"lignes": [{"ticker": "BBB"}]}, "selections": {"entreprises": {"retenues": []}}}, "agent-chef"))
    # Historique propre de l'agent : indicateurs avancés des mois précédents (accumulés par les exécutions passées)
    for k, d in enumerate(("2026-11-02", "2026-11-09", "2026-11-16")):
        ecrire(f"data/historique/anticipation/{d}.json", {"meta": {}, "donnees": {
            "cli_pays": {"FR": dict(cli_fr[:4 + k]), "US": dict(cli_us[:4 + k])}, "per_pays": {"FR": 14.0, "US": 24.0}}})
    ecrire("surveillance.json", {"societes": [{"ticker": "AAA", "pays": "US"}, {"ticker": "CCC", "pays": "US"}]})


if __name__ == "__main__":
    main()
