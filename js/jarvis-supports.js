/* ==========================================================================
   Jarvis : écrans à ouvrir pour appuyer ce qu'il dit (calculs sans affichage, testés avec node --test).
   Recherche de noms dans sa réponse : entreprises, pays, matières premières, puis sujets suivis par un agent.
   Rien n'est deviné : sans nom reconnu, aucun écran n'est proposé.
   ========================================================================== */

import { normaliser } from './outils.js';

export const MAX_SUPPORTS = 3;
const MOTS = /[\p{L}\p{N}&]+/gu;
const SUFFIXES = new Set('inc incorporated corp corporation company co ltd limited plc llc lp nv sa se ag ab asa oyj spa kgaa holding holdings group and the'.split(' '));
/** Noms d'entreprises qui désignent autre chose dans une phrase de Jarvis (indice, mot courant). */
const AMBIGUS = new Set(['nasdaq', 'dow', 'next', 'global', 'euronext', 'moody']);

/** Noms qui sont aussi des mots : en début de phrase, la majuscule ne prouve rien ; il faut les retrouver dans les données ou la question. */
const COURANTS = new Set('argan ball banner bill block cactus canal carnival city comet compass crane crown dave deluxe diodes diploma disco eternal everest flex inter integer interface legend lion match mara news noble nova orange partners people perimeter pool post reply seven spire stride target titan toast unite universal urban vale visa'.split(' '));

const decouper = (texte) => [...String(texte ?? '').matchAll(MOTS)].map((m) => ({ brut: m[0], mot: normaliser(m[0]), debut: m.index, fin: m.index + m[0].length }));

/** Nom sans forme juridique : « Astellas Pharma Inc. » → astellas, pharma. « N.V. », « S.A. » : lettres isolées à la fin. */
function motsNom(nom) {
  const m = decouper(nom);
  while (m.length > 1 && (SUFFIXES.has(m.at(-1).mot) || m.at(-1).mot.length === 1)) m.pop();
  return m;
}

/** Index des noms : premier mot → noms possibles, du plus long au plus court. */
export function indexNoms({ entreprises = [], pays = [] }) {
  const index = new Map(), pris = new Map();
  const ajouter = (mots, libelle, route, genre) => {
    const cle = mots.map((m) => m.mot).join(' ');
    if (!cle || pris.has(cle)) return; // même nom (deux cotations) : la première, la plus grosse, est gardée
    pris.set(cle, true);
    const x = { mots: mots.map((m) => m.mot), brut: mots.map((m) => m.brut).join(' '), libelle, route, genre };
    index.set(x.mots[0], [...(index.get(x.mots[0]) ?? []), x]);
  };
  for (const p of pays) ajouter(decouper(p.nom), p.nom, { type: 'pays', id: p.code }, 'pays');
  const noms = entreprises.map((e) => ({ e, m: motsNom(e.nom) }));
  for (const { e, m } of noms) ajouter(m, m.map((x) => x.brut).join(' '), { type: 'entreprise', id: e.ticker }, 'actif');
  // Nom long, souvent dit en deux mots ; retenu seulement si aucune autre société ne commence pareil
  const debuts = new Map();
  const debut = (m) => m.slice(0, 2).map((x) => x.mot).join(' ');
  for (const { m } of noms) if (m.length > 1) debuts.set(debut(m), (debuts.get(debut(m)) ?? 0) + 1);
  for (const { e, m } of noms) if (m.length > 2 && debuts.get(debut(m)) === 1 && m[1].mot.length > 3) ajouter(m.slice(0, 2), m.slice(0, 2).map((x) => x.brut).join(' '), { type: 'entreprise', id: e.ticker }, 'actif');
  for (const l of index.values()) l.sort((a, b) => b.mots.length - a.mots.length);
  return index;
}

