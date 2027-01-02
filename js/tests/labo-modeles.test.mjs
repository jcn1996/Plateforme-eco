import test from 'node:test';
import assert from 'node:assert/strict';
import { lignesModeles, modelesMasques } from '../labo-page.js';

test('un modèle masqué n’apparaît pas, une option absente est dite', () => {
  const l = lignesModeles({ mois_pct: 4.2, methode: 'simple', es_pct: -2.3, es_methode: 'simple', option: null });
  assert.deepEqual(l.map((x) => x[0]), ['Mouvement attendu en 1 mois', 'Perte moyenne des pires séances', 'Ce que les options attendent']);
  assert.equal(l[2][1], 'n. d.');
});

test('raison du masquage', () => {
  const t = modelesMasques({ a: { nom: 'A', garde: true, t: 3 }, b: { nom: 'B', garde: false, t: -1, essais: 80 }, c: { nom: 'C', garde: false, t: 0.5, essais: 80 }, d: { nom: 'D', garde: false, t: null, essais: 0 } });
  assert.equal(t.length, 3);
  assert.match(t[0], /moins bien/); assert.match(t[1], /hasard/); assert.match(t[2], /pas assez/);
});
