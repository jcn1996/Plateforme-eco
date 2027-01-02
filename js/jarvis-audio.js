/* ==========================================================================
   Jarvis : sa propre voix.
   - enregistrements du briefing, fabriqués chaque matin (agents/jarvis/voix.py) et publiés sur la branche « jarvis-voix » ;
   - un son n'est joué que si son texte est EXACTEMENT celui du briefing affiché : jamais un ancien chiffre ;
   - niveau sonore réel, pour la lumière orange du visage.
   Les portefeuilles n'ont pas d'enregistrement : la voix du téléphone les lit.
   ========================================================================== */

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

/** Niveau (0 à 1) d'un bloc de sons centrés sur 128. */
export function niveau(octets) {
  let s = 0;
  for (const o of octets) s += ((o - 128) / 128) ** 2;
  return Math.min(1, Math.sqrt(s / octets.length) * 4.2);
}

export class VoixJarvis {
  constructor({ Contexte = globalThis.AudioContext ?? globalThis.webkitAudioContext, charger = (u, o) => fetch(u, o), base = BASE_VOIX } = {}) {
    Object.assign(this, { Contexte, charger, base });
    this.sons = new Map(); // texte → AudioBuffer
    this.source = null;
  }

  #contexte() {
    if (!this.ctx && this.Contexte) {
      this.ctx = new this.Contexte();
      this.analyse = this.ctx.createAnalyser();
      this.analyse.fftSize = 512;
      this.octets = new Uint8Array(this.analyse.fftSize);
      this.analyse.connect(this.ctx.destination);
    }
    return this.ctx ?? null;
  }

  /** À appeler dans le geste de l'utilisateur (exigé par l'iPhone). */
  reveiller() { try { this.#contexte()?.resume?.()?.catch?.(() => {}); } catch { /* sans Web Audio : voix du téléphone */ } }

  /** Télécharge à l'avance les sons des textes demandés ; ceux qui manquent seront lus par le téléphone. */
  async preparer(textes) {
    try {
      const ctx = this.#contexte();
      if (!ctx || !textes.length) return 0;
      const r = await this.charger(`${this.base}index.json?t=${Math.floor(Date.now() / 60000)}`, { cache: 'no-store' });
      if (!r.ok) return 0;
      const clips = new Map(((await r.json())?.clips ?? []).filter((c) => /^[0-9a-f]{20}\.mp3$/.test(c?.fichier)).map((c) => [c.texte, c.fichier]));
      for (const t of this.sons.keys()) if (!textes.includes(t)) this.sons.delete(t);
      await Promise.all(textes.filter((t) => clips.has(t) && !this.sons.has(t)).map(async (t) => {
        try {
          const f = await this.charger(this.base + clips.get(t));
          if (f.ok) this.sons.set(t, await this.decoder(await f.arrayBuffer()));
        } catch { /* ce son manquera : voix du téléphone */ }
      }));
      return this.sons.size;
    } catch { return 0; }
  }

  decoder(tampon) {
    return new Promise((ok, ko) => { const p = this.#contexte().decodeAudioData(tampon, ok, ko); p?.then?.(ok, ko); });
  }

  a(texte) { return this.sons.has(texte); }

  /** Joue un texte enregistré ou un son déjà décodé. Renvoie false si c'est impossible. */
  jouer(son, { surLigne = () => {}, surFin = () => {}, texte = typeof son === 'string' ? son : '' } = {}) {
    this.couper();
    const tampon = typeof son === 'string' ? this.sons.get(son) : son;
    const ctx = this.#contexte();
    if (!tampon || !ctx) return false;
    try {
      const s = ctx.createBufferSource();
      s.buffer = tampon;
      s.connect(this.analyse);
      const lignes = sousTitres(texte, tampon.duration);
      const debut = ctx.currentTime;
      let i = 0;
      const suivre = () => { while (i < lignes.length && ctx.currentTime - debut >= lignes[i].debut) surLigne(lignes[i++].texte); };
      this.suivi = setInterval(suivre, 80);
      s.onended = () => { if (this.source === s) { this.couper(); surFin(); } };
      this.source = s;
      s.start();
      suivre();
      return true;
    } catch { this.couper(); return false; }
  }

  couper() {
    clearInterval(this.suivi);
    const s = this.source;
    this.source = null;
    if (s) { s.onended = null; try { s.stop(); } catch { /* déjà fini */ } s.disconnect?.(); }
  }

  /** L'horloge du son avance-t-elle ? (iPhone : le son peut rester suspendu après un appel.) */
  get horloge() { return this.ctx?.currentTime ?? 0; }

  /** Niveau actuel de la voix, ou null si Jarvis ne joue pas de son. */
  lireNiveau() {
    if (!this.source) return null;
    this.analyse.getByteTimeDomainData(this.octets);
    return niveau(this.octets);
  }
}
