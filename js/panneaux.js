/* ==========================================================================
   Panneaux des agents : composant unique (js/panneaux-logique.js prépare les fiches).
   La même carte a deux tailles, réglées par la feuille de style :
   - mini (accueil) : nom, chiffre et courbe, mesure, fait clé ; grille de 2 colonnes sur téléphone (sans la mesure), deux colonnes courbes autour de Jarvis sur grand écran ;
   - complète : panneau de l'agent cité par la voix (sur téléphone : un à la fois, balayage).
   Toucher un mini-panneau l'agrandit en détail complet ; il reprend sa place à la fermeture.
   Un filet relie Jarvis à l'agent actif seulement ; il est rouge si l'agent est en panne.
   ========================================================================== */

import { el, svg, nombre } from './outils.js';
import { ETATS_RESEAU } from './reseau.js';
import { jourLong } from './jarvis-logique.js';
import { courbe, arc } from './panneaux-logique.js';

const grandEcran = matchMedia('(min-width: 960px)');
const mouvementReduit = matchMedia('(prefers-reduced-motion: reduce)');
const sansAnimation = () => mouvementReduit.matches || document.body.classList.contains('mode-leger');
const texteDate = (f) => (f.date ? `Données du ${jourLong(f.date)}${f.ancienne ? ' · ancienne' : ''}` : 'Sans date');
/** Espaces insécables : « % » et guillemets ne passent jamais seuls à la ligne. */
const insecable = (t) => String(t ?? '').replace(/ (?=[%»:;?!])/g, '\u00a0').replace(/« /g, '«\u00a0');
/** Ligne 3 ou 4 du mini-panneau : textes et variations ; masquée sans donnée. */
const ligneMini = (classe, morceaux) => {
  const m = (morceaux ?? []).filter(Boolean);
  return m.length ? el('span', { class: classe }, m.flatMap((x, i) => [i ? ' ' : '', typeof x === 'string' ? x : el('b', { class: x.sens > 0 ? 'est-hausse' : x.sens < 0 ? 'est-baisse' : '' }, insecable(x.texte))])) : null;
};
const classeDate = (f) => `pn-date${f.ancienne ? ' est-ancienne' : ''}`;

/** Courbe ; à défaut jauge ; à défaut rien (le chiffre suffit). */
function dessin(f) {
  const c = courbe(f.serie, f.repere?.valeur);
  if (!c && f.jauge) return el('span', { class: 'pn-jauge' }, el('i', { style: { width: `${Math.max(2, Math.min(100, f.jauge.part * 100)).toFixed(1)}%` } }), f.jauge.repere ? el('b', { style: { left: `${f.jauge.repere * 100}%` } }) : null);
  if (!c) return null;
  const [x, y] = c.points.at(-1);
  return el('span', { class: 'pn-courbe' },
    svg('svg', { viewBox: '0 0 100 100', preserveAspectRatio: 'none', 'aria-hidden': 'true' },
      svg('path', { class: 'pn-aire', d: c.aire }),
      c.repere != null ? svg('line', { class: 'pn-repere', x1: 0, x2: 100, y1: c.repere, y2: c.repere }) : null,
      svg('path', { class: 'pn-trait', d: c.trace })),
    el('span', { class: 'pn-point', style: { left: `${x}%`, top: `${y}%` } }));
}

