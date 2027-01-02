/* ==========================================================================
   Jarvis : conversation vocale continue. On parle, il entend la fin de la phrase, répond à voix haute,
   puis écoute de nouveau, sans rien toucher.
   Le micro est coupé pendant qu'il réfléchit et qu'il parle : il ne s'entend pas lui-même, et l'iPhone
   garde le plein volume. Sur ordinateur, il entend quand même « ouvre… » et « stop » pendant qu'il parle.
   La question (le son) part vers le relais, qui la fait transcrire par Google ; rien n'est envoyé tant que personne ne parle.
   Ordres d'ouverture et questions personnelles : traités sur l'appareil (`surLocal`), sans réponse de l'IA, et jamais gardés
   dans l'historique transmis. Aucune donnée de portefeuille n'est envoyée ici.
   ========================================================================== */

import { el } from './outils.js';
import { lirePreference, memoriserPreference } from './interface.js';
import { decoder } from './jarvis-audio.js';
import { cibleOrdre, rubriquePrivee } from './menu-index.js';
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
const RESUME = 'Touchez pour reprendre. Ce que vous dites est envoyé à Google pour être transcrit : ne dictez rien de confidentiel. Vos portefeuilles ne sont jamais envoyés.';
const ORDRES_MAX = 3; // phrases écoutées pendant une réponse
const iOS = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);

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
 * - surLocal(question) : promesse de { ouvert } (écran ouvert), de { voix: [phrases] } (réponse calculée sur l'appareil), ou null (à l'IA de répondre) ;
 * - surReponse({ question, reponse, rubriques, sources }) : réponse reçue, avant la voix ; surVoix() : premiers mots prononcés ; surSilence() : tout est coupé.
 */
