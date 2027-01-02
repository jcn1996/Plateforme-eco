/* Page Labo maths : jauges et recherche (node --test). */
import test from 'node:test';
import assert from 'node:assert/strict';
import { jauges, chercher } from '../labo-page.js';

test('jauges : position bornée, mesure absente dite', () => {
  const m = { tendance: { 6: { gain_pct: 30, force: 9 } }, volatilite: { niveau_pct: 20, rang_pct: 40 }, exces: { ecart_mm200_pct: -5, ecart_rang_pct: null }, fourchette: { zone_90_pct: [-8.4, 7.6] } };
  const j = jauges({ mesure: m, etats: { tendance: 'tendu', volatilite: 'normal', exces: null } });
  assert.deepEqual(j.map((x) => x.part), [100, 40, null, undefined]);
  assert.equal(j[3].valeur, '−8 % à +8 %');
  assert.ok(jauges({ mesure: null }).every((x) => x.valeur === 'n. d.'));
});

test('recherche : symbole exact, puis début du nom ; accents ignorés', () => {
  const index = [['OR.PA', "L'Oréal S.A."], ['GC=F', 'Or'], ['ORCL', 'Oracle Corporation'], ['EWZ', 'Brésil'], ['FOR', 'Forestar Group']];
  assert.deepEqual(chercher(index, 'or').slice(0, 2).map((x) => x[0]), ['GC=F', 'ORCL']);
  assert.equal(chercher(index, 'bresil')[0][0], 'EWZ');
  assert.equal(chercher(index, 'FOR')[0][0], 'FOR');
  assert.deepEqual(chercher(index, 'o'), []);
});
