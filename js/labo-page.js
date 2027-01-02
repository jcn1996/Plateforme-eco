/* Page « Labo maths » (#/labo) : synthèse, jauges des 5 grands actifs, actifs les plus tendus, recherche, formules.
   Probabilité, pas prévision. Données et règles : data/labo/synthese.json, data/labo/index.json (agents/labo/synthese.py, regles.md). */
import { el, nombre } from './outils.js';
import { charger, contenu, pct } from './labo.js';

let donnees; // undefined : pas encore lu ; null : indisponible
let promesse = null, luA = 0;

export const syntheseLaboChargee = () => donnees;

export function chargerSyntheseLabo() {
  if (!promesse || Date.now() - luA > 15 * 60 * 1000) {
    luA = Date.now();
    promesse = fetch('data/labo/synthese.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null)).then((j) => j?.donnees ?? null).catch(() => null)
      .then((x) => { donnees = x ?? donnees ?? null; if (!x) promesse = null; return donnees; });
  }
  return promesse;
}

const jourCourt = (d) => String(d).slice(5, 10).split('-').reverse().join('/');

/** Lignes des modèles d'un actif : [nom, valeur, explication]. Un modèle masqué n'apparaît pas. */
export function lignesModeles(a) {
  const o = a.option;
  return [
    ['Mouvement attendu en 1 mois', `±${nombre(a.mois_pct)} %`, `Dépassé environ 1 mois sur 3. Méthode : ${a.methode === 'garch' ? 'GARCH' : 'volatilité récente'}.`],
    a.agite_pct == null ? null : ['Marché agité', `${nombre(a.agite_pct, 0)} % de probabilité`, 'D’après les seules séances déjà passées.'],
    ['Perte moyenne des pires séances', pct(a.es_pct), `Moyenne des séances les plus basses : 1 sur 20. Méthode : ${a.es_methode === 'garch' ? 'historique corrigé par GARCH' : 'historique des 2 dernières années'}.`],
    o ? ['Ce que les options attendent', `${nombre(o.implicite_pct)} % par an`, `Option d’achat ${o.fonds} à ${nombre(o.exercice)} $, échéance ${jourFr(o.echeance)} : ${nombre(o.prix, 2)} $ sur le marché le ${jourCourt(o.date)}, ${nombre(o.prix_modele, 2)} $ avec la volatilité prévue (${nombre(a.volatilite_pct)} % par an).`]
      : ['Ce que les options attendent', 'n. d.', 'Prix des options absents ou périmés.'],
    a.kelly_pct == null ? null : ['Part maximale (un quart de Kelly)', `${nombre(a.kelly_pct, 0)} %`, 'Plafond théorique, pas un conseil.'],
  ].filter(Boolean);
}

/** Modèles masqués, dits en clair. */
export const modelesMasques = (essais) => Object.values(essais ?? {}).filter((e) => !e.garde).map((e) => `${e.nom} : ${e.t == null ? 'pas assez d’essais' : e.t <= 0 ? 'fait moins bien que la méthode simple' : 'gain trop faible, peut-être dû au hasard'}${e.essais ? ` (${nombre(e.essais, 0)} essais passés)` : ''}.`);

/** Carte d'un écart : le modèle dit, le marché dit, explications possibles, ce qui a suivi. */
export function lignesEcart(c) {
  if (c.etat === 'non fiable') return [['Non fiable', c.raison]];
  return [['Le modèle dit', c.modele], ['Le marché dit', c.marche],
    ['Niveau de l’écart', c.rang_pct >= 50 ? `Plus haut que ${nombre(Math.min(99, c.rang_pct), 0)} % des écarts depuis ${nombre(c.annees, 0)} ans.` : `Plus bas que ${nombre(Math.min(99, 100 - c.rang_pct), 0)} % des écarts depuis ${nombre(c.annees, 0)} ans.`],
    ...(c.explications ? [['Explications possibles', `${c.explications.join(' ; ')}.`]] : []), ...(c.suite ? [['Ce qui a suivi', c.suite.texte]] : [])];
}
/** Pastille d'une carte : couleur et mot. */
export const pastilleEcart = (c) => (c.etat === 'non fiable' ? ['neutre', 'non fiable'] : c.options ? [{ 'bon marché': 'calme', 'chères': 'tendu' }[c.prix] ?? 'neutre', c.prix] : c.etat === 'inhabituel' ? ['tendu', 'inhabituel'] : ['neutre', 'habituel']);

const borne = (x) => Math.max(0, Math.min(100, x));
const jourFr = (d) => String(d).slice(0, 10).split('-').reverse().join('/');

/** Les 4 jauges d'un actif : { nom, part (0 à 100, null si non mesurable), valeur, etat }. */
export function jauges(g) {
  const m = g.mesure, t = m?.tendance?.['6'], v = m?.volatilite, e = m?.exces, f = m?.fourchette;
  const rang = (x) => (x == null ? null : borne(x));
  return [
    { nom: 'Tendance', part: t?.force == null ? null : borne(50 + (t.force / 3) * 50), valeur: t?.gain_pct == null ? 'n. d.' : `${pct(t.gain_pct)} en 6 mois`, etat: g.etats?.tendance ?? null, centre: true },
    { nom: 'Volatilité', part: rang(v?.rang_pct), valeur: v?.niveau_pct == null ? 'n. d.' : `${nombre(v.niveau_pct)} % par an`, etat: g.etats?.volatilite ?? null },
    { nom: 'Excès', part: rang(e?.ecart_rang_pct), valeur: e?.ecart_mm200_pct == null ? 'n. d.' : `${pct(e.ecart_mm200_pct)} face à sa moyenne`, etat: g.etats?.exces ?? null, centre: true },
    { nom: 'Fourchette 1 mois', zone: f ? f.zone_90_pct : null, valeur: f ? `${pct(f.zone_90_pct[0], 0)} à ${pct(f.zone_90_pct[1], 0)}` : 'n. d.', etat: null },
  ];
}

const sansAccent = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

/** Recherche par nom ou symbole : débuts de nom ou de symbole d'abord, 8 résultats au plus. */
export function chercher(index, demande) {
  const q = sansAccent(demande.trim());
  if (q.length < 2) return [];
  const note = ([s, n]) => { const a = sansAccent(n), b = s.toLowerCase(); return b === q ? 0 : a.startsWith(q) ? 1 : b.startsWith(q) ? 2 : a.includes(` ${q}`) ? 3 : a.includes(q) ? 4 : 9; };
  return index.map((x) => [note(x), x]).filter(([k]) => k < 9).sort((a, b) => a[0] - b[0] || a[1][1].length - b[1][1].length).slice(0, 8).map(([, x]) => x);
}

const FORMULES = [
  ['Tendance', 'Gain sur 6 mois ÷ (volatilité d’un an × √0,5). Entre −0,5 et 0,5 : pas de tendance nette. Au-delà de 1,5 : mouvement très fort.'],
  ['Volatilité', 'Écart-type des 20 dernières variations quotidiennes × √252. La jauge montre son rang sur 5 ans : 80 veut dire « plus agité que 80 % du temps ».'],
  ['Excès', 'Cours ÷ moyenne des 200 dernières séances − 1. La jauge montre son rang sur 10 ans au plus : tendu dans les 5 % extrêmes.'],
  ['Fourchette à 1 mois', '1 000 mois fictifs, faits de morceaux de 5 séances tirés dans les 2 dernières années. 9 mois fictifs sur 10 finissent dans la zone affichée.'],
  ['Écarts', 'Écart du jour classé parmi ses écarts passés. Inhabituel : parmi les 5 % les plus hauts ou les plus bas. Options : vert bon marché, orange chères, gris normal.'],
  ['GARCH(1,1)', 'Variance de demain = ω + α × (dernière variation)² + β × (variance du jour). Réglé sur le passé, prolongé sur 21 séances.'],
  ['Régimes de Hamilton', 'Deux états, calme et agité, chacun avec sa volatilité. Probabilité filtrée : mise à jour après chaque séance, jamais corrigée après coup.'],
  ['Pires séances (Expected Shortfall 95 %)', 'Moyenne des 5 % de séances les plus basses, sur 504 séances.'],
  ['Black-Scholes', 'Volatilité implicite : celle qui redonne le prix de l’option la plus proche du cours, à 30 jours environ.'],
  ['Kelly', '(Gain annuel moyen passé − taux sans risque) ÷ variance annuelle, divisé par 4, entre 0 et 100 %.'],
  ['Sharpe dégonflé', 'Probabilité que le meilleur résultat du backtest dépasse ce que la chance seule aurait donné, vu le nombre d’essais.'],
  ['Modèle affiché ou masqué', 'Chaque prévision est rejouée dans le passé, sans donnée future, face à une ou deux méthodes simples. Masquée si le gain n’est pas net (test de Diebold et Mariano, t > 1,28).'],
  ['Actifs les plus tendus', 'Écart à la moyenne 200 jours dans les 5 % extrêmes de l’historique, classé par écart ÷ volatilité d’un an.'],
];

function jauge(j) {
  const zone = j.zone ? { left: `${borne(50 + j.zone[0])}%`, width: `${borne(50 + j.zone[1]) - borne(50 + j.zone[0])}%` } : null; // échelle : −50 % à +50 %
  return el('div', { class: 'lp-jauge' },
    el('span', {}, j.nom, j.etat ? el('em', { class: `lp-etat lp-etat--${j.etat}` }, j.etat) : null), el('b', { class: 'mono' }, j.valeur),
    el('span', { class: `lp-rail${j.etat ? ` lp-rail--${j.etat}` : ''}`, 'aria-hidden': 'true' },
      j.centre || zone ? el('u', {}) : null, zone ? el('i', { class: 'lp-zone', style: zone }) : j.part == null ? null : el('i', { style: { left: `${j.part}%` } })));
}

/** Détail d'un actif, chargé au toucher. */
function repliable(resume, fichier, symbole, pied) {
  const zone = el('div', { class: 'labo' });
  const d = el('details', { class: 'lp-detail' }, el('summary', {}, resume), zone);
  d.addEventListener('toggle', () => {
    if (!d.open || zone.childElementCount) return;
    zone.replaceChildren(el('p', { class: 'sante-ligne' }, 'Chargement…'));
    charger(fichier).then((x) => zone.replaceChildren(...(x ? contenu(x[symbole]) : [el('p', { class: 'sante-ligne' }, 'Données absentes.')]), ...(pied ? [pied] : [])));
  });
  return d;
}

function sectionEcarts(x) {
  if (!x) return null;
  const jours = (Date.now() - Date.parse(x.date)) / 864e5;
  const detail = (c) => el('dl', { class: 'lp-ecart' }, lignesEcart(c).flatMap(([n, t]) => [el('dt', {}, n), el('dd', {}, t)]));
  const etat = (c) => { const [k, mot] = pastilleEcart(c); return el('em', { class: `lp-pastille lp-pastille--${k}` }, mot); };
  return el('section', {}, el('h3', { class: 'section-titre' }, 'Écarts entre modèle et marché'),
    el('p', { class: 'sante-ligne' }, x.phrase, jours > 5 ? ` Calcul du ${jourFr(x.date)} : ancien.` : ''),
    x.cartes.filter((c) => c.alerte).map((c) => el('div', { class: 'carte lp-actif' }, el('h3', {}, c.titre, etat(c)), detail(c))),
    el('div', { class: 'lp-liste' }, x.cartes.filter((c) => !c.alerte).map((c) => el('details', { class: 'lp-detail' }, el('summary', {}, el('span', { class: 'lp-nom' }, c.titre), etat(c)), detail(c)))),
    el('p', { class: 'lp-note' }, `Un écart n’est pas une erreur du marché.${x.dates_resultats ? '' : ' Dates des prochains résultats indisponibles.'}`));
}

function sectionModeles(m) {
  if (!m) return null;
  const jours = (Date.now() - Date.parse(m.date)) / 864e5, masques = modelesMasques(m.essais), sh = m.sharpe;
  return el('section', {}, el('h3', { class: 'section-titre' }, 'Modèles avancés'),
    el('p', { class: 'carte lp-synthese' }, m.phrase, jours > 5 ? el('small', {}, ` Calcul du ${jourFr(m.date)} : ancien.`) : null),
    el('div', { class: 'lp-liste' }, m.actifs.map((a) => el('details', { class: 'lp-detail' },
      el('summary', {}, el('span', { class: 'lp-nom' }, a.nom, el('small', {}, `cours du ${jourFr(a.date)}`)), el('b', { class: 'mono' }, `±${nombre(a.mois_pct)} % / mois`)),
      el('dl', { class: 'lp-modeles' }, lignesModeles(a).map(([n, v, t]) => el('div', {}, el('dt', {}, n), el('dd', { class: 'mono' }, v), el('small', {}, t))))))),
    sh ? el('p', { class: 'lp-note' }, `Meilleure des ${nombre(sh.essais, 0)} méthodes du backtest (${sh.nom}) : Sharpe de ${nombre(sh.sharpe, 2)}. La chance seule pouvait donner ${nombre(sh.chance, 2)}. ${nombre(sh.probabilite_pct, 0)} % de probabilité qu’elle soit vraiment bonne${sh.probabilite_pct < 95 ? ' : pas assez pour s’y fier' : ''}.`) : null,
    masques.length ? el('details', { class: 'lp-detail lp-formules' }, el('summary', {}, `Modèles masqués (${masques.length})`), el('ul', { class: 'lp-note' }, masques.map((t) => el('li', {}, t)))) : null);
}

export function ecranLabo(s, nav) {
  const entete = el('header', {}, el('div', { class: 'fiche-surtitre' }, 'Analyses · probabilité, pas prévision'), el('h2', { class: 'fiche-titre' }, 'Labo maths'));
  if (s === undefined) return [entete, el('p', { class: 'sante-ligne' }, 'Chargement…')];
  if (!s) return [entete, el('p', { class: 'sante-ligne' }, 'Labo maths indisponible pour l’instant.')];
  const fiche = (symbole, type) => (type === 'entreprise' && nav?.entrepriseExiste?.(symbole) ? el('button', { class: 'bouton', type: 'button', onclick: () => nav.ouvrirEntreprise(symbole) }, 'Ouvrir la fiche') : null);
  const tendus = (titre, l, sens) => el('section', {}, el('h3', { class: 'section-titre' }, titre),
    l.length ? el('div', { class: 'lp-liste' }, l.map((x) => repliable([el('span', { class: 'lp-nom' }, x.nom, el('small', {}, x.type)), el('b', { class: `mono ${sens}` }, pct(x.ecart_pct))], x.fichier, x.symbole, fiche(x.symbole, x.type))))
      : el('p', { class: 'sante-ligne' }, 'Aucun actif dans les 5 % extrêmes.'));
  const resultats = el('div', { class: 'lp-liste', 'aria-live': 'polite' });
  let index = null;
  const lancer = async (champ) => {
    index ??= await charger('index');
    resultats.replaceChildren(...(!index ? [el('p', { class: 'sante-ligne' }, 'Recherche indisponible.')] : champ.value.trim().length < 2 ? []
      : chercher(index, champ.value).map(([sym, nom, type, fichier]) => repliable([el('span', { class: 'lp-nom' }, nom, el('small', {}, `${sym} · ${type}`))], fichier, sym, fiche(sym, type)))));
    if (index && champ.value.trim().length >= 2 && !resultats.childElementCount) resultats.replaceChildren(el('p', { class: 'sante-ligne' }, 'Aucun actif trouvé.'));
  };
  const jours = (Date.now() - Date.parse(s.date)) / 864e5;
  return [entete,
    el('p', { class: `carte lp-synthese${s.etat ? ` lp-synthese--${s.etat}` : ''}` }, s.phrase, jours > 5 ? el('small', {}, ` Calcul du ${jourFr(s.date)} : ancien.`) : null),
    el('input', { class: 'lp-recherche', type: 'search', placeholder: 'Entreprise, pays, matière…', 'aria-label': 'Chercher un actif', autocomplete: 'off', oninput: (e) => lancer(e.target) }), resultats,
    ...s.grands.map((g) => el('section', { class: 'carte lp-actif' }, el('h3', {}, g.nom, g.mesure ? el('small', {}, jourFr(g.mesure.date)) : null),
      ...(g.mesure ? [...jauges(g).map(jauge), repliable('Détail', 'marches', g.symbole)] : [el('p', { class: 'sante-ligne' }, 'Pas de mesure récente.')]))),
    sectionEcarts(s.ecarts), sectionModeles(s.modeles),
    tendus('Les plus tendus à la hausse', s.hausse, 'hausse'), tendus('Les plus tendus à la baisse', s.baisse, 'baisse'),
    el('p', { class: 'lp-note' }, `Écart avec la moyenne des 200 dernières séances. ${nombre(s.compares)} actifs comparés. Tendu ne veut dire ni « acheter » ni « vendre ».`),
    el('details', { class: 'lp-detail lp-formules' }, el('summary', {}, 'Formules'), el('dl', {}, FORMULES.flatMap(([n, t]) => [el('dt', {}, n), el('dd', {}, t)])))].filter(Boolean);
}
