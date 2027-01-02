/* ==========================================================================
   Accueil : Jarvis et les agents (premier écran)
   --------------------------------------------------------------------------
   Sous l'en-tête et le bandeau des marchés (inchangés) :
   - le visage de Jarvis (js/jarvis-scene.js ; toucher = il écoute, js/jarvis.js) ;
   - les 12 agents en mini-panneaux (js/panneaux.js) : grille de 2 colonnes sous le visage sur téléphone,
     deux colonnes courbes de chaque côté sur grand écran ; toucher = panneau complet (#/accueil/<agent>) ;
   - les raccourcis : « Briefing », « Quoi de neuf ? », « Où investir », puis recommandations et signaux d'achat ;
   - « À retenir aujourd'hui » : carte repliable, bande horizontale en bas sur grand écran (liste unique du chef d'orchestre, révisée chaque mois).
   Le globe reste accessible par le panneau « Pays » et par le Menu.
   ========================================================================== */

import { el } from './outils.js';
import { lirePreference, memoriserPreference } from './interface.js';
import { statutAgent } from './sante.js';
import { CONFIG_RESEAU, calculerReseau, fichiersReseau, aRetenir } from './reseau.js';
import { SceneJarvis } from './jarvis-scene.js';
import { creerPanneaux } from './panneaux.js';
import { creerJarvis } from './jarvis.js';
import { fichesPanneaux, fichiersPanneaux, nomCourt } from './panneaux-logique.js';
import { instantane, visite, comparer } from './nouveautes.js';

const CLE_CARTE = 'salle-controle:a-retenir';
const CLE_VISITE = 'salle-controle:derniere-visite';
const ATTENTE_VISAGE_MS = 700; // au-delà, les panneaux arrivent sans attendre le visage
const mouvementReduit = matchMedia('(prefers-reduced-motion: reduce)');
const grandEcran = matchMedia('(min-width: 960px)');
// Lus seulement pour « Quoi de neuf ? »
const FICHIERS_NOUVEAUTES = ['data/signaux_forts.json'];

async function chargerConfig() {
  try {
    const r = await fetch(CONFIG_RESEAU, { cache: 'no-cache' });
    return r.ok ? await r.json() : null;
  } catch {
    return null;
  }
}

/** Lecture par défaut d'un fichier de données : bloc « donnees » (null si absent). */
async function lireDonnees(fichier) {
  try {
    const r = await fetch(fichier, { cache: 'no-cache' });
    if (!r.ok) return null;
    const j = await r.json();
    if (Array.isArray(j?.donnees)) return j.donnees;
    return j?.donnees ? { meta: j.meta ?? {}, ...j.donnees } : null;
  } catch {
    return null;
  }
}

/**
 * Crée l'accueil.
 * - section : élément #accueil ;
 * - sources : données déjà chargées par l'appli { 'data/chef.json': chef, … } ;
 * - chargeurs : lecteurs à utiliser pour les autres fichiers { 'data/inities.json': () => … } ;
 * - contexte() : { chef, alertes, entrepriseExiste(ticker), paysExiste(code) } ;
 * - publics() : données publiques utiles à la carte des portefeuilles de Jarvis { entreprises, pays, chef } ;
 * - agir(action) : action du Menu demandée à Jarvis ;
 * - conseils(), signauxForts() : promesse de { texte, route } pour le raccourci (null si indisponible) ;
 * - naviguer(route), fermer() : navigation de l'appli.
 */
