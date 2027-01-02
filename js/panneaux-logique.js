/* ==========================================================================
   Panneaux des agents : logique sans affichage (testée avec node --test).
   Un agent = une fiche { cle, nom, couleur, chiffre, unite, legende, serie, jauge, repere, phrase, date, ancienne, details, source }.
   La même fiche sert au mini-panneau de l'accueil et au panneau complet.
   Lecture seule : chaque valeur vient d'un fichier d'agent ; absente, la fiche le dit.
   Ajouter un agent = ajouter une entrée à AGENTS_PANNEAUX.
   ========================================================================== */

import { nombre, variation } from './outils.js';
import { jourLong } from './jarvis-logique.js';
import { joursManquants } from './portefeuille.js';

const JOURS_MAX = 7; // au-delà, la donnée est signalée comme ancienne
const nombreValide = (x) => typeof x === 'number' && Number.isFinite(x);
const jour = (iso) => (/^\d{4}-\d{2}-\d{2}/.test(iso ?? '') ? iso.slice(0, 10) : null);
const serieValide = (s) => (Array.isArray(s) ? s.filter((p) => jour(p?.[0]) && nombreValide(p[1])) : []);

/** Carte du briefing de Jarvis : le panneau affiche le même chiffre que celui que dit la voix. */
const faitJarvis = (sources, id, libelle) => {
  const c = sources['data/jarvis.json']?.cartes?.find((x) => x.id === id && x.disponible);
  const f = c?.faits?.find((x) => x.libelle === libelle);
  return f ? { texte: f.texte, date: jour(c.date_donnee) } : null;
};

function marches(sources) {
  const liste = Array.isArray(sources['data/marches.json']) ? sources['data/marches.json'] : [];
  const serie = serieValide(sources['data/cours/marches.json']?.['^NDX']);
  const dernier = serie.at(-1);
  const ndx = liste.find((m) => m.symbole === '^NDX');
  const sommet = faitJarvis(sources, 'nasdaq', 'Depuis le sommet');
  const date = dernier?.[0] ?? null;
  let chiffre = null, legende = '';
  // Le sommet historique vient du briefing ; s'il date d'un autre jour que la courbe, calcul sur l'année affichée
  if (sommet && (!date || sommet.date === date)) { chiffre = sommet.texte; legende = 'Nasdaq 100, sous son sommet historique'; }
  else if (dernier) { chiffre = variation((dernier[1] / Math.max(...serie.map((p) => p[1])) - 1) * 100, 1); legende = 'Nasdaq 100, sous son plus haut sur un an'; }
  return {
    chiffre, legende,
    serie, decimales: 0, libelleSerie: 'Nasdaq 100, clôtures sur un an',
    phrase: nombreValide(ndx?.variation) ? `Le Nasdaq 100 fait ${variation(ndx.variation, 1)} sur la séance${nombreValide(ndx.variation_1an) ? ` et ${variation(ndx.variation_1an, 1)} sur un an` : ''}.` : null,
    date: date ?? (chiffre ? sommet?.date : null) ?? jour(ndx?.heure),
    details: liste.filter((m) => nombreValide(m.valeur)).map((m) => ({
      libelle: m.nom,
      texte: [`${nombre(m.valeur, Math.abs(m.valeur) < 10 ? 4 : m.valeur < 1000 ? 2 : 0)} ${m.unite ?? ''}`.trim(), nombreValide(m.variation) ? variation(m.variation, 1) : null].filter(Boolean).join(' · '),
      note: [jour(m.heure) ? jourLong(m.heure) : 'sans date', m.ancienne ? 'cours ancien' : null].filter(Boolean).join(' · '),
    })),
    source: 'Yahoo Finance, cours différés d’environ 15 minutes',
  };
}

function risque(sources) {
  const d = sources['data/risque.json'];
  const m = d?.mondial;
  if (!nombreValide(m?.score)) return { chiffre: null, source: 'Agent risque' };
  const seuil = d.seuils?.[m.palier];
  const tension = faitJarvis(sources, 'risque', 'Point de tension');
  const depuis = jour(m.depuis);
  return {
    chiffre: nombre(m.score), unite: '/100', legende: `Stress financier, palier « ${m.palier} »`,
    serie: serieValide(d.historique), decimales: 0, libelleSerie: 'Score de stress, une valeur par semaine (date du calcul)',
    repere: nombreValide(seuil) ? { valeur: seuil, libelle: `Seuil « ${m.palier} » : ${nombre(seuil, 0)}` } : null,
    phrase: `Palier « ${m.palier} »${depuis ? ` depuis le ${jourLong(depuis)}` : ''}${m.palier_precedent ? `, après « ${m.palier_precedent} »` : ''}.`,
    date: jour(m.date_donnees),
    details: [
      tension && tension.date === jour(m.date_donnees) ? { libelle: 'Point de tension', texte: tension.texte } : null,
      ...(m.principaux ?? []).filter((p) => nombreValide(p.percentile)).map((p) => ({ libelle: p.nom, texte: `plus tendu que ${nombre(p.percentile)} % du temps` })),
      m.contre?.[0] ? { libelle: 'Scénario contraire', texte: m.contre[0] } : null,
      m.confiance?.niveau ? { libelle: 'Confiance', texte: m.confiance.niveau } : null,
    ].filter(Boolean),
    source: 'Agent risque (FRED, BCE, Yahoo Finance)',
  };
}

