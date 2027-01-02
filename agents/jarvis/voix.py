"""
Voix de Jarvis : enregistre le briefing de data/jarvis_matin.json (un fichier par carte), pour la branche « jarvis-voix ».

- Voix de synthèse originale (elle n'imite personne) : agents/jarvis/voix/reference.*, modèle libre Qwen3-TTS (Apache 2.0), sur processeur.
- Un enregistrement est retrouvé par son TEXTE EXACT : si un chiffre change, l'ancien son n'est jamais joué, la voix du
  téléphone prend le relais en attendant le nouveau.
- Chaque enregistrement est réécouté par un logiciel de transcription ; s'il manque des mots ou un nombre, il est refait, puis abandonné.
- Parmi les essais fidèles, on garde celui dont la hauteur et l'expressivité sont les plus proches de la voix de référence :
  un essai monotone ou trop grave sonnerait « robot ».
- Les portefeuilles ne passent jamais ici.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import math
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from agents.commun.journal import journal
from agents.commun.sortie import lire_json

from .diction import a_dire, mots

LOG = journal("agent-jarvis-voix")
ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
REGLAGES = json.loads((ICI / "voix" / "reglages.json").read_text(encoding="utf-8"))
NOMBRES = {"virgule", "cent", "cents", "mille"} | set("un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize vingt trente quarante cinquante soixante".split())


def briefing_lu(data: Path) -> dict:
    """Briefing lu par l'accueil ; avant le tout premier briefing du matin, celui de data/jarvis.json."""
    return next(x for f in ("jarvis_matin.json", "jarvis.json") if (x := (lire_json(data / f) or {}).get("donnees")))


def textes(jarvis: dict, developpe: bool = True) -> list[str]:
    """Textes à enregistrer, tels que le téléphone les cherchera : l'introduction, un texte par carte, puis les phrases de « développe »."""
    return list(dict.fromkeys([f"Bonjour. {jarvis['intro']}", *[" ".join(c["voix"]) for c in jarvis["cartes"]], *[t for c in jarvis["cartes"] if developpe for t in c.get("developpe") or []]]))


def cle(texte: str, reglages: dict = REGLAGES) -> str:
    return hashlib.sha256(f"{reglages['version']}|{texte}".encode()).hexdigest()[:20]


def fidele(voulu: str, entendu: str, seuil: float) -> bool:
    """Le son dit-il bien le texte ? Presque les mêmes lettres, et les mêmes nombres."""
    a, b = mots(voulu), mots(entendu)
    nombres = lambda l: sorted(m.rstrip("s") for m in l if m in NOMBRES and m not in ("un", "cents"))
    # À l'oreille, un pluriel ou un « e » muet ne s'entend pas : comparaison lettre à lettre sans eux
    colle = lambda l: "".join(re.sub(r"e?[sxt]?$", "", m) if len(m) > 3 else m for m in l)
    return difflib.SequenceMatcher(None, colle(a), colle(b), autojunk=False).ratio() >= seuil and nombres(a) == nombres(b)


def debit(texte: str, duree: float) -> float:
    """Signes dits par seconde, nombres en toutes lettres : « 0,5 % » se dit « zéro virgule cinq pour cent »."""
    return len(a_dire(texte)) / duree


def ecart(mesure: tuple[float, float], reglages: dict = REGLAGES) -> float:
    """Écart à la voix de référence : 0 = dans la tolérance. `mesure` = (hauteur en Hz, variation en demi-tons)."""
    hauteur, variation = mesure
    trop = abs(12 * math.log2(max(hauteur, 1) / reglages["hauteur_hz"])) - reglages["ecart_demi_tons_max"]
    plat = reglages["variation_demi_tons_min"] - variation
    return max(0.0, trop) + max(0.0, plat)


def plan(jarvis: dict, ancien: dict, dossier: Path, developpe: bool = True) -> tuple[list[dict], list[str]]:
    """(enregistrements du jour, textes à fabriquer). Un son déjà fait est réutilisé."""
    clips, a_faire = [], []
    for t in textes(jarvis):
        connu = next((c for c in ancien.get("clips") or [] if c["texte"] == t and c["fichier"] == f"{cle(t)}.mp3" and (dossier / c["fichier"]).is_file()), None)
        if connu:
            clips.append(connu)
        elif developpe or t in textes(jarvis, False):
            a_faire.append(t)
    return clips, a_faire


