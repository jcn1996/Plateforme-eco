import { test } from 'node:test';
import assert from 'node:assert/strict';
import { indexNoms, moments, supportsReponse } from '../jarvis-supports.js';

const index = indexNoms({
  entreprises: [['AAPL', 'Apple Inc.'], ['4503.T', 'Astellas Pharma Inc.'], ['ORA.PA', 'Orange S.A.'], ['TSM', 'Taiwan Semiconductor Manufacturing Company Limited'], ['NDAQ', 'Nasdaq, Inc.'], ['HPQ', 'HP Inc.'], ['OR.PA', "L'Oréal S.A."], ['TGT', 'Target Corporation'], ['NVDA', 'NVIDIA Corporation']].map(([ticker, nom]) => ({ ticker, nom })),
  pays: [['US', 'États-Unis'], ['TW', 'Taïwan'], ['AE', 'Émirats arabes unis']].map(([code, nom]) => ({ code, nom })),
});
const s = (reponse, question = '', surs = '') => supportsReponse({ reponse, question }, index, { surs });
const routes = (r) => r.liste.map((x) => `${x.route.type}/${x.route.id ?? ''}`);

test('entreprises, pays et matières citées, dans l’ordre', () => {
  assert.deepEqual(routes(s('Je regarde Astellas Pharma, puis le platine.')), ['entreprise/4503.T', 'matieres/platine']);
  assert.deepEqual(routes(s('Le pari, c’est les Émirats arabes unis.')), ['pays/AE']);
  assert.deepEqual(routes(s('J’aime bien Nvidia et L’Oréal.')), ['entreprise/NVDA', 'entreprise/OR.PA']);
  assert.deepEqual(routes(s('Côté puces, Taiwan Semiconductor domine.')), ['entreprise/TSM'], 'pas la fiche Taïwan');
});

test('début de phrase et liste', () => {
  assert.deepEqual(routes(s('Le stress est à 64. Apple tient bon.')), ['accueil/risque', 'entreprise/AAPL']);
  assert.deepEqual(routes(s('Astellas Pharma, une piste à étudier.')), ['entreprise/4503.T'], 'la fiche suffit');
  assert.deepEqual(routes(s('Trois pistes à étudier.')), ['conseils/'], 'sans nom : la liste');
});

test('mots courants : jamais pris pour une entreprise ou une matière', () => {
  assert.deepEqual(routes(s('Or, rien ne presse. Mais votre argent dort, une orange aussi.')), []);
  assert.deepEqual(routes(s('Target est un mot anglais.')), [], 'début de phrase, sans confirmation');
  assert.deepEqual(routes(s('Target progresse.', '', 'Target Corporation')), ['entreprise/TGT'], 'confirmé par les données');
  assert.deepEqual(routes(s('Le Nasdaq recule.')), ['accueil/marches'], 'l’indice, pas la société');
  assert.deepEqual(routes(s('L’once d’or monte, le maïs aussi, mais doucement.')), ['matieres/or', 'matieres/mais']);
});

test('sujets : un pays cité en passant n’ouvre pas sa fiche', () => {
  assert.deepEqual(routes(s('Les États-Unis sont en surchauffe.')), ['accueil/macro']);
  assert.deepEqual(routes(s('Le stress est à 64 sur 100.')), ['accueil/risque']);
});

test('trois écrans au plus', () => {
  assert.equal(s('Apple ? Non : Nvidia, HP, le cuivre, le café et le sucre.').liste.length, 3);
});

test('ordre direct', () => {
  const r = s('Voilà la fiche d’Apple.', 'Ouvre la fiche apple');
  assert.deepEqual(r.ordre.route, { type: 'entreprise', id: 'AAPL' });
  assert.deepEqual(r.liste, [], 'pas deux fois le même écran');
  assert.deepEqual(s('C’est fait.', 'Montre-moi le backtest').ordre.route, { type: 'backtest' });
  assert.deepEqual(s('Bien.', 'Reviens à l’accueil').ordre.route, { type: 'accueil' });
  assert.equal(s('Il monte.', 'Pourquoi le marché monte ?').ordre, null);
});

test('réponse sans nom : l’écran de la question', () => {
  assert.deepEqual(routes(s('Plutôt bien, merci pour lui.', 'Comment va Apple ?')), ['entreprise/AAPL']);
});

test('ouverture quand le nom est dit, avec le temps de regarder', () => {
  assert.deepEqual(moments([{ position: 0 }, { position: 30 }, { position: 300 }]), [0, 5000, 20000]);
});