const pluriel = (n, un, des) => (Math.abs(n) < 2 ? un : des);
const lignesCours = (serie) => (serie.length ? [jourLong(serie.at(-1)[0])] : []);

function entreprises(sources) {
  const c = sources['data/chef.json'];
  const e = c?.selections?.entreprises;
  const n = Array.isArray(e?.retenues) ? e.retenues.length : null;
  if (n == null) return { source: 'Chef d’orchestre' };
  const liste = (c.liste?.lignes ?? []).filter((l) => l.categorie === 'entreprises');
  return {
    chiffre: nombre(n), unite: pluriel(n, 'retenue', 'retenues'), legende: 'Entreprises qui passent les critères du backtest',
    jauge: e.univers > 0 ? { part: n / e.univers, libelle: `${nombre((n / e.univers) * 100, 0)} % des ${nombre(e.univers)} entreprises notées` } : null,
    phrase: liste.length ? `Dans la liste du mois : ${liste.slice(0, 4).map((l) => l.nom).join(', ')}${liste.length > 4 ? '…' : ''}` : 'Aucune entreprise dans la liste du mois.',
    date: jour(c.selections.date), details: liste.slice(0, 8).map((l) => ({ libelle: l.ticker ?? l.symbole ?? '', texte: l.nom, note: l.secteur_nom })),
    source: 'Chef d’orchestre, sélections issues du backtest',
  };
}

function matieres(sources) {
  const serie = serieValide(sources['data/cours/marches.json']?.['CL=F']);
  const or = serieValide(sources['data/cours/marches.json']?.['GC=F']);
  const dernier = serie.at(-1);
  const retenues = sources['data/chef.json']?.selections?.matieres?.retenues;
  const suivies = sources['data/chef.json']?.matieres;
  const noms = Array.isArray(retenues) ? retenues.map((m) => m.nom) : null;
  return {
    chiffre: dernier ? nombre(dernier[1], 1) : null, unite: '$', legende: 'Pétrole américain (WTI), prix du baril',
    serie, decimales: 2, libelleSerie: 'Baril de WTI en dollars, clôtures sur un an',
    phrase: noms ? (noms.length ? `Retenues par le backtest : ${noms.slice(0, 4).join(', ')}.` : 'Aucune matière première retenue par le backtest.') : null,
    date: dernier?.[0] ?? null,
    details: [
      or.length ? { libelle: 'Or', texte: `${nombre(or.at(-1)[1], 0)} $ l’once`, note: lignesCours(or)[0] } : null,
      ...(Array.isArray(suivies) ? suivies : []).filter((m) => m.verdict).slice(0, 8).map((m) => ({ libelle: m.nom, texte: m.verdict })),
    ].filter(Boolean),
    source: 'Yahoo Finance (contrat le plus proche) ; chef d’orchestre',
  };
}

function inities(sources) {
  const d = sources['data/inities.json'];
  if (!d?.societes) return { source: 'Agent initiés' };
  const groupes = Object.entries(d.societes).filter(([, x]) => x.acheteurs_30j >= 2).sort((a, b) => (b[1].score_achats ?? 0) - (a[1].score_achats ?? 0));
  const n = groupes.length;
  return {
    chiffre: nombre(n), unite: pluriel(n, 'société', 'sociétés'), legende: 'Au moins 2 dirigeants acheteurs en 30 jours',
    phrase: n ? `Les achats les plus marqués : ${groupes.slice(0, 4).map(([t]) => t).join(', ')}.` : 'Aucun achat groupé de dirigeants.',
    date: jour(d.date),
    details: groupes.slice(0, 6).map(([t, x]) => ({ libelle: t, texte: `note ${nombre(x.score_achats)}/100`, note: `${x.acheteurs_30j} acheteurs en 30 jours` })),
    source: 'SEC et AMF, déclarations de dirigeants',
  };
}

