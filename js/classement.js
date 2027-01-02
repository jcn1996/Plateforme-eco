/* ==========================================================================
   Écran « Classement » : deux onglets
   - Pays : tous les pays suivis, triés par note ou par flux des ETF (1 semaine, 1 mois, 3 mois)
   - Entreprises : les 20 meilleures notes, tous pays confondus
   Toucher une ligne ouvre la fiche correspondante.
   ========================================================================== */

import { MENTION_PAYS } from './chef.js';
import { el, nombre, classeNote, libelleNiveau, niveauNote, badgeTendance, tendanceNote, variation } from './outils.js';
import { PERIODES_FLUX, classerFlux, dateFr, millions } from './flux-investissement.js';
import { lirePreference, memoriserPreference } from './interface.js';

const NB_ENTREPRISES = 20;

/** Onglet affiché (mémorisé pendant la session pour le retour depuis une fiche). */
let ongletActif = 'pays';
const CLE_TRI = 'salle-controle:classement-tri';
const TRIS = [{ cle: 'note', libelle: 'Note' }, ...PERIODES_FLUX.map((p) => ({ cle: p.cle, libelle: `Flux ${p.libelle}` }))];

export function ecranClassement(d, nav) {
  const conteneur = el('div', {});
  const onglets = [
    { cle: 'pays', libelle: `Pays (${d.pays.length})` },
    { cle: 'entreprises', libelle: `Entreprises (top ${NB_ENTREPRISES})` },
  ];
  const boutons = onglets.map((o) => el('button', {
    class: 'onglet', type: 'button', role: 'tab', id: `classement-${o.cle}`,
    'aria-controls': 'classement-liste',
    onclick: () => choisir(o.cle),
  }, o.libelle));
  const liste = el('div', { class: 'classement', id: 'classement-liste', role: 'tabpanel' });

  function choisir(cle) {
    ongletActif = cle;
    boutons.forEach((b, i) => b.setAttribute('aria-selected', String(onglets[i].cle === cle)));
    liste.setAttribute('aria-labelledby', `classement-${cle}`);
    liste.replaceChildren(...(cle === 'pays' ? contenuPays(d, nav, () => choisir('pays')) : lignesEntreprises(d, nav)));
  }
  choisir(ongletActif);

  conteneur.append(
    el('div', { class: 'onglets', role: 'tablist', 'aria-label': 'Type de classement' }, boutons),
    liste,
  );
  return [
    el('header', {},
      el('div', { class: 'fiche-surtitre' }, 'Pays et entreprises'),
      el('h2', { class: 'fiche-titre' }, 'Classement'),
    ),
    conteneur,
    el('p', { class: 'mention-legale' }, d.fictifPar?.pays === false
      ? 'Pays : données réelles analysées par l’agent pays · entreprises : notes fictives (démonstration).'
      : 'Notes fictives — démonstration uniquement.'),
  ];
}

function ligne({ rang, note, nom, info, surClic, tendance }) {
  return el('button', { class: `ligne-classement ${classeNote(note)}`, type: 'button', onclick: surClic,
    'aria-label': `${rang}. ${nom}, ${info}, note ${note} sur 100, ${libelleNiveau(niveauNote(note))}` },
    el('span', { class: 'ligne-classement-rang', 'aria-hidden': 'true' }, String(rang)),
    el('span', { class: 'pastille', 'aria-hidden': 'true' }),
    el('span', { class: 'ligne-classement-textes', 'aria-hidden': 'true' },
      el('span', { class: 'ligne-classement-nom' }, nom),
      el('span', { class: 'ligne-classement-info' }, info),
    ),
    el('span', { class: 'ligne-classement-note' }, el('span', { 'aria-hidden': 'true' }, nombre(note)), badgeTendance(tendance)),
  );
}

/** Onglet « Pays » : tri par note, ou par flux nets de l'ETF du pays. */
function contenuPays(d, nav, rendre) {
  const choix = lirePreference(CLE_TRI, 'note'), tri = TRIS.some((t) => t.cle === choix) ? choix : 'note';
  const puces = el('div', { class: 'classement-tri', role: 'radiogroup', 'aria-label': 'Trier les pays par' }, TRIS.map((t) => el('button', {
    class: 'puce', type: 'button', role: 'radio', 'aria-checked': String(t.cle === tri), onclick: () => { memoriserPreference(CLE_TRI, t.cle); rendre(); },
  }, t.libelle)));
  if (tri === 'note') return [puces, el('p', { class: 'chef-petit classement-mention' }, `Notes pays : ${MENTION_PAYS}.`), ...lignesPays(d, nav)];
  const lignes = classerFlux(d.pays, tri), dates = lignes.map((x) => x.date).filter(Boolean).sort();
  return [puces, el('p', { class: 'chef-petit classement-mention' }, `Argent entré (+) ou sorti (−) de l’ETF du pays coté aux États-Unis, en % de sa taille.${dates.length ? ` Données du ${dateFr(dates.at(-1))}.` : ''}`),
    ...lignes.map((x, i) => ligneFlux(x, i + 1, nav))];
}

function ligneFlux(x, rang, nav) {
  const texte = x.pct != null ? variation(x.pct, 1) : x.attente ? 'historique trop court' : 'n. d.';
  const info = x.pct != null ? `${x.symbole} · ${millions(x.musd)}` : x.symbole ?? 'pas d’ETF suivi';
  return el('button', { class: 'ligne-classement ligne-classement--flux', type: 'button', onclick: () => nav.ouvrirPays(x.pays.code), 'aria-label': `${x.pct != null ? `${rang}. ` : ''}${x.pays.nom}, ${info}, ${texte}` },
    el('span', { class: 'ligne-classement-rang', 'aria-hidden': 'true' }, x.pct != null ? String(rang) : '–'),
    el('span', { class: 'ligne-classement-textes', 'aria-hidden': 'true' }, el('span', { class: 'ligne-classement-nom' }, x.pays.nom), el('span', { class: 'ligne-classement-info' }, info)),
    el('span', { class: `ligne-classement-flux mono ${x.pct > 0 ? 'hausse' : x.pct < 0 ? 'baisse' : ''}`, 'aria-hidden': 'true' }, texte));
}

function lignesPays(d, nav) {
  return [...d.pays]
    .sort((a, b) => b.note - a.note || a.nom.localeCompare(b.nom, 'fr'))
    .map((p, i) => ligne({
      rang: i + 1, note: p.note, nom: p.nom, info: p.verdict, tendance: tendanceNote(p),
      surClic: () => nav.ouvrirPays(p.code),
    }));
}

function lignesEntreprises(d, nav) {
  return [...d.entreprises]
    .sort((a, b) => b.note - a.note || a.nom.localeCompare(b.nom, 'fr'))
    .slice(0, NB_ENTREPRISES)
    .map((e, i) => ligne({
      rang: i + 1, note: e.note, nom: e.nom, tendance: tendanceNote(e),
      info: `${d.secteurParId.get(e.secteur)?.nom ?? ''} · ${d.paysParCode.get(e.pays)?.nom ?? e.pays}`,
      surClic: () => nav.ouvrirEntreprise(e.ticker),
    }));
}
