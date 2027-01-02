/* Conversation de Jarvis : calculs sans affichage (testés avec node --test). */

export const HZ = 16000;

/**
 * Repère à l'oreille le début et la fin d'une prise de parole. `mesurer(volume, t)` (secondes) renvoie
 * 'debut', 'fin' ou null. Le bruit de fond est suivi en continu : rue ou salon, le seuil s'adapte.
 */
export class Oreille {
  constructor({ silence = 0.9, confirmation = 0.18, mini = 0.012, fond = null } = {}) {
    Object.assign(this, { silence, confirmation, mini, fond, parle: false, depuis: null, dernier: null });
  }

  mesurer(volume, t) {
    this.fond ??= Math.min(volume, this.mini);
    const seuil = Math.max(this.mini, this.fond * 3);
    const fort = volume > (this.parle ? seuil * 0.6 : seuil);
    if (!fort) this.fond += (volume - this.fond) * 0.05;
    else this.fond *= 1.002; // un bruit qui s'installe (ventilateur) finit par être ignoré
    if (fort) {
      this.depuis ??= t;
      this.dernier = t;
      if (!this.parle && t - this.depuis >= this.confirmation) { this.parle = true; this.debut = this.depuis; return 'debut'; }
    } else if (!this.parle) {
      if (this.dernier == null || t - this.dernier > 0.12) this.depuis = null;
    } else if (t - this.dernier >= this.silence) {
      this.parle = false;
      this.depuis = null;
      return 'fin';
    }
    return null;
  }
}

/** Garde la parole seule : le silence d'attente n'est pas envoyé. */
export function garder(echantillons, debut, fin = Infinity, hz = HZ) {
  return echantillons.subarray(Math.max(0, Math.floor((debut - 0.5) * hz)), Math.min(echantillons.length, fin === Infinity ? echantillons.length : Math.ceil((fin + 0.3) * hz)));
}

