/* ==========================================================================
   Jarvis : conversation vocale continue. On parle, il entend la fin de la phrase, répond à voix haute,
   puis écoute de nouveau, sans rien toucher.
   Le micro est coupé pendant qu'il réfléchit et qu'il parle : il ne s'entend pas lui-même, et l'iPhone
   garde le plein volume. Sur ordinateur, il entend quand même « ouvre… » et « stop » pendant qu'il parle.
   La question (le son) part vers le relais, qui la transcrit chez Cloudflare (Google en secours) ; rien n'est envoyé tant que personne ne parle.
   Le relais choisit qui répond, du moins cher au plus cher : script, Gemini, Claude Haiku, puis Sonnet sur « analyse approfondie ».
   Ordres d'ouverture et questions personnelles : traités sur l'appareil (`surLocal`), sans réponse de l'IA.
   Seule exception, si « Partager avec Claude » est activé : noms et poids en % des positions, pour Claude seul (réponse lue par le téléphone).
   ========================================================================== */

import { el } from './outils.js';
import { lirePreference, memoriserPreference } from './interface.js';
import { decoder } from './jarvis-audio.js';
import { cibleOrdre, positionsPartageables, rubriquePrivee, sansMontants, suiteDe } from './menu-index.js';
import { Oreille, garder, wav, enBase64, nombresInconnus, phrasesReponse, demandeArret, ordreBrief, evenements, FluxVoix, Decoupeur, TexteContinu, ligneCout, raisonEchec } from './jarvis-parole-logique.js';

const PAROLE_MAX_S = 30;
const SILENCE_MAX_S = 6; // personne ne parle : le micro se coupe
const ATTENTE_VOIX_MS = 5000; // premiers mots de la voix de synthèse ; au-delà, voix du téléphone
const PAUSE_VOIX_MS = 10 * 60000; // quota de la voix de Google épuisé : inutile de redemander à chaque réponse
const SILENCE_RESEAU_MS = 8000;
const secondes = (ms) => `${(ms / 1000).toFixed(1).replace('.', ',')} s`;

/** Lit la suite d'un flux ; erreur si rien n'arrive à temps. */
function lireAvant(lecteur, ms) {
  let t;
  return Promise.race([lecteur.read(), new Promise((_, ko) => { t = setTimeout(() => { lecteur.cancel().catch(() => {}); ko(new Error('lent')); }, ms); })]).finally(() => clearTimeout(t));
}

