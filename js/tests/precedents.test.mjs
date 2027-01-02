import { test } from 'node:test';
import assert from 'node:assert/strict';
import { graduations, indiceDeDepart, lecture, phraseLargeur } from '../precedents.js';

test('lecture : peu de cas, hasard possible, écart rare, aucun cas', () => {
  const x = (cas, hasard_pct) => ({ horizons: { 12: { cas } }, hasard_pct });
  assert.equal(lecture(x(14, null)).niveau, 'fragile');
  assert.equal(lecture(x(30, 45)).niveau, 'hasard');
  assert.equal(lecture(x(30, 2.6)).niveau, 'net');
  assert.equal(lecture(x(0)).niveau, 'absent');
  assert.equal(lecture(undefined).niveau, 'absent');
});

test('indice montré : celui où la situation est active, sinon le premier', () => {
  assert.equal(indiceDeDepart({ indices: { sp500: { active: false }, nasdaq: { active: true } } }), 'nasdaq');
  assert.equal(indiceDeDepart({ indices: { sp500: { active: false }, nasdaq: { active: false } } }), 'sp500');
  assert.equal(indiceDeDepart({ indices: {} }), null);
});

test('graduations rondes, 5 au plus', () => {
  for (const [a, b] of [[-47, 38], [-3, 4], [-70, 120], [-12, 22]]) {
    const g = graduations(a, b);
    assert.ok(g.length >= 1 && g.length <= 5 && g.every((v) => v >= a && v <= b), `${a} à ${b} : ${g}`);
    assert.ok(g.includes(0));
  }
});

test('largeur : la phrase suit le signe de l’écart, et se tait sans donnée', () => {
  const l = (ecart_pt) => ({ date: '2026-12-31', hausse_pct: 11.6, taille: { 3: { ecart_pt } } });
  assert.match(phraseLargeur(l(7.7)), /12 % .*7,7 points de mieux/);
  assert.match(phraseLargeur(l(-4)), /4,0 points de moins/);
  assert.doesNotMatch(phraseLargeur({ date: '2026-12-31', hausse_pct: 50, taille: {} }), /3 mois/);
});
