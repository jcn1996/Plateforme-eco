/* ==========================================================================
   Panneaux des agents : composant unique (js/panneaux-logique.js prépare les fiches).
   Téléphone : un panneau à la fois, balayage horizontal. Grand écran : arc autour de Jarvis.
   Le panneau actif est agrandi, les autres s'estompent ; le toucher ouvre le détail complet.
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
const classeDate = (f) => `pn-date${f.ancienne ? ' est-ancienne' : ''}`;

function dessin(f) {
  const c = courbe(f.serie, f.repere?.valeur);
  if (!c) return el('span', { class: 'pn-courbe pn-courbe--vide' }, 'Pas d’historique');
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
  if (!c) return zone;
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

/**
 * - naviguer(route) : ouvre l'écran complet de l'agent ;
 * - surActif(cle) : l'utilisateur a changé de panneau (balayage).
 */
export function creerPanneaux({ naviguer, surActif = () => {} }) {
  let fiches = [];
  let active = null;
  let minuteur = null;
  let geste = false; // balayage de l'utilisateur, et non défilement demandé par la voix
  const boutons = new Map();
  const points = el('div', { class: 'pn-points', 'aria-hidden': 'true' });
  const piste = el('div', { class: 'pn-piste' });
  const noeud = el('div', { class: 'pn', role: 'group', 'aria-label': 'Panneaux des agents' }, piste, points);
  const detail = el('dialog', { class: 'pn-detail', 'aria-labelledby': 'pn-detail-titre' });
  detail.addEventListener('click', (e) => { if (e.target === detail) detail.close(); });
  detail.addEventListener('keydown', (e) => { if (e.key === 'Escape') e.stopPropagation(); }); // Échap ne ferme que le détail
  document.body.append(detail);

  function ouvrirDetail(f) {
    detail.style.setProperty('--c', f.couleur);
    const fermer = () => detail.close();
    detail.replaceChildren(el('div', { class: 'pn-detail-corps' },
      el('div', { class: 'pn-detail-tete' },
        el('h2', { id: 'pn-detail-titre' }, f.nom),
        el('button', { class: 'bouton bouton--icone', type: 'button', title: 'Fermer le détail', onclick: fermer }, el('span', { 'aria-hidden': 'true' }, '✕'), el('span', { class: 'visuellement-cache' }, 'Fermer le détail'))),
      el('p', { class: 'pn-chiffre mono' }, f.chiffre ?? 'n. d.', el('small', {}, f.unite)),
      el('p', { class: 'pn-legende' }, insecable(f.legende)),
      el('p', { class: 'pn-phrase' }, insecable(f.phrase)),
      grandeCourbe(f),
      f.details.length ? el('dl', { class: 'pn-faits' }, f.details.map((x) => el('div', {}, el('dt', {}, x.libelle), el('dd', {}, insecable(x.texte), x.note ? el('small', {}, x.note) : null)))) : null,
      el('p', { class: 'pn-etat' }, el('strong', {}, `État de l’agent : ${ETATS_RESEAU[f.etat]?.libelle ?? f.etat}`), f.raisons.length ? ` · ${f.raisons.slice(0, 3).join(' ; ')}` : null),
      el('p', { class: 'pn-etat' }, f.description),
      el('p', { class: classeDate(f) }, `${texteDate(f)} · ${f.source}`),
      f.route ? el('button', { class: 'bouton bouton--accent', type: 'button', onclick: () => { fermer(); naviguer(f.route); } }, f.action ?? 'Ouvrir') : null));
    detail.showModal();
    detail.scrollTop = 0;
  }

  const contenu = (f) => [
    el('span', { class: 'pn-tete' }, el('span', { class: 'pn-nom' }, f.nom), el('span', { class: 'pn-ouvrir', 'aria-hidden': 'true' }, 'Détail ›')),
    el('span', { class: 'pn-milieu' },
      el('span', { class: 'pn-valeur' }, el('span', { class: 'pn-chiffre mono' }, f.chiffre ?? 'n. d.', el('small', {}, f.unite)), el('span', { class: 'pn-legende' }, insecable(f.legende))),
      dessin(f)),
    el('span', { class: 'pn-phrase' }, insecable(f.phrase)),
    el('span', { class: classeDate(f) }, texteDate(f)),
  ];

  function maj(liste) {
    fiches = liste;
    for (const f of fiches) {
      let b = boutons.get(f.cle);
      if (!b) {
        b = el('button', { class: 'pn-carte', type: 'button', onclick: () => ouvrirDetail(fiches.find((x) => x.cle === f.cle)) });
        boutons.set(f.cle, b);
        piste.append(b);
        points.append(el('i', {}));
      }
      b.style.setProperty('--c', f.couleur);
      b.classList.toggle('est-indisponible', !f.disponible);
      b.replaceChildren(...contenu(f));
    }
    marquer();
  }

  function marquer() {
    [...boutons].forEach(([cle, b], i) => {
      b.classList.toggle('est-active', cle === active);
      b.classList.toggle('est-estompee', cle !== active && (active !== null || noeud.classList.contains('est-suivi')));
      points.children[i].classList.toggle('est-active', cle === active);
    });
  }

  /** Met un panneau en avant (null : aucun agent cité, tous estompés). */
  function activer(cle, { doux = true } = {}) {
    active = boutons.has(cle) ? cle : null;
    geste = false;
    noeud.classList.add('est-suivi');
    marquer();
    if (active && !grandEcran.matches) piste.scrollTo({ left: [...boutons.keys()].indexOf(active) * piste.clientWidth, behavior: doux && !sansAnimation() ? 'smooth' : 'instant' });
  }

  for (const type of ['touchstart', 'wheel', 'focusin']) piste.addEventListener(type, () => { geste = true; }, { passive: true });
  piste.addEventListener('scroll', () => {
    clearTimeout(minuteur);
    minuteur = setTimeout(() => { // défilement terminé : le panneau visible devient l'actif
      if (!geste || grandEcran.matches || !piste.clientWidth) return;
      const cle = [...boutons.keys()][Math.round(piste.scrollLeft / piste.clientWidth)];
      if (!cle || cle === active) return;
      active = cle;
      marquer();
      surActif(cle);
    }, 120);
  }, { passive: true });

  function placer() {
    const grand = grandEcran.matches;
    noeud.classList.toggle('pn--arc', grand);
    const cartes = [...boutons.values()];
    if (!grand || !noeud.clientWidth) { for (const b of cartes) b.removeAttribute('data-place'); return; }
    const l = Math.max(...cartes.map((b) => b.offsetWidth)), h = Math.max(...cartes.map((b) => b.offsetHeight));
    arc(cartes.length, { largeur: noeud.clientWidth, hauteur: noeud.clientHeight, l, h }).forEach((p, i) => {
      cartes[i].dataset.place = '';
      cartes[i].style.setProperty('--x', `${Math.round(p.x)}px`);
      cartes[i].style.setProperty('--y', `${Math.round(p.y)}px`);
      cartes[i].style.setProperty('--e', p.echelle.toFixed(3));
    });
  }
  new ResizeObserver(placer).observe(noeud);

  /** Ouverture en cascade : des copies partent du visage de Jarvis et se posent à la place des panneaux. */
  function deployer(origine) {
    placer();
    if (!origine || sansAnimation() || !noeud.isConnected) return;
    const visibles = grandEcran.matches ? [...boutons.values()] : [...boutons.values()].slice(0, 5);
    const ox = origine.left + origine.width / 2, oy = origine.top + origine.height / 2;
    const cadre = piste.getBoundingClientRect();
    const rang = Math.max(0, [...boutons.keys()].indexOf(active));
    visibles.forEach((b, i) => {
      const r = grandEcran.matches ? b.getBoundingClientRect() : { left: cadre.left + 2, top: cadre.top, width: cadre.width - 4, height: cadre.height };
      const copie = b.cloneNode(true);
      copie.classList.add('pn-copie');
      copie.classList.remove('est-estompee');
      copie.setAttribute('aria-hidden', 'true');
      copie.tabIndex = -1;
      Object.assign(copie.style, { left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${r.height}px` });
      // Téléphone : paquet en éventail, le panneau actif arrive en dernier, au-dessus
      const ordre = grandEcran.matches ? i : (i - rang - 1 + visibles.length) % visibles.length;
      const delai = ordre * 130;
      if (!grandEcran.matches) copie.style.zIndex = String(20 + ordre);
      document.body.append(copie);
      b.style.visibility = 'hidden';
      const fin = () => { copie.remove(); b.style.visibility = ''; };
      copie.animate([
        { transform: `translate(${ox - r.left - r.width / 2}px, ${oy - r.top - r.height / 2}px) scale(0.08)`, opacity: 0 },
        { opacity: 1, offset: 0.35 },
        { transform: 'none', opacity: 1 },
      ], { duration: 620, delay: delai, easing: 'cubic-bezier(0.2, 0.85, 0.25, 1)', fill: 'both' }).finished.then(fin, fin);
    });
  }

  return {
    noeud, maj, activer, deployer,
    a: (cle) => boutons.has(cle),
    fermer() { noeud.remove(); noeud.classList.remove('est-suivi'); active = null; marquer(); if (detail.open) detail.close(); },
  };
}