const MATIERES = [
  ['or', 'Or', /\b(?:l|d)['’]or\b|\bonce d['’]or\b/], ['argent', 'Argent', /\bargent[- ]metal\b|\bonce d['’]argent\b/],
  ['platine', 'Platine', /\bplatine\b/], ['palladium', 'Palladium', /\bpalladium\b/], ['cuivre', 'Cuivre', /\bcuivre\b/], ['aluminium', 'Aluminium', /\baluminium\b/], ['uranium', 'Uranium', /\buranium\b/],
  ['brent', 'Pétrole Brent', /\bbrent\b/], ['wti', 'Pétrole WTI', /\bwti\b|\bpetrole\b(?! brent)/], ['gaz_europe', 'Gaz européen', /\bgaz europeen\b|\bttf\b/], ['gaz_us', 'Gaz américain', /\bgaz (?:naturel|americain)\b/],
  ['ble', 'Blé', /\bble\b/], ['soja', 'Soja', /\bsoja\b/], ['cafe', 'Café', /\bcafe\b/], ['sucre', 'Sucre', /\bsucre\b/], ['cacao', 'Cacao', /\bcacao\b/], ['coton', 'Coton', /\bcoton\b/],
].map(([id, libelle, dit]) => ({ libelle, route: { type: 'matieres', id }, dit, genre: 'actif' }));
const MAIS = /\b[Mm]aïs\b/; // avec son tréma : « mais » est partout

/** `dit` : reconnu dans une réponse ; `demande` : suffit dans « ouvre… ». */
const SUJETS = [
  ['Marchés', { type: 'accueil', id: 'marches' }, /\bnasdaq\b|\bs&p\b|\bcac 40\b|\bdow jones\b|\bindices? boursiers?\b/, /\bmarches?\b|\bbourses?\b/],
  ['Risque', { type: 'accueil', id: 'risque' }, /\bstress financier\b|\b(?:score|niveau) de (?:risque|stress)\b|\bstress est\b|\bpalier\b|\bhigh yield\b|\bvix\b|\bcredit (?:fragile|americain)\b/, /\brisques?\b|\bstress\b/],
  ['Macro', { type: 'accueil', id: 'macro' }, /\bralentissement inflationniste\b|\bsurchauffe\b|\bphase (?:economique|macro)\b|\binflation\b|\brecession\b|\bcourbe des taux\b|\bbanques? centrales?\b/, /\bmacro\b|\beconomie\b/],
  ['Géopolitique', { type: 'accueil', id: 'geopolitique' }, /\bgeopolitiques?\b|\bguerre\b|\bblocus\b|\btensions militaires\b|\bsanctions\b/, /\bactualites?\b/],
  ['Signaux d’achat forts', { type: 'signaux-forts' }, /\bsignaux d['’]achat\b|\bsignaux forts\b/, null, 'liste'],
  ['Recommandations', { type: 'conseils' }, /\bmes recommandations\b|\bpistes? a etudier\b/, /\brecommandations?\b|\bconseils?\b/, 'liste'],
  ['Initiés', { type: 'inities' }, /\binities\b|\bdirigeants\b.{0,30}\bachet|\bachats? (?:de|des) dirigeants\b/, /\bdirigeants\b/],
  ['Anticipation', { type: 'anticipation' }, /\bagent anticipation\b|\bcas d['’]anticipation\b/, /\banticipation\b/],
  ['Précédents historiques', { type: 'precedents' }, /\bprecedents historiques\b/, /\bprecedents\b/],
  ['Backtest', { type: 'backtest' }, /\bresultats? du backtest\b/, /\bbacktest\b/],
  ['Trader démo', { type: 'portefeuille' }, /\btrader demo\b|\bportefeuille demo\b/, /\btrader\b/],
  ['Où investir', { type: 'investir' }, /\bou investir\b/, null, 'liste'],
  ['Mes portefeuilles', { type: 'mes-portefeuilles' }, null, /\bmes portefeuilles?\b|\bmon portefeuille\b/],
  ['Santé des agents', { type: 'sante' }, null, /\bsante des agents\b|\betat des agents\b/],
  ['Classement', { type: 'classement' }, null, /\bglobe\b|\bcarte du monde\b|\bclassement\b|\bflux (?:des )?etf\b/],
  ['Accueil', { type: 'accueil' }, null, /\baccueil\b/],
].map(([libelle, route, dit, demande, genre = 'sujet']) => ({ libelle, route, dit, demande, genre })); // 'liste' : inutile si un actif de la liste est cité

/** Sans accents ni majuscules, à longueur égale : les positions restent celles du texte. */
const plat = (t) => [...t].map((c) => { const n = c.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); return n.length === c.length ? n : c; }).join('');
const cleRoute = (r) => `${r.type}/${r.id ?? ''}`;

/** Tout ce qui est nommé dans un texte, dans l'ordre. `surs` : texte où un nom confirme un mot de début de phrase. */
function reperer(texte, index, { demande = false, surs = '' } = {}) {
  const trouves = [], p = plat(texte), mots = decouper(texte), connus = ` ${decouper(surs).map((m) => m.mot).join(' ')} `;
  for (let i = 0; i < mots.length; i++) {
    const m = mots[i];
    if (!/^[\p{Lu}\p{N}]/u.test(m.brut) && !demande) continue;
    const x = (index.get(m.mot) ?? []).find((c) => {
      if (!c.mots.every((mot, k) => mots[i + k]?.mot === mot)) return false;
      if (c.genre === 'pays' || c.mots.length > 1) return true;
      if (AMBIGUS.has(c.mots[0]) || /^\d+$/.test(c.mots[0])) return false;
      if (c.mots[0].length < 4) return m.brut === c.brut && m.brut === m.brut.toUpperCase();
      const debutPhrase = !/[\p{L}\p{N},;:’'(«-]\s*$/u.test(texte.slice(0, m.debut));
      return !debutPhrase || demande || !COURANTS.has(c.mots[0]) || connus.includes(` ${c.mots[0]} `);
    });
    if (!x) continue;
    trouves.push({ libelle: x.libelle, route: x.route, genre: x.genre, position: m.debut });
    i += x.mots.length - 1;
  }
  for (const s of [...MATIERES, ...SUJETS]) {
    const k = [s.dit, demande ? s.demande : null].map((r) => (r ? p.search(r) : -1)).filter((n) => n >= 0);
    if (k.length) trouves.push({ libelle: s.libelle, route: s.route, genre: s.genre, position: Math.min(...k) });
  }
  const mais = texte.search(MAIS);
  if (mais >= 0) trouves.push({ libelle: 'Maïs', route: { type: 'matieres', id: 'mais' }, genre: 'actif', position: mais });
  const vus = new Set();
  return trouves.sort((a, b) => a.position - b.position).filter((t) => !vus.has(cleRoute(t.route)) && vus.add(cleRoute(t.route)));
}

/** Fiche (entreprise, pays, matière première) nommée dans une demande d'ouverture, ou null. */
export const ficheNommee = (cible, index) => reperer(cible, index, { demande: true }).find((x) => x.genre !== 'sujet' && x.genre !== 'liste') ?? null;

const ORDRE = /\b(?:ouvre|ouvrir|montre|montrer|affiche|afficher|va sur|va dans|aller sur|emmene|retourne|reviens)\b/;

/**
 * Écrans à l'appui d'une réponse : { ordre, liste } ; `ordre` : écran demandé (« ouvre la fiche Apple »), à ouvrir tout de suite.
 * Les actifs cités passent avant les sujets, et les sujets avant les pays (un pays est souvent cité en passant).
 */
export function supportsReponse({ question = '', reponse = '' }, index, { surs = '' } = {}) {
  const o = plat(question).search(ORDRE);
  const ordre = o >= 0 ? reperer(question.slice(o), index, { demande: true })[0] ?? null : null;
  let cites = reperer(reponse, index, { surs: `${surs} ${question}` });
  if (!cites.length && !ordre) cites = reperer(question, index, { demande: false }).map((x) => ({ ...x, position: 0 }));
  const rang = { actif: 0, sujet: 1, liste: 2, pays: 3 };
  let gardes = cites.filter((x) => !ordre || cleRoute(x.route) !== cleRoute(ordre.route));
  if (gardes.some((x) => x.genre === 'sujet')) gardes = gardes.filter((x) => x.genre !== 'pays');
  if (gardes.some((x) => x.genre === 'actif')) gardes = gardes.filter((x) => x.genre !== 'liste');
  gardes = [...gardes].sort((a, b) => rang[a.genre] - rang[b.genre] || a.position - b.position).slice(0, MAX_SUPPORTS).sort((a, b) => a.position - b.position);
  return { ordre, liste: gardes };
}

const LETTRES_PAR_S = 15, ECART_MS = 5000;
/** Moment d'ouverture de chaque écran après le début de la voix : quand le nom est prononcé, avec le temps de regarder le précédent. */
export function moments(liste) {
  let libre = 0;
  return liste.map((x) => { const t = Math.max(libre, (x.position / LETTRES_PAR_S) * 1000); libre = t + ECART_MS; return Math.round(t); });
}