function macro(sources) {
  const d = sources['data/macro.json'];
  const serie = serieValide(d?.courbe_us?.series?.T10Y2Y);
  const dernier = serie.at(-1);
  const zone = d?.cycle?.zones?.[0];
  return {
    chiffre: dernier ? nombre(dernier[1], 2) : null, unite: 'pt', legende: 'Taux américains, écart entre 10 ans et 2 ans',
    serie, decimales: 2, libelleSerie: 'Écart de taux 10 ans − 2 ans (États-Unis), par semaine',
    repere: { valeur: 0, libelle: 'Zéro : en dessous, la courbe est inversée, signe qui a souvent précédé une récession' },
    phrase: d?.recession?.synthese ? `Signaux de récession : ${d.recession.synthese.split('. ')[0].replace(/\.$/, '')}.` : null,
    date: dernier?.[0] ?? null,
    details: [
      zone ? { libelle: 'Cycle aux États-Unis', texte: zone.phase, note: zone.depuis ? `depuis le ${jourLong(zone.depuis)}` : null } : null,
      ...(d?.recession?.signaux ?? []).map((x) => ({ libelle: x.libelle, texte: x.texte, note: jour(x.date) ? jourLong(x.date) : null })),
    ].filter((x) => x?.texte),
    source: 'FRED, OCDE, banques centrales',
  };
}

function geopolitique(sources) {
  const d = sources['data/geopolitique.json'];
  const g = d?.indices?.gpr;
  const evenements = [...(d?.evenements ?? [])].sort((a, b) => (b.gravite ?? 0) - (a.gravite ?? 0));
  const moyenne = nombreValide(g?.moyenne_12m) ? g.moyenne_12m : null;
  return {
    chiffre: nombreValide(g?.moyenne_7j) ? nombre(g.moyenne_7j) : null, legende: 'Indice de risque géopolitique, 100 = moyenne 1985-2019',
    serie: serieValide(g?.serie), decimales: 0, libelleSerie: 'Indice GPR, moyenne sur 7 jours',
    repere: moyenne != null ? { valeur: moyenne, libelle: `Moyenne sur 12 mois : ${nombre(moyenne)}` } : null,
    phrase: evenements[0] ? `${evenements[0].titre}.` : null,
    date: jour(g?.date),
    details: evenements.slice(0, 5).map((e) => ({ libelle: `Gravité ${e.gravite}/5`, texte: e.titre, note: jour(e.dernier) ? jourLong(e.dernier) : null })),
    source: 'Caldara et Iacoviello (indice) ; presse internationale (événements)',
  };
}

function alternatives(sources) {
  const d = sources['data/donnees_alternatives.json'];
  const us = (d?.pays ?? []).find((p) => p.code === 'US');
  const lus = (d?.indicateurs ?? []).filter((i) => nombreValide(i.valeur));
  const vieux = lus.filter((i) => i.perimee).length;
  return {
    chiffre: nombreValide(us?.score) ? nombre(us.score) : null, unite: '/100', legende: 'Activité réelle aux États-Unis (camions, fret, électricité…)',
    jauge: nombreValide(us?.score) ? { part: us.score / 100, libelle: '50 = activité habituelle' } : null,
    phrase: us?.lecture ? `Lecture : ${us.lecture}.${vieux ? ` ${vieux} indicateur${vieux > 1 ? 's' : ''} sur ${lus.length} trop ancien${vieux > 1 ? 's' : ''} pour compter.` : ''}` : null,
    date: jour(d?.date),
    details: lus.filter((i) => i.pays === 'US' && nombreValide(i.note)).map((i) => ({
      libelle: i.nom, texte: `note ${nombre(i.note)}/100`, note: [jour(i.date) ? jourLong(i.date) : 'sans date', i.perimee ? 'trop ancien, écarté' : null].filter(Boolean).join(' · '),
    })),
    source: 'FRED, EIA, TSA, Indeed et autres sources publiques',
  };
}

function anticipation(sources) {
  const d = sources['data/anticipation.json'];
  if (!Array.isArray(d?.retenus)) return { source: 'Agent anticipation' };
  const n = d.retenus.length;
  return {
    chiffre: nombre(n), unite: 'cas', legende: 'Bons points d’entrée retenus',
    phrase: n ? `Retenus : ${d.retenus.slice(0, 3).map((x) => x.nom.replace(/,? Inc\.?$/, '')).join(', ')}${n > 3 ? '…' : '.'}` : 'Aucun point d’entrée retenu.',
    date: jour(d.date), details: d.retenus.slice(0, 8).map((x) => ({ libelle: x.nom, texte: x.raison })),
    source: 'Agent anticipation',
  };
}

