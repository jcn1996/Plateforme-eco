/* Recommandations de Jarvis : trois listes courtes (actions, indices pays, thématiques), lues dans data/jarvis.json.
   Lecture seule ; les règles sont dans agents/jarvis/conseils.py. */
import { el, nombre } from './outils.js';

let donnees; // undefined : pas encore lu ; null : indisponible
let promesse = null;
let luA = 0;
const FRAICHEUR_MS = 15 * 60 * 1000; // l'appli peut rester ouverte toute la journée

export const conseilsCharges = () => donnees;

export function chargerConseils() {
  if (!promesse || Date.now() - luA > FRAICHEUR_MS) {
    luA = Date.now();
    promesse = fetch('data/jarvis.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => j?.donnees?.conseils ?? null)
      .catch(() => null)
      .then((x) => { donnees = x ?? donnees ?? null; if (!x) promesse = null; return donnees; });
  }
  return promesse;
}

const jour = (iso) => (iso ? String(iso).slice(0, 10).split('-').reverse().join('/') : 'date inconnue');

/** Évolution du cours depuis le premier conseil (null si rien à comparer). */
export function evolution(x) {
  if (!(x.cours > 0) || !(x.cours_depuis > 0) || !(x.date_cours > x.depuis)) return null; // cours plus récent que le premier conseil
  return (x.cours / x.cours_depuis - 1) * 100;
}

/** Nombre d'idées par fiabilité : { solides, pistes, attentes }. */
export function compter(c) {
  const t = [...(c?.actions ?? []), ...(c?.indices ?? []), ...(c?.themes ?? [])];
  const n = (a) => t.filter((x) => x.action === a).length;
  return { solides: n('Achat envisageable'), pistes: n('Piste à étudier'), attentes: t.length - n('Achat envisageable') - n('Piste à étudier') };
}

export const texteRaccourci = (c) => (c ? 'Recommandations de Jarvis' : null);

const CLASSES = { 'Achat envisageable': 'cs-oui', 'Piste à étudier': 'cs-piste' };
const SENS = { 1: ['pour', 'sf-ok', '✓'], 0: ['neutre', 'sf-non', '–'], '-1': ['contre', 'cs-contre', '✕'] };

function liste(titre, textes) {
  return textes?.length ? [el('h4', {}, titre), el('ul', { class: 'cs-points' }, textes.map((t) => el('li', {}, t)))] : [];
}

function carte(x, taille, nav) {
  const e = evolution(x);
  const nom = x.famille === 'action' && nav?.entrepriseExiste?.(x.cle)
    ? el('button', { class: 'lien', type: 'button', onclick: () => nav.ouvrirEntreprise(x.cle) }, x.nom) : x.nom;
  return el('article', { class: 'carte cs-carte' },
    el('div', { class: 'sf-tete' }, el('h3', { class: 'sf-nom' }, nom, el('small', { class: 'mono' }, ` ${x.symbole}`))),
    el('p', { class: 'cs-ligne' }, el('span', { class: `cs-action ${CLASSES[x.action] ?? 'cs-attente'}` }, x.action), ` Confiance ${x.confiance} · ${x.favorables} pour, ${x.defavorables} contre`),
    el('p', { class: 'cs-cle' }, el('strong', {}, 'Pour : '), x.pour[0]),
    el('p', { class: 'cs-cle' }, el('strong', {}, 'Contre : '), x.contre[0]),
    el('p', { class: 'cs-cle' }, el('strong', {}, 'Point d’entrée : '), x.entree),
    x.doublon ? el('p', { class: 'cs-cle cs-note' }, x.doublon) : null,
    el('details', { class: 'pe-replie' }, el('summary', {}, 'Détail et avis de chaque agent'),
      ...liste('Autres arguments pour', x.pour.slice(1)),
      ...liste('Autres arguments contre', x.contre.slice(1)),
      ...liste('J’ai tort si', x.changer_avis),
      el('h4', {}, 'Avis des agents'),
      el('ul', { class: 'sf-signaux' }, x.avis.map((a) => {
        const [lu, classe, marque] = SENS[a.sens] ?? ['donnée absente', 'sf-inconnu', '?'];
        return el('li', { class: classe }, el('span', { 'aria-hidden': 'true' }, `${marque} `), el('span', { class: 'visuellement-cache' }, `${lu} : `), el('strong', {}, a.nom), ` — ${a.texte}`);
      })),
      el('p', { class: 'chef-petit' }, `Taille prudente : ${taille}`),
      x.note_fonds ? el('p', { class: 'chef-petit' }, x.note_fonds) : null),
    el('p', { class: 'chef-petit' }, x.cours != null ? `Cours ${nombre(x.cours, 2)} ${x.devise ?? ''} au ${jour(x.date_cours)}` : 'Cours indisponible',
      ` · dans la liste depuis le ${jour(x.depuis)}`, e == null ? '' : ` (${e > 0 ? '+' : e < 0 ? '−' : ''}${nombre(Math.abs(e), 1)} % depuis)`));
}

function section(titre, aide, lignes, taille, nav) {
  return [el('h3', { class: 'section-titre' }, titre, el('small', {}, ` ${aide}`)),
    lignes?.length ? el('div', { class: 'sf-liste' }, lignes.map((x) => carte(x, taille, nav)))
      : el('p', { class: 'sf-aucun' }, 'Rien à faire aujourd’hui.')];
}

export function ecranConseils(c, nav) {
  const entete = el('header', {}, el('div', { class: 'fiche-surtitre' }, 'Jarvis · synthèse de tous les agents'), el('h2', { class: 'fiche-titre' }, 'Recommandations'));
  if (c === undefined) return [entete, el('p', { class: 'sante-ligne' }, 'Chargement…')];
  if (!c) return [entete, el('p', { class: 'sante-ligne' }, 'Recommandations pas encore disponibles : elles sont calculées chaque matin vers 8 h UTC.')];
  if (!c.disponible) return [entete, el('p', { class: 'sf-aucun', role: 'status' }, 'Je ne peux rien conseiller aujourd’hui.'), el('p', { class: 'chef-petit' }, (c.manques ?? []).join(' ; '))];
  const n = compter(c);
  const pluriel = (k, un, des) => `${k} ${k > 1 ? des : un}`;
  return [
    entete,
    el('p', { class: 'chef-avertissement' }, 'Des pistes argumentées, pas des certitudes : ces signaux ne sont pas encore validés par le backtest. Avis automatique, sans prise en compte de votre situation.'),
    el('p', { class: 'cs-resume' }, `Au ${jour(c.date)} : ${pluriel(n.solides, 'achat envisageable', 'achats envisageables')}, ${pluriel(n.pistes, 'piste à étudier', 'pistes à étudier')}, ${n.attentes} à attendre.`),
    el('p', { class: 'chef-petit' }, `Climat : risque « ${c.contexte?.palier ?? 'inconnu'} », économie mondiale en ${(c.contexte?.phase_monde ?? 'phase inconnue').toLowerCase()}. ${c.taille}`),
    (c.manques ?? []).length ? el('p', { class: 'chef-petit sf-inconnu' }, `Données manquantes : ${c.manques.join(' ; ')}.`) : null,
    ...section('Actions', 'un titre par secteur', c.actions, c.taille, nav),
    ...section('Indices pays', 'via un fonds coté', c.indices, c.taille, nav),
    ...section('Thématiques', 'un secteur, via un fonds coté', c.themes, c.taille, nav),
    (c.ecartees ?? []).length ? el('details', { class: 'pe-replie' }, el('summary', {}, `Écartées, et pourquoi (${c.ecartees.length})`),
      el('ul', { class: 'cs-points' }, c.ecartees.map((x) => el('li', {}, el('strong', {}, x.nom), ` (${x.origine}) : ${x.raisons.join(' ; ')}.`)))) : null,
    el('p', { class: 'chef-petit' }, c.regle),
  ];
}
