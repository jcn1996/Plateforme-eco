/* ==========================================================================
   Accueil : Jarvis et les agents (premier écran)
   --------------------------------------------------------------------------
   Sous l'en-tête et le bandeau des marchés (inchangés) :
   - le visage de Jarvis (js/jarvis-scene.js ; toucher = briefing, js/jarvis.js) ;
   - les 12 agents en mini-panneaux (js/panneaux.js) : grille sous le visage sur téléphone,
     deux colonnes courbes de chaque côté sur grand écran ; toucher = panneau complet (#/accueil/<agent>) ;
   - les raccourcis (« Parler à Jarvis », « Où investir », « Signaux d'achat forts »…) et une légende discrète ;
   - la carte repliable « À retenir aujourd'hui » (liste unique du chef d'orchestre, révisée chaque mois).
   Le globe reste accessible par le panneau « Pays » et par le Menu.
   ========================================================================== */

import { el } from './outils.js';
import { lirePreference, memoriserPreference } from './interface.js';
import { statutAgent } from './sante.js';
import { CONFIG_RESEAU, calculerReseau, fichiersReseau, aRetenir } from './reseau.js';
import { SceneJarvis } from './jarvis-scene.js';
import { creerPanneaux } from './panneaux.js';
import { creerJarvis } from './jarvis.js';
import { fichesPanneaux, fichiersPanneaux } from './panneaux-logique.js';

const CLE_CARTE = 'salle-controle:a-retenir';
const ATTENTE_VISAGE_MS = 700; // au-delà, les panneaux arrivent sans attendre le visage
const mouvementReduit = matchMedia('(prefers-reduced-motion: reduce)');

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
 * - conseils(), signauxForts() : promesse de { texte, route } pour le raccourci (null si indisponible) ;
 * - naviguer(route), fermer() : navigation de l'appli.
 */