function pays(sources) {
  const s = sources['data/chef.json']?.selections;
  const p = s?.paris_pays;
  if (!Array.isArray(p?.candidats)) return { source: 'Chef d’orchestre' };
  const n = p.candidats.length, evalues = Array.isArray(p.evaluation) ? p.evaluation.length : 0;
  return {
    chiffre: nombre(n), unite: pluriel(n, 'pari', 'paris'), legende: 'Pays en tendance saine et pas trop chers',
    jauge: evalues ? { part: n / evalues, libelle: `${nombre(n)} sur ${nombre(evalues)} pays évalués` } : null,
    phrase: n ? `${pluriel(n, 'Pari possible', 'Paris possibles')} : ${p.candidats.slice(0, 4).map((x) => x.nom).join(', ')}.` : 'Aucun pari pays possible aujourd’hui.',
    date: jour(s.date), details: p.candidats.slice(0, 6).map((x) => ({ libelle: x.nom, texte: x.tendance })),
    source: 'Chef d’orchestre, règles issues du backtest',
  };
}

function backtest(sources) {
  const d = sources['data/backtest/resultats.json'];
  const v = d?.verdicts;
  const total = v ? Object.values(v).reduce((a, b) => a + (nombreValide(b) ? b : 0), 0) : 0;
  const n = total ? v.Garder ?? 0 : null;
  return {
    chiffre: n == null ? null : nombre(n), unite: pluriel(n ?? 0, 'gardé', 'gardés'), legende: 'Signaux qui ont vraiment anticipé les cours',
    jauge: total ? { part: n / total, libelle: `${nombre(n)} sur ${nombre(total)} signaux testés` } : null,
    phrase: total ? `Sur ${nombre(total)} signaux testés, ${nombre(v.Supprimer ?? 0)} n’anticipent rien.` : null,
    date: jour(d?.jour), details: v ? Object.entries(v).map(([libelle, x]) => ({ libelle, texte: `${nombre(x)} ${pluriel(x, 'signal', 'signaux')}` })) : [],
    source: 'Agent backtest',
  };
}

function trader(sources, aujourdhui) {
  const d = sources['data/portefeuille.json'];
  const perf = d?.statistiques?.performance, ref = d?.statistiques?.performance_msci_world;
  const serie = serieValide((d?.historique ?? []).map((h) => [h.date, h.portefeuille]));
  return {
    chiffre: nombreValide(perf?.depuis_debut) ? variation(perf.depuis_debut, 1) : null, legende: 'Portefeuille fictif, depuis le départ',
    serie, decimales: 0, libelleSerie: 'Valeur en euros, jours connus seulement',
    repere: nombreValide(d?.capital_initial) ? { valeur: d.capital_initial, libelle: `Départ : ${nombre(d.capital_initial)} €` } : null,
    phrase: nombreValide(ref?.depuis_debut) ? `Sur la même période, les actions mondiales font ${variation(ref.depuis_debut, 1)}.` : null,
    date: serie.at(-1)?.[0] ?? null,
    details: nombreValide(d?.valeur_actuelle) ? [
      { libelle: 'Valeur', texte: `${nombre(d.valeur_actuelle)} €` }, { libelle: 'Liquidités', texte: nombreValide(d.liquidites_pct) ? `${nombre(d.liquidites_pct, 1)} %` : 'n. d.' },
      { libelle: 'Lignes', texte: nombre(d.positions?.length ?? 0) },
      ...joursManquants(d.historique, aujourdhui).map((p) => ({ libelle: 'Jours sans valeur', texte: `${p.jours} jour${p.jours > 1 ? 's' : ''} de bourse, non reconstitué${p.jours > 1 ? 's' : ''}`, note: p.jours > 1 ? `du ${jourLong(p.debut)} au ${jourLong(p.fin)}` : jourLong(p.debut) })),
    ] : [],
    source: 'Agent trader (démonstration, aucun ordre réel)',
  };
}

