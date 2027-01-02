/* ==========================================================================
   Panneaux des agents : logique sans affichage (testée avec node --test).
   Un agent = une fiche { cle, nom, couleur, chiffre, unite, legende, serie, repere, phrase, date, ancienne, details, source }.
   Lecture seule : chaque valeur vient d'un fichier d'agent ; absente, la fiche le dit.
   Ajouter un agent = ajouter une entrée à AGENTS_PANNEAUX.
   ========================================================================== */

import { nombre, variation } from './outils.js';
import { jourLong } from './jarvis-logique.js';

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

/** Agents qui ont un panneau, dans l'ordre d'affichage. `fichiers` : données lues en plus de celles de l'accueil. */
export const AGENTS_PANNEAUX = {
  marches: { calculer: marches, fichiers: ['data/cours/marches.json', 'data/jarvis.json'] },
  risque: { calculer: risque, fichiers: ['data/jarvis.json'] },
};

export const fichiersPanneaux = () => [...new Set(Object.values(AGENTS_PANNEAUX).flatMap((a) => a.fichiers))];

/** Fiches prêtes à afficher. `agents` : nœuds du réseau (nom, couleur, état, route) ; `aujourdhui` : AAAA-MM-JJ. */
export function fichesPanneaux(agents, sources, aujourdhui) {
  const parCle = new Map((agents ?? []).map((a) => [a.cle, a]));
  return Object.entries(AGENTS_PANNEAUX).filter(([cle]) => parCle.has(cle)).map(([cle, { calculer }]) => {
    const n = parCle.get(cle);
    const f = calculer(sources);
    const date = f.date ?? null;
    return {
      unite: '', legende: '', serie: [], repere: null, details: [], decimales: 0, ...f,
      cle, nom: n.nom, couleur: n.couleur ?? '#00e5ff', etat: n.etat, raisons: n.raisons ?? [], description: n.description ?? '', route: n.route, action: n.action,
      disponible: f.chiffre != null, phrase: f.chiffre == null ? 'Donnée indisponible pour le moment.' : f.phrase ?? 'Pas de commentaire : donnée manquante.',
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
 * Grand écran : deux ailes en arc autour de Jarvis (moitié à gauche, moitié à droite).
 * Renvoie le centre de chaque panneau (px) et l'échelle commune pour que rien ne se chevauche.
 */
export function arc(n, { largeur, hauteur, l, h }) {
  const gauche = Math.ceil(n / 2);
  const rayon = Math.min(largeur / 2 - l * 0.54 - 12, 480);
  const echelle = Math.min(1, (hauteur * 0.94) / (gauche * (h + 14)));
  const pas = Math.min(h + 60, (hauteur * 0.94) / gauche);
  return Array.from({ length: n }, (_, i) => {
    const [sens, rang, total] = i < gauche ? [-1, i, gauche] : [1, i - gauche, n - gauche];
    const ecart = rang - (total - 1) / 2;
    const milieu = Math.max(hauteur * 0.34, (total * pas) / 2 + hauteur * 0.03);
    const courbure = total > 1 ? (2 * ecart) / (total - 1) : 0;
    return { x: largeur / 2 + sens * rayon * Math.sqrt(1 - (0.5 * courbure) ** 2), y: milieu + ecart * pas, echelle };
  });
}
