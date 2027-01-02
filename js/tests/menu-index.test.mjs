import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { SECTIONS_MENU } from '../menu.js';
import { cibleOrdre, estPublique, nu, rubriqueOrdre, rubriquePrivee, rubriquesUtiles } from '../menu-index.js';
import { repondrePortefeuilles } from '../jarvis-prive.js';
import { portefeuillesExemple } from '../portefeuilles-exemple.js';
import { traiter } from '../../relais/worker.js';

const racine = new URL('../../', import.meta.url);
const lire = (f) => JSON.parse(readFileSync(new URL(f, racine), 'utf8'));
const index = lire('data/menu-index.json').donnees;

test('chaque entrée du Menu a sa rubrique (sinon : l’ajouter dans agents/jarvis/rubriques.py)', () => {
  for (const e of SECTIONS_MENU.flatMap((s) => s.entrees)) {
    const r = index.find((x) => (e.route ? x.route?.type === e.route.type && !x.route.id : x.action === e.action));
    assert.ok(r, `rubrique manquante : ${e.libelle}`);
    assert.ok(['public', 'privé'].includes(r.type), e.libelle);
    for (const c of ['nom', 'description', 'synonymes']) assert.ok(r[c]?.length, `${e.libelle} : ${c}`);
  }
});

test('public : un résumé daté existe ; privé : ni fichier, ni résumé, ni date', () => {
  for (const r of index) {
    if (r.type === 'public') { assert.ok(estPublique(r) && existsSync(new URL(r.resume, racine)), r.id); } else assert.deepEqual([r.fichier, r.resume, r.date, r.noms], [null, null, null, []], r.id);
  }
  for (const id of ['mes-portefeuilles', 'mes-alertes', 'analyses', 'fiabilite', 'leger']) assert.equal(index.find((r) => r.id === id).type, 'privé');
  assert.equal(estPublique({ resume: 'data/jarvis/x.json' }), false); // non classée
  assert.equal(estPublique({ type: 'public', resume: 'data/jarvis/../secret.json' }), false);
});

const QUESTIONS = [
  ['Quelle action regarder en premier ?', 'conseils'], ['Quel est le niveau de risque ?', 'risque'], ['Comment va la bourse ?', 'marches'],
  ['Que disent les précédents historiques ?', 'precedents'], ['Quoi de neuf en géopolitique ?', 'geopolitique'], ['Où en est le trader démo ?', 'portefeuille'],
  ['Les dirigeants achètent quoi ?', 'inities'], ['Faut-il craindre une récession ?', 'macro'],
];
test('1 à 3 rubriques utiles par question', () => {
  for (const [q, id] of QUESTIONS) {
    const r = rubriquesUtiles(q, index);
    assert.equal(r[0].id, id, q);
    assert.ok(r.length <= 3 && r.every(estPublique));
    assert.equal(rubriquePrivee(q, index), null, q);
  }
  assert.equal(rubriquesUtiles('Et pourquoi ?', index, 'Le risque ?')[0].id, 'risque'); // question de suite
  assert.ok(rubriquesUtiles('Euh', index).length >= 1);
});

test('« ouvre… » : compris sans IA ; une vraie question n’est pas un ordre', () => {
  for (const [q, id] of [['Ouvre le risque', 'risque'], ['Jarvis, montre-moi les précédents historiques s’il te plaît', 'precedents'], ['Tu peux m’ouvrir mes portefeuilles ?', 'mes-portefeuilles'], ['Affiche la vue macro', 'macro'], ['Va sur le backtest', 'backtest']]) assert.equal(rubriqueOrdre(q, index)?.rubrique.id, id, q);
  for (const e of SECTIONS_MENU.flatMap((s) => s.entrees)) assert.ok(rubriqueOrdre(`Ouvre ${e.libelle}`, index), e.libelle);
  for (const q of ['Montre-moi pourquoi le risque monte', 'Ouvre le risque et dis-moi ce que tu en penses', 'Le risque ?', 'Faut-il ouvrir un PEA ?']) assert.equal(cibleOrdre(q), null, q);
  assert.equal(nu('L’Évolution '), ' l evolution ');
});

