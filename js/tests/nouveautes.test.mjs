/* « Quoi de neuf ? » : comparaison de deux visites (node --test). */
import test from 'node:test';
import assert from 'node:assert/strict';
import { instantane, visite, comparer } from '../nouveautes.js';

const sources = (palier = 'Vigilance', ids = ['a', 'b'], sp = 100, jour = '2026-12-30') => ({
  'data/risque.json': { mondial: { palier, date_donnees: jour } },
  'data/chef.json': { liste: { lignes: ids.map((id) => ({ id, nom: `Société ${id}, Inc.`, categorie: 'entreprises' })) } },
  'data/marches.json': [{ symbole: '^GSPC', valeur: sp, heure: `${jour}T21:00:00Z` }],
  'data/geopolitique.json': { evenements: [{ id: 'e1', gravite: 5, titre: 'Tensions' }] },
});
const H = 3600e3;

test('rien de changé, ou première visite : rien de neuf', () => {
  const a = instantane(sources());
  assert.deepEqual(comparer(a, instantane(sources())), []);
  assert.deepEqual(comparer(visite(null, a, 1).base, a), []);
});

test('trois changements au plus, le risque d’abord, en moins de 15 secondes de lecture', () => {
  const agents = [{ cle: 'trader', nom: 'Trader démo', etat: 'panne' }];
  const r = comparer(instantane(sources(), [{ cle: 'trader', nom: 'Trader démo', etat: 'ok' }]), instantane(sources('Tension', ['a', 'c', 'd'], 95, '2027-01-02'), agents));
  assert.deepEqual(r.map((x) => x.agent), ['risque', 'trader', 'entreprises']);
  assert.match(r[2].texte, /Société c et 1 autre\./);
  assert.ok(r.map((x) => x.texte).join(' ').split(/\s+/).length <= 36);
});

test('donnée absente : non comparée, et pas oubliée pour la visite suivante', () => {
  const a = instantane(sources());
  assert.deepEqual(comparer(a, instantane({})), []);
  const v = visite({ vu: 1, courant: a, base: null }, instantane({}), 10 * H);
  assert.equal(v.courant.palier.nom, 'Vigilance');
});

test('visite : même base pendant 30 minutes, nouvelle base ensuite', () => {
  const [a, b, c] = ['Calme', 'Vigilance', 'Tension'].map((p) => instantane(sources(p)));
  const v1 = visite({ vu: 0.5 * H, courant: a, base: null }, b, 5 * H);
  assert.equal(v1.base.palier.nom, 'Calme');
  const v2 = visite(v1, c, 5.2 * H);
  assert.equal(v2.base.palier.nom, 'Calme');
  assert.equal(visite(v2, c, 9 * H).base.palier.nom, 'Tension');
});

test('bourse : signalée à partir de 2 %, seulement si la date a changé', () => {
  const a = instantane(sources());
  assert.match(comparer(a, instantane(sources('Vigilance', ['a', 'b'], 97, '2027-01-02')))[0].texte, /−3,0 %/);
  assert.deepEqual(comparer(a, instantane(sources('Vigilance', ['a', 'b'], 99, '2027-01-02'))), []);
});

test('informations notées : les mieux notées d’abord, une par agent, ni ancienne ni périmée ; une panne garde sa place', () => {
  const f = (id, agent, note, points = 30, fin = '2027-01-10') => ({ id, agent, note, texte: `${id}.`, date: '2027-01-02', perime_le: fin, criteres: { nouveaute: { points } } });
  const avec = (faits, agents = [{ cle: 'trader', nom: 'Trader démo', etat: 'ok' }]) => instantane({ ...sources(), 'data/pertinence.json': { faits } }, agents);
  const avant = avec([f('vu', 'macro', 99)]);
  const faits = [f('vu', 'macro', 99), f('c', 'pays', 60), f('a', 'matieres', 90), f('b', 'matieres', 85), f('vieux', 'risque', 95, 0), f('fini', 'geopolitique', 95, 30, '2027-01-01'), f('d', 'inities', 70), f('e', 'marches', 55)];
  assert.deepEqual(comparer(avant, avec(faits), '2027-01-02').map((x) => x.texte), ['a.', 'd.', 'c.']);
  assert.deepEqual(comparer(avant, avec(faits, [{ cle: 'trader', nom: 'Trader démo', etat: 'panne' }]), '2027-01-02').map((x) => x.agent), ['matieres', 'inities', 'trader']);
});
