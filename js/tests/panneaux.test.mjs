/* Panneaux des agents : fiches, données absentes ou anciennes, courbe, arc (node --test). */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fichesPanneaux, courbe, arc, nomCourt, AGENTS_PANNEAUX } from '../panneaux-logique.js';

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
  const { marches, risque, trader } = fiches(sources());
  assert.equal(trader, undefined); // pas dans la liste des agents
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
      assert.match(f.phrase, /indisponible|Lecture des données/);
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

test('arc : deux colonnes courbes, sans chevauchement, dans l’écran, visage dégagé', () => {
  for (const [largeur, hauteur] of [[1440, 820], [1000, 590], [1920, 980], [1280, 610]]) {
    for (let n = 2; n <= 12; n++) {
      const l = Math.max(190, Math.min(560, largeur * 0.2));
      const p = arc(n, { largeur, hauteur, l, creux: Math.min(150, largeur * 0.06) });
      p.forEach((a, i) => {
        assert.ok(a.x >= 0 && a.x + l <= largeur && a.y >= 0 && a.y + a.h <= hauteur && a.h >= 44, `hors écran ${n} ${i}`);
        assert.ok(Math.abs(a.x + l / 2 - largeur / 2) - l / 2 > 140, 'visage couvert');
        assert.equal(a.angle > 0, a.x < largeur / 2); // tourné vers Jarvis
        p.slice(i + 1).filter((b) => b.angle === a.angle).forEach((b) => assert.ok(b.y - a.y >= a.h + 8, `chevauchement ${n}`));
      });
    }
  }
});

test('12 agents : un panneau chacun, en attente puis indisponible, jamais de valeur inventée', () => {
  const config = JSON.parse(readFileSync(new URL('../../config/reseau_agents.json', import.meta.url)));
  assert.deepEqual(Object.keys(AGENTS_PANNEAUX).sort(), config.agents.map((a) => a.cle).sort());
  const vide = Object.fromEntries(Object.values(AGENTS_PANNEAUX).flatMap((a) => a.fichiers).map((f) => [f, null]));
  for (const f of fichesPanneaux(config.agents, {}, '2027-01-02')) assert.ok(f.attente && f.chiffre === null, f.cle);
  for (const f of fichesPanneaux(config.agents, vide, '2027-01-02')) assert.ok(!f.attente && !f.disponible && f.chiffre === null, f.cle);
});

test('trader : jours sans valeur signalés', () => {
  const s = { 'data/portefeuille.json': { valeur_actuelle: 98, historique: [{ date: '2026-12-17', portefeuille: 97 }, { date: '2026-12-18', portefeuille: 98 }], statistiques: { performance: { depuis_debut: -1.7 } } } };
  const [f] = fichesPanneaux([{ cle: 'trader', nom: 'Trader démo', etat: 'panne' }], s, '2027-01-02');
  assert.equal(f.chiffre, '−1,7 %');
  assert.equal(f.ancienne, true);
  assert.match(f.details.at(-1).texte, /8 jours de bourse/);
});

const texte = (l) => (l ?? []).filter(Boolean).map((x) => (typeof x === 'string' ? x : x.texte)).join(' ');
const un = (cle, s, jour = '2027-01-02') => fichesPanneaux([{ cle, nom: cle, etat: 'ok' }], s, jour)[0];

test('lignes 3 et 4 : mesure, évolution et fait clé ; masquées sans donnée', () => {
  const s = sources();
  s['data/marches.json'].push({ symbole: '^GSPC', valeur: 7265, variation: -0.9 });
  const { marches } = fiches(s);
  assert.equal(texte(marches.fait), 'S&P 500, séance −0,9 %');
  assert.equal(marches.fait[1].sens, -1);
  assert.ok(Math.abs(marches.serie.at(-1)[1] + 10) < 1e-9); // la courbe porte sur l'écart au sommet
  assert.equal(fiches(sources()).marches.fait, null);
  assert.equal(un('backtest', { 'data/backtest/resultats.json': { verdicts: { Garder: 2, Supprimer: 66 } } }).fait, null);
});

test('matières premières : même prix que le bandeau, courbe comprise, clôture précisée', () => {
  const f = un('matieres', {
    'data/marches.json': [{ symbole: 'CL=F', valeur: 80.64, variation: 5.61, heure: '2026-12-31T21:59:58Z' }],
    'data/cours/marches.json': { 'CL=F': [['2026-12-30', 76.36], ['2026-12-31', 80.87]] },
    'data/matieres_premieres.json': { matieres: [{ nom: 'Or', variation_1m: -0.9 }, { nom: 'Platine', variation_1m: 13.18 }] },
  });
  assert.equal(f.chiffre, '80,64');
  assert.deepEqual(f.serie.at(-1), ['2026-12-31', 80.64]);
  assert.match(f.details[0].texte, /80,87/);
  assert.equal(texte(f.fait), 'Platine, 1 mois +13,2 %');
});

test('trader : écart au S&P 500 converti en euros ; absent si un cours manque', () => {
  const s = (eur) => ({
    'data/portefeuille.json': { capital_initial: 100, date_debut: '2026-11-07', valeur_actuelle: 98, positions: [1, 2], historique: [{ date: '2026-12-18', portefeuille: 98 }], statistiques: { performance: { depuis_debut: -2 } } },
    'data/cours/marches.json': { '^GSPC': [['2026-11-06', 100], ['2026-12-18', 110]], ...(eur ? { 'EURUSD=X': [['2026-11-06', 1.1], ['2026-12-18', 1.1]] } : {}) },
  });
  assert.equal(texte(un('trader', s(true)).mesure), 'écart au S&P 500 −12,0 pt');
  assert.equal(texte(un('trader', s(false)).mesure), 'depuis le départ');
  assert.equal(texte(un('trader', s(true)).fait), '2 positions');
});

test('initiés : plus gros achat récent, date à venir écartée', () => {
  const a = (societe, date, montant, devise = 'USD') => ({ societe, date, montant, devise, declarant: 'X' });
  const f = un('inities', { 'data/inities.json': { date: '2027-01-02', societes: {}, dirigeants: { achats: [a('FUTUR', '2027-11-25', 9e9), a('VIEUX', '2026-10-01', 8e9), a('DELTA AIR LINES, INC.', '2026-12-16', 308.4e6), a('EURO', '2026-12-16', 5e9, 'EUR')] } } });
  assert.equal(texte(f.fait), 'Delta Air Lines 308 M$');
});

test('noms courts', () => {
  assert.equal(nomCourt('Helmerich & Payne, Inc.'), 'Helmerich & Payne');
  assert.equal(nomCourt('General Motors Company'), 'General Motors');
  assert.equal(nomCourt('IBM'), 'IBM');
  assert.equal(nomCourt('Costco Wholesale Corporation'), 'Costco Wholesale');
});