export function creerAccueil({ section, sources = {}, chargeurs = {}, contexte, publics, naviguer, fermer, leger = false, signauxForts = null, conseils = null }) {
  let config = null;
  let scene = null;
  let reseau = null;
  let sante = {};
  let actif = false;
  let agentOuvert = null;
  let modeLeger = leger;
  const donnees = { ...sources };
  let demarrage = null;

  // Structure de l'écran
  const zone = el('div', { class: 'visage-zone', id: 'visage-zone' });
  const grille = el('div', { class: 'accueil-agents' });
  const legende = el('ul', { class: 'pn-aide', 'aria-label': 'Légende' },
    ...[['ok', 'à jour'], ['degrade', 'une source manque'], ['panne', 'en panne']].map(([e, t]) => el('li', {}, el('i', { class: `pn-pastille pn-pastille--${e}`, 'aria-hidden': 'true' }), t)),
    el('li', {}, el('b', { class: 'est-ancienne' }, '12'), 'donnée de plus de 7 jours'));
  const raccourcis = el('div', { class: 'reseau-raccourcis' },
    el('button', { class: 'bouton bouton--accent', type: 'button', onclick: () => naviguer({ type: 'investir' }) }, 'Où investir'));
  const etatScene = el('p', { class: 'reseau-mode', 'aria-live': 'polite' });
  const carte = el('section', { class: 'carte a-retenir', 'aria-labelledby': 'a-retenir-titre' });
  const defilement = el('div', { class: 'accueil-defilement' },
    el('h2', { class: 'visuellement-cache' }, 'Jarvis et ses agents'), zone, grille, raccourcis, legende, etatScene, carte);
  section.replaceChildren(defilement);
  const panneaux = creerPanneaux({
    hote: section, visage: () => zone.querySelector('.visage-bouton')?.getBoundingClientRect() ?? null, naviguer,
    surChoix: (cle) => naviguer({ type: 'accueil', id: cle }), surFermer: fermer,
  });
  const rendrePanneaux = (pendantBriefing) => panneaux.poser(panneaux.grandEcran() ? section : grille, pendantBriefing);
  rendrePanneaux(false);
  const jarvis = creerJarvis({
    section, scene: () => scene, panneaux, rendrePanneaux, publics, naviguer,
    avantDebut: () => { if (agentOuvert) { fermerPanneau({ doux: false }); fermer(); } defilement.scrollTo?.({ top: 0 }); },
  });

  /* ---------------------------------------------------------------- données */

  function reconstruire() {
    if (!config) return;
    reseau = calculerReseau(config, { sources: donnees, sante, entrees: donnees['data/chef.json']?.entrees ?? contexte().chef?.entrees ?? [] });
    panneaux.maj(fichesPanneaux(reseau.agents, donnees, new Date().toLocaleDateString('sv-SE')));
  }

  /** Fichiers que l'appli n'a pas encore lus : chargés après le premier affichage. */
  function chargerManquants() {
    const manquants = [...new Set([...fichiersReseau(config), ...fichiersPanneaux()])].filter((f) => donnees[f] === undefined);
    const lancer = () => manquants.forEach((f) => {
      (chargeurs[f] ?? (() => lireDonnees(f)))().then((x) => { donnees[f] = x ?? null; reconstruire(); });
    });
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

  const modeVoulu = () => (modeLeger || mouvementReduit.matches ? '2d' : '3d');

  async function lancerScene() {
    scene?.detruire();
    scene = new SceneJarvis(zone, { mode: modeVoulu(), surCentre: () => jarvis.lancer() });
    const mode = await scene.demarrer();
    etatScene.textContent = mode === '2d'
      ? (modeLeger ? 'Visage à plat : mode léger.' : mouvementReduit.matches ? 'Visage à plat : l’appareil demande de réduire les animations.' : 'Visage à plat : la 3D n’est pas disponible sur cet appareil.')
      : 'Touchez Jarvis pour le briefing, un panneau pour le détail. Pas de son ? Désactivez le mode silencieux.';
    scene.definirActif(actif);
  }

  /** Raccourcis « Recommandations » et « Signaux d'achat forts » (absents si les données manquent). */
  async function ajouterRaccourcis() {
    if (await jarvis.conversationPrete()) raccourcis.prepend(el('button', { class: 'bouton bouton--accent reseau-raccourci-parler', type: 'button', onclick: () => jarvis.converser() }, '🎙 Parler à Jarvis'));
    const lire = (f) => Promise.resolve().then(() => f?.()).catch(() => null);
    const [c, p] = await Promise.all([lire(conseils), lire(signauxForts)]);
    for (const [x, classe] of [[c, 'reseau-raccourci-conseils'], [p, 'reseau-raccourci-signaux']]) {
      if (x?.texte) raccourcis.append(el('button', { class: `bouton ${classe}`, type: 'button', onclick: () => naviguer(x.route) }, x.texte));
    }
  }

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
    const rubrique = (titre, bloc, route, vide) => el('div', { class: 'a-retenir-rubrique' },
      el('h3', {}, titre, bloc.total ? el('span', { class: 'mono' }, ` · ${bloc.total}`) : null),
      bloc.lignes.length
        ? el('p', { class: 'a-retenir-lignes' }, bloc.lignes.map((x) => lien(x.nom, route(x))),
          bloc.total > bloc.lignes.length ? el('span', { class: 'a-retenir-plus' }, `et ${bloc.total - bloc.lignes.length} autre${bloc.total - bloc.lignes.length > 1 ? 's' : ''}`) : null)
        : el('p', { class: 'a-retenir-vide' }, vide));
    corps.replaceChildren(
      rubrique('Liste · entreprises', r.entreprises, (x) => (entrepriseExiste(x.ticker) ? { type: 'entreprise', id: x.ticker } : { type: 'investir' }), 'Aucune entreprise dans la liste.'),
      rubrique('Liste · matières premières', r.matieres, (x) => ({ type: 'matieres', id: x.cle }), 'Aucune matière première dans la liste.'),
      rubrique('Paris pays', r.paris, (x) => (paysExiste(x.code) ? { type: 'pays', id: x.code } : { type: 'investir' }), 'Aucun pari pays dans la liste.'),
      rubrique('Sorties du mois', r.aRevendre, (x) => (x.code && paysExiste(x.code) ? { type: 'pays', id: x.code } : { type: 'investir', id: 'mouvements' }), 'Aucune sortie ce mois-ci.'),
      el('div', { class: 'a-retenir-rubrique a-retenir-alerte' },
        el('h3', {}, 'Alerte du jour'),
        r.alerte ? lien(r.alerte.titre, r.alerte.route) : el('p', { class: 'a-retenir-vide' }, 'Aucune alerte aujourd’hui.')),
      el('button', { class: 'bouton bouton--accent a-retenir-detail', type: 'button', onclick: () => naviguer({ type: 'investir' }) }, 'Voir le détail'),
      el('button', { class: 'bouton a-retenir-bilan', type: 'button', onclick: () => naviguer({ type: 'bilan' }) }, '📅 Bilan du mois'),
    );
    carte.replaceChildren(bascule, chef ? corps : el('p', { class: 'a-retenir-vide' }, 'Sélections du chef d’orchestre indisponibles.'));
  }

  /* ---------------------------------------------------------------- panneau complet d'un agent */

  function ouvrirPanneau(cle) {
    if (agentOuvert === cle || !panneaux.a(cle)) return;
    jarvis.arreter();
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
      demarrage.then(() => { if (cle) ouvrirPanneau(cle); else fermerPanneau(); });
    },
    agentExiste: (cle) => !config || Boolean(config.agents.some((a) => a.cle === cle)),
    definirActif(a) {
      actif = a;
      section.hidden = !a;
      if (!a) { jarvis.arreter(); fermerPanneau({ doux: false }); }
      scene?.definirActif(a);
    },
    definirLeger(l) {
      if (l === modeLeger) return;
      modeLeger = l;
      if (scene) { jarvis.arreter(); lancerScene(); }
    },
    /** Journaux des agents (écran « Santé des agents ») : états recalculés. */
    majSante(agents) {
      sante = Object.fromEntries((agents ?? []).map((a) => [a.agent, { statut: statutAgent(a), journal: a.sante }]));
      reconstruire();
    },
    /** Nouvelles données lues par l'appli (ex. portefeuille démo relu toutes les 5 minutes). */
    majSource(fichier, valeur) {
      donnees[fichier] = valeur;
      reconstruire();
      if (fichier === 'data/chef.json') remplirCarte();
    },
  };
}
