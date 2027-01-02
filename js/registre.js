/* Registre des sociétés proposées à l'achat par Jarvis (#/registre) : date de détection, performance depuis, face au S&P 500.
   Lecture seule. Données et règles : data/registre.json (agents/jarvis/registre.py). */
import { el, nombre } from './outils.js';

let donnees; // undefined : pas encore lu ; null : indisponible
let promesse = null, luA = 0;

export const registreCharge = () => donnees;

export function chargerRegistre() {
  if (!promesse || Date.now() - luA > 15 * 60 * 1000) {
    luA = Date.now();
    promesse = fetch('data/registre.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null)).then((j) => j?.donnees ?? null).catch(() => null)
      .then((x) => { donnees = x ?? donnees ?? null; if (!x) promesse = null; return donnees; });
  }
  return promesse;
}

const ORIGINES = { jarvis: 'recommandation de Jarvis', 'signaux-forts': 'signal d’achat fort' };
export const FILTRES = { toutes: 'Toutes', cours: 'Toujours proposées', retirees: 'Retirées' };
const jour = (iso) => String(iso).slice(0, 10).split('-').reverse().join('/');
const signe = (x, unite = ' %') => `${x > 0 ? '+' : x < 0 ? '−' : ''}${nombre(Math.abs(x), 1)}${unite}`;
const sens = (x) => (x > 0 ? 'hausse' : x < 0 ? 'baisse' : '');

/** Une seule séance connue : le départ est fixé, mais il n'y a encore rien à mesurer. */
export const mesuree = (l) => Boolean(l.mesure && l.mesure.date > l.mesure.depart);

/** Lignes filtrées, triées par date de détection ou par performance (non mesurées à la fin). */
export function lignesRegistre(lignes, filtre = 'toutes', tri = 'date') {
  const l = (lignes ?? []).filter((x) => filtre === 'toutes' || Boolean(x.retrait) === (filtre === 'retirees'));
  const p = (x) => (mesuree(x) ? x.mesure.perf_eur : -Infinity);
  return tri === 'perf' ? l.sort((a, b) => (p(b) === p(a) ? 0 : p(b) - p(a))) : l.sort((a, b) => b.detection.localeCompare(a.detection));
}

/** Phrase du bilan : ce que montrent les chiffres, et s'il est trop tôt pour conclure. */
export function phraseBilan(b) {
  if (!b?.mesurees) return 'Aucune performance mesurée pour l’instant : il faut deux clôtures après la détection.';
  const pluriel = (n, m) => `${n} ${m}${n > 1 ? 's' : ''}`;
  return `${b.gagnantes} en hausse sur ${pluriel(b.mesurees, 'société')} mesurée${b.mesurees > 1 ? 's' : ''}, ${b.battent_indice} ${b.battent_indice > 1 ? 'font' : 'fait'} mieux que le S&P 500.${b.trop_tot ? ` Trop tôt pour juger : ${pluriel(b.jours_median, 'jour')} de recul en général.` : ''}`;
}

function ligne(l, nav) {
  const m = l.mesure, ok = mesuree(l);
  const nom = nav?.entrepriseExiste?.(l.symbole) ? el('button', { class: 'lien', type: 'button', onclick: () => nav.ouvrirEntreprise(l.symbole) }, l.nom) : el('strong', {}, l.nom);
  return el('li', { class: 'rg-ligne' },
    el('div', { class: 'rg-tete' }, el('span', { class: 'rg-nom' }, nom, el('small', { class: 'mono' }, ` ${l.symbole}`)),
      ok ? el('b', { class: `mono ${sens(m.perf_eur)}` }, signe(m.perf_eur)) : el('span', { class: 'rg-attente' }, 'en attente')),
    el('p', { class: 'rg-info' }, `Détectée le ${jour(l.detection)}`, l.retrait ? ` · retirée le ${jour(l.retrait)}` : ' · toujours proposée',
      ok ? el('span', { class: sens(m.ecart) }, ` · ${signe(m.ecart, ' pt')} face au S&P 500`) : null),
    el('details', {}, el('summary', {}, 'Détail'),
      el('ul', {}, [
        `Origine : ${l.origines.map((o) => ORIGINES[o] ?? o).join(' et ')}${l.avis ? ` (${l.avis.toLowerCase()})` : ''}.`,
        l.motif ? `Pourquoi : ${l.motif}` : null,
        m ? `Départ : ${nombre(m.cours_depart, 2)} ${l.devise}, clôture du ${jour(m.depart)}.` : 'Départ : première clôture après la détection, pas encore connue.',
        ok ? `Dernier cours : ${nombre(m.cours, 2)} ${l.devise}, clôture du ${jour(m.date)}, soit ${signe(m.perf_locale)} dans sa monnaie.` : null,
        ok ? `S&P 500 sur la même période : ${signe(m.sp500)}.` : null,
        l.au_retrait ? `Le jour de son retrait : ${signe(l.au_retrait.perf_eur)}, soit ${signe(l.au_retrait.ecart, ' pt')} face au S&P 500.` : null,
        l.retours ? `Retirée puis reproposée ${l.retours} fois.` : null,
      ].filter(Boolean).map((t) => el('li', {}, t)))));
}

export function ecranRegistre(r, nav) {
  const entete = el('header', {}, el('div', { class: 'fiche-surtitre' }, 'Suivi'), el('h2', { class: 'fiche-titre' }, 'Registre des propositions d’achat'));
  if (r === undefined) return [entete, el('p', { class: 'sante-ligne' }, 'Chargement…')];
  if (!r) return [entete, el('p', { class: 'sante-ligne' }, 'Registre indisponible pour l’instant.')];
  const b = r.bilan, zone = el('div', {});
  let filtre = 'toutes', tri = 'date';
  const onglet = (actif, texte, agir) => el('button', { class: `ini-onglet${actif ? ' est-actif' : ''}`, type: 'button', 'aria-pressed': String(actif), onclick: () => { agir(); rendre(); } }, texte);
  const rendre = () => {
    const l = lignesRegistre(r.lignes, filtre, tri);
    zone.replaceChildren(
      el('div', { class: 'ini-onglets' }, Object.entries(FILTRES).map(([k, t]) => onglet(k === filtre, `${t} (${lignesRegistre(r.lignes, k).length})`, () => { filtre = k; }))),
      el('div', { class: 'ini-onglets' }, onglet(tri === 'date', 'Plus récentes', () => { tri = 'date'; }), onglet(tri === 'perf', 'Meilleure performance', () => { tri = 'perf'; })),
      l.length ? el('ul', { class: 'rg-liste' }, l.map((x) => ligne(x, nav))) : el('p', { class: 'sante-ligne' }, 'Aucune société.'));
  };
  rendre();
  const chiffre = (titre, v, unite) => el('div', {}, el('dt', {}, titre), el('dd', { class: `mono ${sens(v)}` }, v == null ? '–' : signe(v, unite)));
  return [entete,
    el('section', { class: 'carte rg-bilan' },
      el('dl', {}, chiffre('Moyenne', b.perf_moyenne), chiffre('S&P 500', b.sp500_moyen), chiffre('Écart', b.ecart_moyen, ' pt')),
      el('p', {}, phraseBilan(b))),
    zone, el('p', { class: 'rg-regle' }, `${r.regle} Mis à jour le ${jour(r.date)}.`)];
}
