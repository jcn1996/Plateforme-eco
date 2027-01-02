/* ==========================================================================
   Jarvis : conversation vocale continue. On parle, il entend la fin de la phrase, répond à voix haute,
   puis écoute de nouveau, sans rien toucher.
   Le micro est coupé pendant qu'il réfléchit et qu'il parle : il ne s'entend pas lui-même, et l'iPhone
   garde le plein volume. La question (le son) part vers le relais puis Google ; rien n'est envoyé tant que
   personne ne parle, et aucune donnée de portefeuille n'est lue ni envoyée ici.
   ========================================================================== */

import { el } from './outils.js';
import { lirePreference, memoriserPreference } from './interface.js';
import { decoder } from './jarvis-audio.js';
import { Oreille, garder, wav, enBase64, nombresInconnus, phrasesReponse, demandeArret, FluxVoix, Decoupeur, origineReflexion, raisonEchec } from './jarvis-parole-logique.js';

const PAROLE_MAX_S = 30;
const SILENCE_MAX_S = 6; // personne ne parle : le micro se coupe
const ATTENTE_VOIX_MS = 7000; // premiers mots de la voix de synthèse ; au-delà, voix du téléphone
const SILENCE_RESEAU_MS = 8000;
const secondes = (ms) => `${(ms / 1000).toFixed(1).replace('.', ',')} s`;

/** Lit la suite d'un flux ; erreur si rien n'arrive à temps. */
function lireAvant(lecteur, ms) {
  let t;
  return Promise.race([lecteur.read(), new Promise((_, ko) => { t = setTimeout(() => { lecteur.cancel().catch(() => {}); ko(new Error('lent')); }, ms); })]).finally(() => clearTimeout(t));
}

const CLE_CODE = 'jarvis-code';
const RESUME = 'Touchez pour reprendre. Vos questions sont envoyées à Google : ne dictez rien de confidentiel. Vos portefeuilles ne sont jamais envoyés.';

