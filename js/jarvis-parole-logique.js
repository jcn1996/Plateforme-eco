/* Conversation de Jarvis : calculs sans affichage (testés avec node --test). */

export const HZ = 16000;

/**
 * Repère à l'oreille le début et la fin d'une prise de parole. `mesurer(volume, t)` (secondes) renvoie
 * 'debut', 'fin' ou null. Le bruit de fond est suivi en continu : rue ou salon, le seuil s'adapte.
 */
export class Oreille {
  constructor({ silence = 1.3, confirmation = 0.18, mini = 0.012, fond = null } = {}) {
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

/** Réponse découpée en phrases, pour la voix du téléphone. */
export const phrasesReponse = (t) => String(t).trim().split(/(?<=[.!?…])\s+/).filter(Boolean);
