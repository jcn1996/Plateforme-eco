/* ==========================================================================
   Agent anticipation : écran « Anticipation » (Menu → Analyses, panneau de l'accueil)
   et badge « point d'entrée » des fiches pays, entreprise et matière première.
   Les signaux sont AFFICHÉS avec un poids de 0 dans la note du chef d'orchestre
   tant que le suivi à 3, 6 et 12 mois ne les a pas validés. Écran : signaux forts
   (au moins 2 familles, point d'entrée non étiré, 10 au plus), liste repliée
   « à surveiller » et nombre de signaux écartés, avec la raison.
   Données : data/anticipation.json (agents/anticipation/agent.py).
   ========================================================================== */

import { el, nombre } from './outils.js';

export const STATUTS_ENTREE = {
  'Délaissé à surveiller': 'delaisse',
  'Début de retournement': 'retournement',
  'Bonne thèse, attendre un repli': 'repli',
  'Étiré': 'etire',
};

const CATEGORIES = { pays: 'Pays', matieres: 'Matières premières', entreprises: 'Entreprises' };

let donnees; // undefined = pas encore lu ; null = introuvable
let promesse = null;

export function anticipationChargee() {
  return donnees;
}

export function chargerAnticipation() {
  if (!promesse) {
    promesse = fetch('data/anticipation.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => (j?.donnees ? { meta: j.meta ?? {}, ...j.donnees } : null))
      .catch(() => null)
      .then((x) => { donnees = x; return x; });
  }
  return promesse;
}

/** Point d'entrée d'un actif : categorie = 'pays' | 'matieres' | 'entreprises'. */
export function pointEntree(ant, categorie, cle) {
  return ant?.points_entree?.[categorie]?.[cle] ?? null;
}

/** Classe CSS d'un statut (« pe-badge--retournement »…), '' sans statut. */
export function classeStatut(statut) {
  return STATUTS_ENTREE[statut] ? `pe-badge--${STATUTS_ENTREE[statut]}` : '';
}

/** Texte du badge : statut, puis les signaux d'anticipation actifs (« en test »). */
export function texteBadge(pe) {
  if (!pe || (!pe.statut && !(pe.signaux ?? []).length)) return null;
  const n = (pe.signaux ?? []).length;
  return [pe.statut ?? 'Sans statut', pe.signal_fort ? 'signal fort' : null, n ? `${n} ${n > 1 ? 'signaux' : 'signal'} d’anticipation` : null,
    pe.retenu ? 'cas retenu' : null]
    .filter(Boolean).join(' · ');
}

/** Badge « point d'entrée » pour une fiche (null si les données ne sont pas lues ou s'il n'y a rien à dire). */
export function badgePointEntree(categorie, cle) {
  const pe = pointEntree(donnees, categorie, cle);
  const texte = texteBadge(pe);
  if (!texte) return null;
  const m = pe.mesures ?? {};
  const details = [
    pe.raison,
    m.ecart_mm200_pct != null ? `écart à la MM200 ${m.ecart_mm200_pct > 0 ? '+' : ''}${nombre(m.ecart_mm200_pct, 1)} %` : null,
    m.rsi14 != null ? `RSI 14 : ${nombre(m.rsi14, 0)}` : null,
    pe.valorisation?.percentile != null ? `valorisation au percentile ${nombre(pe.valorisation.percentile, 0)} de ses 5 ans` : null,
    pe.positionnement?.texte || null,
  ].filter(Boolean);
  return el('div', { class: `pe-badge ${classeStatut(pe.statut)}`, title: details.join(' · ') },
    el('strong', {}, 'Point d’entrée : '), texte,
    el('small', {}, `${details.join(' · ')} — signaux affichés à titre d’information, sans poids dans la note tant qu’ils sont en test.`));
}

const CAT_PE = { entreprise: 'entreprises', pays: 'pays', matiere: 'matieres', or: 'matieres' };

/** Signaux individuels d'un actif (« or », ticker, code pays, matière). */
export function signauxDe(ant, actif) {
  return (ant?.signaux_actifs ?? []).filter((s) => (s.actif ?? s.cle) === actif);
}

/** Lignes « écartés » : combien de signaux et pourquoi (filtres resserrés, convergence, plafond). */
export function lignesEcartes(ant) {
  const e = ant?.ecartes ?? {};
  const lignes = [];
  for (const [type, raisons] of Object.entries(e.filtres ?? {})) {
    for (const [raison, n] of Object.entries(raisons)) lignes.push({ groupe: 'filtre', type, raison, n });
  }
  for (const [raison, n] of Object.entries(e.convergence ?? {})) lignes.push({ groupe: 'convergence', type: null, raison, n });
  return lignes;
}

function blocEcartes(ant) {
  const lignes = lignesEcartes(ant);
  if (!lignes.length) return null;
  const libelles = Object.fromEntries((ant.signaux_actifs ?? []).map((s) => [s.type, s.libelle_type]));
  return el('details', { class: 'pe-replie' },
    el('summary', {}, `Écartés : ${ant.ecartes?.total_filtres ?? 0} par les filtres, ${ant.ecartes?.total_convergence ?? 0} par la convergence`),
    el('ul', { class: 'pe-detail' }, lignes.map((l) => el('li', {}, `${l.type ? `${libelles[l.type] ?? l.type} — ` : ''}${l.raison} : ${l.n}`))));
}

/** Lignes du tableau « convergence » : signaux forts, signaux isolés, puis chaque combinaison de familles. */
export function lignesConvergence(vc) {
  if (!vc) return [];
  return [['Signaux forts', vc.signaux_forts ?? {}], ['Signaux isolés (à surveiller)', vc.a_surveiller ?? {}],
    ...Object.entries(vc.par_combinaison ?? {}).map(([k, v]) => [`Fort : ${k}`, v])];
}

const titre = (t, sous) => el('h3', { class: 'section-titre' }, t, sous ? el('small', {}, ` ${sous}`) : null);

function lienActif(categorie, cle, nom, nav) {
  if (categorie === 'entreprises' && nav?.entrepriseExiste?.(cle)) return el('button', { class: 'lien', type: 'button', onclick: () => nav.ouvrirEntreprise(cle) }, nom);
  if (categorie === 'pays' && nav?.ouvrirPays) return el('button', { class: 'lien', type: 'button', onclick: () => nav.ouvrirPays(cle) }, nom);
  if (categorie === 'matieres' && nav?.ouvrir) return el('button', { class: 'lien', type: 'button', onclick: () => nav.ouvrir({ type: 'matieres', id: cle }) }, nom);
  return el('strong', {}, nom);
}

/** Actifs groupés par statut, dans l'ordre des statuts. */
export function parStatut(ant) {
  const res = Object.fromEntries(Object.keys(STATUTS_ENTREE).map((s) => [s, []]));
  for (const [categorie, liste] of Object.entries(ant?.points_entree ?? {})) {
    for (const [cle, x] of Object.entries(liste ?? {})) {
      if (res[x.statut]) res[x.statut].push({ categorie, cle, ...x });
    }
  }
  return res;
}

export function ecranAnticipation(ant, nav) {
  const entete = el('header', {},
    el('div', { class: 'fiche-surtitre' }, 'Analyses · anticiper plutôt que confirmer'),
    el('h2', { class: 'fiche-titre' }, 'Anticipation'));
  if (ant === undefined) return [entete, el('p', { class: 'sante-ligne' }, 'Chargement…')];
  if (!ant) return [entete, el('p', { class: 'sante-ligne' }, 'Aucune donnée pour l’instant (data/anticipation.json introuvable) : l’agent tourne chaque lundi (complet) et du mardi au vendredi (point d’entrée).')];
  const o = ant.or ?? {};
  const groupes = parStatut(ant);
  return [
    entete,
    el('p', { class: 'chef-avertissement' }, ant.regle ?? 'Signaux affichés avec un poids de 0 dans la note tant qu’ils sont en test.'),
    el('p', { class: 'chef-petit' }, `Mise à jour du ${ant.date} (mode ${ant.mode === 'entree' ? 'point d’entrée' : 'complet'} ; dernière exécution complète : ${ant.derniere_execution_complete ?? 'n. d.'}). ${ant.methode ?? ''}`),

    titre('Cas retenus', 'valorisation basse + fondamentaux qui s’améliorent + début de retournement'),
    (ant.retenus ?? []).length
      ? el('ul', { class: 'pf-fil' }, ant.retenus.map((r) => el('li', {}, lienActif(r.categorie, r.cle, r.nom, nav), el('p', { class: 'chef-petit' }, r.raison))))
      : el('p', { class: 'chef-petit' }, 'Aucun cas ne réunit les trois conditions aujourd’hui.'),

    titre('Étirés', 'note haute mais cours à plus de 20 % au-dessus de sa MM200'),
    (ant.etires ?? []).length
      ? el('ul', { class: 'pf-fil' }, ant.etires.map((r) => el('li', {}, lienActif(r.categorie, r.cle, r.nom, nav), el('p', { class: 'chef-petit' }, r.raison))))
      : el('p', { class: 'chef-petit' }, 'Aucun actif étiré parmi ceux qui ont une note haute.'),

    titre('Signaux forts', `au moins 2 familles concordantes, point d’entrée non étiré ; ${ant.compteurs?.plafond ?? 10} au plus ; en test : poids 0`),
    (ant.signaux_forts ?? []).length
      ? el('ol', { class: 'pf-fil' }, ant.signaux_forts.map((x) => el('li', {},
        el('div', { class: 'pf-op-tete' }, el('span', { class: 'obs-type' }, `${x.rang}. ${(x.familles ?? []).length} familles`),
          lienActif(CAT_PE[x.categorie] ?? x.categorie, x.cle, x.nom, nav),
          x.statut_entree ? el('span', { class: `pe-validation ${classeStatut(x.statut_entree)}` }, x.statut_entree) : null),
        el('p', { class: 'chef-petit' }, (x.familles ?? []).join(' · ')),
        el('ul', { class: 'pe-detail' }, (signauxDe(ant, x.actif)).map((s) => el('li', {}, el('strong', {}, s.titre), ` — ${s.explication ?? ''}`))))))
      : el('p', { class: 'chef-petit' }, 'Aucun actif ne réunit deux familles de signaux avec un point d’entrée non étiré aujourd’hui.'),
    blocEcartes(ant),
    el('details', { class: 'pe-replie' },
      el('summary', {}, `À surveiller (${(ant.a_surveiller ?? []).length}) : signaux isolés, points d’entrée étirés ou au-delà du plafond`),
      el('ul', { class: 'pf-fil' }, (ant.a_surveiller ?? []).map((x) => el('li', {},
        el('div', { class: 'pf-op-tete' }, el('span', { class: 'obs-type' }, x.raison), lienActif(CAT_PE[x.categorie] ?? x.categorie, x.cle, x.nom, nav)),
        el('ul', { class: 'pe-detail' }, (signauxDe(ant, x.actif)).map((s) => el('li', {}, el('strong', {}, s.titre), ` — ${s.explication ?? ''}`))))))),

    titre('Or : banques centrales et ETF'),
    el('table', { class: 'chef-table' },
      el('thead', {}, el('tr', {}, el('th', {}, 'Zone'), el('th', {}, 'Dernier mois'), el('th', {}, 'Mois d’achats consécutifs'), el('th', {}, '6 mois'), el('th', {}, '6 mois précédents'))),
      el('tbody', {}, Object.values(o.banques_centrales ?? {}).map((z) => el('tr', {},
        el('td', {}, z.nom), el('td', { class: 'mono' }, `${z.dernier_mois} : ${nombre(z.achat_dernier_mois_t, 1)} t`),
        el('td', { class: 'mono' }, String(z.mois_consecutifs)), el('td', { class: 'mono' }, `${nombre(z.achats_6m_t, 1)} t`),
        el('td', { class: 'mono' }, z.achats_6m_precedents_t == null ? 'n. d.' : `${nombre(z.achats_6m_precedents_t, 1)} t`))))),
    !o.etf && o.etf_etat ? el('p', { class: 'chef-petit' }, `Flux des ETF : ${o.etf_etat}.`) : null,
    o.etf ? el('p', { class: 'chef-petit' }, `ETF ${(o.etf.etf ?? []).join(', ')} : parts ${o.etf.variation_pct > 0 ? '+' : ''}${nombre(o.etf.variation_pct, 2)} % en ${o.etf.mois} ; ${o.etf.mois_decollecte} mois de décollecte sur les ${o.etf.fenetre_mois} précédents.`) : null,
    o.decalage ? el('p', { class: 'chef-petit' }, `Décalage : ${o.decalage}.`) : null,
    o.mention ? el('p', { class: 'chef-avertissement' }, o.mention) : null,

    titre('Point d’entrée', 'pays, matières premières et entreprises suivis'),
    ...Object.entries(groupes).map(([statut, liste]) => el('section', {},
      el('h4', { class: `pe-titre ${classeStatut(statut)}` }, `${statut} (${liste.length})`),
      liste.length ? el('ul', { class: 'pf-fil' }, liste.slice(0, 40).map((x) => el('li', {},
        el('div', { class: 'pf-op-tete' }, el('span', { class: 'obs-type' }, CATEGORIES[x.categorie] ?? x.categorie), lienActif(x.categorie, x.cle, x.nom, nav)),
        el('p', { class: 'chef-petit' }, x.raison)))) : el('p', { class: 'chef-petit' }, 'aucun'))),

    titre('Validation', 'suivi en conditions réelles : taux de réussite · rendement moyen (mesures)'),
    el('table', { class: 'chef-table' },
      el('thead', {}, el('tr', {}, el('th', {}, 'Signal'), el('th', {}, 'Enregistrés'), ['3', '6', '12'].map((h) => el('th', {}, `${h} mois`)), el('th', {}, 'Statut'))),
      el('tbody', {}, Object.entries(ant.validation ?? {}).map(([, v]) => el('tr', {},
        el('td', {}, v.libelle), el('td', { class: 'mono' }, String(v.enregistres ?? 0)),
        ['3', '6', '12'].map((h) => {
          const x = v.horizons?.[h] ?? {};
          return el('td', { class: 'mono' }, x.n ? `${nombre(x.taux_reussite_pct, 0)} % · ${x.rendement_moyen_pct > 0 ? '+' : ''}${nombre(x.rendement_moyen_pct, 1)} % (${x.n})` : '—');
        }),
        el('td', {}, v.valide ? 'validé (décision humaine requise)' : 'en test'))))),
    titre('La convergence apporte-t-elle quelque chose ?', 'chaque signal fort suivi séparément, comparé aux signaux isolés'),
    el('table', { class: 'chef-table' },
      el('thead', {}, el('tr', {}, el('th', {}, 'Groupe'), el('th', {}, 'Enregistrés'), ['3', '6', '12'].map((h) => el('th', {}, `${h} mois`)))),
      el('tbody', {}, lignesConvergence(ant.validation_convergence).map(([lib, v]) => el('tr', {},
        el('td', {}, lib), el('td', { class: 'mono' }, String(v.enregistres ?? 0)),
        ['3', '6', '12'].map((h) => {
          const x = v.horizons?.[h] ?? {};
          return el('td', { class: 'mono' }, x.n ? `${nombre(x.taux_reussite_pct, 0)} % · ${x.rendement_moyen_pct > 0 ? '+' : ''}${nombre(x.rendement_moyen_pct, 1)} % (${x.n})` : '—');
        }))))),
    el('p', { class: 'chef-petit' }, ant.avertissement ?? ''),
  ];
}
