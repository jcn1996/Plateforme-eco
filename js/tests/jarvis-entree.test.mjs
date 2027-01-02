import test from 'node:test';
import assert from 'node:assert/strict';
import * as entree from '../../relais/index.js';

test('relais : l’entrée n’exporte que le service et sa mémoire (Cloudflare refuse le reste)', () => {
  assert.deepEqual(Object.keys(entree).sort(), ['Memoire', 'default']);
  assert.equal(typeof entree.default.fetch, 'function');
});