/** Grande courbe du détail : glisser le doigt lit la valeur et la date. */
function grandeCourbe(f) {
  const zone = dessin(f);
  const c = courbe(f.serie, f.repere?.valeur);
  if (!c) return zone ? el('figure', { class: 'pn-figure' }, zone, el('figcaption', {}, f.jauge.libelle)) : null;
  const ecrire = (i) => `${jourLong(f.serie[i][0])} : ${nombre(f.serie[i][1], f.decimales)}`;
  const lecture = el('p', { class: 'pn-lecture mono' }, ecrire(f.serie.length - 1));
  const curseur = zone.querySelector('.pn-point');
  const lire = (e) => {
    const r = zone.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * 100;
    const i = c.points.reduce((m, p, k) => (Math.abs(p[0] - x) < Math.abs(c.points[m][0] - x) ? k : m), 0);
    curseur.style.left = `${c.points[i][0]}%`;
    curseur.style.top = `${c.points[i][1]}%`;
    lecture.textContent = ecrire(i);
  };
  zone.addEventListener('pointerdown', lire);
  zone.addEventListener('pointermove', lire);
  return el('figure', { class: 'pn-figure' },
    el('figcaption', {}, f.libelleSerie), lecture, zone,
    el('p', { class: 'pn-axe mono' }, el('span', {}, jourLong(f.serie[0][0])), el('span', {}, jourLong(f.serie.at(-1)[0]))),
    f.repere ? el('p', { class: 'pn-legende-repere' }, f.repere.libelle) : null);
}

const CRITERES = { nouveaute: 'Nouveauté', rarete: 'Rareté', confirmation: 'Confirmation', exploitable: 'Encore exploitable' };
/** L'information mise en avant et, au toucher, le détail de sa note. */
function pourquoi(f) {
  if (f.info === undefined) return null;
  if (!f.info) return el('p', { class: 'pn-info' }, el('strong', {}, 'Rien de notable.'), ' Aucune information récente ne dépasse 50 sur 100.');
  return el('div', { class: 'pn-info' }, el('p', {}, insecable(f.info.texte)),
    el('details', {}, el('summary', {}, 'Pourquoi cette info ?', el('b', { class: 'mono' }, ` ${f.info.note}/100`)),
      el('dl', { class: 'pn-faits' }, Object.entries(CRITERES).map(([k, nom]) => {
        const c = f.info.criteres[k];
        return el('div', {}, el('dt', {}, nom), el('dd', {}, c.points == null ? 'exclu' : `${c.points} sur ${c.max}`, el('small', {}, insecable(c.texte))));
      })),
      el('small', {}, `Source : ${f.info.source}, donnée du ${jourLong(f.info.date)}.`)));
}

const ETATS_COURTS = { ok: 'à jour', degrade: 'dégradé', panne: 'en panne' };
const role = (f) => [
  f.poids === 'decision' ? 'Pèse dans la décision du chef d’orchestre.' : 'Éclaire la décision sans la déterminer.',
  f.sens === 'depuis_centre' ? ' Il applique les décisions du chef d’orchestre.' : '',
  f.coef != null && f.coef < 1 ? ` Ses données pèsent ${Math.round(f.coef * 100)} % de leur poids normal aujourd’hui.` : '',
].join('');
const milieu = (r) => [r.left + r.width / 2, r.top + r.height / 2];

/**
 * - hote : écran d'accueil (le filet s'y dessine) ; visage() : rectangle du visage de Jarvis ;
 * - naviguer(route) : ouvre l'écran complet de l'agent ;
 * - surChoix(cle) : mini-panneau touché sur l'accueil ; surFermer() : détail fermé par l'utilisateur ;
 * - surActif(cle) : l'utilisateur a changé de panneau (balayage).
 */
