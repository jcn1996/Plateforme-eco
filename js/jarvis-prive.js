/* ==========================================================================
   Jarvis : réponses aux questions personnelles, calculées sur l'appareil (testées avec node --test).
   `repondrePortefeuilles` : rien n'est envoyé. `positionsEnPourcent` : seule donnée qui puisse partir, vers Claude,
   si « Partager avec Claude » est activé (noms et poids en %, aucun montant). Voix du téléphone seulement.
   La voix dit des pourcentages ; les montants sont affichés, jamais prononcés.
   ========================================================================== */

import { construireReferences, enrichir } from './portefeuilles-analyse.js';
import { cartePortefeuilles } from './jarvis-logique.js';
import { nu, positionsPartageables } from './menu-index.js';
import { variation } from './outils.js';

const pct = (v) => `${v.toFixed(1).replace('.', ',')} %`;

export function enrichies(etat, publics) {
  const toutes = { ...publics.series, ...(etat.series_synchro ?? {}) }, fx = toutes['EURUSD=X'];
  const refs = construireReferences({ entreprises: publics.entreprises ?? [], pays: publics.pays ?? [], chef: publics.chef ?? null, series: toutes, eurusd: fx?.length ? fx.at(-1)[1] : null });
  return enrichir(etat.portefeuilles.flatMap((p) => p.lignes ?? []), refs);
}

/** Noms et poids en % des lignes (40 plus grosses), ou null. Ni montant, ni quantité, ni nom de compte. */
export function positionsEnPourcent(etat, publics = {}) {
  if (!etat?.portefeuilles?.length) return null;
  const poids = new Map();
  for (const x of enrichies(etat, publics).lignes) if (x.valeur != null && x.poids > 0) poids.set(x.ligne.nom, (poids.get(x.ligne.nom) ?? 0) + x.poids);
  return positionsPartageables([...poids].sort((a, b) => b[1] - a[1]).slice(0, 40).map(([nom, p]) => ({ nom: String(nom), poids: Math.min(100, p) })));
}

/**
 * Réponse locale : { voix: [phrases], faits: [{ libelle, texte }], date }.
 * - etat : contenu d'IndexedDB ; publics : { entreprises, pays, chef, series }, déjà chargés par l'appli.
 */
export function repondrePortefeuilles(question, etat, publics = {}) {
  const carte = cartePortefeuilles(etat, publics);
  const fin = (voix, faits = carte.faits) => ({ voix, faits, date: carte.date_donnee });
  if (!carte.disponible) return fin(carte.voix);

  const { lignes } = enrichies(etat, publics);
  const gain = (x) => (x.cout > 0 && x.valeur != null ? (x.valeur / x.cout - 1) * 100 : null);
  const q = nu(question);

  // Un titre détenu, cité par son nom
  const cite = lignes.filter((x) => { const m = nu(x.ligne.nom).trim().split(' ')[0]; return m.length > 2 && q.includes(` ${m} `); });
  if (cite.length) {
    return fin(cite.slice(0, 2).map((x) => `${x.ligne.nom} : ${x.valeur == null ? 'valeur inconnue' : `${pct(x.poids)} de vos portefeuilles`}, ${gain(x) == null ? 'plus-value non calculable, le prix de revient manque' : `${variation(gain(x), 1)} par rapport au prix d'achat`}.`));
  }
  const valorisees = lignes.filter((x) => x.valeur != null).sort((a, b) => b.valeur - a.valeur);
  if (/ (?:gros|grosse|grosses|principale|principales|premiere|poids|pese|pesent|repartition|concentre|concentration|diversifie|diversification|lourde?) /.test(q) && valorisees.length) {
    const t = valorisees.slice(0, 3);
    return fin([`Votre plus grosse ligne est ${t[0].ligne.nom}, ${pct(t[0].poids)} du total.`, ...(t.length > 1 ? [`Ensuite : ${t.slice(1).map((x) => `${x.ligne.nom}, ${pct(x.poids)}`).join(' ; ')}.`] : [])]);
  }
  const notees = lignes.filter((x) => gain(x) != null).sort((a, b) => gain(b) - gain(a));
  if (/ (?:meilleure?s?|pires?|mieux|moins bien|gagnante?s?|perdante?s?|baisse|hausse) /.test(q) && notees.length) {
    const a = notees[0], b = notees.at(-1);
    return fin([`Votre meilleure ligne est ${a.ligne.nom}, ${variation(gain(a), 1)}.`, ...(b !== a ? [`La moins bonne est ${b.ligne.nom}, ${variation(gain(b), 1)}.`] : [])]);
  }
  return fin([...carte.voix, 'Pour les montants, touchez « Voir le détail ».']);
}
