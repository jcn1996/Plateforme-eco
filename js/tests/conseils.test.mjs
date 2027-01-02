/* Recommandations de Jarvis : calculs de l'écran (node --test). */
import test from 'node:test';
import assert from 'node:assert/strict';
import { compter, evolution, texteRaccourci } from '../conseils.js';

test('évolution depuis le premier conseil, jamais inventée', () => {
  assert.equal(Math.round(evolution({ cours: 110, cours_depuis: 100, depuis: '2027-01-01', date_cours: '2027-01-08' })), 10);
  assert.equal(evolution({ cours: 100, cours_depuis: 100, depuis: '2027-01-02', date_cours: '2026-12-31' }), null);
  assert.equal(evolution({ cours: 110, cours_depuis: null, depuis: '2027-01-01' }), null);
  assert.equal(evolution({ cours: null, cours_depuis: 100, depuis: '2027-01-01' }), null);
});

test('comptage par fiabilité', () => {
  const c = { actions: [{ action: 'Piste à étudier' }], indices: [{ action: 'Achat envisageable' }, { action: 'Attendre un redressement' }], themes: [] };
  assert.deepEqual(compter(c), { solides: 1, pistes: 1, attentes: 1 });
  assert.deepEqual(compter(null), { solides: 0, pistes: 0, attentes: 0 });
  assert.equal(texteRaccourci(null), null);
});