export function creerPanneaux({ hote, visage, naviguer, surChoix, surFermer, surActif = () => {} }) {
  let fiches = [];
  let active = null;
  let ouvert = null; // agent dont le détail est ouvert depuis l'accueil
  let briefing = false;
  let minuteur = null;
  let geste = false; // balayage de l'utilisateur, et non défilement demandé par la voix
  const boutons = new Map();
  const points = el('div', { class: 'pn-points', 'aria-hidden': 'true' });
  const piste = el('div', { class: 'pn-piste' });
  const noeud = el('div', { class: 'pn est-attendu', role: 'group', 'aria-label': 'Panneaux des agents' }, piste, points);
  const trait = svg('path', {});
  const filet = svg('svg', { class: 'pn-filet', 'aria-hidden': 'true' }, trait);
  hote.append(filet);
  const detail = el('dialog', { class: 'pn-detail', 'aria-labelledby': 'pn-detail-titre' });
  detail.addEventListener('click', (e) => { if (e.target === detail && !ouvert) detail.close(); });
  detail.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !ouvert) e.stopPropagation(); }); // pendant le briefing, Échap ne ferme que le détail
  hote.append(detail);

  const fiche = (cle) => fiches.find((f) => f.cle === cle);
  const mini = () => !briefing || grandEcran.matches;

  /* ---------------------------------------------------------------- détail complet */

  function remplirDetail(f) {
    detail.style.setProperty('--c', f.couleur);
    const fermer = () => (ouvert ? surFermer() : detail.close());
    detail.replaceChildren(el('div', { class: 'pn-detail-corps' },
      el('div', { class: 'pn-detail-tete' },
        el('h2', { id: 'pn-detail-titre' }, f.nom),
        el('button', { class: 'bouton bouton--icone', type: 'button', title: 'Fermer le détail', onclick: fermer }, el('span', { 'aria-hidden': 'true' }, '✕'), el('span', { class: 'visuellement-cache' }, 'Fermer le détail'))),
      el('p', { class: 'pn-chiffre mono' }, f.chiffre ?? (f.attente ? '…' : 'n. d.'), f.disponible ? el('small', {}, f.unite) : null),
      el('p', { class: 'pn-legende' }, insecable(f.legende)),
      el('p', { class: 'pn-phrase' }, insecable(f.phrase)),
      pourquoi(f),
      grandeCourbe(f),
      f.route ? el('button', { class: 'bouton bouton--accent', type: 'button', onclick: () => { if (!ouvert) detail.close(); naviguer(f.route); } }, f.action ?? 'Ouvrir') : null,
      f.details.length ? el('dl', { class: 'pn-faits' }, f.details.map((x) => el('div', {}, el('dt', {}, x.libelle), el('dd', {}, insecable(x.texte), x.note ? el('small', {}, x.note) : null)))) : null,
      el('p', { class: 'pn-etat' }, el('i', { class: `pn-pastille pn-pastille--${f.etat}`, 'aria-hidden': 'true' }), el('strong', {}, `État de l’agent : ${ETATS_RESEAU[f.etat]?.libelle ?? f.etat}`), f.derniere ? ` · dernière exécution le ${f.derniere}` : null),
      f.raisons.length ? el('ul', { class: 'pn-raisons' }, f.raisons.slice(0, 4).map((r) => el('li', {}, r))) : null,
      el('p', { class: 'pn-etat' }, `${f.description} ${role(f)}`),
      el('p', { class: classeDate(f) }, [texteDate(f), f.source].filter(Boolean).join(' · '))));
  }

  /** Le mini-panneau devient le détail (ou l'inverse) : même rectangle au départ et à l'arrivée. */
  function agrandir(carte, sens) {
    const [de, vers] = [carte.getBoundingClientRect(), detail.getBoundingClientRect()];
    if (sansAnimation() || !de.width || !vers.width) return Promise.resolve();
    const [a, b] = [milieu(de), milieu(vers)];
    const petit = { transform: `translate(${a[0] - b[0]}px, ${a[1] - b[1]}px) scale(${de.width / vers.width}, ${de.height / vers.height})`, opacity: 0.25 };
    const grand = { transform: 'none', opacity: 1 };
    return detail.animate(sens > 0 ? [petit, grand] : [grand, petit], { duration: sens > 0 ? 340 : 240, easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)', fill: sens > 0 ? 'none' : 'forwards' }).finished.catch(() => {});
  }

  /** Téléphone : sous le visage. Grand écran : du côté du mini-panneau, le visage reste visible. */
  function placerDetail(carte) {
    const cadre = hote.getBoundingClientRect(), v = visage();
    detail.classList.add('est-ancre');
    detail.style.removeProperty('top');
    if (!grandEcran.matches) { detail.style.top = `${Math.round(v ? Math.max(v.bottom + 14, cadre.top + 90) : cadre.top + 90)}px`; return; }
    const c = carte.getBoundingClientRect(), h = detail.offsetHeight;
    detail.classList.toggle('est-a-droite', c.left > innerWidth / 2);
    detail.style.top = `${Math.round(Math.max(cadre.top + 12, Math.min(c.top + c.height / 2 - h / 2, innerHeight - h - 12)))}px`;
  }

  /** Accueil : agrandit le mini-panneau d'un agent ; les autres s'estompent. */
  function ouvrir(cle) {
    const f = fiche(cle), carte = boutons.get(cle);
    if (!f || ouvert === cle) return;
    if (ouvert) boutons.get(ouvert).classList.remove('est-agrandi');
    detail.getAnimations().forEach((x) => x.cancel());
    if (detail.open) detail.close();
    ouvert = active = cle;
    remplirDetail(f);
    detail.show();
    detail.scrollTop = 0;
    placerDetail(carte);
    marquer();
    agrandir(carte, 1);
    carte.classList.add('est-agrandi');
    tracer();
  }

  /** Le détail reprend la place du mini-panneau. */
  function refermer({ doux = true } = {}) {
    if (!ouvert) return;
    const carte = boutons.get(ouvert);
    const avaitFocus = detail.contains(document.activeElement);
    ouvert = active = null;
    marquer();
    tracer();
    const fin = () => {
      carte.classList.remove('est-agrandi');
      if (ouvert) return; // un autre agent a été ouvert entre-temps
      if (detail.open) detail.close();
      detail.getAnimations().forEach((x) => x.cancel());
      detail.classList.remove('est-ancre', 'est-a-droite');
      detail.style.removeProperty('top');
      if (avaitFocus) carte.focus({ preventScroll: true });
    };
    if (doux) agrandir(carte, -1).then(fin); else fin();
  }

  /* ---------------------------------------------------------------- cartes */

  const contenu = (f) => [
    el('span', { class: 'pn-tete' },
      el('span', { class: 'pn-nom' }, f.nom),
      el('span', { class: 'pn-ouvrir', 'aria-hidden': 'true' }, 'Détail ›'),
      el('i', { class: `pn-pastille pn-pastille--${f.etat}`, 'aria-hidden': 'true' })),
    el('span', { class: 'pn-milieu' },
      el('span', { class: 'pn-valeur' },
        el('span', { class: `pn-chiffre mono${f.ancienne ? ' est-ancienne' : ''}` }, f.chiffre ?? (f.attente ? '…' : 'n. d.'), f.disponible ? el('small', {}, f.unite) : null),
        el('span', { class: 'pn-legende' }, insecable(f.legende))),
      dessin(f)),
    f.disponible ? ligneMini('pn-mesure', f.mesure) : null,
    f.disponible ? ligneMini('pn-fait', f.fait) : null,
    el('span', { class: 'pn-phrase' }, insecable(f.phrase)),
    el('span', { class: classeDate(f) }, texteDate(f)),
  ];
  const nomAccessible = (f) => `${f.nom} : ${f.disponible ? `${f.chiffre} ${f.unite}, ${f.legende}` : f.phrase}. ${texteDate(f)}. Agent ${ETATS_COURTS[f.etat] ?? f.etat}. Ouvrir le détail.`;

  function toucher(cle) {
    if (!briefing) { surChoix(cle); return; }
    remplirDetail(fiche(cle));
    detail.showModal();
    detail.scrollTop = 0;
  }

  function maj(liste) {
    fiches = liste;
    for (const f of fiches) {
      let b = boutons.get(f.cle);
      if (!b) {
        b = el('button', { class: 'pn-carte', type: 'button', onclick: () => toucher(f.cle) });
        b.dataset.cle = f.cle;
        boutons.set(f.cle, b);
        piste.append(b);
        points.append(el('i', {}));
      }
      b.style.setProperty('--c', f.couleur);
      b.classList.toggle('est-indisponible', !f.disponible && !f.attente);
      b.setAttribute('aria-label', nomAccessible(f));
      b.replaceChildren(...contenu(f));
    }
    if (ouvert) { const y = detail.scrollTop, deplie = detail.querySelector('details')?.open; remplirDetail(fiche(ouvert)); if (deplie && detail.querySelector('details')) detail.querySelector('details').open = true; detail.scrollTop = y; }
    marquer();
    placer();
  }

  function marquer() {
    [...boutons].forEach(([cle, b], i) => {
      b.classList.toggle('est-active', briefing && cle === active);
      b.classList.toggle('est-estompee', cle !== active && (active !== null || briefing));
      points.children[i].classList.toggle('est-active', cle === active);
    });
  }

  /** Briefing : met un panneau en avant, en grand (null : aucun agent cité, tous estompés). */
  function activer(cle, { doux = true } = {}) {
    const avant = new Map([active, cle].filter((c) => boutons.has(c)).map((c) => [c, boutons.get(c).getBoundingClientRect()]));
    active = boutons.has(cle) ? cle : null;
    geste = false;
    marquer();
    if (!grandEcran.matches) {
      if (active) piste.scrollTo({ left: [...boutons.keys()].indexOf(active) * piste.clientWidth, behavior: doux && !sansAnimation() ? 'smooth' : 'instant' });
    } else {
      placer();
      if (doux && !sansAnimation()) for (const [c, r] of avant) glisser(boutons.get(c), r, { duration: 320 });
    }
    tracer();
  }

  /** La carte part d'un autre rectangle et rejoint sa place (propriétés séparées de la perspective). */
  function glisser(carte, de, options, debut = {}) {
    const vers = carte.getBoundingClientRect();
    if (!vers.width || !de.width) return null;
    const [a, b] = [milieu(de), milieu(vers)];
    return carte.animate([
      { translate: `${a[0] - b[0]}px ${a[1] - b[1]}px`, scale: String(debut.scale ?? de.width / vers.width), ...(debut.opacity != null ? { opacity: debut.opacity } : {}) },
      { translate: '0px 0px', scale: '1' },
    ], { easing: 'cubic-bezier(0.2, 0.85, 0.25, 1)', fill: 'backwards', ...options });
  }

  for (const type of ['touchstart', 'wheel', 'focusin']) piste.addEventListener(type, () => { geste = true; }, { passive: true });
  piste.addEventListener('scroll', () => {
    clearTimeout(minuteur);
    minuteur = setTimeout(() => { // défilement terminé : le panneau visible devient l'actif
      if (!geste || mini() || !piste.clientWidth) return;
      const cle = [...boutons.keys()][Math.round(piste.scrollLeft / piste.clientWidth)];
      if (!cle || cle === active) return;
      active = cle;
      marquer();
      tracer();
      surActif(cle);
    }, 120);
  }, { passive: true });

  /* ---------------------------------------------------------------- disposition */

  function placer() {
    const grand = grandEcran.matches;
    noeud.classList.toggle('pn--arc', grand);
    noeud.classList.toggle('pn--mini', mini());
    const cartes = [...boutons.values()];
    if (!grand || !noeud.clientWidth) return;
    const [largeur, hauteur] = [noeud.clientWidth, noeud.clientHeight];
    const l = Math.round(Math.max(190, Math.min(560, largeur * 0.2))), creux = Math.round(Math.min(150, largeur * 0.06));
    const places = arc(cartes.length, { largeur, hauteur, l, creux });
    noeud.style.setProperty('--m', Math.max(0.74, Math.min(1.9, l / 280, places[0]?.h / 100)).toFixed(3)); // écran large : textes agrandis
    hote.style.setProperty('--mini-l', `${l}px`);
    hote.style.setProperty('--cote', `${l + creux + 40}px`); // place prise de chaque côté de la colonne centrale
    places.forEach((p, i) => {
      const s = cartes[i].style;
      s.setProperty('--h', `${Math.round(p.h)}px`);
      s.setProperty('--angle', `${p.angle}deg`);
      let { x, y } = p;
      if (cartes[i].classList.contains('est-active')) { // panneau complet : reste dans l'écran, contre son bord
        const [cl, ch] = [cartes[i].offsetWidth, cartes[i].offsetHeight];
        x = p.angle > 0 ? 28 : largeur - 28 - cl;
        y = Math.max(12, Math.min(p.y + p.h / 2 - ch / 2, hauteur - ch - 12));
      }
      s.left = `${Math.round(x)}px`;
      s.top = `${Math.round(y)}px`;
    });
  }

  /** Filet entre Jarvis et l'agent actif ; rien si aucun agent n'est actif. */
  function tracer() {
    const f = active ? fiche(active) : null;
    const v = f ? visage() : null;
    filet.classList.toggle('est-visible', Boolean(v));
    if (!v) return;
    const cadre = hote.getBoundingClientRect();
    const cible = ouvert ? detail : boutons.get(active);
    // Position finale, sans attendre la fin du mouvement
    const r = grandEcran.matches && !ouvert
      ? { left: cible.offsetLeft, top: cible.offsetTop, width: cible.offsetWidth, height: cible.offsetHeight }
      : (() => { const q = ouvert ? { left: detail.offsetLeft, top: detail.offsetTop, width: detail.offsetWidth, height: detail.offsetHeight } : piste.getBoundingClientRect(); return { left: q.left - cadre.left, top: q.top - cadre.top, width: q.width, height: q.height }; })();
    const [vx, vy] = [v.left - cadre.left + v.width / 2, v.top - cadre.top + v.height * 0.34];
    let d;
    if (grandEcran.matches) {
      const gauche = r.left + r.width / 2 < vx;
      const x0 = vx + (gauche ? -1 : 1) * v.width * 0.22, x1 = gauche ? r.left + r.width : r.left;
      const y1 = Math.max(r.top + 24, Math.min(vy, r.top + r.height - 24));
      d = `M${x0} ${vy}C${(x0 + x1) / 2} ${vy} ${(x0 + x1) / 2} ${y1} ${x1} ${y1}`;
    } else {
      // Téléphone : le filet longe le visage et rejoint le haut du panneau
      const x0 = vx + v.width * 0.22, x1 = r.left + r.width - 46;
      d = `M${x0} ${vy}C${x1} ${vy} ${x1} ${vy} ${x1} ${r.top}`;
    }
    trait.setAttribute('d', d);
    filet.style.setProperty('--c', f.etat === 'panne' ? 'var(--rouge)' : f.couleur);
    if (!sansAnimation()) trait.animate([{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }], { duration: 420, easing: 'ease-out' });
  }
  trait.setAttribute('pathLength', '1');

  new ResizeObserver(() => { placer(); if (ouvert) placerDetail(boutons.get(ouvert)); tracer(); }).observe(noeud);

  /** Arrivée : les panneaux sortent du visage, l'un après l'autre, et se posent (1,1 s en tout). */
  function deployer() {
    placer();
    const v = visage();
    noeud.classList.remove('est-attendu');
    if (!v || sansAnimation() || !noeud.isConnected) return;
    [...boutons.values()].forEach((b, i) => glisser(b, v, { duration: 520, delay: i * 48 }, { scale: 0.1, opacity: 0 }));
  }

  /** Pose les panneaux dans l'accueil, ou (téléphone) dans la zone du briefing. */
  function poser(parent, pendantBriefing) {
    briefing = pendantBriefing;
    if (!briefing) active = ouvert;
    hote.classList.toggle('a-des-minis', mini());
    if (noeud.parentNode !== parent) { parent.append(noeud); piste.scrollLeft = 0; }
    placer();
    marquer();
    tracer();
  }

  return {
    noeud, maj, activer, deployer, poser, ouvrir, refermer, tracer,
    grandEcran: () => grandEcran.matches,
    a: (cle) => boutons.has(cle),
    fermerDetail() { if (detail.open && !ouvert) detail.close(); },
  };
}
