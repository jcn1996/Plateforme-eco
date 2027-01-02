"""
Le ton de Jarvis : des répliques ironiques choisies selon la situation du jour (fonctions pures, sans IA).

Règles : une réplique ne contient ni chiffre, ni information, ni conseil nouveau ; aucune sur l'actualité (souvent grave),
ni en cas de tension ou de crise. Même jour et même situation : même réplique (le briefing ne change pas au fil des passages).
"""
from __future__ import annotations

from datetime import date

REPLIQUES = {
    "accroche": ["J'ai lu tous les rapports à votre place. De rien.",
                 "Tous les agents ont parlé. J'ai gardé l'essentiel, et mon calme.",
                 "Installez-vous, je me suis occupé de la partie pénible.",
                 "Promis, je serai plus bref qu'un banquier central.",
                 "J'ai fait le tri. Il y en avait besoin.",
                 "Un café, et on regarde ça ensemble ? Enfin, surtout moi.",
                 "Les chiffres sont là. Le génie aussi, mais passons."],
    "sommet": ["Jolie vue. Regardez quand même où vous mettez les pieds.", "Tout le monde se croit brillant, ces jours-là."],
    "egratignure": ["Une égratignure.", "On s'en remettra."],
    "repli": ["Ça pique un peu.", "Rien qui mérite de renverser son café."],
    "correction": ["Oui, ça s'appelle une correction. Non, ce n'est pas la fin du monde.", "Les titres catastrophe arrivent toujours après. Comme d'habitude.",
                   "De quoi rendre certains génies soudain très discrets."],
    "baissier": ["Là, on range les blagues. Enfin, presque."],
    "pistes": ["Et croyez-moi, j'ai cherché.", "Je sais, j'aurais préféré être spectaculaire.", "Mon ego s'en remettra."],
    "rien": ["C'est frustrant, je sais. C'est aussi gratuit.", "Ne rien faire, c'est une compétence. Rare, d'ailleurs.", "L'impatience n'a jamais été une stratégie."],
    "unanime": ["Personne contre. Ça m'inquiéterait presque.", "L'unanimité, chez mes agents. Notez la date."],
    "calme": ["Presque trop calme.", "Profitez-en, ça ne dure jamais."],
    "vigilance": ["Rien d'alarmant, mais je garde un œil ouvert.", "On garde la ceinture attachée."],
    "fin": ["Voilà. Vous pouvez reprendre une vie normale.", "C'est tout. L'impatience n'a jamais été une stratégie.", "Fin du briefing. Essayez de ne rien casser d'ici demain.",
            "C'est tout pour moi. À vous de jouer, doucement."],
}


def replique(situation: str | None, jour: str) -> str | None:
    """Réplique du jour pour cette situation (rotation quotidienne), None si aucune ne convient."""
    liste = REPLIQUES.get(situation or "")
    return liste[(date.fromisoformat(jour[:10]).toordinal() + len(situation)) % len(liste)] if liste else None


def situation_baisse(baisse_pct: float) -> str:
    return "sommet" if baisse_pct >= 0 else "egratignure" if baisse_pct > -5 else "repli" if baisse_pct > -10 else "correction" if baisse_pct > -20 else "baissier"


def habiller(cartes: list[dict], jour: str) -> list[dict]:
    """Ajoute les répliques à la voix des cartes (d'après leur clé « humeur »), et le mot de la fin."""
    vues = set()
    res = []
    for c in cartes:
        h = c.get("humeur")
        r = replique(h, jour) if h not in vues else None
        vues.add(h)
        res.append({**{k: v for k, v in c.items() if k != "humeur"}, "voix": c["voix"] + ([r] if r else [])})
    grave = any(c.get("humeur") in ("tension", "crise", "baissier") for c in cartes)
    if res and res[-1].get("disponible") and not grave:
        res[-1]["voix"] = res[-1]["voix"] + [replique("fin", jour)]
    return res
