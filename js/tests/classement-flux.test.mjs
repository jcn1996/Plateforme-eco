import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { classerFlux } from '../flux-investissement.js';

const p = (nom, per) => ({ nom, code: nom, detail: per ? { flux_etrangers: { symbole: 'X', date: '2026-12-31', periodes: { '1m': per } } } : {} });

test('flux : entrées d’abord, puis historique trop court, puis pays sans ETF', () => {
  const r = classerFlux([p('Sans'), p('Court', { complet: false }), p('Sort', { complet: true, pct_encours: -2, flux_musd: -5 }), p('Entre', { complet: true, pct_encours: 3, flux_musd: 9 })], '1m');
  assert.deepEqual(r.map((x) => x.pays.nom), ['Entre', 'Sort', 'Court', 'Sans']);
  assert.deepEqual(r.map((x) => x.pct), [3, -2, null, null]);
  assert.equal(r[2].attente, true);
});

test('les fichiers du globe ne sont plus chargés et tout le préchargement existe', () => {
  const sw = readFileSync('sw.js', 'utf8');
  assert.ok(!/globe|countries|pulsations/i.test(sw));
  for (const [, f] of sw.matchAll(/^\s+'((?:js|data|css)\/[^']+)',/gm)) assert.ok(existsSync(f), f);
});
