import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fichierLabo, lireRang, lireReussite, lireTendance } from '../labo.js';

test('fichier d’une entreprise : première lettre ou premier chiffre', () => {
  assert.deepEqual(['MC.PA', '7203.T', 'aapl', '^GSPC'].map(fichierLabo), ['M', '7', 'A', 'autres']);
});

test('tendance en clair', () => {
  const t = (force) => lireTendance({ 6: { force } });
  assert.match(t(0.2), /Sans tendance/);
  assert.match(t(0.8), /^Hausse .*dans ses variations/);
  assert.match(t(-1.4), /^Baisse .*plus forte/);
  assert.match(lireTendance({}), /trop court/);
});

test('réussite passée : alerte si peu d’essais ou fourchette trop étroite', () => {
  const f = (reussite_90_pct, essais = 90) => lireReussite({ reussite_90_pct, reussite_50_pct: 50, essais, fiable: essais >= 30 });
  assert.equal(f(90).alerte, false);
  assert.match(f(80).texte, /trop étroite/);
  assert.match(f(95, 12).texte, /Peu fiable/);
  assert.equal(lireReussite({}).alerte, true);
});

test('rang absent : dit, jamais inventé', () => {
  assert.match(lireRang(null, 'x', 'y'), /trop court/);
  assert.equal(lireRang(78, 'Plus agité que', 'sur 5 ans'), 'Plus agité que 78 % du temps sur 5 ans.');
});
