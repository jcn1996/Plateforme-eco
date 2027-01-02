/* ==========================================================================
   Bloc « Labo maths » des fiches (entreprise, pays, matière première) : tendance, agitation, excès et fourchette à 1 mois.
   Probabilité, pas prévision. Données : data/labo/<initiale>.json et data/labo/marches.json (agents/labo, règles : agents/labo/regles.md).
   ========================================================================== */

import { el, nombre, variation } from './outils.js';

const ok = (x) => typeof x === 'number' && Number.isFinite(x);
export const pct = (x, d = 1) => (ok(x) ? variation(Number(x.toFixed(d)), d) : 'n. d.');
const dateFr = (d) => `${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(0, 4)}`;
const prix = (x) => nombre(x, Math.abs(x) >= 1000 ? 0 : Math.abs(x) >= 1 ? 2 : 4);

const fichiers = new Map();
/** Fichier d'une entreprise : première lettre ou premier chiffre du symbole (même règle dans agents/labo/agent.py). */
export const fichierLabo = (symbole) => (/^[a-z0-9]/i.test(symbole) ? symbole[0].toUpperCase() : 'autres');

export function charger(fichier) {
  if (!fichiers.has(fichier)) {
    fichiers.set(fichier, fetch(`data/labo/${fichier}.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((j) => j?.donnees ?? null)
      .catch(() => { fichiers.delete(fichier); return null; }));
  }
  return fichiers.get(fichier);
}

/** Tendance en clair, d'après la force à 6 mois (à défaut 3 mois) : gain divisé par la variation habituelle. */
export function lireTendance(t) {
  const f = t?.['6']?.force ?? t?.['3']?.force;
  if (!ok(f)) return 'Historique trop court.';
  if (Math.abs(f) < 0.5) return 'Sans tendance nette sur 6 mois.';
  return `${f > 0 ? 'Hausse' : 'Baisse'} sur 6 mois, ${Math.abs(f) >= 1 ? 'plus forte que ses variations habituelles' : 'dans ses variations habituelles'}.`;
}

/** Rang en clair : « plus agité que 78 % du temps ». */
export function lireRang(rang, adjectif, periode) {
  return ok(rang) ? `${adjectif} ${nombre(rang)} % du temps ${periode}.` : 'Historique trop court pour un rang.';
}

/** Les fourchettes passées ont-elles tenu leur promesse ? */
export function lireReussite(f) {
  if (!f?.essais) return { texte: 'Réussite passée : historique trop court pour la mesurer.', alerte: true };
  const base = `Réussite passée, sur ${f.essais} essais : ${nombre(f.reussite_50_pct)} fois sur 100 dans la zone étroite (attendu : 50), ${nombre(f.reussite_90_pct)} fois sur 100 dans la zone large (attendu : 90).`;
  if (!f.fiable) return { texte: `${base} Peu fiable : moins de 30 essais.`, alerte: true };
  if (f.reussite_90_pct < 85) return { texte: `${base} La fourchette est trop étroite pour cet actif : attendez-vous à plus de surprises.`, alerte: true };
  return { texte: base, alerte: false };
}

/** Barre de la fourchette : zone 90 %, zone 50 %, cours du jour. */
function barre(f, cours) {
  const [a, d] = f.zone_90_pct, [b, c] = f.zone_50_pct;
  const min = Math.min(a, 0) * 1.06, max = Math.max(d, 0) * 1.06;
  const x = (v) => `${(((v - min) / (max - min)) * 100).toFixed(1)}%`;
  const largeur = (u, v) => `${(((v - u) / (max - min)) * 100).toFixed(1)}%`;
  return el('div', { class: 'labo-fourchette', role: 'img', 'aria-label': `Zone 50 % : ${pct(b)} à ${pct(c)}. Zone 90 % : ${pct(a)} à ${pct(d)}.` },
    el('div', { class: 'labo-rail' },
      el('span', { class: 'labo-z90', style: { left: x(a), width: largeur(a, d) } }),
      el('span', { class: 'labo-z50', style: { left: x(b), width: largeur(b, c) } }),
      el('span', { class: 'labo-cours', style: { left: x(0) } })),
    el('ul', { class: 'labo-zones' },
      el('li', { class: 'labo-cle labo-cle--50' }, '1 chance sur 2 : ', el('b', { class: 'mono' }, `${pct(b)} à ${pct(c)}`), el('small', { class: 'mono' }, `${prix(f.zone_50_prix[0])} à ${prix(f.zone_50_prix[1])}`)),
      el('li', { class: 'labo-cle labo-cle--90' }, '9 chances sur 10 : ', el('b', { class: 'mono' }, `${pct(a)} à ${pct(d)}`), el('small', { class: 'mono' }, `${prix(f.zone_90_prix[0])} à ${prix(f.zone_90_prix[1])}`)),
      el('li', { class: 'labo-cle labo-cle--cours' }, 'Cours actuel : ', el('b', { class: 'mono' }, prix(cours)))));
}

const carte = (nom, ...contenu) => el('div', { class: 'labo-carte' }, el('h4', {}, nom), ...contenu);

export function contenu(m) {
  if (!m) return [el('p', { class: 'sante-ligne' }, 'Pas encore mesuré pour cet actif.')];
  if (m.absent) return [el('p', { class: 'sante-ligne' }, `Non mesuré : ${m.absent}.`)];
  const e = m.exces, v = m.volatilite, f = m.fourchette, r = f ? lireReussite(f) : null;
  const depuis = `depuis ${e.depuis.slice(0, 4)}`;
  return [
    carte('Fourchette à 1 mois', ...(f ? [barre(f, m.cours), el('p', { class: r.alerte ? 'labo-alerte' : '' }, r.texte)] : [el('p', {}, 'Il faut 2 ans de cours : historique trop court.')])),
    el('div', { class: 'labo-grille' },
      carte('Tendance',
        el('ul', { class: 'labo-gains' }, [3, 6, 12].map((k) => el('li', {}, el('span', {}, `${k} mois`), el('b', { class: 'mono' }, pct(m.tendance[k]?.gain_pct)), el('small', { class: 'mono' }, ok(m.tendance[k]?.force) ? `force ${variation(m.tendance[k].force, 1, '')}` : '')))),
        el('p', {}, lireTendance(m.tendance)), el('p', { class: 'chef-petit' }, 'Force : gain divisé par la variation habituelle. Au-delà de 1, mouvement plus grand que d’habitude.')),
      carte('Volatilité', el('b', { class: 'mono labo-chiffre' }, `${nombre(v.niveau_pct)} % par an`), el('p', {}, lireRang(v.rang_pct, 'Plus agité que', v.annees >= 4.5 ? 'sur 5 ans' : `sur ${nombre(v.annees, 1)} ans`))),
      carte('Excès',
        el('p', {}, el('b', { class: 'mono' }, pct(e.ecart_mm200_pct)), ' par rapport à sa moyenne 200 jours. ', lireRang(e.ecart_rang_pct, 'Écart plus haut que', depuis)),
        el('p', {}, el('b', { class: 'mono' }, pct(e.baisse_pct)), ` depuis son sommet du ${dateFr(e.sommet_date)}. `, e.baisse_pct === 0 ? '' : lireRang(e.baisse_rang_pct, 'Baisse plus profonde que', depuis)))),
    el('p', { class: 'chef-petit' }, `Cours du ${dateFr(m.date)}, dividendes réinvestis, Yahoo Finance. Fourchette tirée des 2 dernières années de l’actif : une crise plus ancienne n’y figure pas. Sans effet sur les notes ni les signaux.`),
  ];
}

/** Section prête à insérer dans une fiche. `fichier` : 'marches' pour un fonds pays ou une matière première ; `precision` : ce qui est mesuré. */
export function blocLabo(symbole, { fichier = fichierLabo(symbole ?? ''), precision } = {}) {
  if (!symbole) return null;
  const zone = el('div', { class: 'labo' }, el('p', { class: 'sante-ligne' }, 'Chargement…'));
  charger(fichier).then((d) => zone.replaceChildren(...(d ? contenu(d[symbole]) : [el('p', { class: 'sante-ligne' }, 'Labo maths : données absentes.')])));
  return el('section', {}, el('h3', { class: 'section-titre' }, 'Labo maths', el('small', {}, `probabilité, pas prévision${precision ? ` · ${precision}` : ''}`)), zone);
}
