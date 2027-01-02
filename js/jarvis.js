/* ==========================================================================
   Jarvis : briefing de l'accueil (lecture seule).
   Toucher le visage : environ une minute, lue par la voix française du téléphone, avec sous-titres,
   une seule carte à la fois et la bulle de l'agent cité allumée. Aucune requête n'est faite avec des
   données de portefeuille : leur carte est calculée ici, puis oubliée à la fermeture.
   ========================================================================== */

import { el } from './outils.js';
import { lireEtat, chargerSeriesPubliques } from './portefeuilles-donnees.js';
import { Lecteur, cartePortefeuilles, phrases, jourLong, sonMuet } from './jarvis-logique.js';

const FICHIER = 'data/jarvis.json';

async function chargerBriefing() {
  try {
    const r = await fetch(FICHIER, { cache: 'no-cache' });
    const d = r.ok ? (await r.json())?.donnees : null;
    return Array.isArray(d?.cartes) ? d : null;
  } catch {
    return null;
  }
}

/**
 * - scene() : scène du réseau (état du visage, bulle citée) ou null ;
 * - section : #accueil (classe « jarvis-actif » pendant le briefing) ;
 * - publics() : données publiques déjà chargées { entreprises, pays, chef } ;
 * - naviguer(route), avantDebut().
 */
export function creerJarvis({ section, scene, publics, naviguer, avantDebut = () => {} }) {
  let briefing = null;
  let charge = null;
  let cartes = [];
  let rang = -1;
  const panneau = el('aside', { class: 'jarvis-panneau', hidden: true, 'aria-label': 'Briefing de Jarvis' });
  section.append(panneau);

  const sousTitre = el('p', { class: 'jarvis-sous-titre', tabindex: '-1' });
  const avis = el('p', { class: 'jarvis-avis' });
  const AIDE_SON = 'Pas de son ? Coupez le mode silencieux de l’iPhone.';
  const compteur = el('span', { class: 'jarvis-compteur mono' });
  const zoneCarte = el('div', { class: 'jarvis-zone-carte' });
  const suivant = el('button', { class: 'bouton', type: 'button', onclick: () => lecteur.passer() }, 'Suivant');
  const stop = el('button', { class: 'bouton jarvis-stop', type: 'button', onclick: () => arreter() }, '■ Stop');
  panneau.append(el('div', { class: 'jarvis-tete' }, el('strong', { class: 'jarvis-nom' }, 'Jarvis'), compteur, suivant, stop), sousTitre, avis, zoneCarte);

  const lecteur = new Lecteur({
    surPhrase(p) {
      avis.textContent = AIDE_SON;
      sousTitre.textContent = p.texte;
      if (p.carte !== rang) montrer(p.carte);
      scene()?.definirEtatJarvis('parole');
      scene()?.accentuer();
    },
    surMuet(p) {
      avis.textContent = p.prive ? 'Lecture à l’écran : aucune voix installée sur l’appareil, rien n’est envoyé à un service de voix.' : 'La voix du téléphone n’a pas démarré : lecture à l’écran. Touchez Stop, puis le visage, pour réessayer.';
    },
    surFin(raison) {
      taireSession();
      scene()?.definirEtatJarvis('veille');
      if (raison === 'fini') terminer(); else fermer();
    },
  });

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
    charge = chargerBriefing().then((b) => { briefing = b ?? briefing; });
    return charge;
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
    zoneCarte.replaceChildren(...(c ? [dessinerCarte(c)] : []));
    zoneCarte.scrollTop = 0;
    scene()?.citer(c?.agent ?? null);
  }

  /** Appelé dans le geste de l'utilisateur : la première phrase doit partir tout de suite (règle de l'iPhone). */
  function lancer() {
    if (lecteur.actif) { arreter(); return; }
    avantDebut();
    cartes = [];
    section.classList.add('jarvis-actif');
    panneau.hidden = false;
    suivant.hidden = false;
    stop.textContent = '■ Stop';
    zoneCarte.replaceChildren();
    const b = briefing;
    const aujourdhui = new Date().toLocaleDateString('sv-SE');
    const intro = !b ? 'Bonjour. Le briefing du jour n’est pas disponible.'
      : b.date === aujourdhui ? `Bonjour. ${b.intro}` : `Bonjour. Dernier briefing disponible : celui du ${jourLong(b.date)}.`;
    scene()?.citer(null); // tout de suite : libellés masqués et bulles écartées, rien ne se superpose
    ouvrirSession();
    lecteur.demarrer([{ carte: -1, texte: intro }]);
    lecteur.attendreSuite();
    const numero = (lancer.numero = (lancer.numero ?? 0) + 1);
    portefeuilles().then((c) => {
      if (!lecteur.actif || numero !== lancer.numero) return; // arrêté pendant le calcul
      cartes = [c, ...(b?.cartes ?? [])];
      lecteur.completer(phrases(cartes));
    });
  }

  async function portefeuilles() {
    try {
      const [etat, series] = await Promise.all([lireEtat(), chargerSeriesPubliques()]);
      return cartePortefeuilles(etat, { ...publics(), series });
    } catch {
      return { ...cartePortefeuilles(null), voix: ['Portefeuilles : stockage de l’appareil illisible.'] };
    }
  }

  function terminer() {
    scene()?.citer(null);
    compteur.textContent = '';
    suivant.hidden = true;
    stop.textContent = 'Fermer';
    sousTitre.textContent = 'Briefing terminé.';
    avis.textContent = AIDE_SON;
    const aller = (route) => () => { fermer(); naviguer(route); };
    zoneCarte.replaceChildren(el('div', { class: 'jarvis-fin' },
      briefing?.retires?.length ? el('p', {}, `Non lu, pour tenir en une minute : ${briefing.retires.join(' ; ')}.`) : null,
      el('div', { class: 'jarvis-actions' },
        el('button', { class: 'bouton bouton--accent', type: 'button', onclick: aller({ type: 'conseils' }) }, 'Recommandations'),
        el('button', { class: 'bouton', type: 'button', onclick: aller({ type: 'mes-portefeuilles' }) }, 'Mes portefeuilles')),
      el('p', { class: 'jarvis-source' }, briefing?.mention ?? '')));
  }

  function fermer() {
    section.classList.remove('jarvis-actif');
    panneau.hidden = true;
    zoneCarte.replaceChildren(); // les montants ne restent pas dans la page
    sousTitre.textContent = '';
    cartes = [];
    rang = -1;
    scene()?.finBriefing();
    scene()?.definirEtatJarvis('veille');
    preparer(); // prochain briefing : fichier le plus récent
  }

  function arreter() { if (lecteur.actif) lecteur.arreter(); else if (!panneau.hidden) fermer(); }

  // Appli en arrière-plan ou fermée : silence
  document.addEventListener('visibilitychange', () => { if (document.hidden) arreter(); else if (panneau.hidden) preparer(); });
  addEventListener('pagehide', arreter);

  return { preparer, lancer, arreter };
}
