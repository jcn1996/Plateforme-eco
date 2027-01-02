/* Registre des propositions d'achat : tri, filtres et phrase du bilan (node --test). */
import test from 'node:test';
import assert from 'node:assert/strict';
import { lignesRegistre, mesuree, phraseBilan } from '../registre.js';

const l = (symbole, detection, perf_eur, retrait = null) => ({ symbole, detection, retrait, mesure: perf_eur == null ? null : { depart: '2026-12-21', date: '2026-12-31', perf_eur } });
const lignes = [l('A', '2026-12-20', -3), l('B', '2026-12-28', 5, '2026-12-30'), l('C', '2027-01-02', null), l('D', '2026-12-22', null)];

test('filtres et tris ; sociétés non mesurées à la fin', () => {
  assert.deepEqual(lignesRegistre(lignes).map((x) => x.symbole), ['C', 'B', 'D', 'A']);
  assert.deepEqual(lignesRegistre(lignes, 'toutes', 'perf').map((x) => x.symbole), ['B', 'A', 'C', 'D']);
  assert.deepEqual(lignesRegistre(lignes, 'retirees').map((x) => x.symbole), ['B']);
  assert.equal(lignesRegistre(lignes, 'cours').length, 3);
});

test('une seule séance : pas de performance affichée', () => {
  assert.equal(mesuree({ mesure: { depart: '2026-12-31', date: '2026-12-31', perf_eur: 0 } }), false);
  assert.equal(mesuree(lignes[0]), true);
});

test('bilan : dit quand il est trop tôt', () => {
  assert.match(phraseBilan({ mesurees: 0 }), /Aucune performance/);
  const b = { mesurees: 12, gagnantes: 7, battent_indice: 5, jours_median: 9, trop_tot: true };
  assert.match(phraseBilan(b), /^7 en hausse sur 12 sociétés mesurées, 5 font mieux.*Trop tôt pour juger : 9 jours/);
  assert.doesNotMatch(phraseBilan({ ...b, trop_tot: false }), /Trop tôt/);
});
