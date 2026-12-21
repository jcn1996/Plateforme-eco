/* ==========================================================================
   Écran « Signaux d'achat forts » (#/signaux-forts ; accueil : pastille sous la
   bulle centrale ; Menu → Synthèse). Les actifs où les signaux convergent :
   sécurité (qualité ≥ 60, pas de zone de détresse d'Altman, vente à découvert
   sous 10 %) puis au moins 2 signaux moteurs et 1 de confirmation ; 5 au plus.
   Aide à la décision seulement : aucune règle du chef d'orchestre ni du trader
   ne change. Données : data/signaux_forts.json (agents/chef/signaux_forts.py).
   ========================================================================== */

import { el, nombre } from './outils.js';

const FAMILLES = {
  moteur: ['momentum', 'revisions', 'surprise'],
  confirmation: ['achats_groupes', 'rachats', 'plus_haut_52s'],
  securite: ['qualite', 'altman', 'vente_decouvert'],
};
const NOMS_FAMILLES = { moteur: 'Moteur', confirmation: 'Confirmation', securite: 'Sécurité' };

let donnees; // undefined = pas encore lu ; null = introuvable
let promesse = null;

export function signauxFortsCharges() {
  return donnees;
}

export function chargerSignauxForts() {
  if (!promesse) {
    promesse = fetch('data/signaux_forts.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => (j?.donnees ? { meta: j.meta ?? {}, ...j.donnees } : null))
      .catch(() => null)
      .then((x) => { donnees = x; return x; });
  }
  return promesse;
}

/** Texte de la pastille de l'accueil (sous la bulle centrale). */
export function textePastille(sf) {
  if (!sf) return null;
  const n = (sf.lignes ?? []).length;
  return n ? `⚡ ${n} ${n > 1 ? 'signaux' : 'signal'} d’achat fort${n > 1 ? 's' : ''}` : '⚡ Aucun signal fort aujourd’hui';
}

const signe = (x, d = 1) => (x == null ? 'n. d.' : `${x > 0 ? '+' : x < 0 ? '−' : ''}${nombre(Math.abs(x), d)} %`);

/** Tendance à 3, 6 et 12 mois : [{ libelle, valeur, sens }]. */
export function tendances(l) {
  const t = l.tendance ?? {};
  return [['3 mois', t.m3], ['6 mois', t.m6], ['12 mois', t.m12]]
    .map(([libelle, v]) => ({ libelle, valeur: v ?? null, texte: signe(v), sens: v == null ? 'inconnu' : v > 0 ? 'hausse' : v < 0 ? 'baisse' : 'stable' }));
}

/** Signaux cochés et manquants d'une société, par famille (sécurité : toujours passés pour une ligne affichée). */
export function signauxParFamille(l) {
  return Object.entries(FAMILLES).map(([fam, cles]) => ({
    famille: fam, nom: NOMS_FAMILLES[fam],
    signaux: cles.map((k) => ({ cle: k, ...(l.signaux?.[k] ?? { ok: null, texte: 'non disponible' }) })),
  }));
}

const BADGES_VALO = {
  tendue: { texte: '⚠ Valorisation tendue', classe: 'sf-valo--tendue' },
  attractive: { texte: 'Valorisation attractive', classe: 'sf-valo--attractive' },
};

/** Valorisation en une ligne : PER actuel, moyenne historique, écart au secteur ; avertissement ou mention. */
export function ligneValorisation(v) {
  if (!v) return null;
  const badge = BADGES_VALO[v.statut] ?? null;
  return { texte: v.ligne ?? 'valorisation non disponible', badge: badge?.texte ?? null, classe: badge?.classe ?? `sf-valo--${v.statut ?? 'inconnue'}`, detail: v.texte ?? '' };
}

function blocValorisation(v) {
  const x = ligneValorisation(v);
  if (!x) return null;
  return el('p', { class: `sf-valo ${x.classe}`, title: [x.detail, v.historique].filter(Boolean).join(' — ') },
    el('strong', {}, 'Valorisation : '), x.texte,
    x.badge ? el('span', { class: 'sf-valo-badge' }, x.badge) : null);
}

function etatSignal(s) {
  if (s.ok === true) return { classe: 'sf-ok', marque: '✓', lecteur: 'coché' };
  if (s.ok === false) return { classe: 'sf-non', marque: '✕', lecteur: 'non coché' };
  return { classe: 'sf-inconnu', marque: '?', lecteur: 'donnée absente' };
}

function lienNom(l, nav) {
  if (l.type === 'entreprise' && nav?.entrepriseExiste?.(l.ticker)) {
    return el('button', { class: 'lien', type: 'button', onclick: () => nav.ouvrirEntreprise(l.ticker) }, l.nom);
  }
  if (l.type === 'matiere' && nav?.ouvrir) return el('button', { class: 'lien', type: 'button', onclick: () => nav.ouvrir({ type: 'matieres', id: l.matiere }) }, l.nom);
  return el('strong', {}, l.nom);
}

function carte(l, nav) {
  const t = tendances(l);
  const tete = el('div', { class: 'sf-tete' },
    el('span', { class: 'sf-rang mono' }, String(l.rang)),
    el('h3', { class: 'sf-nom' }, lienNom(l, nav), l.ticker ? el('small', { class: 'mono' }, ` ${l.ticker}`) : null),
    el('span', { class: 'sf-compte' }, l.type === 'matiere' ? `${l.nombre_signaux} familles` : `${l.nombre_signaux} signaux`));
  const tendance = el('ul', { class: 'sf-tendance', 'aria-label': 'Tendance' },
    t.map((x) => el('li', { class: `sf-tendance--${x.sens}` }, el('span', {}, x.libelle), el('strong', { class: 'mono' }, x.texte))));
  const taille = l.taille?.libelle
    ? el('p', { class: `sf-taille sf-taille--${(l.taille.palier ?? '').toLowerCase()}` }, el('strong', {}, `Taille de ligne suggérée : ${l.taille.libelle}`), ` · ${l.taille.texte}`)
    : el('p', { class: 'sf-taille' }, l.taille?.texte ?? 'Palier de risque inconnu : taille de ligne non suggérée.');
  if (l.type === 'matiere') {
    return el('article', { class: 'carte sf-carte' }, tete,
      el('p', { class: 'sf-verdict' }, l.verdict),
      el('p', { class: 'chef-petit' }, 'Matière première : signal fort de l’agent anticipation (familles concordantes) ; les filtres de sécurité des sociétés sont sans objet.'),
      el('ul', { class: 'sf-signaux' }, (l.titres ?? []).map((x) => el('li', { class: 'sf-ok' }, el('span', { 'aria-hidden': 'true' }, '✓ '), x))),
      tendance, taille);
  }
  const familles = signauxParFamille(l).map((f) => el('div', { class: `sf-famille sf-famille--${f.famille}` },
    el('h4', {}, f.nom),
    el('ul', { class: 'sf-signaux' }, f.signaux.map((s) => {
      const e = etatSignal(s);
      return el('li', { class: e.classe },
        el('span', { 'aria-hidden': 'true' }, `${e.marque} `), el('span', { class: 'visuellement-cache' }, `${e.lecteur} : `),
        el('strong', {}, s.libelle ?? s.cle), ` — ${s.texte}`);
    }))));
  return el('article', { class: 'carte sf-carte' }, tete,
    el('p', { class: 'sf-verdict' }, l.verdict),
    blocValorisation(l.valorisation),
    ...familles,
    (l.manquants ?? []).length ? el('p', { class: 'chef-petit' }, `Manquent : ${l.manquants.map((m) => m.libelle.toLowerCase() + (m.inconnu ? ' (donnée absente)' : '')).join(', ')}.`) : null,
    tendance, taille);
}

function blocSuivi(sf) {
  const b = sf.suivi?.bilan ?? {};
  const lignes = ['1', '3', '6'].map((h) => {
    const x = b[h] ?? {};
    return el('tr', {}, el('td', {}, `${h} mois`), el('td', { class: 'mono' }, String(x.n ?? 0)),
      el('td', { class: 'mono' }, x.n ? `${nombre(x.taux_battent_indice_pct, 0)} %` : '—'),
      el('td', { class: 'mono' }, x.n ? signe(x.relative_moyenne_pct) : '—'));
  });
  return [
    el('h3', { class: 'section-titre' }, 'L’écran fonctionne-t-il ?', el('small', {}, ` chaque entrée datée, comparée au ${sf.suivi?.indice_nom ?? 'MSCI World'}`)),
    el('table', { class: 'chef-table' },
      el('thead', {}, el('tr', {}, el('th', {}, 'Horizon'), el('th', {}, 'Mesures'), el('th', {}, 'Battent l’indice'), el('th', {}, 'Écart moyen'))),
      el('tbody', {}, lignes)),
    el('p', { class: 'chef-petit' }, `${b.entrees ?? 0} entrée(s) enregistrée(s) depuis la mise en service ; une mesure apparaît une fois l’horizon atteint.`),
  ];
}

export function ecranSignauxForts(sf, nav) {
  const entete = el('header', {},
    el('div', { class: 'fiche-surtitre' }, 'Synthèse · aide à la décision'),
    el('h2', { class: 'fiche-titre' }, 'Signaux d’achat forts'));
  if (sf === undefined) return [entete, el('p', { class: 'sante-ligne' }, 'Chargement…')];
  if (!sf) return [entete, el('p', { class: 'sante-ligne' }, 'Aucune donnée pour l’instant (data/signaux_forts.json introuvable) : l’écran est calculé à chaque analyse complète du chef d’orchestre (7 h 15 UTC).')];
  const lignes = sf.lignes ?? [];
  const c = sf.compteurs ?? {};
  return [
    entete,
    el('p', { class: 'chef-avertissement' }, sf.mention ?? ''),
    el('p', { class: 'chef-petit' }, `Mise à jour du ${String(sf.date ?? '').split('-').reverse().join('/')} · palier de risque : ${sf.palier ?? 'inconnu'}. ${sf.regle ?? ''}`),
    lignes.length
      ? el('div', { class: 'sf-liste' }, lignes.map((l) => carte(l, nav)))
      : el('p', { class: 'sf-aucun', role: 'status' }, sf.message ?? 'Aucun signal fort aujourd’hui'),
    el('p', { class: 'chef-petit' },
      `${c.societes_analysees ?? 0} sociétés analysées ; ${c.securite_passee ?? 0} passent les filtres de sécurité, ${c.deux_moteurs ?? 0} cochent au moins 2 signaux moteurs, ${c.retenues ?? 0} ont aussi une confirmation ; `
      + `${c.exclues_vente_decouvert ?? 0} exclue(s) par la vente à découvert ; ${c.exclues_valorisation ?? 0} exclue(s) par le filtre de valorisation ; ${c.matieres_signal_fort ?? 0} matière(s) première(s) avec un signal fort de l’agent anticipation.`),
    (sf.filtre_valorisation?.ecartes ?? []).length ? el('details', { class: 'pe-replie' },
      el('summary', {}, `Écartées par le filtre de valorisation (${sf.filtre_valorisation.ecartes.length}) : plus de ${nombre(sf.filtre_valorisation.seuil_pct, 0)} % au-dessus de leur secteur et de leur moyenne historique`),
      el('ul', { class: 'pf-fil' }, sf.filtre_valorisation.ecartes.map((x) => el('li', {}, lienNom(x, nav),
        el('p', { class: 'chef-petit' }, `${x.ligne} — ${x.texte}`))))) : null,
    (sf.presque ?? []).length ? el('details', { class: 'pe-replie' },
      el('summary', {}, `Presque (${sf.presque.length}) : sécurité passée et 2 signaux moteurs, sans confirmation`),
      el('ul', { class: 'pf-fil' }, sf.presque.map((x) => el('li', {}, lienNom(x, nav),
        el('p', { class: 'chef-petit' }, `${x.moteurs.map((k) => x.signaux[k].libelle.toLowerCase()).join(', ')} ; aucune confirmation.`))))) : null,
    ...blocSuivi(sf),
  ];
}