def fabrique():  # pragma: no cover - modèles lourds, chargés seulement s'il y a du travail
    """Renvoie (dire(texte, graine) -> (son, fréquence), entendre(fichier) -> texte, mesurer(fichier) -> (hauteur, variation))."""
    import librosa
    import numpy as np
    import torch
    from faster_whisper import WhisperModel
    from qwen_tts import Qwen3TTSModel
    rapide = "avx512_bf16" in Path("/proc/cpuinfo").read_text()
    m = Qwen3TTSModel.from_pretrained(REGLAGES["modele"], revision=REGLAGES["revision"], device_map="cpu", dtype=torch.bfloat16 if rapide else torch.float32)
    amorce = m.create_voice_clone_prompt(ref_audio=str(ICI / "voix" / "reference.flac"), ref_text=(ICI / "voix" / "reference.txt").read_text(encoding="utf-8").strip(), x_vector_only_mode=False)
    oreille = WhisperModel("small", compute_type="int8")

    def dire(texte, graine):
        torch.manual_seed(graine)
        sons, hz = m.generate_voice_clone(text=a_dire(texte), language="French", voice_clone_prompt=amorce)
        return sons[0], hz

    def entendre(f):
        son, _ = librosa.load(str(f), sr=16000, mono=True)
        return " ".join(s.text for s in oreille.transcribe(son, language="fr", beam_size=5)[0])

    def mesurer(f):
        son, _ = librosa.load(str(f), sr=16000, mono=True)
        f0, voise, _ = librosa.pyin(son[:16000 * 8], fmin=60, fmax=300, sr=16000)
        f0 = f0[voise]
        return (float(np.median(f0)), float(12 * np.std(np.log2(f0)))) if len(f0) else (0.0, 0.0)

    return dire, entendre, mesurer


def encoder(son, hz, sortie: Path) -> None:  # pragma: no cover - ffmpeg
    """Niveau régulier, sans changer ni la vitesse ni le timbre (c'est ce qui rendait la voix robotique)."""
    import soundfile as sf
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        sf.write(f.name, son, hz)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f.name, "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "24000", "-ac", "1", "-b:a", "64k", str(sortie)], check=True)


def enregistrer(jarvis: dict, dossier: Path, outils=fabrique, encoder=encoder, reglages: dict = REGLAGES, developpe: bool = True) -> dict:
    dossier.mkdir(parents=True, exist_ok=True)
    ancien = lire_json(dossier / "index.json") or {}
    clips, a_faire = plan(jarvis, ancien, dossier, developpe)
    echecs = []
    if a_faire:
        dire, entendre, mesurer = outils()
        for t in a_faire:
            f, essai_f, meilleur = dossier / f"{cle(t)}.mp3", dossier / "essai.mp3", None
            for graine in reglages["graines"]:
                son, hz = dire(t, graine)
                duree = len(son) / hz
                encoder(son, hz, essai_f)
                entendu = entendre(essai_f)
                if duree > 1 and debit(t, duree) >= reglages["signes_par_seconde_min"] and fidele(t, entendu, reglages["fidelite_min"]):
                    m = mesurer(essai_f)
                    e = ecart(m, reglages)
                    LOG.info("Essai fidèle (%.1f s, %.0f Hz, variation %.1f, écart %.1f) : %s", duree, *m, e, t[:50])
                    if meilleur is None or e < meilleur[0]:
                        meilleur = (e, duree)
                        essai_f.replace(f)
                    if e < 1:  # au-delà d'un demi-ton hors tolérance seulement, un nouvel essai vaut son temps
                        break
                    continue
                LOG.warning("À refaire (%.1f s) : « %s » entendu « %s »", duree, t[:80], entendu[:120])
            essai_f.unlink(missing_ok=True)
            if meilleur:
                clips.append({"texte": t, "fichier": f.name, "duree": round(meilleur[1], 2)})
            else:
                echecs.append(t)
    ordre = {t: i for i, t in enumerate(textes(jarvis))}
    clips.sort(key=lambda c: ordre[c["texte"]])
    # Les sons du passage précédent restent un tour : un téléphone peut encore avoir l'ancien briefing
    veille = ancien.get("veille") or [] if ancien.get("date") == jarvis["date"] else [c["fichier"] for c in ancien.get("clips") or []]
    garder = {c["fichier"] for c in clips} | {c["fichier"] for c in ancien.get("clips") or []} | set(veille)
    for f in dossier.glob("*.mp3"):
        if f.name not in garder:
            f.unlink()
    index = {"genere_le": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "date": jarvis["date"], "version": reglages["version"], "clips": clips, "veille": veille, "echecs": len(echecs)}
    (dossier / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    LOG.info("Voix : %d enregistrement(s), %d fabriqué(s), %d abandonné(s)", len(clips), len(a_faire) - len(echecs), len(echecs))
    return index


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Voix de Jarvis")
    p.add_argument("--data", default=str(RACINE / "data"))
    p.add_argument("--sortie", required=True, help="dossier de la branche jarvis-voix")
    p.add_argument("--essentiel", action="store_true", help="le brief seul, sans les phrases de « développe »")
    a = p.parse_args(argv)
    enregistrer(briefing_lu(Path(a.data)), Path(a.sortie), developpe=not a.essentiel)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
