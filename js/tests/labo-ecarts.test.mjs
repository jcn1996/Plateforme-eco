import test from 'node:test';
import assert from 'node:assert/strict';
import { lignesEcart, pastilleEcart } from '../labo-page.js';

test('couleurs des options : vert bon marché, orange chères, gris normal', () => {
  const c = (prix) => pastilleEcart({ etat: 'habituel', options: true, prix })[0];
  assert.deepEqual(['bon marché', 'chères', 'normales'].map(c), ['calme', 'tendu', 'neutre']);
  assert.deepEqual(pastilleEcart({ etat: 'non fiable', options: true }), ['neutre', 'non fiable']);
});

test('carte non fiable : seulement la raison ; carte inhabituelle : les cinq lignes', () => {
  assert.deepEqual(lignesEcart({ etat: 'non fiable', raison: 'donnée absente' }), [['Non fiable', 'donnée absente']]);
  const l = lignesEcart({ etat: 'inhabituel', rang_pct: 2, annees: 15, modele: 'a', marche: 'b', explications: ['x', 'y'], suite: { texte: '8 cas' } });
  assert.equal(l.length, 5);
  assert.match(l[2][1], /Plus bas que 98 %/);
});