export function creerAccueil({ section, sources = {}, chargeurs = {}, contexte, publics, naviguer, fermer, surPartage = () => {}, agir = () => {}, leger = false, signauxForts = null, conseils = null }) {
  let config = null;
  let scene = null;
  let reseau = null;
  let sante = {};
  let actif = false;
  let partage = false; // grand écran : Jarvis à gauche, un autre écran à droite
  let agentOuvert = null;
  let modeLeger = leger;
  const donnees = { ...sources };
  let demarrage = null;

  // Structure de l'écran
  const zone = el('div', { class: 'visage-zone', id: 'visage-zone' });
  const grille = el('div', { class: 'accueil-agents' });
  const bouton = (texte, action, classe = '') => el('button', { class: `bouton ${classe}`, type: 'button', onclick: action }, texte);
  const raccourcis = el('div', { class: 'reseau-raccourcis reseau-raccourcis--jarvis' },
    bouton('Briefing', () => jarvis.lancer(), 'bouton--accent'), bouton('Quoi de neuf ?', () => jarvis.direNouveautes(), 'bouton--accent'),
    bouton('Où investir', () => naviguer({ type: 'investir' }), 'bouton--accent'));
  const ecrans = el('div', { class: 'reseau-raccourcis reseau-raccourcis--ecrans' });
  const etatScene = el('p', { class: 'reseau-mode', 'aria-live': 'polite' });
  const carte = el('section', { class: 'carte a-retenir', 'aria-labelledby': 'a-retenir-titre' });
  const plateau = el('div', { class: 'accueil-plateau' }, zone, etatScene, raccourcis, grille, ecrans);
  const defilement = el('div', { class: 'accueil-defilement' },
    el('h2', { class: 'visuellement-cache' }, 'Jarvis et ses agents'), plateau, carte);
  section.replaceChildren(defilement);
  // Page défilée : le badge de risque et la mention des cours ne recouvrent pas les panneaux (téléphone)
  defilement.addEventListener('scroll', () => section.ownerDocument.body.classList.toggle('accueil-defile', defilement.scrollTop > 8), { passive: true });
  const panneaux = creerPanneaux({
    hote: section, visage: () => zone.querySelector('.visage-bouton')?.getBoundingClientRect() ?? null, naviguer,
    surChoix: (cle) => naviguer({ type: 'accueil', id: cle }), surFermer: fermer,
  });
  const rendrePanneaux = (pendantBriefing) => panneaux.poser(panneaux.grandEcran() ? plateau : grille, pendantBriefing);
  rendrePanneaux(false);
  const jarvis = creerJarvis({
    section, scene: () => scene, panneaux, rendrePanneaux, publics, naviguer, nouveautes,
    surPartage: (oui) => { partage = oui; montrer(); surPartage(); },
    informer: (t) => { etatScene.textContent = t; }, agir,
    avantDebut: () => { if (agentOuvert) { fermerPanneau({ doux: false }); fermer(); } defilement.scrollTo?.({ top: 0 }); },
  });

  /* ---------------------------------------------------------------- données */

  function reconstruire() {
    if (!config) return;
    reseau = calculerReseau(config, { sources: donnees, sante, entrees: donnees['data/chef.json']?.entrees ?? contexte().chef?.entrees ?? [] });
    panneaux.maj(fichesPanneaux(reseau.agents, donnees, new Date().toLocaleDateString('sv-SE')));
  }

  /* Dernière visite : l'instantané gardé sur l'appareil sert de comparaison pendant toute la visite. */
  let complet; // tous les fichiers sont lus (ou déclarés absents)
  const lecture = new Promise((r) => { complet = r; });
  function memoriser() {
    let memo = null;
    try { memo = JSON.parse(lirePreference(CLE_VISITE, 'null')); } catch { /* illisible : première visite */ }
    const v = visite(memo, instantane(donnees, Object.keys(sante).length ? reseau?.agents : []), Date.now());
    memoriserPreference(CLE_VISITE, JSON.stringify(v));
    return v;
  }
  async function nouveautes() {
    await Promise.race([lecture, new Promise((r) => { setTimeout(r, 6000); })]);
    const v = memoriser();
    return comparer(v.base, v.courant, new Date().toLocaleDateString('sv-SE'));
  }

  /** Fichiers que l'appli n'a pas encore lus : chargés après le premier affichage. */
  function chargerManquants() {
    const manquants = [...new Set([...fichiersReseau(config), ...fichiersPanneaux(), ...FICHIERS_NOUVEAUTES])].filter((f) => donnees[f] === undefined);
    const lancer = () => Promise.all(manquants.map((f) => (
      (chargeurs[f] ?? (() => lireDonnees(f)))().catch(() => null).then((x) => { donnees[f] = x ?? null; reconstruire(); })
    ))).then(() => { complet(); memoriser(); });
    if ('requestIdleCallback' in window) requestIdleCallback(lancer, { timeout: 2500 }); else setTimeout(lancer, 600);
  }

  async function demarrer() {
    config = await chargerConfig();
    if (!config) {
      zone.replaceChildren(el('p', { class: 'reseau-erreur' }, 'Agents indisponibles (configuration illisible). Le globe et tous les écrans restent accessibles par le Menu.'));
      return;
    }
    reconstruire();
    jarvis.preparer();
    // Arrivée : le visage seul, puis les panneaux en cascade
    await Promise.race([lancerScene(), new Promise((r) => { setTimeout(r, ATTENTE_VISAGE_MS); })]);
    panneaux.deployer();
    ajouterRaccourcis();
    remplirCarte();
    chargerManquants();
  }

  /** L'accueil reste visible à gauche quand Jarvis partage l'écran. */
  function montrer() {
    section.hidden = !actif && !partage;
    scene?.definirActif(actif || partage);
  }

  const modeVoulu = () => (modeLeger || mouvementReduit.matches ? '2d' : '3d');

  async function lancerScene() {
    scene?.detruire();
    scene = new SceneJarvis(zone, { mode: modeVoulu(), surCentre: () => jarvis.toucher() });
    const mode = await scene.demarrer();
    etatScene.textContent = mode === '2d'
      ? (modeLeger ? 'Visage à plat : mode léger.' : mouvementReduit.matches ? 'Visage à plat : l’appareil demande de réduire les animations.' : 'Visage à plat : la 3D n’est pas disponible sur cet appareil.')
      : '';
    scene.definirActif(actif || partage);
  }

  /** Raccourcis « Recommandations » et « Signaux d'achat forts » (absents si les données manquent). */
  async function ajouterRaccourcis() {
    jarvis.conversationPrete();
    const lire = (f) => Promise.resolve().then(() => f?.()).catch(() => null);
    const [c, p] = await Promise.all([lire(conseils), lire(signauxForts)]);
    for (const [x, classe] of [[c, 'reseau-raccourci-conseils'], [p, 'reseau-raccourci-signaux']]) {
      if (x?.texte) ecrans.append(el('button', { class: `bouton ${classe}`, type: 'button', onclick: () => naviguer(x.route) }, x.texte));
    }
  }

  grandEcran.addEventListener?.('change', () => remplirCarte());
  mouvementReduit.addEventListener?.('change', () => { if (scene) { jarvis.arreter(); lancerScene(); } });

  /* ---------------------------------------------------------------- carte « À retenir aujourd'hui » */

  function remplirCarte() {
    const { chef, alertes, entrepriseExiste, paysExiste } = contexte();
    const r = aRetenir(chef, alertes);
    const ouvert = lirePreference(CLE_CARTE, '1') === '1';
    const corps = el('div', { class: 'a-retenir-corps', id: 'a-retenir-corps', hidden: !ouvert });
    const bascule = el('button', {
      class: 'a-retenir-bascule', type: 'button', 'aria-expanded': String(ouvert), 'aria-controls': 'a-retenir-corps',
      onclick: () => {
        const o = bascule.getAttribute('aria-expanded') !== 'true';
        bascule.setAttribute('aria-expanded', String(o));
        corps.hidden = !o;
        memoriserPreference(CLE_CARTE, o ? '1' : '0');
      },
    }, el('h2', { id: 'a-retenir-titre' }, 'À retenir aujourd’hui'),
    r.date ? el('span', { class: 'a-retenir-date mono' }, `${r.date.slice(8, 10)}/${r.date.slice(5, 7)}`) : null,
    el('span', { class: 'chevron', 'aria-hidden': 'true' }));

    const lien = (texte, route) => (route ? el('button', { class: 'a-retenir-lien', type: 'button', onclick: () => naviguer(route) }, texte) : el('span', { class: 'a-retenir-lien a-retenir-lien--texte' }, texte));
    const montres = grandEcran.matches ? 2 : 5; // bande d'une ligne sur grand écran
    const rubrique = (titre, lignes, total, vide) => {
      const vus = lignes.slice(0, montres), reste = total - vus.length;
      return el('div', { class: 'a-retenir-rubrique' },
        el('h3', {}, titre, total ? el('span', { class: 'mono' }, ` · ${total}`) : null),
        vus.length
          ? el('p', { class: 'a-retenir-lignes' }, vus.map((x) => lien(x.nom, x.route)), reste > 0 ? el('span', { class: 'a-retenir-plus' }, `+ ${reste}`) : null)
          : el('p', { class: 'a-retenir-vide' }, vide));
    };
    const avec = (bloc, route) => bloc.lignes.map((x) => ({ nom: nomCourt(x.nom), route: route(x) }));
    corps.replaceChildren(
      rubrique('Entreprises', avec(r.entreprises, (x) => (entrepriseExiste(x.ticker) ? { type: 'entreprise', id: x.ticker } : { type: 'investir' })), r.entreprises.total, 'Aucune dans la liste.'),
      rubrique('Matières et pays', [
        ...avec(r.matieres, (x) => ({ type: 'matieres', id: x.cle })),
        ...avec(r.paris, (x) => (paysExiste(x.code) ? { type: 'pays', id: x.code } : { type: 'investir' })),
      ], r.matieres.total + r.paris.total, 'Aucun dans la liste.'),
      rubrique('Sorties du mois', avec(r.aRevendre, (x) => (x.code && paysExiste(x.code) ? { type: 'pays', id: x.code } : { type: 'investir', id: 'mouvements' })), r.aRevendre.total, 'Aucune sortie ce mois-ci.'),
      el('div', { class: 'a-retenir-rubrique a-retenir-alerte' },
        el('h3', {}, 'Alerte du jour'),
        r.alerte ? lien(r.alerte.titre, r.alerte.route) : el('p', { class: 'a-retenir-vide' }, 'Aucune alerte aujourd’hui.')),
      el('div', { class: 'a-retenir-actions' },
        el('button', { class: 'bouton bouton--accent a-retenir-detail', type: 'button', onclick: () => naviguer({ type: 'investir' }) }, 'Voir le détail'),
        el('button', { class: 'bouton a-retenir-bilan', type: 'button', onclick: () => naviguer({ type: 'bilan' }) }, '📅 Bilan du mois')),
    );
    carte.replaceChildren(bascule, chef ? corps : el('p', { class: 'a-retenir-vide' }, 'Sélections du chef d’orchestre indisponibles.'));
  }

  /* ---------------------------------------------------------------- panneau complet d'un agent */

  function ouvrirPanneau(cle) {
    if (agentOuvert === cle || !panneaux.a(cle)) return;
    jarvis.situer(false);
    agentOuvert = cle;
    defilement.scrollTo?.({ top: 0 });
    section.classList.add('a-un-agent');
    panneaux.ouvrir(cle);
  }

  function fermerPanneau(options) {
    if (!agentOuvert) return;
    agentOuvert = null;
    section.classList.remove('a-un-agent');
    panneaux.refermer(options);
  }

  /* ---------------------------------------------------------------- interface publique */

  return {
    /** Affiche l'accueil, avec le panneau complet d'un agent si `cle` est donné. */
    afficher(cle) {
      demarrage ??= demarrer();
      demarrage.then(() => { if (cle) ouvrirPanneau(cle); else fermerPanneau(); if (actif) jarvis.situer(!agentOuvert); });
    },
    agentExiste: (cle) => !config || Boolean(config.agents.some((a) => a.cle === cle)),
    /** Lecture du brief, demandée depuis sa version écrite (dans le geste de l'utilisateur). */
    ecouterBrief: () => jarvis.lancer(),
    definirActif(a) {
      actif = a;
      if (!a) { jarvis.situer(false); fermerPanneau({ doux: false }); }
      montrer();
    },
    definirLeger(l) {
      if (l === modeLeger) return;
      modeLeger = l;
      if (scene) { jarvis.arreter(); lancerScene(); }
    },
    /** Écran affiché par l'appli : Jarvis n'en ouvre plus un autre si vous avez choisi le vôtre. */
    surRoute: (route) => jarvis.surRoute(route),
    /** Journaux des agents (écran « Santé des agents ») : états recalculés. */
    majSante(agents) {
      sante = Object.fromEntries((agents ?? []).map((a) => [a.agent, { statut: statutAgent(a), journal: a.sante }]));
      reconstruire();
      remplirCarte(); // « Alerte du jour » : une panne réparée n'y reste pas
    },
    /** Nouvelles données lues par l'appli (ex. portefeuille démo relu toutes les 5 minutes). */
    majSource(fichier, valeur) {
      donnees[fichier] = valeur;
      reconstruire();
      if (fichier === 'data/chef.json') remplirCarte();
    },
  };
}