/** Ordre dit pendant le brief : 'passe', 'developpe', 'stop' ou null. */
export function ordreBrief(t) {
  const n = String(t).toLowerCase().replace(/[.,!?…]+/g, '').replace(/\s+/g, ' ').trim().replace(/^(ok |allez )?jarvis /, '').replace(/ (jarvis|s[’' ]il (te|vous) pla[iî]t|merci)$/, '');
  if (/^(passe|passez|suivant|la suite|passe (à )?la suite|passe au suivant)$/.test(n)) return 'passe';
  if (/^(d[ée]velopp(e|es|er|ez)|d[ée]taille|plus de d[ée]tails?|dis-m[’' ]en plus)$/.test(n)) return 'developpe';
  return demandeArret(n) ? 'stop' : null;
}

/** « Stop », « au revoir »… : Jarvis cesse d'écouter. */
export const demandeArret = (t) => /^(ok |merci |bon |allez )*(jarvis )?(stop|arr[êe]te(-toi)?|au revoir|c[’']est tout|c[’']est bon merci|bonne (nuit|soir[ée]e|journ[ée]e)|[àa] plus( tard)?|tais-toi)( merci)?( jarvis)?$/i.test(String(t).replace(/[.,!?…]+/g, '').replace(/\s+/g, ' ').trim());

export function wav(echantillons, hz = HZ) {
  const n = echantillons.length, o = new Uint8Array(44 + n * 2), v = new DataView(o.buffer);
  const t = (p, x) => [...x].forEach((c, i) => { o[p + i] = c.charCodeAt(0); });
  t(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); t(8, 'WAVEfmt '); v.setUint32(16, 16, true);
  v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, hz, true); v.setUint32(28, hz * 2, true);
  v.setUint16(32, 2, true); v.setUint16(34, 16, true); t(36, 'data'); v.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, echantillons[i])) * 32767, true);
  return o;
}

export function enBase64(octets) {
  let s = '';
  for (let i = 0; i < octets.length; i += 8192) s += String.fromCharCode(...octets.subarray(i, i + 8192));
  return btoa(s);
}

const NOMBRE = /\d{1,3}(?:[ \u202f\u00a0]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?/g;
const lire = (t) => Number(t.replace(/[ \u202f\u00a0]/g, '').replace(',', '.'));
const decimales = (t) => (/[.,](\d+)$/.exec(t)?.[1].length ?? 0);

/** Nombres de la réponse introuvables dans les données, même arrondis (les entiers jusqu'à 12 sont ignorés : « 3 idées »). */
export function nombresInconnus(reponse, donnees) {
  if (!donnees?.trim()) return [];
  const connus = (donnees.match(NOMBRE) ?? []).map((t) => Math.abs(lire(t)));
  return [...new Set(reponse.match(NOMBRE) ?? [])].filter((t) => {
    const x = lire(t), d = decimales(t);
    return !(d === 0 && x <= 12) && !connus.some((c) => Math.abs(c - x) < 0.5 * 10 ** -d + 1e-9);
  });
}

/** D'où vient le temps de réflexion : modèle qui a répondu et, si c'était long, sort des autres essais. */
export function origineReflexion(x, ms) {
  if (!x?.modele) return '';
  const nom = (m) => String(m).replace(/^(?:gemini|claude)-/, '');
  const autres = ms > 6000 ? (x.essais ?? []).filter((e) => e.modele !== x.modele).map((e) => `${nom(e.modele)} : ${e.statut}`) : [];
  return ` par ${[nom(x.modele), ...autres].join(' ; ')}`;
}

/** Pourquoi aucun modèle n'a répondu : dernier code d'erreur de chacun. */
export function raisonEchec(x) {
  const m = new Map((x?.essais ?? []).map((e) => [String(e.modele).replace(/^gemini-/, ''), e.statut]));
  return m.size ? ` (${[...m].map(([nom, statut]) => `${nom} : ${statut}`).join(' ; ')})` : '';
}

export const dollars = (v, d = 4) => `${v.toFixed(d).replace('.', ',')} $`;
/** « Haiku · 0,0003 $ · aujourd'hui 0,0120 $ » : qui a répondu et ce que cela a coûté. */
export function ligneCout(fin) {
  if (!fin?.modele) return '';
  const nom = fin.modele === 'script' ? 'Sans IA' : /haiku/.test(fin.modele) ? 'Haiku' : /sonnet/.test(fin.modele) ? 'Sonnet' : 'Gemini';
  return [nom, fin.reprise ? 'réponse réutilisée' : null, dollars(fin.cout ?? 0), fin.depense == null ? null : `aujourd’hui ${dollars(fin.depense)}`].filter(Boolean).join(' · ');
}

/** Réponse découpée en phrases, pour la voix du téléphone. */
export const phrasesReponse = (t) => String(t).trim().split(/(?<=[.!?…])\s+/).filter(Boolean);

/** Événements d'une réponse en continu : un objet par ligne « data: ». */
export async function* evenements(lecteur) {
  const lettres = new TextDecoder();
  let reste = '';
  for (;;) {
    const { done, value } = await lecteur.read();
    const lignes = (reste + (done ? '\n' : lettres.decode(value, { stream: true }))).split('\n');
    reste = lignes.pop();
    for (const l of lignes) if (l.startsWith('data:')) { try { yield JSON.parse(l.slice(5)); } catch { /* ligne abîmée */ } }
    if (done) return;
  }
}

/**
 * Réponse qui arrive petit à petit, découpée pour la voix. Chaque segment est une demande de voix, et leur nombre gratuit est limité :
 * - réponse terminée peu après sa première phrase (`patience` ms) : un seul segment ;
 * - sinon la première phrase part seule, puis tout le reste d'un bloc (par paquets de MAX_SEGMENT signes pour un long développement).
 */
const MAX_SEGMENT = 850; // le relais coupe au-delà de 900

export class TexteContinu {
  constructor({ patience = 600 } = {}) { this.patience = patience; this.texte = ''; this.pris = 0; this.fini = false; this.segments = []; this.eveil = () => {}; }

  ajouter(t) { this.texte += t; this.eveil(); }
  finir() { this.fini = true; this.eveil(); }

  pret() {
    const reste = this.texte.slice(this.pris);
    if (this.fini && reste.length <= MAX_SEGMENT) return reste.length;
    const fins = [...reste.matchAll(/[.!?…]\s+(?=\S)/g)].map((m) => m.index + m[0].length).filter((n) => n > 15); // « Oui. » seul : trop court
    if (!this.pris && !this.fini) return fins[0] ?? 0;
    return reste.length > MAX_SEGMENT ? fins.filter((n) => n <= MAX_SEGMENT).at(-1) ?? MAX_SEGMENT : 0; // la suite : d'un bloc
  }

  /** Segment n° i, dès qu'il est prêt ; null après le dernier. Plusieurs lecteurs peuvent demander le même. */
  segment(i) {
    return (this.segments[i] ??= (async () => {
      if (i) await this.segments[i - 1];
      while (!this.pret() && !this.fini) await new Promise((ok) => { this.eveil = ok; });
      if (!i && !this.fini) { // presque finie ? un seul segment
        const limite = Date.now() + this.patience;
        while (!this.fini && Date.now() < limite) await new Promise((ok) => { this.eveil = ok; setTimeout(ok, limite - Date.now()); });
      }
      const t = this.texte.slice(this.pris, this.pris += this.pret()).trim();
      return t || null;
    })());
  }
}

/** Flux SSE de la voix : extrait le son (PCM 16 bits) des morceaux de texte reçus, même coupés n'importe où. */
export class FluxVoix {
  constructor() { this.reste = ''; this.impair = new Uint8Array(0); this.debut = true; this.erreur = false; }

  /** Renvoie les échantillons (−1 à 1) nouvellement reçus. */
  lire(texte) {
    const lignes = (this.reste + texte).split(/\r?\n/);
    this.reste = lignes.pop();
    const sons = [];
    for (const l of lignes) {
      if (!l.startsWith('data:')) continue;
      let x;
      try { x = JSON.parse(l.slice(5)); } catch { continue; } // « [DONE] »
      if (x?.event_type === 'error' || x?.error) this.erreur = true;
      if (x?.delta?.type === 'audio' && typeof x.delta.data === 'string') sons.push(Uint8Array.from(atob(x.delta.data), (c) => c.charCodeAt(0)));
    }
    let o = new Uint8Array(this.impair.length + sons.reduce((s, b) => s + b.length, 0));
    o.set(this.impair);
    let p = this.impair.length;
    for (const b of sons) { o.set(b, p); p += b.length; }
    if (this.debut && o.length >= 4) { this.debut = false; if (String.fromCharCode(...o.subarray(0, 4)) === 'RIFF') o = o.slice(44); }
    const n = o.length >> 1, v = new DataView(o.buffer, o.byteOffset);
    this.impair = o.slice(n * 2);
    return Float32Array.from({ length: n }, (_, i) => v.getInt16(i * 2, true) / 32768);
  }
}

/**
 * Coupe la voix reçue en morceaux à jouer l'un après l'autre, toujours au milieu d'un silence : l'enchaînement ne s'entend pas.
 * Le premier part au plus tôt ; les suivants sont les plus longs possible.
 */
export class Decoupeur {
  constructor({ hz = 24000, premier = 0.8, suivants = 2, silence = 0.12, seuil = 0.012 } = {}) {
    Object.assign(this, { hz, premier, suivants, silence, seuil, tampon: new Float32Array(0), coupes: 0 });
  }

  ajouter(s) { const t = new Float32Array(this.tampon.length + s.length); t.set(this.tampon); t.set(s, this.tampon.length); this.tampon = t; }

  /** Morceau prêt, ou null s'il faut attendre ; `fin` : tout ce qui reste. */
  prendre(fin = false) {
    let coupe = fin ? this.tampon.length : 0;
    const pas = Math.round(this.hz * 0.02), voulu = Math.ceil(this.silence / 0.02);
    for (let i = Math.round((this.coupes ? this.suivants : this.premier) * this.hz), calme = 0; !fin && i + pas <= this.tampon.length; i += pas) {
      let s = 0;
      for (let k = i; k < i + pas; k++) s += this.tampon[k] ** 2;
      calme = Math.sqrt(s / pas) < this.seuil ? calme + 1 : 0;
      if (calme >= voulu) { coupe = i + pas - Math.round((voulu * pas) / 2); if (!this.coupes) break; }
    }
    if (!coupe) return null;
    const m = this.tampon.slice(0, coupe);
    this.tampon = this.tampon.slice(coupe);
    this.coupes++;
    return m;
  }
}
