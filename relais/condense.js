/* ==========================================================================
   Résumés publics ramenés à l'essentiel pour Haiku (2 000 tokens au plus en entrée), par script, sans IA.
   Chaque élément devient une ligne datée par sa rubrique ; les lignes qui parlent de la question passent d'abord.
   Rien n'est réécrit : une ligne trop longue est coupée, une ligne sans place est omise et c'est dit.
   ========================================================================== */

import { nu } from '../js/menu-index.js';

const LIGNE_MAX = 420;
const VIDES = new Set('a ai au aux avec ce ces cette comment dans de des du elle en est et faut il je la le les leur ma mais me mes moi mon ne nous on ou par pas plus pour pourquoi que quel quelle quelles quels qu qui sa se ses si son sont sur ta te tes toi ton tu un une vous vos votre y avis penses pensez analyse analyser approfondie developpe acheter vendre l d c j n s m t'.split(' '));

export const motsUtiles = (question) => [...new Set(nu(question).trim().split(' '))].filter((m) => m && !VIDES.has(m));

const plat = (v) => (v == null || v === '' ? '' : Array.isArray(v) ? v.map(plat).filter(Boolean).join(' ; ') : typeof v === 'object' ? Object.entries(v).map(([k, x]) => [k, plat(x)]).filter(([, x]) => x).map(([k, x]) => `${k.replace(/_/g, ' ')} ${x}`).join(', ') : String(v));

/** Une ligne par élément de liste ou par champ simple. */
function lignes(v, titre = '') {
  const tete = titre ? `${titre.replace(/_/g, ' ')} : ` : '';
  if (Array.isArray(v)) return v.map((x) => tete + plat(x));
  if (v && typeof v === 'object') return Object.entries(v).flatMap(([k, x]) => (Array.isArray(x) ? lignes(x, k) : [`${k.replace(/_/g, ' ')} : ${plat(x)}`]));
  return v == null ? [] : [tete + plat(v)];
}

/** Texte de `max` caractères au plus. `resumes` : [{ rubrique, date, contenu }], la plus utile d'abord. */
export function condenser(resumes, question, max) {
  const mots = motsUtiles(question), FIN = '(Autres éléments omis, faute de place.)';
  const tout = resumes.flatMap((r, i) => lignes(r.contenu).filter((t) => t.trim()).map((t, rang) => {
    const n = nu(t);
    return { i, rang, texte: t.length > LIGNE_MAX ? `${t.slice(0, LIGNE_MAX - 1)}…` : t, note: mots.filter((m) => n.includes(` ${m} `)).length };
  }));
  // Des éléments parlent de la question : les rubriques qui n'en disent rien sont laissées de côté
  const cites = new Set(tout.filter((l) => l.note).map((l) => l.i)), retenus = tout.filter((l) => !cites.size || cites.has(l.i));
  const entete = (r) => `## ${r.rubrique ?? 'Rubrique'} (${r.date ?? 'sans date'})`;
  let place = max - FIN.length - 1;
  const gardes = [], ouverts = new Set();
  for (const l of [...retenus].sort((a, b) => b.note - a.note || a.rang - b.rang || a.i - b.i)) {
    const prix = l.texte.length + 1 + (ouverts.has(l.i) ? 0 : entete(resumes[l.i]).length + 1);
    if (prix > place) continue;
    place -= prix;
    ouverts.add(l.i);
    gardes.push(l);
  }
  const corps = [...ouverts].sort((a, b) => a - b).flatMap((i) => [entete(resumes[i]), ...gardes.filter((l) => l.i === i).sort((a, b) => a.rang - b.rang).map((l) => l.texte)]);
  return [...corps, ...(gardes.length < tout.length ? [FIN] : [])].join('\n');
}
