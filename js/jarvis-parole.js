/* ==========================================================================
   Jarvis : conversation vocale. Toucher le micro, parler, retoucher : il répond à voix haute.
   La question (le son) part vers le relais puis Google ; aucune donnée de portefeuille n'est lue ni envoyée ici.
   ========================================================================== */

import { el } from './outils.js';
import { lirePreference, memoriserPreference } from './interface.js';
import { enWav, enBase64, nombresInconnus, phrasesReponse } from './jarvis-parole-logique.js';

const DUREE_MAX_MS = 30000;
const ATTENTE_VOIX_MS = 9000;
const CLE_CODE = 'jarvis-code';

let relais; // undefined : pas lu ; null : pas branché
export async function adresseRelais() {
  if (relais === undefined) {
    relais = await fetch('config/jarvis_relais.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((x) => (/^https:\/\/[a-z0-9.-]+\.workers\.dev$/.test(x?.url ?? '') ? x.url : null)).catch(() => undefined);
  }
  return relais ?? null;
}

/**
 * - scene() : état du visage ; voixJarvis : lecteur de sons (js/jarvis-audio.js) ;
 * - dire(phrases, fini) : voix du téléphone, en secours ; taire() ; session(type) : mode audio de l'iPhone.
 */
export function creerParole({ scene, voixJarvis, dire, taire, session }) {
  const historique = [];
  let etat = 'repos'; // repos, ecoute, reflexion, parole
  let enregistreur = null, flux = null, minuteur = null, jeton = 0, requete = null, contexte = null;

  const fil = el('div', { class: 'parole-fil', 'aria-live': 'polite' });
  const aide = el('p', { class: 'jarvis-avis' });
  const micro = el('button', { class: 'bouton bouton--accent parole-micro', type: 'button', onclick: () => toucher() });
  const champ = el('input', { class: 'parole-code', type: 'password', autocomplete: 'off', placeholder: 'Code personnel', 'aria-label': 'Code personnel' });
  const formulaire = el('form', { class: 'parole-form', hidden: true, onsubmit: (e) => { e.preventDefault(); if (champ.value.trim()) { memoriserPreference(CLE_CODE, champ.value.trim()); champ.value = ''; changer('repos'); } } },
    el('p', {}, 'Votre code personnel (une seule fois, gardé sur cet appareil) :'), champ, el('button', { class: 'bouton', type: 'submit' }, 'Valider'));
  const noeud = el('div', { class: 'parole' }, fil, formulaire, micro, aide);

  const code = () => lirePreference(CLE_CODE, '') || '';
  const TEXTES = {
    repos: ['🎙 Toucher pour parler', 'Votre question est envoyée à Google pour être comprise. Ne dictez rien de confidentiel : vos portefeuilles ne sont jamais envoyés.'],
    ecoute: ['■ J’ai fini de parler', 'Je vous écoute…'], reflexion: ['Annuler', 'Je réfléchis…'], parole: ['■ L’interrompre', ''],
  };
  const VISAGE = { repos: 'veille', ecoute: 'ecoute', reflexion: 'reflexion', parole: 'parole' };

  function changer(e, message) {
    etat = e;
    const sansCode = e === 'repos' && !code();
    formulaire.hidden = !sansCode;
    micro.hidden = sansCode;
    micro.textContent = TEXTES[e][0];
    micro.classList.toggle('est-ecoute', e === 'ecoute');
    aide.textContent = message ?? TEXTES[e][1];
    scene()?.definirEtatJarvis(VISAGE[e]);
  }

  function ajouter(qui, texte, note) {
    const p = el('p', { class: `parole-${qui}` }, el('span', { class: 'visuellement-cache' }, qui === 'moi' ? 'Vous : ' : 'Jarvis : '), texte, note ? el('small', {}, note) : null);
    fil.append(p);
    while (fil.children.length > 12) fil.firstChild.remove();
    p.scrollIntoView({ block: 'nearest' });
  }

  function couper() {
    jeton++;
    clearTimeout(minuteur);
    requete?.abort();
    requete = null;
    if (enregistreur?.state === 'recording') { enregistreur.onstop = null; enregistreur.stop(); }
    enregistreur = null;
    flux?.getTracks().forEach((t) => t.stop());
    flux = null;
    voixJarvis.couper();
    taire();
  }

  async function toucher() {
    if (etat === 'ecoute') { voixJarvis.reveiller(); if (enregistreur?.state === 'recording') enregistreur.stop(); else { couper(); changer('repos'); } return; }
    if (etat !== 'repos') { couper(); changer('repos'); return; }
    couper();
    const j = jeton;
    if (!navigator.mediaDevices?.getUserMedia || !globalThis.MediaRecorder) { changer('repos', 'Ce navigateur ne permet pas d’enregistrer la voix.'); return; }
    // Dans le geste : sons et voix autorisés pour la réponse
    voixJarvis.reveiller();
    dire([' '], () => {});
    session('play-and-record');
    changer('ecoute', 'Autorisez le micro si l’iPhone le demande…');
    try {
      const f = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      if (j !== jeton) { f.getTracks().forEach((t) => t.stop()); return; }
      flux = f;
      const morceaux = [];
      const e = enregistreur = new MediaRecorder(f);
      e.ondataavailable = (x) => { if (x.data?.size) morceaux.push(x.data); };
      e.onstop = () => {
        clearTimeout(minuteur);
        f.getTracks().forEach((t) => t.stop()); // le micro se coupe tout de suite
        if (j === jeton) envoyer(new Blob(morceaux, { type: e.mimeType }), j);
      };
      e.start();
      changer('ecoute');
      minuteur = setTimeout(() => e.state === 'recording' && e.stop(), DUREE_MAX_MS);
    } catch (x) {
      if (j === jeton) changer('repos', x?.name === 'NotAllowedError' ? 'Micro refusé : Réglages de l’iPhone → Safari → Microphone → Autoriser.' : 'Le micro n’a pas démarré. Réessayez.');
    }
  }

  async function poster(chemin, corps, signal) {
    const r = await fetch((await adresseRelais()) + chemin, { method: 'POST', signal, cache: 'no-store', credentials: 'omit', headers: { 'Content-Type': 'application/json', 'X-Jarvis-Code': encodeURIComponent(code()) }, body: JSON.stringify(corps) });
    const x = await r.json().catch(() => null);
    if (!r.ok) {
      if (r.status === 401) memoriserPreference(CLE_CODE, '');
      throw Object.assign(new Error(x?.erreur ?? 'Le relais n’a pas répondu. Réessayez.'), { pourMoi: true });
    }
    return x;
  }

  async function envoyer(blob, j) {
    session('playback');
    changer('reflexion');
    requete = new AbortController();
    const { signal } = requete;
    const delai = setTimeout(() => requete?.abort(), 45000);
    try {
      const audio = enBase64(await enWav(await voixJarvis.decoder(await blob.arrayBuffer())));
      if (j !== jeton) return;
      contexte ??= fetch('data/jarvis_contexte.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.text() : '')).catch(() => '');
      const x = await poster('/question', { audio, historique: historique.slice(-4) }, signal);
      if (j !== jeton) return;
      ajouter('moi', x.question || '(rien entendu)');
      const inconnus = nombresInconnus(x.reponse, `${await contexte} ${x.question} ${historique.map((h) => `${h.q} ${h.r}`).join(' ')}`);
      ajouter('lui', x.reponse, inconnus.length ? `À vérifier, absent des données des agents : ${inconnus.join(', ')}` : null);
      historique.push({ q: x.question ?? '', r: x.reponse });
      await parler(x.reponse, j, signal);
    } catch (e) {
      if (j === jeton) changer('repos', e.pourMoi ? e.message : e.name === 'AbortError' ? 'Trop long : réessayez.' : 'Pas de réponse : vérifiez la connexion, puis réessayez.');
    } finally { clearTimeout(delai); }
  }

  /** Voix de synthèse du relais si elle arrive vite, sinon voix du téléphone. */
  async function parler(texte, j, signal) {
    const fini = () => { if (j === jeton) changer('repos'); };
    let son = null;
    try {
      const attente = new Promise((_, ko) => { setTimeout(() => ko(new Error('lent')), ATTENTE_VOIX_MS); });
      const x = await Promise.race([poster('/voix', { texte }, signal), attente]);
      const data = (x?.steps ?? []).filter((s) => s.type === 'model_output').flatMap((s) => s.content ?? []).filter((c) => c.type === 'audio').pop()?.data;
      if (data) son = await voixJarvis.decoder(Uint8Array.from(atob(data), (c) => c.charCodeAt(0)).buffer);
    } catch { /* quota, lenteur : voix du téléphone */ }
    if (j !== jeton) return;
    changer('parole');
    const telephone = () => dire(phrasesReponse(texte), fini);
    voixJarvis.reveiller();
    const depart = voixJarvis.horloge;
    if (!son || !voixJarvis.jouer(son, { texte, surLigne: () => scene()?.accentuer(), surFin: fini })) { telephone(); return; }
    // Son resté suspendu (iPhone, après le micro) : la voix du téléphone prend le relais
    minuteur = setTimeout(() => { if (j === jeton && etat === 'parole' && voixJarvis.horloge - depart < 0.2) { voixJarvis.couper(); telephone(); } }, 2500);
  }

  return { noeud, ouvrir: () => changer('repos'), fermer: () => { couper(); fil.replaceChildren(); historique.length = 0; contexte = null; } };
}