let relais; // undefined : pas lu ; null : pas branché
export async function adresseRelais() {
  if (relais === undefined) {
    relais = await fetch('config/jarvis_relais.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((x) => (/^https:\/\/[a-z0-9.-]+\.workers\.dev$/.test(x?.url ?? '') ? x.url : null)).catch(() => undefined);
  }
  return relais ?? null;
}

/**
 * - scene() : état du visage ; voixJarvis : lecteur de sons (js/jarvis-audio.js) ;
 * - dire(phrases, fini, muet) : voix du téléphone, en secours ; taire() ; session(type) : mode audio de l'iPhone ;
 * - sansMicro(message) : micro refusé ou indisponible ; sansQuestion() : personne n'a parlé à la première écoute ;
 * - surMessage(texte, codeDemande) : ligne d'état, affichée même sans la transcription ;
 * - surReponse({ question, reponse }) : réponse reçue, avant la voix ; surVoix() : premiers mots prononcés ; surSilence() : tout est coupé.
 */
export function creerParole({ scene, voixJarvis, dire, taire, session, sansMicro, sansQuestion, surMessage = () => {}, surReponse = () => {}, surVoix = () => {}, surSilence = () => {} }) {
  const historique = [];
  let etat = 'repos'; // repos, ecoute, reflexion, parole
  let micro = null; // { flux, enregistreur, contexte, suivi, finir }
  let fondConnu = null, incompris = 0; // bruit ambiant gardé d'un tour à l'autre ; tours sans question
  let minuteur = null, jeton = 0, requete = null, contexte = null, veilleEcran = null;

  const fil = el('div', { class: 'parole-fil', 'aria-live': 'polite' });
  const aide = el('p', { class: 'jarvis-avis' });
  const bouton = el('button', { class: 'bouton bouton--accent parole-micro', type: 'button', onclick: () => toucher() });
  const champ = el('input', { class: 'parole-code', type: 'password', autocomplete: 'off', placeholder: 'Code personnel', 'aria-label': 'Code personnel' });
  const formulaire = el('form', { class: 'parole-form', hidden: true, onsubmit: (e) => { e.preventDefault(); if (champ.value.trim()) { memoriserPreference(CLE_CODE, champ.value.trim()); champ.value = ''; champ.blur(); commencer(); } } },
    el('p', {}, 'Votre code personnel (une seule fois, gardé sur cet appareil) :'), champ, el('button', { class: 'bouton', type: 'submit' }, 'Valider et parler'));
  const noeud = el('div', { class: 'parole' }, fil, formulaire, bouton, aide);

  const code = () => lirePreference(CLE_CODE, '') || '';
  const TEXTES = {
    repos: ['🎙 Parler', RESUME], ecoute: ['⏸ Pause', 'Je vous écoute, parlez…'],
    reflexion: ['Annuler', 'Je réfléchis…'], parole: ['■ Stop', 'Je vous écoute dès que j’ai fini.'],
  };
  const VISAGE = { repos: 'veille', ecoute: 'ecoute', reflexion: 'reflexion', parole: 'parole' };

  /** Ligne d'état ; `reserve` : chiffres de la réponse absents des données, à signaler même sans transcription. */
  let reserve = '';
  function annoncer(texte) { aide.textContent = texte; surMessage([reserve, texte].filter(Boolean).join(' '), !formulaire.hidden); }

  function changer(e, message) {
    if (e === 'ecoute' || e === 'reflexion') reserve = '';
    etat = e;
    const sansCode = e === 'repos' && !code();
    formulaire.hidden = !sansCode;
    bouton.hidden = sansCode;
    bouton.textContent = TEXTES[e][0];
    bouton.classList.toggle('est-ecoute', e === 'ecoute');
    annoncer(message ?? TEXTES[e][1]);
    scene()?.definirEtatJarvis(VISAGE[e]);
    if (e === 'repos') { veilleEcran?.release?.().catch?.(() => {}); veilleEcran = null; }
  }

  function ajouter(qui, texte, note) {
    const p = el('p', { class: `parole-${qui}` }, el('span', { class: 'visuellement-cache' }, qui === 'moi' ? 'Vous : ' : 'Jarvis : '), texte, note ? el('small', {}, note) : null);
    fil.append(p);
    while (fil.children.length > 20) fil.firstChild.remove();
    fil.scrollTop = p.offsetTop - fil.offsetTop; // début de la réponse en haut
  }

  function couperMicro() {
    const m = micro;
    micro = null;
    if (!m) return;
    clearInterval(m.suivi);
    if (m.enregistreur?.state === 'recording') { m.enregistreur.onstop = null; m.enregistreur.stop(); }
    m.flux?.getTracks().forEach((t) => t.stop());
    m.contexte?.close?.().catch?.(() => {});
  }

  function couper() {
    jeton++;
    clearTimeout(minuteur);
    requete?.abort();
    requete = null;
    couperMicro();
    voixJarvis.couper();
    taire();
    surSilence();
  }

  /** Toujours dans un geste : l'iPhone autorise alors les sons et la voix pour toute la conversation. */
  function commencer() {
    couper();
    if (!code()) { changer('repos'); return; }
    if (!navigator.mediaDevices?.getUserMedia || !globalThis.MediaRecorder) { sansMicro('Micro indisponible sur ce navigateur. Les raccourcis restent utilisables.'); return; }
    incompris = 0;
    session('playback');
    voixJarvis.reveiller();
    dire([' '], () => {});
    navigator.wakeLock?.request('screen').then((v) => { if (etat === 'repos') v.release(); else veilleEcran = v; }).catch(() => {});
    ecouter();
  }

  function toucher() {
    if (etat === 'repos') { commencer(); return; }
    if (etat === 'ecoute' && micro?.manuel) { micro.finir(); return; }
    arreter();
  }

  /** Silence immédiat : micro, réflexion et voix. Sans échange à l'écran, la conversation se referme. */
  function arreter() {
    couper();
    session('playback');
    if (!historique.length && !fil.children.length && code()) sansQuestion(); else changer('repos');
  }

  async function ecouter(message) {
    const j = jeton;
    session('play-and-record');
    changer('ecoute', message ?? (historique.length ? undefined : 'Autorisez le micro si l’iPhone le demande, puis parlez…'));
    let flux;
    try {
      flux = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    } catch (x) {
      if (j === jeton) { sansMicro(x?.name === 'NotAllowedError' ? 'Micro refusé. Pour parler à Jarvis : Réglages de l’iPhone → Safari → Microphone → Autoriser.' : 'Le micro n’a pas démarré. Les raccourcis restent utilisables.'); }
      return;
    }
    if (j !== jeton) { flux.getTracks().forEach((t) => t.stop()); return; }
    try {
      const morceaux = [], oreille = new Oreille({ fond: fondConnu });
      const enregistreur = new MediaRecorder(flux);
      const m = micro = { flux, enregistreur, manuel: false };
      let depart = performance.now(), debut = null;
      enregistreur.onstart = () => { depart = performance.now(); };
      enregistreur.ondataavailable = (x) => { if (x.data?.size) morceaux.push(x.data); };
      m.finir = () => {
        if (enregistreur.state !== 'recording') return;
        clearInterval(m.suivi);
        fondConnu = oreille.fond;
        enregistreur.onstop = () => {
          couperMicro();
          session('playback');
          if (j === jeton) envoyer(new Blob(morceaux, { type: enregistreur.mimeType }), m.manuel ? 0 : debut ?? 0, j);
        };
        enregistreur.stop();
        changer('reflexion');
      };
      flux.getAudioTracks()[0].onended = () => { if (micro === m) { couper(); changer('repos', 'Le micro a été coupé par l’iPhone. Touchez pour reprendre.'); } };
      enregistreur.start();
      changer('ecoute');

      // Volume du micro : entend le début et la fin de la parole
      const Contexte = globalThis.AudioContext ?? globalThis.webkitAudioContext;
      let analyse = null;
      try {
        m.contexte = new Contexte();
        m.contexte.resume?.().catch?.(() => {});
        analyse = m.contexte.createAnalyser();
        analyse.fftSize = 1024;
        m.contexte.createMediaStreamSource(flux).connect(analyse);
      } catch { /* mode manuel ci-dessous */ }
      const ondes = new Float32Array(1024);
      let entendu = false;
      m.suivi = setInterval(() => {
        const t = (performance.now() - depart) / 1000;
        let v = 0;
        if (analyse && m.contexte.state === 'running') {
          analyse.getFloatTimeDomainData(ondes);
          v = Math.sqrt(ondes.reduce((s, x) => s + x * x, 0) / ondes.length);
        }
        if (v > 0) entendu = true;
        // Aucun volume mesurable : on garde la parole au bouton plutôt que de ne jamais répondre
        if (!entendu && t > 2 && !m.manuel) { m.manuel = true; bouton.textContent = '■ J’ai fini de parler'; annoncer('Parlez, puis touchez Jarvis.'); }
        if (m.manuel) { if (t > PAROLE_MAX_S) m.finir(); return; }
        const signe = oreille.mesurer(v, t);
        if (signe === 'debut') { debut = oreille.debut; annoncer('Je vous entends…'); }
        if (signe === 'fin' || (oreille.parle && t - debut > PAROLE_MAX_S)) m.finir();
        else if (!oreille.parle && t > SILENCE_MAX_S) arreter();
      }, 50);
    } catch {
      couper();
      session('playback');
      changer('repos', 'L’enregistrement n’a pas démarré. Réessayez.');
    }
  }

  async function demander(chemin, corps, signal) {
    const r = await fetch((await adresseRelais()) + chemin, { method: 'POST', signal, cache: 'no-store', credentials: 'omit', headers: { 'Content-Type': 'application/json', 'X-Jarvis-Code': encodeURIComponent(code()) }, body: JSON.stringify(corps) });
    if (!r.ok) {
      const x = await r.json().catch(() => null);
      if (r.status === 401) memoriserPreference(CLE_CODE, '');
      throw Object.assign(new Error((x?.erreur ?? 'Le relais n’a pas répondu. Réessayez.') + raisonEchec(x)), { pourMoi: true });
    }
    return r;
  }

  async function envoyer(blob, debut, j) {
    const depart = performance.now();
    requete = new AbortController();
    const { signal } = requete;
    const delai = setTimeout(() => requete?.abort(), 45000);
    try {
      const son = await decoder(await blob.arrayBuffer());
      const audio = enBase64(wav(garder(son.getChannelData(0), debut, Infinity, son.sampleRate), son.sampleRate));
      if (j !== jeton) return;
      contexte ??= fetch('data/jarvis_contexte.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.text() : '')).catch(() => '');
      const x = await (await demander('/question', { audio, historique: historique.slice(-4) }, signal)).json();
      if (j !== jeton) return;
      if (!x.question?.trim()) { // bruit : il ne répond pas dans le vide
        if (++incompris >= 3) changer('repos', 'Trop de bruit pour vous comprendre. Touchez pour réessayer.'); else ecouter('Je n’ai pas compris. Redites-le-moi ?');
        return;
      }
      incompris = 0;
      ajouter('moi', x.question);
      if (demandeArret(x.question)) { changer('repos', 'À plus tard. ' + RESUME); return; }
      const inconnus = nombresInconnus(x.reponse, `${await contexte} ${x.question} ${historique.map((h) => `${h.q} ${h.r}`).join(' ')}`);
      reserve = inconnus.length ? `À vérifier, absent des données : ${inconnus.join(', ')}.` : '';
      ajouter('lui', x.reponse, inconnus.length ? `À vérifier, absent des données des agents : ${inconnus.join(', ')}` : null);
      historique.push({ q: x.question, r: x.reponse });
      surReponse({ question: x.question, reponse: x.reponse });
      clearTimeout(delai);
      const duree = performance.now() - depart;
      await parler(x.reponse, j, signal, secondes(duree) + origineReflexion(x, duree));
    } catch (e) {
      if (j === jeton) changer('repos', e.pourMoi ? e.message : e.name === 'AbortError' ? 'Trop long : réessayez.' : 'Pas de réponse : vérifiez la connexion, puis réessayez.');
    } finally { clearTimeout(delai); }
  }

  /**
   * Voix de synthèse du relais, jouée dès les premiers mots reçus ; trop lente ou refusée : voix du téléphone.
   * Puis retour à l'écoute.
   */
  async function parler(texte, j, signal, reflexion) {
    const debut = performance.now();
    const file = [];
    let joue = false, recu = false, parti = false, secours = false;
    const actif = () => j === jeton && !secours;
    const fini = () => { if (j === jeton) { clearTimeout(minuteur); minuteur = setTimeout(() => { if (j === jeton) ecouter(); }, 250); } };
    const telephone = (pourquoi) => {
      if (!actif()) return;
      secours = true;
      clearTimeout(minuteur);
      requete?.abort();
      voixJarvis.couper();
      changer('parole', `Voix du téléphone (${pourquoi}).`);
      if (!parti) surVoix();
      dire(phrasesReponse(texte), fini, () => { annoncer('L’iPhone bloque le son. Montez le volume et coupez le mode silencieux.'); });
    };
    const suivant = () => {
      if (!actif()) return;
      clearTimeout(minuteur);
      const son = file.shift();
      joue = Boolean(son);
      if (!son) { if (recu) fini(); return; } // sinon : la suite arrive
      if (!parti) {
        parti = true;
        changer('parole', `${TEXTES.parole[1]} (réflexion ${reflexion}, voix ${secondes(performance.now() - debut)})`);
        surVoix();
      }
      const libre = () => voixJarvis.liberer(son.url);
      if (!voixJarvis.jouer(son, { texte: '.', surLigne: () => scene()?.accentuer(), surFin: () => { libre(); suivant(); }, surEchec: () => { libre(); telephone('son refusé par l’appareil'); } })) { telephone('son illisible'); return; }
      minuteur = setTimeout(() => { if (voixJarvis.avance < 0.2) telephone('son bloqué'); }, 2500);
    };
    const ajouterSon = async (octets) => {
      const son = await voixJarvis.preparerSon(octets.buffer, 'audio/wav');
      if (!actif()) { voixJarvis.liberer(son.url); return; }
      file.push(son);
      if (!joue) suivant();
    };
    const attente = setTimeout(() => { if (!parti) telephone('voix de synthèse trop lente'); }, ATTENTE_VOIX_MS);
    try {
      const r = await demander('/voix', { texte, flux: true }, signal);
      if (/event-stream/.test(r.headers.get('Content-Type') ?? '') && r.body) {
        const lecteur = r.body.getReader(), lettres = new TextDecoder(), flux = new FluxVoix(), coupe = new Decoupeur();
        while (actif()) {
          const { done, value } = await lireAvant(lecteur, SILENCE_RESEAU_MS);
          if (done) break;
          coupe.ajouter(flux.lire(lettres.decode(value, { stream: true })));
          for (let m = coupe.prendre(); m; m = coupe.prendre()) await ajouterSon(wav(m, 24000));
          if (flux.erreur) throw new Error('flux');
        }
        coupe.ajouter(flux.lire('\n'));
        const m = actif() ? coupe.prendre(true) : null;
        if (m?.length) await ajouterSon(wav(m, 24000));
      } else {
        const x = await r.json();
        const data = (x?.steps ?? []).filter((s) => s.type === 'model_output').flatMap((s) => s.content ?? []).filter((c) => c.type === 'audio').pop()?.data;
        if (data) {
          const o = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
          // Son brut (sans en-tête) : rendu lisible par le téléphone
          await ajouterSon(o[0] === 0x52 && o[1] === 0x49 && o[2] === 0x46 && o[3] === 0x46 ? o : wav(Float32Array.from(new Int16Array(o.buffer, 0, o.length >> 1), (v) => v / 32768), 24000));
        }
      }
      recu = true;
      if (!parti) telephone('voix de synthèse vide');
      else if (!joue && actif()) fini();
    } catch (e) {
      // Coupure en cours de route : le téléphone relit la réponse depuis le début
      telephone(e.pourMoi ? e.message : parti ? 'la connexion a coupé' : 'voix de synthèse indisponible');
    } finally { clearTimeout(attente); }
  }

  return {
    noeud,
    /** Ouvre et écoute aussitôt (appelé dans le geste). */
    ouvrir: () => commencer(),
    /** Visage touché pendant la conversation : stop, ou nouvelle écoute si Jarvis est au repos. */
    toucherVisage: () => { if (etat === 'repos') commencer(); else if (etat === 'ecoute' && micro?.manuel) micro.finir(); else arreter(); },
    fermer: () => { couper(); changer('repos'); fil.replaceChildren(); historique.length = 0; contexte = null; },
  };
}
