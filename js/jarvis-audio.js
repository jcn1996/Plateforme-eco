/* ==========================================================================
   Jarvis : sa propre voix.
   - enregistrements du briefing, fabriqués chaque matin (agents/jarvis/voix.py) et publiés sur la branche « jarvis-voix » ;
   - un son n'est joué que si son texte est EXACTEMENT celui du briefing affiché : jamais un ancien chiffre ;
   - niveau sonore réel, pour la lumière orange du visage.
   Les sons passent par un lecteur audio ordinaire, comme une vidéo : sur iPhone, Web Audio devient muet en mode
   silencieux et après l'usage du micro, sans le signaler.
   Les portefeuilles n'ont pas d'enregistrement : la voix du téléphone les lit.
   ========================================================================== */

import { sonMuet } from './jarvis-logique.js';

export const BASE_VOIX = 'https://raw.githubusercontent.com/jcn1996/Plateforme-eco/jarvis-voix/';

/** Découpe un texte en sous-titres et les place dans le temps : [{ texte, debut }] (secondes), selon leur longueur. */
export function sousTitres(texte, duree) {
  const morceaux = String(texte).split(/(?<=[.!?…])\s+/).filter(Boolean);
  const lignes = [];
  for (const m of morceaux) {
    const d = lignes[lignes.length - 1];
    // Une abréviation ou un fragment très court reste avec la phrase précédente
    if (d && (m.length < 12 || !/^[«\p{Lu}\d]/u.test(m))) lignes[lignes.length - 1] = `${d} ${m}`; else lignes.push(m);
  }
  const total = lignes.reduce((s, t) => s + t.length + 6, 0);
  let fait = 0;
  return lignes.map((t) => { const debut = (fait / total) * duree; fait += t.length + 6; return { texte: t, debut }; });
}

const PAS = 0.04; // secondes entre deux mesures de volume

/** Volume (0 à 1) toutes les 40 ms. */
export function enveloppe(echantillons, hz) {
  const n = Math.max(1, Math.round(hz * PAS)), e = [];
  for (let i = 0; i < echantillons.length; i += n) {
    const fin = Math.min(i + n, echantillons.length);
    let s = 0;
    for (let k = i; k < fin; k++) s += echantillons[k] ** 2;
    e.push(Math.min(1, Math.sqrt(s / (fin - i)) * 4.2));
  }
  return e;
}

/** Décode un son sans le jouer (16 kHz : assez pour mesurer et pour envoyer la voix). */
export function decoder(tampon, Hors = globalThis.OfflineAudioContext ?? globalThis.webkitOfflineAudioContext) {
  return new Promise((ok, ko) => { const p = new Hors(1, 1, 16000).decodeAudioData(tampon, ok, ko); p?.then?.(ok, ko); });
}

export class VoixJarvis {
  constructor({ Lecture = globalThis.Audio, charger = (u, o) => fetch(u, o), decode = decoder, adresse = (b) => URL.createObjectURL(b), liberer = (u) => URL.revokeObjectURL(u), base = BASE_VOIX } = {}) {
    Object.assign(this, { Lecture, charger, decode, adresse, liberer, base });
    this.sons = new Map(); // texte → son préparé
    this.courant = null;
  }

