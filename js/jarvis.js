/* ==========================================================================
   Jarvis : briefing de l'accueil (lecture seule).
   Toucher le visage : il écoute aussitôt (js/jarvis-parole.js) ; le toucher pendant qu'il parle le fait taire et écouter.
   La conversation garde le visage en grand ; la transcription ne s'ouvre qu'à la demande (choix mémorisé).
   Pendant la conversation on peut changer d'écran : Jarvis suit dans une barre en bas, et ouvre les écrans qu'il cite (js/jarvis-supports.js).
   « Quoi de neuf ? » : 3 changements au plus depuis la dernière visite (js/nouveautes.js).
   « Briefing » : environ une minute, lue par la voix française du téléphone, avec sous-titres,
   une seule carte à la fois et le panneau de l'agent cité en avant. Aucune requête n'est faite avec des
   données de portefeuille : leur carte est calculée ici, puis oubliée à la fermeture.
   ========================================================================== */

import { el, svg } from './outils.js';
import { lireEtat, chargerSeriesPubliques } from './portefeuilles-donnees.js';
import { lirePreference, memoriserPreference, notifier } from './interface.js';
import { creerParole, adresseRelais } from './jarvis-parole.js';
import { VoixJarvis } from './jarvis-audio.js';
import { traitsBuste } from './jarvis-buste.js';
import { ficheNommee, indexNoms, moments, supportsReponse } from './jarvis-supports.js';
import { cibleOrdre, demandeReflexion, rubriqueOrdre, rubriquePrivee } from './menu-index.js';
import { positionsEnPourcent, repondrePortefeuilles } from './jarvis-prive.js';
import { enrichies } from './jarvis-prive.js';
import { phraseTouchees, positionsTouchees } from './brief.js';
import { dollars } from './jarvis-parole-logique.js';
import { Lecteur, cartePortefeuilles, ordonner, phrases, redactionDe, jourLong, sonMuet } from './jarvis-logique.js';

const FICHIERS = ['data/jarvis_matin.json', 'data/jarvis.json']; // briefing du matin ; à défaut (avant le tout premier), la synthèse
const CLE_TRANSCRIPTION = 'salle-controle:jarvis-transcription';
const CLE_PARTAGE = 'salle-controle:jarvis-partage-claude';
const CLE_MESURES = 'salle-controle:jarvis-mesures'; // moyennes du jour : aucune question, aucune réponse

async function chargerBriefing() {
  for (const f of FICHIERS) {
    try {
      const r = await fetch(f, { cache: 'no-cache' });
      const d = r.ok ? (await r.json())?.donnees : null;
      if (Array.isArray(d?.cartes)) return d;
    } catch { /* fichier suivant */ }
  }
  return null;
}

/**
 * - scene() : scène du visage (js/jarvis-scene.js) ou null ;
 * - panneaux : panneaux des agents (js/panneaux.js) ; rendrePanneaux() : les remet sur l'accueil ;
 * - section : #accueil (classe « jarvis-actif » pendant le briefing) ;
 * - publics() : données publiques déjà chargées { entreprises, pays, chef } ;
 * - naviguer(route), avantDebut() ; surPartage(oui) : grand écran, Jarvis à gauche et l'écran ouvert à droite ;
 * - agir(action) : 'analyser', 'legende' ou 'menu' (js/app.js) ;
 * - nouveautes() : promesse des changements depuis la dernière visite (js/nouveautes.js) ; informer(message) : ligne d'état de l'accueil.
 */
