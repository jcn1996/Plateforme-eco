// Jours sans valorisation du trader démo : signalés, jamais reconstitués.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { joursManquants } from '../portefeuille.js';

const h = (...dates) => dates.map((date) => ({ date, portefeuille: 1 }));

test('jours manquants : week-ends, Noël et jour de l’An exclus', () => {
  assert.deepEqual(joursManquants(h('2026-12-17', '2026-12-18'), '2027-01-02'), [{ debut: '2026-12-21', fin: '2026-12-31', jours: 8 }]);
  assert.deepEqual(joursManquants(h('2026-12-18', '2027-01-04'), '2027-01-04'), [{ debut: '2026-12-21', fin: '2026-12-31', jours: 8 }]);
  assert.deepEqual(joursManquants(h('2026-12-18'), '2026-12-21'), []);
  assert.deepEqual(joursManquants([], '2026-12-21'), []);
});
