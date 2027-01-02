/* Conversation de Jarvis : calculs sans affichage (testés avec node --test). */

export const HZ = 16000;

/** AudioBuffer → WAV mono 16 kHz 16 bits (petit, accepté partout). */
export async function enWav(tampon, Hors = globalThis.OfflineAudioContext ?? globalThis.webkitOfflineAudioContext) {
  const h = new Hors(1, Math.max(1, Math.ceil(tampon.duration * HZ)), HZ);
  const s = h.createBufferSource();
  s.buffer = tampon;
  s.connect(h.destination);
  s.start();
  return wav((await h.startRendering()).getChannelData(0));
}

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