export function creerJarvis({ section, scene, panneaux, rendrePanneaux, publics, naviguer, avantDebut = () => {}, surPartage = () => {}, nouveautes, informer = () => {}, agir = () => {} }) {
  let briefing = null;
  let charge = null, sons = Promise.resolve();
  let cartes = [];
  let rang = -1;
  let sujet = 'briefing'; // ou 'nouveautes'
  const panneau = el('aside', { class: 'jarvis-panneau', hidden: true, 'aria-label': 'Briefing de Jarvis' });
  section.append(panneau);

  const sousTitre = el('p', { class: 'jarvis-sous-titre', tabindex: '-1' });
  const avis = el('p', { class: 'jarvis-avis' });
  const AIDE_SON = 'Pas de son ? Coupez le mode silencieux de l’iPhone.';
  const compteur = el('span', { class: 'jarvis-compteur mono' });
  const zoneCarte = el('div', { class: 'jarvis-zone-carte' });
  const suivant = el('button', { class: 'bouton', type: 'button', onclick: () => lecteur.passer() }, 'Passe');
  const developpe = el('button', { class: 'bouton', type: 'button', hidden: true, onclick: () => developper() }, 'Développe');
  const stop = el('button', { class: 'bouton jarvis-stop', type: 'button', onclick: () => arreter() }, '■ Stop');

  const transcrire = el('button', { class: 'bouton', type: 'button', hidden: true, onclick: () => {
    const ouvrir = panneau.classList.contains('est-compact');
    if (nomade) deplie = ouvrir; else memoriserPreference(CLE_TRANSCRIPTION, ouvrir ? '1' : '0');
    montrerTranscription();
  } });
  // Hors de l'accueil : petit buste à toucher (pour l'arrêter ou lui reparler) ; écrans cités, à rouvrir d'un toucher
  const mini = el('button', { class: 'jarvis-mini', type: 'button', 'aria-label': 'Jarvis : arrêter ou reparler', onclick: () => parole.toucherVisage() },
    svg('svg', { viewBox: '-1.25 -1.2 2.5 2.35', 'aria-hidden': 'true' }, ...traitsBuste().slice(0, 2).map((d) => svg('path', { d }))));
  const zoneSupports = el('div', { class: 'jarvis-supports', hidden: true, role: 'group', 'aria-label': 'Écrans cités par Jarvis' });
  let nomade = false, deplie = false;
  // Écrire au lieu de parler : un ordre (« ouvre le risque ») ou une question personnelle ne quitte pas l'appareil
  const champ = el('input', { type: 'text', maxlength: '300', autocomplete: 'off', enterkeyhint: 'send', placeholder: 'Écrire : « ouvre le risque »…', 'aria-label': 'Écrire à Jarvis', onfocus: () => parole.ecrire() });
  const ecrire = el('form', { class: 'jarvis-ecrire', onsubmit: (e) => { e.preventDefault(); const t = champ.value.trim(); if (!t) return; champ.value = ''; champ.blur(); parole.demanderTexte(t); } },
    champ, el('button', { type: 'submit', 'aria-label': 'Envoyer' }, '›'));

  // Claude : dépense du jour, partage des positions (désactivé par défaut), fiche de profil (gardée dans la mémoire privée du relais)
  const partageActif = () => lirePreference(CLE_PARTAGE, '0') === '1';
  const jauge = el('button', { class: 'jarvis-jauge', type: 'button', 'aria-expanded': 'false', onclick: () => { reglages.hidden = !reglages.hidden; jauge.setAttribute('aria-expanded', String(!reglages.hidden)); if (!reglages.hidden) ouvrirReglages(); } }, 'Claude');
  const coche = el('input', { type: 'checkbox', onchange: () => memoriserPreference(CLE_PARTAGE, coche.checked ? '1' : '0') });
  const fiche = el('textarea', { rows: '5', maxlength: '2000', 'aria-label': 'Ma fiche de profil', placeholder: 'Mon objectif, ma façon de réagir, ce que j’attends de vous…' });
  const etatFiche = el('small', { 'aria-live': 'polite' }), moyennes = el('p', {}), detail = el('ul', { class: 'jarvis-usage', hidden: true, 'aria-label': 'Détail de la dépense du jour' });
  const reglages = el('form', { class: 'jarvis-reglages', hidden: true, onsubmit: (e) => { e.preventDefault(); etatFiche.textContent = 'Enregistrement…'; parole.relais('/profil', { texte: fiche.value }).then((x) => { etatFiche.textContent = x ? 'Enregistrée.' : 'Code personnel requis.'; }, (x) => { etatFiche.textContent = x.pourMoi ? x.message : 'Pas de connexion.'; }); } },
    moyennes, detail,
    el('label', { class: 'jarvis-partager' }, coche, el('span', {}, el('strong', {}, 'Partager avec Claude'), el('small', {}, 'Noms et poids en % de vos positions, seulement quand vous demandez un avis dessus. Jamais de montant ni de numéro de compte, jamais à Google.'))),
    el('label', {}, el('strong', {}, 'Ma fiche de profil'), fiche),
    el('div', { class: 'jarvis-actions' }, el('button', { class: 'bouton', type: 'submit' }, 'Enregistrer la fiche'), etatFiche));

  let dernierCout = null, usage = null;
  function montrerBudget(x) {
    if (!x?.plafond) return;
    if ('usage' in x) usage = x.usage;
    if (x.cout != null) dernierCout = x.cout;
    jauge.textContent = x.claude === false ? 'Claude : pas branché ▾' : `${dernierCout == null ? '' : `Réponse : ${dollars(dernierCout)} · `}Aujourd’hui : ${dollars(x.depense)} sur ${dollars(x.plafond, 2)} ▾`;
    jauge.classList.toggle('est-plein', x.depense > x.plafond * 0.9);
    montrerUsage(x.depense);
  }
  /** Détail du jour : réponses, tokens et coût par usage (compteurs du relais, tous appareils confondus). */
  function montrerUsage(depense) {
    const lignes = Object.entries(usage?.lignes ?? {}), reste = depense - lignes.reduce((s, [, l]) => s + l.cout, 0) / 1e6;
    detail.replaceChildren(...lignes.map(([nom, l]) => el('li', {}, `${nom} : ${l.n} · ${l.entree ? `${(l.entree + l.sortie).toLocaleString('fr-FR')} tokens · ` : ''}${dollars(l.cout / 1e6)}`)),
      ...(reste > 0.00005 ? [el('li', {}, `Sans détail (avant la mise à jour, ou réponse coupée) : ${dollars(reste)}`)] : []));
    detail.hidden = !detail.children.length;
  }
  function mesures() {
    let m = null;
    try { m = JSON.parse(lirePreference(CLE_MESURES, 'null')); } catch { /* repart de zéro */ }
    return m?.jour === new Date().toLocaleDateString('sv-SE') ? m : { jour: new Date().toLocaleDateString('sv-SE'), n: 0, cout: 0, delai: 0 };
  }
  function montrerMoyennes() {
    const m = mesures();
    moyennes.textContent = m.n ? `Aujourd’hui sur cet appareil : ${m.n} réponse${m.n > 1 ? 's' : ''}, en moyenne ${dollars(m.cout / m.n)} et ${(m.delai / m.n / 1000).toFixed(1).replace('.', ',')} s avant les premiers mots.` : 'Pas encore de réponse aujourd’hui sur cet appareil.';
  }
  function noterMesure(x) {
    montrerBudget(x);
    if (x.delai == null) return;
    const m = mesures();
    memoriserPreference(CLE_MESURES, JSON.stringify({ ...m, n: m.n + 1, cout: m.cout + x.cout, delai: m.delai + x.delai }));
    montrerMoyennes();
  }
  function ouvrirReglages() {
    coche.checked = partageActif();
    montrerMoyennes();
    parole.relais('/etat').then(montrerBudget).catch(() => {});
    parole.relais('/profil').then((x) => { if (x && document.activeElement !== fiche) fiche.value = x.profil; }).catch(() => { etatFiche.textContent = 'Fiche illisible pour le moment.'; });
  }

  /** Transcription ouverte ou repliée ; toujours ouverte quand le code personnel est demandé. */
  function montrerTranscription(codeDemande = false) {
    const ouverte = codeDemande || (nomade ? deplie : lirePreference(CLE_TRANSCRIPTION, '0') === '1');
    panneau.classList.toggle('est-compact', !ouverte);
    section.classList.toggle('jarvis-compact', !ouverte && !nomade);
    transcrire.textContent = ouverte ? 'Masquer' : nomade ? 'Texte' : 'Transcription';
    transcrire.setAttribute('aria-expanded', String(ouverte));
  }

  // Panneaux des agents : dans la carte sur téléphone, à leur place autour du visage sur grand écran
  function poserPanneaux() {
    if (panneaux.grandEcran()) rendrePanneaux(true); else { zoneCarte.replaceChildren(); panneaux.poser(zoneCarte, true); }
  }
  matchMedia('(min-width: 960px)').addEventListener?.('change', () => arreter()); // rotation d'une tablette : disposition à refaire

  panneau.append(el('div', { class: 'jarvis-tete' }, mini, el('strong', { class: 'jarvis-nom' }, 'Jarvis'), compteur, developpe, suivant, transcrire, stop), zoneSupports, ecrire, jauge, reglages, sousTitre, avis, zoneCarte);

  const voixJarvis = new VoixJarvis();
  const lecteur = new Lecteur({
    voixJarvis,
    surPhrase(p) {
      avis.textContent = AIDE_SON;
      sousTitre.textContent = p.texte;
      if (p.carte !== rang) montrer(p.carte);
      scene()?.definirEtatJarvis('parole');
      scene()?.accentuer();
    },
    surMuet(p) {
      avis.textContent = p.prive ? 'Lecture à l’écran : aucune voix installée sur l’appareil, rien n’est envoyé à un service de voix.' : 'La voix du téléphone n’a pas démarré : lecture à l’écran. Touchez Stop, puis relancez, pour réessayer.';
    },
    surFin(raison) {
      taireSession();
      scene()?.definirEtatJarvis('veille');
      if (raison === 'fini') terminer(); else fermer();
    },
  });

  // Conversation : mêmes voix et même visage ; la voix du téléphone n'y sert que de secours
  let conversation = false;
  let finReponse = null, sansVoix = null;
  const secours = new Lecteur({ surPhrase: () => scene()?.accentuer(), surMuet: () => sansVoix?.(), surFin: (raison) => { if (raison === 'fini') finReponse?.(); } });
  const parole = creerParole({
    scene: () => ({ definirEtatJarvis(e) { panneau.dataset.etat = e; scene()?.definirEtatJarvis(e); }, accentuer() { scene()?.accentuer(); } }),
    voixJarvis,
    dire(liste, fini, muet, prive = false) { finReponse = null; secours.arreter(); finReponse = fini; sansVoix = muet; secours.demarrer(liste.map((texte) => ({ carte: -1, texte, prive }))); },
    taire() { finReponse = sansVoix = null; secours.arreter(); },
    sansMicro(message) { if (nomade) notifier(message); fermer(); informer(message); },
    sansQuestion() { fermer(); },
    surMessage(texte, codeDemande) { if (!conversation) return; compteur.textContent = texte; montrerTranscription(codeDemande); },
    surLocal: traiterIci, partageActif, surMesure: noterMesure,
    surOuvrir: (id) => lirePlan().then((p) => { const r = p.find((x) => x.id === id); if (r?.route && conversation) ouvrirSupport(r.route); }),
    surReponse: preparerSupports, surVoix: () => lancerSupports(), surSilence: annulerSupports,
    session(type) { muetAudio?.pause(); try { if (navigator.audioSession) navigator.audioSession.type = type; } catch { /* non géré */ } },
  });

  /* ---------------------------------------------------------------- écrans à l'appui de la réponse */

  let index = null, plan = null, supports = [], minuteurs = [], adresse = '', attendue = null;
  const cle = (route) => `${route.type}/${route.id ?? ''}`;

  function annulerSupports() { minuteurs.forEach(clearTimeout); minuteurs = []; }

  function ouvrirSupport(route) {
    if (cle(route) === adresse) return;
    attendue = cle(route);
    naviguer(route);
  }

  const noms = () => { const { entreprises, pays } = publics(); return (index ??= indexNoms({ entreprises, pays })); };
  /** Plan de l'appli (data/menu-index.json) ; absent : liste vide, les questions personnelles restent reconnues. */
  const lirePlan = () => (plan ??= fetch('data/menu-index.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((x) => x?.donnees ?? []).catch(() => { plan = null; return []; }));

  /** « Voir le détail » : l'écran d'où vient la réponse d'abord, puis les autres écrans cités. */
  function montrerBoutons(liste) {
    zoneSupports.hidden = !liste.length;
    zoneSupports.replaceChildren(...liste.map((x, i) => el('button', { type: 'button', onclick: () => { annulerSupports(); naviguer(x.route); } }, `${i ? '' : 'Voir le détail : '}${x.libelle} ›`)));
    zoneSupports.scrollLeft = 0;
  }

  /** Sans IA ni réseau : ordre d'ouverture, puis question personnelle. null : à l'IA de répondre. */
  async function traiterIci(question, { suite = false, sansPartage = false } = {}) {
    const rubriques = await lirePlan(), cible = cibleOrdre(question);
    if (cible) {
      const r = rubriqueOrdre(question, rubriques), fiche = r?.exact ? null : ficheNommee(cible, noms());
      if (fiche) { annulerSupports(); ouvrirSupport(fiche.route); return { ouvert: fiche.libelle }; }
      if (r?.rubrique.route) { annulerSupports(); ouvrirSupport(r.rubrique.route); return { ouvert: r.rubrique.nom }; }
      if (r?.rubrique.action === 'briefing') { setTimeout(lancer, 0); return { ouvert: r.rubrique.nom }; }
      // Lecture seule : Jarvis ne change pas un réglage, il montre où il se trouve
      if (r) { agir(r.rubrique.action === 'leger' ? 'menu' : r.rubrique.action); return { ouvert: r.rubrique.action === 'leger' ? 'le Menu, pour changer ce réglage vous-même' : r.rubrique.nom }; }
      if (/^(menu|tout)$/.test(cible)) { agir('menu'); return { ouvert: 'le Menu' }; }
    }
    const privee = rubriquePrivee(question, rubriques) ?? (suite || sansPartage ? rubriques.find((r) => r.id === 'mes-portefeuilles') : null);
    if (!privee) return null;
    annulerSupports();
    if (privee.route) montrerBoutons([{ libelle: privee.nom, route: privee.route }]);
    if (privee.id !== 'mes-portefeuilles') return { voix: [`Cela reste sur votre appareil, je n'en parle à personne. ${privee.route ? 'Touchez « Voir le détail ».' : 'C’est dans le Menu.'}`] };
    try {
      const [etat, series] = await Promise.all([lireEtat(), chargerSeriesPubliques()]);
      montrerBoutons([{ libelle: 'Mes portefeuilles', route: { type: 'mes-portefeuilles' } }]);
      // Avis demandé et partage activé : noms et poids en % pour Claude ; sinon, calcul sur l'appareil
      const positions = partageActif() && !sansPartage && (suite || demandeReflexion(question)) ? positionsEnPourcent(etat, { ...publics(), series }) : null;
      if (positions) return { positions };
      return repondrePortefeuilles(question, etat, { ...publics(), series });
    } catch { return { voix: ['Portefeuilles : stockage de l’appareil illisible.'] }; }
  }

  function preparerSupports(echange, depuis = null) {
    annulerSupports();
    const { ordre, liste } = supportsReponse(echange, noms(), { surs: echange.sources });
    supports = liste;
    const tous = [ordre, ...liste].filter(Boolean);
    montrerBoutons(tous);
    if (!tous.length) lirePlan().then((p) => { const r = p.find((x) => x.id === echange.rubriques[0] && x.route); if (r && supports === liste) montrerBoutons([{ libelle: r.nom, route: r.route }]); });
    if (ordre) ouvrirSupport(ordre.route);
    if (depuis != null) lancerSupports(depuis); // il parle déjà
  }

  /** La voix démarre : chaque écran s'ouvre quand son nom est prononcé. */
  function lancerSupports(depuis = 0) {
    const liste = supports;
    minuteurs = moments(liste).map((ms, i) => setTimeout(() => ouvrirSupport(liste[i].route), Math.max(0, ms - depuis)));
  }

  /** Écran affiché par l'appli. Si vous naviguez vous-même pendant qu'il parle, il n'ouvre plus rien : les boutons restent. */
  function surRoute(route) {
    const a = cle(route);
    if (a === adresse) return;
    adresse = a;
    if (a !== attendue) annulerSupports();
    attendue = null;
  }

  let partage = false;
  /** Grand écran : tant que la conversation dure, Jarvis garde la moitié gauche (sauf devant le globe, qui prend tout). */
  function majPartage() {
    const oui = nomade && panneaux.grandEcran() && !adresse.startsWith('globe/');
    if (oui === partage) return;
    partage = oui;
    document.body.classList.toggle('jarvis-partage', oui);
    surPartage(oui);
  }

  /** Place de Jarvis selon l'écran : en grand sur l'accueil, dans la barre ailleurs ; un briefing en cours s'arrête. */
  function situer(surAccueil) {
    if (!conversation) { if (!surAccueil) arreter(); return; }
    if (nomade === !surAccueil) { majPartage(); return; }
    nomade = !surAccueil;
    deplie = false;
    panneau.classList.toggle('est-nomade', nomade);
    document.body.classList.toggle('jarvis-nomade', nomade);
    section.classList.toggle('jarvis-actif', !nomade);
    (nomade ? document.body : section).append(panneau);
    majPartage();
    montrerTranscription();
  }

  /** Ouvre la conversation et écoute aussitôt. Appelé dans le geste de l'utilisateur. */
  function converser() {
    if (lecteur.actif) lecteur.arreter();
    avantDebut();
    informer('');
    conversation = true;
    zoneSupports.hidden = true;
    supports = [];
    lirePlan();
    parole.relais('/etat').then(montrerBudget).catch(() => {});
    section.classList.add('jarvis-actif');
    panneau.hidden = false;
    panneau.classList.add('est-conversation');
    suivant.hidden = developpe.hidden = true;
    stop.textContent = 'Fermer';
    compteur.textContent = '';
    transcrire.hidden = false;
    sousTitre.textContent = '';
    avis.textContent = '';
    montrerTranscription();
    scene()?.ecouterVoix(() => voixJarvis.lireNiveau());
    zoneCarte.replaceChildren(parole.noeud);
    parole.ouvrir();
  }

  // Mode silencieux : iOS coupe les sons « d'ambiance ». Un son muet en boucle demande le mode « lecture »
  // (comme une vidéo). Sans garantie pour la voix du téléphone : l'aide reste affichée.
  let muetAudio = null;
  function ouvrirSession() {
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch { /* non géré */ }
    try {
      if (!muetAudio) {
        muetAudio = new Audio(URL.createObjectURL(new Blob([sonMuet()], { type: 'audio/wav' })));
        muetAudio.loop = true;
        muetAudio.setAttribute('playsinline', '');
      }
      muetAudio.play()?.catch?.(() => {});
    } catch { /* pas d'audio : la voix est tentée quand même */ }
  }
  function taireSession() {
    muetAudio?.pause();
    try { if (navigator.audioSession) navigator.audioSession.type = 'auto'; } catch { /* non géré */ }
  }

  /** Préparation sans bloquer : fichier du jour et liste des voix (vide au premier appel sur iPhone). */
  function preparer() {
    globalThis.speechSynthesis?.getVoices();
    charge = chargerBriefing().then((b) => {
      briefing = b ?? briefing;
      if (briefing) sons = voixJarvis.preparer([introduction(briefing), ...briefing.cartes.map((c) => c.voix.join(' ')), ...briefing.cartes.flatMap((c) => c.developpe ?? [])]);
    });
    return charge;
  }

  function introduction(b) {
    if (!b) return 'Bonjour. Le briefing du jour n’est pas disponible.';
    // L'introduction enregistrée dit déjà sa date : gardée le week-end, pour ne pas commencer avec la voix du téléphone
    return Date.now() - Date.parse(b.date) < 4 * 86400000 ? `Bonjour. ${b.intro}` : `Bonjour. Dernier briefing disponible : celui du ${jourLong(b.date)}.`;
  }

  function dessinerCarte(c) {
    return el('article', { class: `jarvis-carte jarvis-carte--${c.type}${c.disponible ? '' : ' est-indisponible'}` },
      el('h2', {}, c.titre),
      c.faits.length ? el('dl', {}, c.faits.flatMap((f) => [el('dt', {}, f.libelle), el('dd', {}, f.texte)])) : null,
      (c.liens ?? []).filter((l) => /^https:\/\//.test(l.url)).map((l) => el('a', { class: 'jarvis-lien', href: l.url, target: '_blank', rel: 'noopener noreferrer' }, l.titre || 'Source')),
      el('p', { class: 'jarvis-source' }, [c.date_donnee ? `Données du ${jourLong(c.date_donnee)}` : 'Sans date : donnée indisponible', c.source].filter(Boolean).join(' · ')));
  }

  /** Une seule carte visible : la précédente est remplacée. */
  function montrer(i) {
    rang = i;
    const c = cartes[i];
    compteur.textContent = c ? `${i + 1} / ${cartes.length}` : '';
    developpe.hidden = !c?.developpe?.length;
    const avecPanneau = Boolean(c) && panneaux.a(c.agent) && !['conseil', 'piste', 'entreprise'].includes(c.type) && !c.liens?.length; // une carte avec lien ou fiche reste visible
    if (avecPanneau) poserPanneaux();
    if (!avecPanneau || panneaux.grandEcran()) zoneCarte.replaceChildren(...(c ? [dessinerCarte(c)] : []));
    panneaux.activer(avecPanneau ? c.agent : panneaux.grandEcran() ? c?.agent ?? null : null);
    zoneCarte.scrollTop = 0;
  }

  const developper = () => { developpe.hidden = true; lecteur.developper(cartes[rang]?.developpe); };

  /** Appelé dans le geste de l'utilisateur : la première phrase doit partir tout de suite (règle de l'iPhone). */
  function lancer() {
    if (conversation) fermer();
    if (lecteur.actif) { arreter(); return; }
    sujet = 'briefing';
    ouvrirPanneau();
    const b = briefing;
    const intro = introduction(b);
    // Ses enregistrements se chargent encore : les attendre un peu, plutôt que de commencer avec la voix du téléphone
    const pret = voixJarvis.a(intro) && (b?.cartes ?? []).every((c) => voixJarvis.a(c.voix.join(' ')));
    const attente = pret ? null : Promise.race([sons, new Promise((ok) => { setTimeout(ok, 4000); })]);
    lecteur.attendreSuite();
    lecteur.demarrer(pret ? [{ carte: -1, texte: intro, son: true }] : []);
    if (!pret) sousTitre.textContent = 'Un instant…';
    const numero = (lancer.numero = (lancer.numero ?? 0) + 1);
    parole.ecouterBrief(() => lecteur.actif && numero === lancer.numero, (o) => { if (o === 'passe') lecteur.passer(); else if (o === 'developpe') developper(); else arreter(); });
    Promise.all([portefeuilles(), attente]).then(([c]) => {
      if (!lecteur.actif || numero !== lancer.numero) return; // arrêté pendant le calcul
      cartes = ordonner(b, c);
      lecteur.completer([...(pret ? [] : [{ carte: -1, texte: intro, son: voixJarvis.a(intro) }]), ...phrases(cartes, (t) => voixJarvis.a(t))]);
    });
  }

  /** « Quoi de neuf ? » : trois changements au plus, une quinzaine de secondes. */
  function direNouveautes() {
    if (conversation) fermer();
    if (lecteur.actif) { arreter(); return; }
    sujet = 'nouveautes';
    ouvrirPanneau();
    lecteur.demarrer([{ carte: -1, texte: 'Je regarde.' }]);
    lecteur.attendreSuite();
    const numero = (lancer.numero = (lancer.numero ?? 0) + 1);
    nouveautes().then((liste) => {
      if (!lecteur.actif || numero !== lancer.numero) return;
      cartes = liste.map((n) => ({ type: 'nouveaute', disponible: true, agent: n.agent, titre: n.titre, faits: [], date_donnee: n.date, source: '', voix: [n.texte] }));
      lecteur.completer(cartes.length ? phrases(cartes, () => null) : [{ carte: -1, texte: 'Rien de neuf.' }]);
    });
  }

  /** Panneau prêt à lire, dans le geste de l'utilisateur. */
  function ouvrirPanneau() {
    avantDebut();
    informer('');
    cartes = [];
    section.classList.add('jarvis-actif');
    panneau.hidden = false;
    suivant.hidden = false;
    stop.textContent = '■ Stop';
    zoneCarte.replaceChildren();
    compteur.textContent = '';
    poserPanneaux();
    panneaux.activer(null);
    ouvrirSession();
    voixJarvis.reveiller();
    scene()?.ecouterVoix(() => voixJarvis.lireNiveau());
  }

  async function portefeuilles() {
    try {
      const [etat, series] = await Promise.all([lireEtat(), chargerSeriesPubliques()]);
      const carte = cartePortefeuilles(etat, { ...publics(), series });
      if (!carte.disponible || !briefing?.parties) return carte;
      const touchees = positionsTouchees(enrichies(etat, { ...publics(), series }).lignes, briefing.parties);
      return { ...carte, voix: [...carte.voix, phraseTouchees(touchees)], faits: [...touchees.map((t) => ({ libelle: t.nom, texte: `${t.partie} : ${t.texte}` })), ...carte.faits] };
    } catch {
      return { ...cartePortefeuilles(null), voix: ['Portefeuilles : stockage de l’appareil illisible.'] };
    }
  }

  /** À la fin du briefing : fiches des entreprises citées et articles d'origine. */
  function aLire(aller) {
    const lignes = (briefing?.cartes ?? []).flatMap((c) => (c.type === 'entreprise' && c.route ? [el('button', { type: 'button', onclick: aller(c.route) }, `${c.titre} ›`)]
      : (c.liens ?? []).filter((l) => /^https:\/\//.test(l.url)).slice(0, 1).map((l) => el('a', { href: l.url, target: '_blank', rel: 'noopener noreferrer' }, `${c.type === 'risque' ? 'Risque du jour' : c.titre} ↗`))));
    return lignes.length ? el('div', { class: 'jarvis-a-lire' }, lignes) : null;
  }

  function terminer() {
    panneaux.activer(null);
    compteur.textContent = '';
    suivant.hidden = true;
    stop.textContent = 'Fermer';
    avis.textContent = AIDE_SON;
    if (sujet === 'nouveautes') {
      sousTitre.textContent = cartes.length ? 'Depuis votre dernière visite' : 'Rien de neuf';
      zoneCarte.replaceChildren(el('ul', { class: 'jarvis-nouveautes' }, cartes.map((c) => el('li', {}, c.voix[0]))));
      return;
    }
    sousTitre.textContent = 'Briefing terminé.';
    const aller = (route) => () => { fermer(); naviguer(route); };
    zoneCarte.replaceChildren(el('div', { class: 'jarvis-fin' },
      briefing?.retires?.length ? el('p', {}, `Non lu, faute de temps : ${briefing.retires.join(' ; ')}.`) : null,
      aLire(aller),
      el('div', { class: 'jarvis-actions' },
        relaisPret ? el('button', { class: 'bouton', type: 'button', onclick: converser }, '🎙 Lui parler') : null,
        el('button', { class: 'bouton bouton--accent', type: 'button', onclick: aller({ type: 'brief' }) }, 'Lire le brief'),
        el('button', { class: 'bouton', type: 'button', onclick: aller({ type: 'conseils' }) }, 'Recommandations'),
        el('button', { class: 'bouton', type: 'button', onclick: aller({ type: 'mes-portefeuilles' }) }, 'Mes portefeuilles')),
      el('p', { class: 'jarvis-source' }, [redactionDe(briefing), briefing?.parties ? null : briefing?.mention].filter(Boolean).join(' '))));
  }

  function fermer() {
    const ailleurs = nomade;
    if (ailleurs) { nomade = false; panneau.classList.remove('est-nomade'); document.body.classList.remove('jarvis-nomade'); section.append(panneau); majPartage(); }
    if (conversation) { conversation = false; zoneSupports.hidden = true; zoneSupports.replaceChildren(); parole.fermer(); taireSession(); panneau.classList.remove('est-conversation', 'est-compact'); section.classList.remove('jarvis-compact'); transcrire.hidden = true; }
    if (!ailleurs) { panneaux.fermerDetail(); rendrePanneaux(false); } // avant de vider la carte : les panneaux retrouvent l'accueil
    section.classList.remove('jarvis-actif');
    panneau.hidden = true;
    zoneCarte.replaceChildren(); // les montants ne restent pas dans la page
    sousTitre.textContent = '';
    cartes = [];
    rang = -1;
    scene()?.definirEtatJarvis('veille');
    preparer(); // prochain briefing : fichier le plus récent
  }

  /** Visage touché : stop s'il parle ou écoute, sinon écoute immédiate. */
  function toucher() {
    if (lecteur.actif) { lecteur.arreter(); return; }
    if (conversation) { parole.toucherVisage(); return; }
    if (!panneau.hidden) fermer();
    if (relaisPret === false) { informer('La conversation n’est pas disponible. Les raccourcis restent utilisables.'); return; }
    converser();
  }

  function arreter() { if (lecteur.actif) lecteur.arreter(); else if (!panneau.hidden) fermer(); }

  // Appli en arrière-plan ou fermée : silence
  document.addEventListener('visibilitychange', () => { if (document.hidden) arreter(); else if (panneau.hidden) preparer(); });
  addEventListener('pagehide', arreter);

  let relaisPret; // undefined : pas encore vérifié
  /** La conversation n'est possible que si son relais est installé (config/jarvis_relais.json). */
  const conversationPrete = () => adresseRelais().then((u) => (relaisPret = Boolean(u)));

  return {
    preparer, lancer, direNouveautes, toucher, arreter, conversationPrete, situer, surRoute,
  };
}
