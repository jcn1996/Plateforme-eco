/* ==========================================================================
   Écran « Précédents historiques » (Menu → Analyses) : que s'est-il passé après des situations comparables ?
   1 à 3 situations actives avec leur trajectoire, largeur du marché, puis les 32 situations testées.
   Données : data/precedents.json (agents/precedents, règles fixées avant les résultats : agents/precedents/regles.md).
   ========================================================================== */

import { el, nombre, variation } from './outils.js';

const HORIZONS = [1, 3, 6, 12];
const NS = 'http://www.w3.org/2000/svg';
const svg = (nom, attrs = {}, ...enfants) => {
  const n = document.createElementNS(NS, nom);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  n.append(...enfants.filter(Boolean));
  return n;
};
const ok = (x) => typeof x === 'number' && Number.isFinite(x);
const pct = (x, d = 1) => (ok(x) ? variation(Number(x.toFixed(d)), d) : 'n. d.');
const dateFr = (iso) => (iso ? new Date(`${iso}T12:00:00`).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' }).replace(/^1 /, '1er ') : 'n. d.');

export async function chargerPrecedents() {
  try {
    const r = await fetch('data/precedents.json', { cache: 'no-cache' });
    const j = r.ok ? await r.json() : null;
    return j?.donnees?.situations ? j.donnees : null;
  } catch {
    return null;
  }
}

/** Indice montré en premier pour une situation : celui où elle est active, le S&P 500 d'abord. */
export function indiceDeDepart(s) {
  const cles = Object.keys(s.indices ?? {});
  return cles.find((k) => s.indices[k].active) ?? cles[0] ?? null;
}

/** Ce que disent les chiffres à 12 mois, sans jargon : peu de cas, écart dû au hasard possible, ou écart rare. */
export function lecture(x, casMin = 15) {
  const h = x?.horizons?.['12'];
  if (!h?.cas) return { niveau: 'absent', texte: 'Aucun cas dont les 12 mois sont passés.' };
  if (h.cas < casMin) return { niveau: 'fragile', texte: `Peu fiable : ${h.cas} cas seulement.` };
  if (ok(x.hasard_pct) && x.hasard_pct < 10) return { niveau: 'net', texte: `Écart rare : des dates tirées au hasard ne font aussi fort que ${nombre(x.hasard_pct, 1)} fois sur 100.` };
  return { niveau: 'hasard', texte: 'Proche d’une période quelconque : l’écart peut venir du hasard.' };
}

/** Graduations rondes qui couvrent [min, max] (5 au plus). */
export function graduations(min, max) {
  const pas = [5, 10, 20, 25, 50, 100].find((p) => Math.floor(max / p) - Math.ceil(min / p) + 1 <= 5) ?? 200;
  const res = [];
  for (let v = Math.ceil(min / pas) * pas; v <= max; v += pas) res.push(v || 0);
  return res;
}

/* ------------------------------------------------------------------ graphique */

const [L, H, G, D, B] = [360, 210, 42, 8, 22]; // largeur, hauteur, marges gauche, droite, bas

/** Trajectoire sur 12 mois : zone où tombe la moitié des cas, médiane, pire cas, et le cas en cours. */
function graphique(x) {
  const t = x.trajectoire;
  const cours = x.en_cours ?? [];
  const toutes = [...t.bas, ...t.haut, ...t.pire, ...cours];
  const [min, max] = [Math.min(...toutes, 0) - 2, Math.max(...toutes, 0) + 2];
  const px = (k) => G + (k / (t.mediane.length - 1)) * (L - G - D);
  const py = (v) => 6 + ((max - v) / (max - min)) * (H - B - 6);
  const trace = (s) => s.map((v, k) => `${k ? 'L' : 'M'}${px(k).toFixed(1)} ${py(v).toFixed(1)}`).join('');
  const regle = svg('line', { class: 'pr-regle', y1: 6, y2: H - B, visibility: 'hidden' });
  const dessin = svg('svg', { class: 'pr-graphe', viewBox: `0 0 ${L} ${H}`, role: 'img', 'aria-label': `Trajectoire sur 12 mois : médiane ${pct(t.mediane.at(-1))}, pire cas ${pct(t.pire.at(-1))}` },
    ...graduations(min, max).flatMap((v) => [
      svg('line', { class: v === 0 ? 'pr-zero' : 'pr-grille', x1: G, x2: L - D, y1: py(v), y2: py(v) }),
      Object.assign(svg('text', { class: 'pr-axe', x: G - 5, y: py(v) + 3.5, 'text-anchor': 'end' }), { textContent: pct(v, 0) })]),
    ...[1, 3, 6, 9, 12].map((m) => Object.assign(svg('text', { class: 'pr-axe', x: Math.min(px((m * 52) / 12), L - D), y: H - 6, 'text-anchor': m === 12 ? 'end' : 'middle' }), { textContent: `${m} mois` })),
    svg('path', { class: 'pr-zone', d: `${trace(t.haut)}${t.bas.map((v, k) => `L${px(k).toFixed(1)} ${py(v).toFixed(1)}`).reverse().join('')}Z` }),
    svg('path', { class: 'pr-pire', d: trace(t.pire) }),
    svg('path', { class: 'pr-mediane', d: trace(t.mediane) }),
    cours.length > 1 ? svg('path', { class: 'pr-cours', d: trace(cours) }) : null,
    cours.length ? svg('circle', { class: 'pr-point', cx: px(cours.length - 1), cy: py(cours.at(-1)), r: 4 }) : null,
    regle);
  const valeur = { mediane: el('b', { class: 'mono' }), zone: el('b', { class: 'mono' }), pire: el('b', { class: 'mono' }), cours: el('b', { class: 'mono' }) };
  const moment = el('span', { class: 'pr-moment' });
  function lire(k) {
    moment.textContent = k == null ? 'Après 52 semaines' : k === 0 ? 'Au départ' : `Après ${k} semaine${k > 1 ? 's' : ''}`;
    const i = k ?? t.mediane.length - 1;
    valeur.mediane.textContent = pct(t.mediane[i]);
    valeur.zone.textContent = `${pct(t.bas[i], 0)} à ${pct(t.haut[i], 0)}`;
    valeur.pire.textContent = pct(t.pire[i]);
    const c = k == null ? cours.at(-1) : cours[i];
    valeur.cours.textContent = ok(c) ? pct(c) : 'à venir';
    regle.setAttribute('visibility', k == null ? 'hidden' : 'visible');
    regle.setAttribute('x1', px(i));
    regle.setAttribute('x2', px(i));
  }
  const viser = (e) => {
    const r = dessin.getBoundingClientRect();
    lire(Math.max(0, Math.min(t.mediane.length - 1, Math.round((((e.clientX - r.left) / r.width) * L - G) / (L - G - D) * (t.mediane.length - 1)))));
  };
  dessin.addEventListener('pointermove', viser);
  dessin.addEventListener('pointerdown', viser);
  dessin.addEventListener('pointerleave', () => lire(null));
  lire(null);
  const ligne = (cle, texte) => el('li', { class: `pr-cle pr-cle--${cle}` }, texte, ' ', valeur[cle]);
  return el('figure', { class: 'pr-figure' }, dessin, el('figcaption', {}, moment,
    el('ul', { class: 'pr-legende' }, ligne('mediane', 'Médiane'), ligne('zone', 'La moitié des cas'), ligne('pire', `Pire cas (${t.pire_date.slice(0, 4)})`),
      cours.length ? ligne('cours', 'Cette fois') : null)));
}

/* ------------------------------------------------------------------ situations */

function tableau(x) {
  return el('table', { class: 'chef-table pr-table' },
    el('thead', {}, el('tr', {}, ['Après', 'Cas', 'En hausse', 'Gain médian', 'Écart', 'Pire cas'].map((t) => el('th', {}, t)))),
    el('tbody', {}, HORIZONS.map((h) => {
      const m = x.horizons[h] ?? {};
      return el('tr', {}, el('td', {}, `${h} mois`), el('td', { class: 'mono' }, String(m.cas ?? 0)), el('td', { class: 'mono' }, ok(m.hausses_pct) ? `${nombre(m.hausses_pct)} %` : '—'),
        el('td', { class: 'mono' }, pct(m.mediane_pct)), el('td', { class: 'mono' }, ok(m.ecart_mediane_pt) ? variation(m.ecart_mediane_pt, 1, ' pt') : '—'), el('td', { class: 'mono' }, pct(m.pire_pct)));
    })));
}

/** Détail d'une situation, avec le choix de l'indice. */
function detail(s, d) {
  const zone = el('div', {});
  const cles = Object.keys(s.indices ?? {});
  const rendre = (k) => {
    const x = s.indices[k], l = lecture(x, d.cas_min), q = x.horizons['12']?.quelconque;
    zone.replaceChildren(...[
      cles.length > 1 ? el('div', { class: 'ini-onglets', role: 'tablist' }, cles.map((c) => el('button', { class: `ini-onglet${c === k ? ' est-actif' : ''}`, type: 'button', role: 'tab', 'aria-selected': String(c === k), onclick: () => rendre(c) }, d.indices[c]?.nom ?? c))) : null,
      el('p', { class: 'pr-etat' }, x.active ? `En cours depuis le ${dateFr(x.derniere)} (${pct(x.depuis_pct)} depuis).` : `Pas active sur cet indice. Dernière fois : ${dateFr(x.derniere)}.`),
      el('p', { class: `pr-lecture pr-lecture--${l.niveau}` }, l.texte),
      x.trajectoire ? graphique(x) : null,
      tableau(x),
      el('p', { class: 'chef-petit' }, `Écart : différence avec une période quelconque depuis ${x.donnees_depuis.slice(0, 4)}${q ? ` (à 12 mois : ${nombre(q.hausses_pct)} % de hausses, gain médian ${pct(q.mediane_pct)})` : ''}.`),
    ].filter(Boolean));
  };
  if (cles.length) rendre(indiceDeDepart(s));
  else zone.append(el('p', { class: 'sante-ligne' }, s.indisponible ?? 'Donnée absente.'));
  return zone;
}

const carteActive = (s, d) => el('article', { class: 'pr-carte' }, el('h4', {}, s.nom), el('p', { class: 'chef-petit' }, s.regle), detail(s, d));

function liste(d) {
  return Object.entries(d.familles).map(([cle, nom]) => el('div', { class: 'pr-famille' }, el('h4', {}, nom), d.situations.filter((s) => s.famille === cle).map((s) => {
    const k = indiceDeDepart(s), h = s.indices?.[k]?.horizons?.['12'];
    const bloc = el('details', { class: 'pr-ligne' }, el('summary', {}, el('span', {}, s.nom, Object.values(s.indices ?? {}).some((x) => x.active) ? el('em', {}, 'active') : null),
      el('span', { class: 'mono' }, h?.cas ? `${pct(h.mediane_pct, 0)} · ${h.cas} cas` : 'n. d.')));
    bloc.addEventListener('toggle', () => { if (bloc.open && bloc.childElementCount === 1) bloc.append(el('p', { class: 'chef-petit' }, s.regle), detail(s, d)); });
    return bloc;
  })));
}

/* ------------------------------------------------------------------ largeur du marché */

/** La hausse est-elle partagée ? Phrase tirée des seuls chiffres. */
export function phraseLargeur(l) {
  const e = l?.taille?.['3']?.ecart_pt;
  const taille = !ok(e) ? null : Math.abs(e) < 1 ? 'Sur 3 mois, petites et grandes sociétés de l’indice font à peu près pareil.'
    : e > 0 ? `Sur 3 mois, l’action moyenne fait ${nombre(e, 1)} points de mieux que l’indice : ce sont les très grandes sociétés qui pèsent.`
      : `Sur 3 mois, l’action moyenne fait ${nombre(-e, 1)} points de moins que l’indice : les très grandes sociétés portent le marché.`;
  return [`Le ${dateFr(l.date)}, ${nombre(l.hausse_pct)} % des actions du S&P 500 ont monté.`, taille].filter(Boolean).join(' ');
}

function largeur(l) {
  if (!l) return [el('p', { class: 'sante-ligne' }, 'Largeur du marché : donnée absente aujourd’hui.')];
  const chiffre = (v, t) => el('div', { class: 'pr-chiffre' }, el('b', { class: 'mono' }, ok(v) ? `${nombre(v)} %` : 'n. d.'), el('span', {}, t));
  return [
    el('p', {}, phraseLargeur(l)),
    el('div', { class: 'pr-chiffres' }, chiffre(l.hausse_pct, 'en hausse, dernière séance'), chiffre(l.hausse_moyenne_20_pct, 'en hausse, moyenne 20 séances'), chiffre(l.mm200_pct, 'au-dessus de leur moyenne 200 jours')),
    el('table', { class: 'chef-table pr-table' }, el('thead', {}, el('tr', {}, ['Sur', 'Indice (SPY)', 'Action moyenne (RSP)', 'Écart'].map((t) => el('th', {}, t)))),
      el('tbody', {}, Object.entries(l.taille ?? {}).map(([m, x]) => el('tr', {}, el('td', {}, `${m} mois`), el('td', { class: 'mono' }, pct(x.spy_pct)), el('td', { class: 'mono' }, pct(x.rsp_pct)), el('td', { class: 'mono' }, variation(x.ecart_pt, 1, ' pt')))))),
    el('table', { class: 'chef-table pr-table' }, el('thead', {}, el('tr', {}, [`Secteurs (${l.secteurs_en_hausse} sur ${l.secteurs.length} en hausse)`, '1 mois', '3 mois'].map((t) => el('th', {}, t)))),
      el('tbody', {}, l.secteurs.map((s) => el('tr', {}, el('td', {}, s.nom), ...[s.m1_pct, s.m3_pct].map((v) => el('td', { class: `mono ${v > 0 ? 'pr-hausse' : v < 0 ? 'pr-baisse' : ''}` }, pct(v))))))),
    el('p', { class: 'ini-mention' }, l.biais),
  ];
}

/* ------------------------------------------------------------------ écran */

const titre = (t, sous) => el('h3', { class: 'section-titre' }, t, sous ? el('small', {}, ` ${sous}`) : null);

export function ecranPrecedents(d) {
  const entete = el('header', {}, el('div', { class: 'fiche-surtitre' }, 'Analyse · informatif, aucun effet sur les signaux'), el('h2', { class: 'fiche-titre' }, 'Précédents historiques'));
  if (d === undefined) return [entete, el('p', { class: 'sante-ligne' }, 'Chargement…')];
  if (!d) return [entete, el('p', { class: 'sante-ligne' }, 'Données absentes (data/precedents.json) : l’agent les calcule chaque nuit, du mardi au samedi.')];
  const actives = d.actives.map((c) => d.situations.find((s) => s.cle === c)).filter(Boolean);
  const h = d.hasard?.sp500;
  return [
    entete,
    el('p', { class: 'chef-avertissement' }, d.mention),
    titre('En ce moment', `clôture du ${dateFr(d.date)}`),
    actives.length ? el('div', { class: 'pr-cartes' }, actives.map((s) => carteActive(s, d))) : el('p', { class: 'sante-ligne' }, 'Aucune situation active.'),
    titre('Largeur du marché', 'la hausse est-elle partagée ?'),
    el('div', { class: 'pr-carte' }, largeur(d.largeur)),
    titre(`Les ${d.situations.length} situations testées`, 'gain médian à 12 mois et nombre de cas'),
    h ? el('p', { class: 'ini-mention' }, `Attention au hasard : en testant autant de situations, certaines semblent efficaces sans l’être. Sur le S&P 500, ${h.ressortent} sur ${h.testees} ressortent ; le hasard seul en donnerait environ ${nombre(h.attendu_par_hasard, 1)}.`) : null,
    ...liste(d),
    el('p', { class: 'chef-petit' }, `Règles fixées avant de regarder les résultats. Un même épisode n’est compté qu’une fois. Moins de ${d.cas_min} cas : peu fiable. Sources : Yahoo Finance, FRED. ${Object.values(d.indices).map((i) => `${i.nom} depuis ${i.depuis.slice(0, 4)}`).join(', ')}.`),
  ];
}