/** Agents, dans l'ordre d'affichage. `fichiers` : données lues ; `court` : nom pour les petits écrans. */
export const AGENTS_PANNEAUX = {
  marches: { calculer: marches, fichiers: ['data/marches.json', 'data/cours/marches.json', 'data/jarvis.json'] },
  risque: { calculer: risque, fichiers: ['data/risque.json', 'data/jarvis.json'] },
  macro: { calculer: macro, fichiers: ['data/macro.json'] },
  geopolitique: { calculer: geopolitique, fichiers: ['data/geopolitique.json'] },
  matieres: { calculer: matieres, fichiers: ['data/cours/marches.json', 'data/chef.json'], court: 'Matières' },
  trader: { calculer: trader, fichiers: ['data/portefeuille.json'] },
  entreprises: { calculer: entreprises, fichiers: ['data/chef.json'] },
  pays: { calculer: pays, fichiers: ['data/chef.json'] },
  inities: { calculer: inities, fichiers: ['data/inities.json'] },
  anticipation: { calculer: anticipation, fichiers: ['data/anticipation.json'] },
  alternatives: { calculer: alternatives, fichiers: ['data/donnees_alternatives.json'], court: 'Alternatives' },
  backtest: { calculer: backtest, fichiers: ['data/backtest/resultats.json'] },
};

export const fichiersPanneaux = () => [...new Set(Object.values(AGENTS_PANNEAUX).flatMap((a) => a.fichiers))];

/** Fiches prêtes à afficher. `agents` : nœuds du réseau (nom, couleur, état, route) ; `aujourdhui` : AAAA-MM-JJ. */
export function fichesPanneaux(agents, sources, aujourdhui) {
  const parCle = new Map((agents ?? []).map((a) => [a.cle, a]));
  return Object.entries(AGENTS_PANNEAUX).filter(([cle]) => parCle.has(cle)).map(([cle, { calculer, fichiers, court }]) => {
    const n = parCle.get(cle);
    const f = calculer(sources, aujourdhui);
    const chiffre = f.chiffre ?? null, date = f.date ?? null;
    const attente = chiffre == null && fichiers.some((x) => sources[x] === undefined); // fichier pas encore lu
    return {
      unite: '', legende: '', serie: [], jauge: null, repere: null, details: [], decimales: 0, source: '', ...f,
      cle, nom: n.nom, court: court ?? n.nom, couleur: n.couleur ?? '#00e5ff', etat: n.etat, raisons: n.raisons ?? [], derniere: n.derniere ?? null,
      poids: n.poids, sens: n.sens, coef: n.coef ?? null, description: n.description ?? '', route: n.route, action: n.action,
      chiffre, attente, disponible: chiffre != null,
      phrase: chiffre != null ? f.phrase ?? 'Pas de commentaire : donnée manquante.' : attente ? 'Lecture des données…' : 'Donnée indisponible pour le moment.',
      date, ancienne: Boolean(date) && (Date.parse(aujourdhui) - Date.parse(date)) / 864e5 > JOURS_MAX,
    };
  });
}

/** Courbe dans un cadre 100 × 100 : x selon la date, y selon la valeur (le repère reste toujours visible). */
export function courbe(serie, repere = null) {
  if (serie.length < 2) return null;
  const t = serie.map((p) => Date.parse(p[0]));
  const v = [...serie.map((p) => p[1]), ...(nombreValide(repere) ? [repere] : [])];
  const [min, max] = [Math.min(...v), Math.max(...v)];
  const etendue = t.at(-1) - t[0] || 1;
  const y = (x) => (max === min ? 50 : 94 - ((x - min) / (max - min)) * 88);
  const points = serie.map((p, i) => [((t[i] - t[0]) / etendue) * 100, y(p[1])]);
  const trace = points.map(([a, b], i) => `${i ? 'L' : 'M'}${a.toFixed(2)} ${b.toFixed(2)}`).join('');
  return { points, trace, aire: `${trace}L100 100L0 100Z`, repere: nombreValide(repere) ? y(repere) : null };
}

/**
 * Grand écran : deux colonnes courbes autour de Jarvis (moitié à gauche, moitié à droite), sur toute la largeur.
 * Le milieu de chaque colonne touche presque le bord ; le haut et le bas se rapprochent du visage (`creux` px).
 * Renvoie le coin haut gauche (px), la hauteur et l'angle (degrés, tourné vers Jarvis) de chaque mini-panneau.
 */
export function arc(n, { largeur, hauteur, l, creux, marge = 16, hMax = 128 }) {
  const gauche = Math.ceil(n / 2);
  const pas = Math.min(hMax + 18, (hauteur - 2 * marge) / gauche);
  const h = pas - 14;
  return Array.from({ length: n }, (_, i) => {
    const aGauche = i < gauche;
    const [rang, total] = aGauche ? [i, gauche] : [i - gauche, n - gauche];
    const ecart = rang - (total - 1) / 2;
    const retrait = marge + creux * (total > 1 ? (2 * ecart) / (total - 1) : 0) ** 2;
    return { x: aGauche ? retrait : largeur - retrait - l, y: hauteur / 2 + ecart * pas - h / 2, h, angle: aGauche ? 14 : -14 };
  });
}
