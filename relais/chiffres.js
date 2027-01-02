/* ==========================================================================
   Chiffres simples, sans IA : « Combien vaut l'or ? », « Quel est le taux de la Fed ? », « Le niveau de risque ? ».
   Répond seulement si TOUTE la question est comprise ; au moindre mot inconnu : null, et l'IA répond.
   Chiffre absent : null. Chiffre de plus de 7 jours : donné avec sa date, et signalé comme ancien.
   ========================================================================== */

import { nu } from '../js/menu-index.js';

const ANCIEN_MS = 7 * 86400000;
const OUTILS = new Set('a actuel actuelle actuellement aujourd au aux c ce combien cote cotent cours coute d de des directeur donne dis du en est et hui jarvis l la le les maintenant mondial moi niveau on ou points prix quel quelle quelles quels s stp svp t taux valeur vaut'.split(' '));
const DEMANDE = / (?:combien|cours|prix|valeur|vaut|coute|cote|niveau|taux) /;
const SURNOMS = {
  'Nasdaq 100': ['nasdaq'], 'S&P 500': ['s&p', 'sp 500', 's p 500'], 'CAC 40': ['cac'], 'EUR/USD': ['euro dollar', 'euro'], 'Pétrole WTI': ['petrole', 'wti', 'baril'], 'Pétrole Brent': ['brent'],
  'Gaz naturel américain': ['gaz naturel', 'gaz'], BCE: ['banque centrale europeenne'], Fed: ['reserve federale', 'banque centrale americaine'], BoJ: ['banque du japon'], BoE: ['banque d angleterre'], BNS: ['banque nationale suisse'],
};
const UNITES = { pts: 'points', $: 'dollars', '$/once': 'dollars l’once', '$/baril': 'dollars le baril', '$/tonne': 'dollars la tonne', '$/livre': 'dollars la livre', '$/MMBtu': 'dollars le million de BTU' };

const fr = (v, d = 2) => Number(v).toLocaleString('fr-FR', { maximumFractionDigits: d }).replace(/[\u202f\u00a0]/g, ' ');
const signe = (v) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${fr(Math.abs(v), 1)} %`;
const jour = (d) => new Date(d).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', timeZone: 'Europe/Paris' }).replace(/^1 /, '1er ');

/** `lire(id)` : résumé public d'une rubrique ou null. Renvoie { texte, rubriques } ou null. */
export async function reponseChiffre(question, lire, maintenant = Date.now()) {
  const q = nu(question);
  if (!DEMANDE.test(q)) return null;
  /** La question ne contient que ce nom et des mots outils. */
  const seul = (noms) => noms.some((n) => { const m = nu(n); return q.includes(m) && q.replace(m, ' ').trim().split(' ').every((x) => !x || OUTILS.has(x)); });
  const rendre = (texte, date, rubrique) => {
    const t = Date.parse(date);
    if (!Number.isFinite(t)) return null; // sans date : pas de chiffre affirmé
    return { texte: `${texte}, au ${jour(t)}.${maintenant - t > ANCIEN_MS ? ' Attention, cette donnée est ancienne.' : ''}`, rubriques: [rubrique] };
  };

  if (seul(['risque', 'risques', 'stress', 'stress financier'])) {
    const r = await lire('risque'), c = r?.contenu, date = /au (\d{2})\/(\d{2})\/(\d{4})/.exec(c?.explication ?? '');
    return c?.score_sur_100 == null ? null : rendre(`Le risque est à ${fr(c.score_sur_100, 0)} sur 100, palier ${c.palier}`, date ? `${date[3]}-${date[2]}-${date[1]}` : r.date, 'risque');
  }
  if (/ taux /.test(q)) {
    const r = await lire('macro'), b = (r?.contenu?.banques_centrales ?? []).find((x) => seul([x.nom, ...(SURNOMS[x.nom] ?? [])]));
    if (b?.taux == null) return null;
    const suite = b.prochaine_reunion?.date && Date.parse(b.prochaine_reunion.date) > maintenant ? ` Prochaine réunion le ${jour(b.prochaine_reunion.date)}.` : '';
    const x = rendre(`Le taux directeur de la ${b.nom} est de ${fr(b.taux, 3)} %`, r.date, 'macro');
    return x && { ...x, texte: x.texte + suite };
  }
  for (const id of ['marches', 'matieres']) {
    const r = await lire(id), liste = id === 'marches' ? r?.contenu?.cotations : r?.contenu;
    const x = (Array.isArray(liste) ? liste : []).find((c) => seul([c.nom, ...(SURNOMS[c.nom] ?? [])]));
    if (!x) continue;
    const v = x.valeur ?? x.cours, u = UNITES[x.unite] ?? x.unite ?? '';
    if (v == null) return null;
    const mouvement = x.variation != null ? `, ${signe(x.variation)} sur la dernière séance` : x.variation_1m != null ? `, ${signe(x.variation_1m)} en un mois` : '';
    return rendre(`${x.nom} : ${fr(v, x.nom === 'EUR/USD' ? 4 : 2)}${u ? ` ${u}` : ''}${mouvement}`, x.heure ?? x.date_cours, id);
  }
  return null;
}