export function creerParole({ scene, voixJarvis, dire, taire, session, sansMicro, sansQuestion, surMessage = () => {}, surLocal = async () => null, surReponse = () => {}, surVoix = () => {}, surSilence = () => {} }) {
  const historique = [];
  let etat = 'repos'; // repos, ecoute, reflexion, parole
  let micro = null; // { flux, enregistreur, contexte, suivi, finir }
  let fondConnu = null, incompris = 0; // bruit ambiant gardé d'un tour à l'autre ; tours sans question
  let minuteur = null, jeton = 0, requete = null, veilleEcran = null, ecrit = false; // `ecrit` : question tapée, le micro ne se rouvre pas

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
    reflexion: ['Annuler', 'Je réfléchis…'], parole: ['■ Stop', 'Touchez-moi pour me couper la parole.'],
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
    ecrit = false;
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
    // Verrou : même après une erreur ailleurs, une question personnelle ne part pas
    if (chemin === '/question' && [corps.texte, ...(corps.historique ?? []).map((h) => h.q)].some((t) => t && rubriquePrivee(t, []))) throw Object.assign(new Error('Question personnelle : rien n’a été envoyé.'), { pourMoi: true });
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
      await traiter({ audio }, j, depart, signal, delai);
    } catch (e) { echouer(e, j); } finally { clearTimeout(delai); }
  }

  function echouer(e, j) {
    if (j === jeton) changer('repos', e.pourMoi ? e.message : e.name === 'AbortError' ? 'Trop long : réessayez.' : 'Pas de réponse : vérifiez la connexion, puis réessayez.');
  }

  /** Question tapée. Un ordre d'ouverture n'interrompt pas Jarvis ; il ne passe par aucun serveur, comme une question personnelle. */
  async function demanderTexte(texte) {
    const local = await surLocal(texte);
    if (local?.ouvert) { ajouter('moi', texte); if (etat === 'repos') annoncer(`Voici : ${local.ouvert}.`); return; }
    couper();
    const j = jeton;
    ecrit = true;
    session('playback');
    voixJarvis.reveiller();
    dire([' '], () => {});
    if (local) { ajouter('moi', texte); direLocal(local, j); return; }
    if (!code()) { changer('repos'); return; }
    changer('reflexion');
    requete = new AbortController();
    const { signal } = requete, delai = setTimeout(() => requete?.abort(), 45000);
    try { await traiter({ texte, sansOrdre: true }, j, performance.now(), signal, delai); } catch (e) { echouer(e, j); } finally { clearTimeout(delai); }
  }

  /** Réponse calculée sur l'appareil : voix du téléphone, rien dans l'historique transmis. */
  function direLocal(local, j) {
    ajouter('lui', local.voix.join(' '), 'Calculé sur cet appareil, rien n’a été envoyé.');
    changer('parole', local.voix.join(' '));
    taire();
    dire(local.voix, () => { if (j === jeton) reprendre(); }, () => {}, true);
  }

  /** Après une réponse : nouvelle écoute, sauf si la question était tapée. */
  function reprendre(message) { if (ecrit) changer('repos', message); else ecouter(message); }

  async function traiter(corps, j, depart, signal, delai) {
      const passe = historique.slice(-4);
      let x = await (await demander('/question', { ...corps, historique: passe }, signal)).json();
      if (j !== jeton) return;
      if (!x.question?.trim()) { // bruit : il ne répond pas dans le vide
        if (++incompris >= 3) changer('repos', 'Trop de bruit pour vous comprendre. Touchez pour réessayer.'); else ecouter('Je n’ai pas compris. Redites-le-moi ?');
        return;
      }
      incompris = 0;
      ajouter('moi', x.question);
      if (demandeArret(x.question)) { changer('repos', 'À plus tard. ' + RESUME); return; }
      if (x.locale) {
        const local = await surLocal(x.question);
        if (j !== jeton) return;
        if (local?.ouvert) { reprendre(`Voici : ${local.ouvert}. Autre chose ?`); return; }
        if (local) { direLocal(local, j); return; }
        x = { ...x, ...await (await demander('/question', { texte: x.question, sansOrdre: true, historique: passe }, signal)).json() }; // rien à ouvrir à ce nom
        if (j !== jeton) return;
      }
      const sources = await lireResumes(x.rubriques);
      if (j !== jeton) return;
      const inconnus = nombresInconnus(x.reponse, `${sources} ${x.question} ${historique.map((h) => `${h.q} ${h.r}`).join(' ')}`);
      reserve = inconnus.length ? `À vérifier, absent des données : ${inconnus.join(', ')}.` : '';
      ajouter('lui', x.reponse, inconnus.length ? `À vérifier, absent des données des agents : ${inconnus.join(', ')}` : null);
      historique.push({ q: x.question, r: x.reponse });
      surReponse({ question: x.question, reponse: x.reponse, rubriques: x.rubriques ?? [], sources });
      clearTimeout(delai);
      const duree = performance.now() - depart;
      await parler(x.reponse, j, signal, secondes(duree) + origineReflexion(x, duree));
  }

  /** Résumés publics dont la réponse est tirée, relus ici pour vérifier les chiffres cités. */
  const lireResumes = (ids) => Promise.all((ids ?? []).filter((i) => /^[a-z0-9-]+$/.test(i)).map((i) => fetch(`data/jarvis/${i}.json`).then((r) => (r.ok ? r.text() : '')).catch(() => ''))).then((t) => t.join(' '));

  /**
   * Ordinateur : pendant qu'il parle, une phrase dite par-dessus est transcrite ; seuls « ouvre… » et « stop » ont un effet
   * (sa propre voix, captée par le micro, ne déclenche donc rien). Pas sur iPhone : ouvrir le micro y baisse le volume.
   */
  async function surveiller(j) {
    if (ecrit || iOS()) return;
    const la = () => j === jeton && etat === 'parole';
    let flux, contexte, suivi;
    const fermer = () => { clearInterval(suivi); flux?.getTracks().forEach((t) => t.stop()); contexte?.close?.().catch?.(() => {}); };
    try {
      flux = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      if (!la()) { fermer(); return; }
      contexte = new AudioContext();
      const analyse = contexte.createAnalyser(), ondes = new Float32Array(1024);
      analyse.fftSize = 1024;
      contexte.createMediaStreamSource(flux).connect(analyse);
      let reste = ORDRES_MAX, enregistreur, morceaux, oreille, depart;
      const armer = () => {
        const m = morceaux = [];
        oreille = new Oreille({ mini: 0.03, confirmation: 0.25, silence: 0.7 });
        enregistreur = new MediaRecorder(flux);
        enregistreur.ondataavailable = (x) => { if (x.data?.size) m.push(x.data); };
        depart = performance.now();
        enregistreur.start();
      };
      const entendre = (debut) => {
        const e = enregistreur, m = morceaux;
        e.onstop = async () => {
          try {
            const son = await decoder(await new Blob(m, { type: e.mimeType }).arrayBuffer());
            const { question } = await (await demander('/question', { audio: enBase64(wav(garder(son.getChannelData(0), debut, Infinity, son.sampleRate), son.sampleRate)), ordres: true })).json();
            if (!la() || !question) return;
            if (demandeArret(question)) { arreter(); return; }
            if (cibleOrdre(question)) await surLocal(question);
          } catch { /* écoute d'appoint : la réponse continue */ }
        };
        e.stop();
        if (--reste > 0) armer(); else fermer();
      };
      armer();
      suivi = setInterval(() => {
        if (!la()) { fermer(); return; }
        analyse.getFloatTimeDomainData(ondes);
        const t = (performance.now() - depart) / 1000;
        const signe = oreille.mesurer(Math.sqrt(ondes.reduce((s, x) => s + x * x, 0) / ondes.length), t);
        if (signe === 'fin') entendre(oreille.debut);
        else if (t > 8) { enregistreur.stop(); armer(); } // rien d'utile : on repart sans rien envoyer
      }, 50);
    } catch { fermer(); }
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
    const fini = () => { if (j === jeton) { clearTimeout(minuteur); minuteur = setTimeout(() => { if (j === jeton) reprendre(); }, 250); } };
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
        surveiller(j);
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
    demanderTexte,
    /** Champ touché : le micro se ferme pendant qu'on écrit. */
    ecrire: () => { if (etat === 'ecoute') { couper(); changer('repos', 'Écrivez votre question.'); } },
    /** Visage touché pendant la conversation : il se tait et écoute ; touché pendant qu'il écoute : stop. */
    toucherVisage: () => { if (etat === 'repos' || etat === 'parole') commencer(); else if (etat === 'ecoute' && micro?.manuel) micro.finir(); else arreter(); },
    fermer: () => { couper(); changer('repos'); fil.replaceChildren(); historique.length = 0; },
  };
}