  #element() {
    if (!this.audio && this.Lecture) {
      this.audio = new this.Lecture();
      this.audio.setAttribute?.('playsinline', '');
      this.audio.preload = 'auto';
    }
    return this.audio ?? null;
  }

  /** À appeler dans le geste de l'utilisateur : l'iPhone autorise ensuite ce lecteur à jouer seul. */
  reveiller() {
    try {
      const a = this.#element();
      if (!a || this.courant) return;
      a.src = (this.muet ??= this.adresse(new Blob([sonMuet()], { type: 'audio/wav' })));
      a.play()?.catch?.(() => {});
    } catch { /* voix du téléphone */ }
  }

  /**
   * Pendant que la voix du téléphone parle : un son muet en boucle sur le lecteur déjà autorisé. Sans lui, l'iPhone
   * en mode silencieux coupe la voix du téléphone sans le signaler. S'arrête avec couper().
   */
  tenir() {
    try {
      const a = this.#element();
      if (!a || this.courant || this.tenu) return;
      a.onended = a.onerror = null;
      a.src = (this.muet ??= this.adresse(new Blob([sonMuet()], { type: 'audio/wav' })));
      a.loop = this.tenu = true;
      a.play()?.catch?.(() => {});
    } catch { /* la voix est tentée quand même */ }
  }

  /** Octets d'un son → son prêt à jouer. Sans décodage possible, il reste jouable (lumière simulée). */
  async preparerSon(octets, type) {
    const url = this.adresse(new Blob([octets], { type }));
    try {
      const b = await this.decode(octets.slice(0));
      return { url, duree: b.duration, volumes: enveloppe(b.getChannelData(0), b.sampleRate) };
    } catch { return { url, duree: 0, volumes: null }; }
  }

  /** Télécharge à l'avance les sons des textes demandés ; ceux qui manquent seront lus par le téléphone. */
  async preparer(textes) {
    try {
      if (!this.#element() || !textes.length) return 0;
      const r = await this.charger(`${this.base}index.json?t=${Math.floor(Date.now() / 60000)}`, { cache: 'no-store' });
      if (!r.ok) return 0;
      const clips = new Map(((await r.json())?.clips ?? []).filter((c) => /^[0-9a-f]{20}\.mp3$/.test(c?.fichier)).map((c) => [c.texte, c.fichier]));
      for (const [t, s] of this.sons) if (!textes.includes(t)) { this.sons.delete(t); if (s !== this.courant) this.liberer(s.url); }
      await Promise.all(textes.filter((t) => clips.has(t) && !this.sons.has(t)).map(async (t) => {
        try {
          const f = await this.charger(this.base + clips.get(t));
          if (f.ok) this.sons.set(t, await this.preparerSon(await f.arrayBuffer(), 'audio/mpeg'));
        } catch { /* ce son manquera : voix du téléphone */ }
      }));
      return this.sons.size;
    } catch { return 0; }
  }

  a(texte) { return this.sons.has(texte); }

  /**
   * Joue un texte enregistré ou un son préparé. Renvoie false si c'est impossible.
   * surEchec : le son a été refusé ou s'est arrêté sur une erreur.
   */
  jouer(son, { surLigne = () => {}, surFin = () => {}, surEchec = surFin, texte = typeof son === 'string' ? son : '' } = {}) {
    this.couper();
    const s = typeof son === 'string' ? this.sons.get(son) : son;
    const a = this.#element();
    if (!s || !a) return false;
    try {
      this.courant = s;
      let lignes = null, i = 0;
      const suivre = () => {
        const duree = s.duree || (Number.isFinite(a.duration) ? a.duration : 0);
        lignes ??= duree ? sousTitres(texte, duree) : null;
        if (!lignes && i === 0) { i = -1; surLigne(texte); }
        if (lignes && i < 0) i = 1;
        while (lignes && i < lignes.length && a.currentTime >= lignes[i].debut) surLigne(lignes[i++].texte);
      };
      const finir = (suite) => { if (this.courant === s) { this.couper(); suite(); } };
      a.onended = () => finir(surFin);
      a.onerror = () => finir(surEchec);
      a.src = s.url;
      a.play()?.catch?.((e) => { if (e?.name !== 'AbortError') finir(surEchec); });
      this.suivi = setInterval(suivre, 80);
      suivre();
      return true;
    } catch { this.couper(); return false; }
  }

  couper() {
    clearInterval(this.suivi);
    const a = this.audio;
    if (this.tenu) { this.tenu = a.loop = false; try { a.pause(); } catch { /* déjà fini */ } }
    if (!this.courant) return;
    this.courant = null;
    a.onended = a.onerror = null;
    try { a.pause(); } catch { /* déjà fini */ }
  }

  /** Secondes réellement jouées du son en cours : 0 s'il reste bloqué. */
  get avance() { return this.courant ? this.audio.currentTime : 0; }

  /** Niveau actuel de la voix, ou null si Jarvis ne joue pas de son mesuré. */
  lireNiveau() {
    const v = this.courant?.volumes;
    return v ? v[Math.floor(this.audio.currentTime / PAS)] ?? 0 : null;
  }
}
