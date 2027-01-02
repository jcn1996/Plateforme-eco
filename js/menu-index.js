/* ==========================================================================
   Plan de l'appli pour Jarvis (data/menu-index.json) : calculs sans affichage, utilisés par l'appli ET par le relais.
   - rubriques utiles à une question (1 à 3) ; ordre d'ouverture (« ouvre le risque »), traité sans IA ;
   - VERROU : une question personnelle ou une rubrique privée ne va jamais à l'IA. Sans classement explicite = privée.
   ========================================================================== */

export const MAX_RUBRIQUES = 3;

/** Minuscules, sans accents, mots séparés par une espace. */
export const nu = (t) => ` ${String(t ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9&]+/g, ' ').trim()} `;

export const estPublique = (r) => r?.type === 'public' && /^data\/jarvis\/[a-z0-9-]+\.json$/.test(r.resume ?? '');

const contient = (texte, mot) => { const m = nu(mot); return m.trim() !== '' && texte.includes(m); };
/** Nom d'actif : en entier, ou par son premier mot s'il est assez long pour ne pas prêter à confusion (« Astellas »). */
const contientNom = (texte, nom) => contient(texte, nom) || (nu(nom).trim().split(' ')[0].length > 6 && contient(texte, nu(nom).trim().split(' ')[0]));
const ranger = (r, texte) => [r.nom, ...(r.synonymes ?? [])].filter((s) => contient(texte, s)).sort((a, b) => b.length - a.length)[0] ?? null;

/* ------------------------------------------------------------------ privé */

const BIENS = 'portefeuilles?|positions?|lignes?|titres?|actions?|placements?|investissements?|epargne|argent|patrimoine|pea|compte titres|compte|comptes|assurance vie|per|etf|fonds|plus values?|moins values?|gains?|pertes?|achats?|ventes?|liquidites|rendement|performances?';
const PERSONNEL = [
  new RegExp(` (?:mon|ma|mes|nos|notre) (?:[a-z]+ ){0,2}(?:${BIENS}) `),
  new RegExp(` (?:portefeuilles?|${BIENS}) (?:a moi|perso|personnels?|reels?) `),
  / j ai (?:deja |bien |assez |trop |encore )?(?:investi|achete|vendu|place|gagne|perdu|combien|en portefeuille|des actions|\d)/, / je (?:detiens|possede|gagne|perds) /, / (?:combien|est ce que|qu est ce que) (?:j ai|je gagne|je perds|je possede|je detiens) /, / que j ai en /,
];
const DEMO = / (?:demo|demonstration|virtuels?|trader) /;

/** Rubrique privée visée par une question, ou null. Dans le doute sur un portefeuille : privée. */
export function rubriquePrivee(question, index) {
  const q = nu(question);
  const portefeuilles = index.find((r) => r.id === 'mes-portefeuilles') ?? { id: 'mes-portefeuilles', type: 'privé' };
  const nommee = index.map((r) => ({ r, m: estPublique(r) ? null : ranger(r, q) })).filter((x) => x.m).sort((a, b) => b.m.length - a.m.length)[0]?.r;
  if (nommee) return nommee;
  if (DEMO.test(q) && !/ (?:mon|mes) portefeuilles? (?:reel|perso|a moi)/.test(q)) return null;
  return / portefeuilles? /.test(q) || PERSONNEL.some((p) => p.test(q)) ? portefeuilles : null;
}

/* ------------------------------------------------------------------ ordre d'ouverture */

const POLI = 'jarvis|ok|alors|bon|dis|et|maintenant|s il te plait|s il vous plait|stp|svp|merci|tu peux|peux tu|vous pouvez|pouvez vous|tu pourrais|pourrais tu|je veux|je voudrais|j aimerais|est ce que';
const VERBE = '(?:m |me |moi )?(?:ouvre|ouvrir|ouvrez|montre|montrer|montrez|affiche|afficher|affichez|va|aller|allez|emmene|retourne|retourner|reviens|revenir|voir)';
const ORDRE = new RegExp(`^ (?:(?:${POLI}) )*${VERBE} (?:moi |nous )?(.+)$`);
const QUESTION = / (?:pourquoi|comment|combien|quel|quels|quelle|quelles|que|qui|quoi|si|explique|expliquer|dis|dire|parle|resume|compare|penses|pense) /;
const ARTICLES = /^(?:(?:sur|dans|a|au|aux|en|la|le|les|l|un|une|du|de|des|d|page|ecran|rubrique|onglet|partie|section|menu|fiche|vue|moi|ton|tes|votre|vos) )+/;
const FIN = / (?:s il te plait|s il vous plait|stp|svp|merci|jarvis|maintenant) $/;

/** Ce qu'on demande d'ouvrir, sans article ni politesse ; null si ce n'est pas un ordre simple (« montre-moi pourquoi… » est une question). */
export function cibleOrdre(question) {
  const m = ORDRE.exec(nu(question));
  if (!m) return null;
  let c = ` ${m[1]}`;
  if (QUESTION.test(c)) return null;
  while (FIN.test(c)) c = c.replace(FIN, ' ');
  return c.trim().concat(' ').replace(ARTICLES, '').trim() || null;
}

/** Rubrique à ouvrir : { rubrique, exact } ; `exact` : la demande est le nom même de la rubrique. */
export function rubriqueOrdre(question, index) {
  const cible = cibleOrdre(question);
  if (!cible) return null;
  const c = ` ${cible} `;
  const choix = index.map((r) => ({ r, m: ranger(r, c) })).filter((x) => x.m).sort((a, b) => b.m.length - a.m.length)[0];
  return choix ? { rubrique: choix.r, exact: index.some((r) => r === choix.r && [r.nom, ...r.synonymes].some((s) => nu(s).trim().replace(ARTICLES, '') === cible)) } : null;
}

/* ------------------------------------------------------------------ rubriques utiles */

/** 1 à 3 rubriques publiques, la plus utile d'abord. Question de suite (« et pourquoi ? ») : celles de la question d'avant. */
export function rubriquesUtiles(question, index, precedente = '') {
  const noter = (texte) => {
    const q = nu(texte);
    return index.filter(estPublique).map((r, i) => {
      const mots = [r.nom, ...r.synonymes].filter((s) => contient(q, s));
      const noms = (r.noms ?? []).filter((n) => contientNom(q, n));
      return { r, i, note: mots.reduce((s, m) => Math.max(s, 10 + m.length), 0) + Math.min(mots.length, 3) + (noms.length ? 12 : 0) };
    }).filter((x) => x.note > 0).sort((a, b) => b.note - a.note || a.i - b.i).map((x) => x.r);
  };
  let choix = noter(question);
  if (!choix.length && precedente) choix = noter(precedente);
  if (!choix.length) choix = ['accueil', 'conseils'].map((id) => index.find((r) => r.id === id)).filter(estPublique);
  return choix.slice(0, MAX_RUBRIQUES);
}