const PRIVEES = ['Combien vaut mon portefeuille ?', 'Quelle est ma plus grosse ligne ?', 'Est-ce que je perds de l’argent ?', 'J’ai investi 10 000 euros, que faire ?', 'Mes actions montent ?', 'Je détiens du LVMH, je vends ?', 'Parle-moi de mes analyses', 'Mes alertes ?', 'Le portefeuille va bien ?', 'J’ai acheté 20 titres Apple', 'Mon PEA est en hausse ?', 'Combien j’ai gagné cette année ?'];
test('verrou du relais : une question personnelle ne reçoit aucune réponse de l’IA, aucune rubrique privée n’est lue', async () => {
  const vrai = globalThis.fetch, lus = [], envois = [];
  globalThis.fetch = async (u) => { lus.push(String(u)); return new Response(readFileSync(new URL(String(u).replace('https://site.test/app/', ''), racine))); };
  const ia = { transcrire: async () => assert.fail('transcription'), repondre: async (env, x) => { envois.push(x); return { reponse: 'ok' }; } };
  const env = { ORIGINE: 'https://site.test', SITE: 'https://site.test/app', GEMINI_API_KEY: 'k', JARVIS_CODE: 'code-long', LIMITE: { limit: async () => ({ success: true }) } };
  const poser = async (corps, avec = ia) => (await traiter(new Request('https://relais.test/question', { method: 'POST', headers: { Origin: 'https://site.test', 'X-Jarvis-Code': 'code-long' }, body: JSON.stringify(corps) }), env, avec)).json();
  try {
    for (const q of PRIVEES) assert.deepEqual(await poser({ texte: q, sansOrdre: true }), { question: q, locale: 'prive' }, q);
    assert.equal(envois.length, 0);
    assert.deepEqual(lus.filter((u) => !u.endsWith('menu-index.json')), []);
    assert.equal((await poser({ texte: 'Ouvre le risque' })).locale, 'ordre');
    assert.equal(envois.length, 0);
    // Dite à voix haute : transcrite, puis bloquée
    assert.equal((await poser({ audio: 'QUJD' }, { ...ia, transcrire: async () => ({ question: PRIVEES[0] }) })).locale, 'prive');
    assert.deepEqual(await poser({ audio: 'QUJD', ordres: true }, { ...ia, transcrire: async () => ({ question: 'Et l’or ?' }) }), { question: 'Et l’or ?' });
    assert.equal(envois.length, 0);
    for (const [q] of QUESTIONS) {
      const r = await poser({ texte: q, historique: [{ q: PRIVEES[0], r: '12 345 €' }, { q: 'Le risque ?', r: '64' }] });
      assert.ok(r.rubriques.length <= 3);
      const x = JSON.stringify(envois.at(-1));
      assert.ok(!x.includes('12 345') && !x.includes(PRIVEES[0]), 'échange privé retiré');
      assert.ok(x.length < 60000, `${q} : ${x.length} caractères`);
    }
  } finally { globalThis.fetch = vrai; }
});

test('portefeuilles : réponses locales, en pourcentages, sans réseau', () => {
  const vrai = globalThis.fetch;
  globalThis.fetch = () => assert.fail('réseau appelé');
  try {
    const etat = { portefeuilles: portefeuillesExemple() }, dire = (q) => repondrePortefeuilles(q, etat).voix.join(' ');
    const gros = dire('Quelle est ma plus grosse ligne ?');
    assert.match(gros, /^Votre plus grosse ligne est .+, \d+,\d % du total\./);
    assert.match(dire('Quelle est ma meilleure ligne ?'), /meilleure ligne est .+ %/);
    assert.match(dire('Combien vaut mon portefeuille ?'), /par rapport au prix d'achat/);
    for (const q of PRIVEES) assert.doesNotMatch(dire(q), /€/, q);
    assert.match(repondrePortefeuilles('x', { portefeuilles: [] }).voix[0], /Aucun portefeuille/);
  } finally { globalThis.fetch = vrai; }
  assert.doesNotMatch(readFileSync(new URL('js/jarvis-prive.js', racine), 'utf8'), /fetch|XMLHttp|sendBeacon/);
});