const CLE_CODE = 'jarvis-code';
const RESUME = 'Touchez pour reprendre. Ce que vous dites est transcrit en ligne par Cloudflare, ou par Google en secours : ne dictez rien de confidentiel. Vos portefeuilles ne sont jamais envoyés à Google.';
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
 * - surLocal(question, { suite, sansPartage }) : promesse de { ouvert } (écran ouvert), de { voix: [phrases] } (réponse calculée sur l'appareil),
 *   de { positions } (à partager avec Claude) ou null (à l'IA de répondre) ; partageActif() : interrupteur « Partager avec Claude » ;
 * - surOuvrir(id) : page demandée par Claude ; surMesure({ delai, cout, depense, plafond, modele }) : mesures d'une réponse ;
 * - surReponse({ question, reponse, rubriques, sources }, ms) : réponse complète, `ms` après le début de la voix (null : pas commencée) ; surVoix() : premiers mots prononcés ; surSilence() : tout est coupé.
 */
export function creerParole({ scene, voixJarvis, dire, taire, session, sansMicro, sansQuestion, surMessage = () => {}, surLocal = async () => null, partageActif = () => false, surOuvrir = () => {}, surMesure = () => {}, surReponse = () => {}, surVoix = () => {}, surSilence = () => {} }) {
  const historique = [];
  let etat = 'repos'; // repos, ecoute, reflexion, parole
  let micro = null; // { flux, enregistreur, contexte, suivi, finir }
  let fondConnu = null, incompris = 0; // bruit ambiant gardé d'un tour à l'autre ; tours sans question
  let voixEnPause = 0; // voix de synthèse évitée jusqu'à cette heure (ms)
  let minuteur = null, jeton = 0, requete = null, requeteVoix = null, veilleEcran = null, ecrit = false; // `ecrit` : question tapée, le micro ne se rouvre pas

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
    const p = el('p', { class: `parole-${qui}` }, el('span', { class: 'visuellement-cache' }, qui === 'moi' ? 'Vous : ' : 'Jarvis : '), el('span', {}, texte), note ? el('small', {}, note) : null);
    fil.append(p);
    while (fil.children.length > 20) fil.firstChild.remove();
    fil.scrollTop = p.offsetTop - fil.offsetTop; // début de la réponse en haut
    return p;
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
    requeteVoix?.abort();
    requete = requeteVoix = null;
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
    if (chemin === '/question') {
      const passe = corps.historique ?? [], positions = partageActif() && corps.partage === true ? positionsPartageables(corps.positions) : null;
      if (positions) corps = { ...corps, positions };
      else if (corps.positions || passe.some((h) => h.p) || [corps.texte, ...passe.map((h) => h.q)].some((t) => t && rubriquePrivee(t, []))) throw Object.assign(new Error('Question personnelle : rien n’a été envoyé.'), { pourMoi: true });
    }
    const r = await fetch((await adresseRelais()) + chemin, { method: 'POST', signal, cache: 'no-store', credentials: 'omit', headers: { 'Content-Type': 'application/json', 'X-Jarvis-Code': encodeURIComponent(code()) }, body: JSON.stringify(corps) });
    if (!r.ok) {
      const x = await r.json().catch(() => null);
      if (r.status === 401) memoriserPreference(CLE_CODE, '');
      throw Object.assign(new Error((x?.erreur ?? 'Le relais n’a pas répondu. Réessayez.') + raisonEchec(x)), { pourMoi: true, quota: [401, 429].includes(r.status), google: x?.google === true });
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
    if (j !== jeton) return;
    const message = e.pourMoi ? e.message : e.name === 'AbortError' ? 'Trop long : réessayez.' : 'Pas de réponse : vérifiez la connexion, puis réessayez.';
    changer('repos', message);
    // Dit aussi à voix haute : on ne regarde pas toujours l'écran. Les détails entre parenthèses restent à l'écran.
    taire();
    voixJarvis.tenir();
    dire([message.replace(/\s*\([^)]*\)/g, '')], () => voixJarvis.couper(), () => voixJarvis.couper());
  }

  /** Question tapée. Un ordre d'ouverture n'interrompt pas Jarvis ; il ne passe par aucun serveur, comme une question personnelle. */
  async function demanderTexte(texte) {
    const local = await surLocal(texte, { suite: partageActif() && historique.at(-1)?.p === true && suiteDe(texte) });
    if (local?.ouvert) { ajouter('moi', texte); if (etat === 'repos') annoncer(`Voici : ${local.ouvert}.`); return; }
    couper();
    const j = jeton;
    ecrit = true;
    session('playback');
    voixJarvis.reveiller();
    dire([' '], () => {});
    if (local?.voix) { ajouter('moi', texte); direLocal(local, j); return; }
    if (!code()) { changer('repos'); return; }
    changer('reflexion');
    requete = new AbortController();
    const { signal } = requete, delai = setTimeout(() => requete?.abort(), 45000);
    try { await traiter({ texte, sansOrdre: true }, j, performance.now(), signal, delai, local?.positions ?? null); } catch (e) { echouer(e, j); } finally { clearTimeout(delai); }
  }

  /** Réponse calculée sur l'appareil : voix du téléphone, rien dans l'historique transmis. */
  function direLocal(local, j, note = 'Calculé sur cet appareil, rien n’a été envoyé.') {
    reserve = '';
    ajouter('lui', local.voix.join(' '), note);
    changer('parole', local.voix.join(' '));
    taire();
    voixJarvis.tenir();
    dire(local.voix, () => { if (j === jeton) reprendre(); }, () => { annoncer(BLOQUE); }, true);
  }

  /** Après une réponse : nouvelle écoute, sauf si la question était tapée. */
  function reprendre(message) { voixJarvis.couper(); if (ecrit) changer('repos', message); else ecouter(message); }

  /** Envoie la question ; renvoie { question, locale, suite } où `suite` donne la réponse au fil de l'eau. */
  async function interroger(corps, signal) {
    const r = await demander('/question', { ...corps, flux: true }, signal);
    if (/event-stream/.test(r.headers.get('Content-Type') ?? '') && r.body) {
      const suite = evenements(r.body.getReader());
      return { ...(await suite.next()).value, suite };
    }
    const x = await r.json();
    return { ...x, suite: x.reponse ? [{ texte: x.reponse }, { fin: x }] : null };
  }

  const BLOQUE = 'L’iPhone bloque le son. Montez le volume et coupez le mode silencieux.';
  const QUOTA_VOIX = 'quota gratuit de la voix de Google épuisé, sans rapport avec votre budget Claude';
  const MOTIFS = { plafond: 'Plafond Claude du jour atteint', panne: 'Claude ne répond pas', indisponible: 'Claude n’est pas branché' };

  async function traiter(corps, j, depart, signal, delai, positions = null) {
    const publique = historique.filter((h) => !h.p).slice(-4);
    const partagee = (texte, liste) => interroger({ texte: sansMontants(texte), sansOrdre: true, partage: true, positions: liste, historique: historique.slice(-4) }, signal);
    let x = positions ? await partagee(corps.texte, positions) : await interroger({ ...corps, historique: publique, suitePrivee: partageActif() && historique.at(-1)?.p === true }, signal);
    if (j !== jeton) return;
    if (!x.question?.trim()) { // bruit : il ne répond pas dans le vide
      if (++incompris >= 3) changer('repos', 'Trop de bruit pour vous comprendre. Touchez pour réessayer.'); else ecouter('Je n’ai pas compris. Redites-le-moi ?');
      return;
    }
    incompris = 0;
    const question = corps.texte ?? x.question;
    ajouter('moi', question);
    if (demandeArret(question)) { changer('repos', 'À plus tard. ' + RESUME); return; }
    if (x.locale && !positions) {
      const local = await surLocal(question, { suite: x.locale === 'suite' });
      if (j !== jeton) return;
      if (local?.ouvert) { reprendre(`Voici : ${local.ouvert}. Autre chose ?`); return; }
      if (local?.voix) { direLocal(local, j); return; }
      positions = local?.positions ?? null;
      x = positions ? await partagee(question, positions) : await interroger({ texte: question, sansOrdre: true, historique: publique }, signal); // ou rien à ouvrir à ce nom
      if (j !== jeton) return;
    }
    await lireReponse(x, { question, positions, j, depart, delai });
  }

  /** Réponse au fil de l'eau : la voix part dès la première phrase. `positions` : réponse personnelle, lue par le téléphone et jamais par Google. */
  async function lireReponse(x, { question, positions, j, depart, delai }) {
    const prive = Boolean(positions), texte = new TexteContinu();
    let bulle = null, fin = null, voixA = null, lance = false, rate = null;
    const mesure = { delai: null, cout: null };
    const noter = () => { if (mesure.delai != null && mesure.cout != null && j === jeton) surMesure({ ...mesure, ...fin }); };
    const lancer = () => {
      if (lance) return;
      lance = true;
      const attente = performance.now() - depart;
      parler(texte, j, prive, secondes(attente), () => { voixA = performance.now(); mesure.delai = voixA - depart; surVoix(); noter(); });
    };
    try {
      for await (const e of x.suite ?? []) {
        if (j !== jeton) return;
        if (e.erreur) throw Object.assign(new Error((e.erreur.erreur ?? 'Pas de réponse.') + raisonEchec(e.erreur)), { pourMoi: true });
        if (e.ouvrir) surOuvrir(e.ouvrir);
        if (e.fin) fin = e.fin;
        if (!e.texte) continue;
        texte.ajouter(e.texte.replace(/[*#`_]/g, ''));
        bulle ??= ajouter('lui', '');
        bulle.lastChild.textContent = texte.texte;
        if (texte.pret()) lancer();
      }
    } catch (e) { if (!texte.texte.trim()) throw e; rate = e; }
    if (j !== jeton) return;
    clearTimeout(delai);
    const reponse = texte.texte.trim();
    if (!reponse) {
      if (!prive) throw Object.assign(new Error('Pas de réponse. Réessayez.'), { pourMoi: true });
      // Claude indisponible : réponse calculée ici, rien pour Google
      const local = await surLocal(question, { sansPartage: true });
      if (j !== jeton) return;
      if (fin?.plafond) surMesure(fin);
      direLocal({ voix: [`${MOTIFS[fin?.signal] ?? MOTIFS.panne} : je réponds depuis votre appareil.`, ...(local?.voix ?? ['Je ne peux pas en dire plus.'])] }, j, 'Calculé sur cet appareil. Rien n’est parti chez Google.');
      return;
    }
    lancer();
    texte.finir();
    const sources = await lireResumes(fin?.rubriques);
    if (j !== jeton) return;
    const inconnus = nombresInconnus(reponse, `${sources} ${JSON.stringify(positions ?? '')} ${question} ${historique.map((h) => `${h.q} ${h.r}`).join(' ')}`);
    const notes = [
      fin?.signal === 'gemini' ? 'Gemini indisponible : Claude a répondu.' : fin?.signal ? `${MOTIFS[fin.signal] ?? MOTIFS.panne} : Gemini a répondu, sans vos portefeuilles.` : '',
      rate || fin?.coupe ? 'Réponse interrompue.' : '',
      inconnus.length ? `À vérifier, absent des données : ${inconnus.join(', ')}.` : '',
      prive ? 'Noms et poids en % partagés avec Claude, aucun montant.' : ''].filter(Boolean);
    reserve = notes.slice(0, prive ? -1 : undefined).join(' ');
    if (reserve && etat === 'parole') annoncer(aide.textContent);
    if (notes.length) bulle.append(el('small', {}, notes.join(' ')));
    bulle.append(el('small', { class: 'parole-cout' }, ligneCout(fin)));
    fil.scrollTop = bulle.offsetTop - fil.offsetTop;
    historique.push({ q: prive ? sansMontants(question) : question, r: reponse, ...(prive ? { p: true } : {}) });
    while (historique.length > 8) historique.shift();
    surReponse({ question, reponse, rubriques: fin?.rubriques ?? [], sources }, voixA == null ? null : performance.now() - voixA);
    mesure.cout = fin?.cout ?? 0;
    noter();
  }

  /** Résumés publics dont la réponse est tirée, relus ici pour vérifier les chiffres cités. */
  const lireResumes = (ids) => Promise.all((ids ?? []).filter((i) => /^[a-z0-9-]+$/.test(i)).map((i) => fetch(`data/jarvis/${i}.json`).then((r) => (r.ok ? r.text() : '')).catch(() => ''))).then((t) => t.join(' '));

  /**
   * Ordinateur : pendant qu'il parle, une phrase dite par-dessus est transcrite ; seuls « ouvre… » et « stop » ont un effet
   * (sa propre voix, captée par le micro, ne déclenche donc rien). Pas sur iPhone : ouvrir le micro y baisse le volume.
   */
  async function surveiller(la, surPhrase, ordres = ORDRES_MAX) {
    if (iOS()) return;
    let flux, contexte, suivi;
    const fermer = () => { clearInterval(suivi); flux?.getTracks().forEach((t) => t.stop()); contexte?.close?.().catch?.(() => {}); };
    try {
      flux = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      if (!la()) { fermer(); return; }
      contexte = new AudioContext();
      const analyse = contexte.createAnalyser(), ondes = new Float32Array(1024);
      analyse.fftSize = 1024;
      contexte.createMediaStreamSource(flux).connect(analyse);
      let reste = ordres, enregistreur, morceaux, oreille, depart;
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
            await surPhrase(question);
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
   * Voix de synthèse du relais, jouée dès les premiers mots reçus ; trop lente, refusée ou réponse personnelle : voix du téléphone.
   * Puis retour à l'écoute. `texte` : TexteContinu ; `surDebut` : premiers mots prononcés.
   */
  async function parler(texte, j, prive, reflexion, surDebut) {
    const debut = performance.now(), abandon = requeteVoix = new AbortController();
    const file = [];
    let joue = false, recu = false, parti = false, secours = false, enCours = 0; // `enCours` : segment en train d'être dit
    const actif = () => j === jeton && !secours;
    const fini = () => { if (j === jeton) { clearTimeout(minuteur); minuteur = setTimeout(() => { if (j === jeton) reprendre(); }, 250); } };
    const telephone = (pourquoi) => {
      if (!actif()) return;
      secours = true;
      clearTimeout(minuteur);
      abandon.abort();
      voixJarvis.couper();
      voixJarvis.tenir();
      changer('parole', `Voix du téléphone (${pourquoi}).`);
      if (!parti) surDebut();
      const dire1 = async () => {
        const t = await texte.segment(enCours++);
        if (j !== jeton) return;
        if (t) dire(phrasesReponse(t), dire1, () => { annoncer(BLOQUE); }, prive); else fini();
      };
      dire1();
    };
    if (prive) { telephone('réponse personnelle, rien pour Google'); return; }
    if (Date.now() < voixEnPause) { telephone(QUOTA_VOIX); return; }
    const suivant = () => {
      if (!actif()) return;
      clearTimeout(minuteur);
      const son = file.shift();
      joue = Boolean(son);
      if (!son) { if (recu) fini(); return; } // sinon : la suite arrive
      enCours = son.segment;
      if (!parti) {
        parti = true;
        changer('parole', `${TEXTES.parole[1]} (réflexion ${reflexion}, voix ${secondes(performance.now() - debut)})`);
        surDebut();
        if (!ecrit) surveiller(() => j === jeton && etat === 'parole', (q) => { if (demandeArret(q)) arreter(); else if (cibleOrdre(q)) return surLocal(q); return null; });
      }
      const libre = () => voixJarvis.liberer(son.url);
      if (!voixJarvis.jouer(son, { texte: '.', surLigne: () => scene()?.accentuer(), surFin: () => { libre(); suivant(); }, surEchec: () => { libre(); telephone('son refusé par l’appareil'); } })) { telephone('son illisible'); return; }
      minuteur = setTimeout(() => { if (voixJarvis.avance < 0.2) telephone('son bloqué'); }, 2500);
    };
    const ajouterSon = async (octets, segment) => {
      const son = await voixJarvis.preparerSon(octets.buffer, 'audio/wav');
      if (!actif()) { voixJarvis.liberer(son.url); return; }
      file.push(Object.assign(son, { segment }));
      if (!joue) suivant();
    };
    const lireSegment = async (t, i, surSon) => {
      const r = await demander('/voix', { texte: t, flux: true }, abandon.signal);
      if (/event-stream/.test(r.headers.get('Content-Type') ?? '') && r.body) {
        const lecteur = r.body.getReader(), lettres = new TextDecoder(), flux = new FluxVoix(), coupe = new Decoupeur();
        while (actif()) {
          const { done, value } = await lireAvant(lecteur, SILENCE_RESEAU_MS);
          if (done) break;
          coupe.ajouter(flux.lire(lettres.decode(value, { stream: true })));
          for (let m = coupe.prendre(); m; m = coupe.prendre()) { surSon(); await ajouterSon(wav(m, 24000), i); }
          if (flux.erreur) throw new Error('flux');
        }
        coupe.ajouter(flux.lire('\n'));
        const m = actif() ? coupe.prendre(true) : null;
        if (m?.length) await ajouterSon(wav(m, 24000), i);
      } else {
        const x = await r.json();
        const data = (x?.steps ?? []).filter((s) => s.type === 'model_output').flatMap((s) => s.content ?? []).filter((c) => c.type === 'audio').pop()?.data;
        if (data) {
          const o = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
          // Son brut (sans en-tête) : rendu lisible par le téléphone
          await ajouterSon(o[0] === 0x52 && o[1] === 0x49 && o[2] === 0x46 && o[3] === 0x46 ? o : wav(Float32Array.from(new Int16Array(o.buffer, 0, o.length >> 1), (v) => v / 32768), 24000), i);
        }
      }
    };
    const attente = setTimeout(() => { if (!parti) telephone('voix de synthèse trop lente'); }, ATTENTE_VOIX_MS);
    try {
      for (let i = 0, t; actif() && (t = await texte.segment(i)); i++) {
        if (!actif()) break;
        let recus = 0;
        const essai = () => lireSegment(t, i, () => { recus++; });
        // Un raté avant le premier son du passage : second essai, pour ne pas changer de voix en pleine réponse
        try { await essai(); } catch (e) { if (!actif() || recus || e.quota) throw e; await essai(); }
      }
      recu = true;
      if (!parti) telephone('voix de synthèse vide');
      else if (!joue && actif()) fini();
    } catch (e) {
      // Coupure en cours de route : le téléphone reprend au début du passage en cours
      if (e.google) voixEnPause = Date.now() + PAUSE_VOIX_MS;
      telephone(e.google ? QUOTA_VOIX : e.pourMoi ? e.message : parti ? 'la connexion a coupé' : 'voix de synthèse indisponible');
    } finally { clearTimeout(attente); }
  }

  return {
    noeud,
    /** Ouvre et écoute aussitôt (appelé dans le geste). */
    ouvrir: () => commencer(),
    demanderTexte,
    /** Autres demandes au relais (compteur, fiche de profil) ; null sans code personnel. */
    relais: (chemin, corps = {}) => (code() ? demander(chemin, corps).then((r) => r.json()) : Promise.resolve(null)),
    /** Champ touché : le micro se ferme pendant qu'on écrit. */
    ecrire: () => { if (etat === 'ecoute') { couper(); changer('repos', 'Écrivez votre question.'); } },
    /** Visage touché pendant la conversation : il se tait et écoute ; touché pendant qu'il écoute : stop. */
    toucherVisage: () => { if (etat === 'repos' || etat === 'parole') commencer(); else if (etat === 'ecoute' && micro?.manuel) micro.finir(); else arreter(); },
    /** Pendant le brief, sur ordinateur et seulement si le micro est déjà autorisé : « passe », « développe », « stop ». */
    ecouterBrief: async (la, surOrdre) => {
      if (!code() || (await navigator.permissions?.query({ name: 'microphone' }).catch(() => null))?.state !== 'granted' || !la()) return;
      surveiller(la, (q) => { const o = ordreBrief(q); if (o) surOrdre(o); }, 8);
    },
    fermer: () => { couper(); changer('repos'); fil.replaceChildren(); historique.length = 0; },
  };
}
