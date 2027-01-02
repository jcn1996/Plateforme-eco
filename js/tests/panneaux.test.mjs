/* Panneaux des agents : fiches, données absentes ou anciennes, courbe, arc (node --test). */
import test from 'node:test';
import assert from 'node:assert/strict';
import { fichesPanneaux, courbe, arc, AGENTS_PANNEAUX } from '../panneaux-logique.js';

const agents = [{ cle: 'risque', nom: 'Risque', couleur: '#ff3fd2', etat: 'ok' }, { cle: 'marches', nom: 'Marchés', couleur: '#1fe0b8', etat: 'ok' }, { cle: 'macro', nom: 'Macro' }];
const sources = () => ({
  'data/marches.json': [{ nom: 'Nasdaq 100', symbole: '^NDX', valeur: 90, unite: 'pts', variation: -1.06, variation_1an: 8, heure: '2026-12-31T22:00:00Z' }],
  'data/cours/marches.json': { '^NDX': [['2026-10-06', 100], ['2026-12-30', 95], ['2026-12-31', 90]] },
  'data/jarvis.json': { cartes: [{ id: 'nasdaq', disponible: true, date_donnee: '2026-12-31', faits: [{ libelle: 'Depuis le sommet', texte: '−12,7 %' }] }] },
  'data/risque.json': {
    mondial: { score: 63.7, palier: 'Vigilance', palier_precedent: 'Tension', depuis: '2026-12-17', date_donnees: '2026-12-31', principaux: [{ nom: 'Écart', percentile: 93 }], contre: ['Autre lecture.'] },
    seuils: { Vigilance: 56.5 }, historique: [['2026-12-25', 60], ['2027-01-01', 64]],
  },
});
const fiches = (s, jour = '2027-01-02') => Object.fromEntries(fichesPanneaux(agents, s, jour).map((f) => [f.cle, f]));

test('fiches : seulement les agents prévus, chiffre, phrase et date', () => {
  const { marches, risque, macro } = fiches(sources());
  assert.equal(macro, undefined);
  assert.equal(marches.chiffre, '−12,7 %'); // le même que celui que dit Jarvis
  assert.match(marches.legende, /sommet historique/);
  assert.match(marches.phrase, /−1,1 % sur la séance et \+8,0 % sur un an/);
  assert.equal(marches.date, '2026-12-31');
  assert.equal(risque.chiffre + risque.unite, '64/100');
  assert.match(risque.phrase, /« Vigilance » depuis le 17 décembre 2026, après « Tension »/);
  assert.equal(risque.repere.valeur, 56.5);
  assert.equal(risque.ancienne, false);
});

test('marchés : briefing d’un autre jour que la courbe, le chiffre est recalculé sur un an et le dit', () => {
  const s = sources();
  s['data/jarvis.json'].cartes[0].date_donnee = '2026-12-30';
  const { marches } = fiches(s);
  assert.equal(marches.chiffre, '−10,0 %');
  assert.match(marches.legende, /sur un an/);
});

test('données absentes ou anciennes : signalées, jamais inventées', () => {
  for (const s of [{}, { 'data/marches.json': null, 'data/risque.json': {}, 'data/cours/marches.json': null, 'data/jarvis.json': null }]) {
    for (const f of Object.values(fiches(s))) {
      assert.equal(f.disponible, false);
      assert.equal(f.chiffre, null);
      assert.match(f.phrase, /indisponible/);
      assert.equal(f.date, null);
    }
  }
  assert.equal(fiches(sources(), '2027-01-20').risque.ancienne, true);
});

test('courbe : axe en dates, repère dans le cadre, série trop courte refusée', () => {
  const c = courbe([['2026-01-01', 10], ['2026-01-02', 20], ['2026-01-11', 30]], 40);
  assert.deepEqual(c.points.map((p) => p[0]), [0, 10, 100]);
  assert.ok(c.repere >= 0 && c.points.every((p) => p[1] > c.repere && p[1] <= 100));
  assert.equal(courbe([['2026-01-01', 10]]), null);
  assert.ok(courbe([['2026-01-01', 5], ['2026-01-02', 5]]).points.every((p) => p[1] === 50));
});

test('arc : de 2 à 12 panneaux, sans chevauchement, dans l’écran, visage dégagé', () => {
  for (const [largeur, hauteur] of [[1440, 820], [1024, 660], [1920, 980]]) {
    for (let n = Object.keys(AGENTS_PANNEAUX).length; n <= 12; n++) {
      const l = Math.min(300, Math.max(220, largeur * 0.21)), h = 210;
      const p = arc(n, { largeur, hauteur, l, h });
      p.forEach((a, i) => {
        const [dl, dh] = [(l * a.echelle) / 2, (h * a.echelle) / 2];
        assert.ok(a.x - dl >= 0 && a.x + dl <= largeur && a.y - dh >= 0 && a.y + dh <= hauteur, `hors écran ${n} ${i}`);
        assert.ok(Math.abs(a.x - largeur / 2) - dl > 90, 'visage couvert');
        p.slice(i + 1).filter((b) => (b.x > largeur / 2) === (a.x > largeur / 2)).forEach((b) => assert.ok(Math.abs(a.y - b.y) >= h * a.echelle, `chevauchement ${n}`));
      });
    }
  }
});
