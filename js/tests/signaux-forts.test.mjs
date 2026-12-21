// Tests de l'écran « Signaux d'achat forts » (logique sans navigateur) : node --test js/tests/
// Données de test uniquement (jamais les vrais config/ et data/).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { textePastille, tendances, signauxParFamille, ligneValorisation } from '../signaux-forts.js';

test('pastille de l’accueil : nombre de signaux ou « Aucun signal fort aujourd’hui »', () => {
  assert.equal(textePastille(null), null);
  assert.equal(textePastille({ lignes: [] }), '⚡ Aucun signal fort aujourd’hui');
  assert.equal(textePastille({ lignes: [{}] }), '⚡ 1 signal d’achat fort');
  assert.equal(textePastille({ lignes: [{}, {}, {}] }), '⚡ 3 signaux d’achat forts');
});

test('tendance à 3, 6 et 12 mois, sens et donnée absente', () => {
  const t = tendances({ tendance: { m3: 4.2, m6: -1.5, m12: null } });
  assert.deepEqual(t.map((x) => x.libelle), ['3 mois', '6 mois', '12 mois']);
  assert.deepEqual(t.map((x) => x.sens), ['hausse', 'baisse', 'inconnu']);
  assert.equal(t[2].texte, 'n. d.');
});

test('signaux classés par famille : moteur, confirmation, sécurité ; absents marqués inconnus', () => {
  const f = signauxParFamille({ signaux: { momentum: { ok: true, texte: '+30 %' }, surprise: { ok: false, texte: '+2 %' } } });
  assert.deepEqual(f.map((x) => x.famille), ['moteur', 'confirmation', 'securite']);
  assert.deepEqual(f[0].signaux.map((s) => [s.cle, s.ok]), [['momentum', true], ['revisions', null], ['surprise', false]]);
  assert.equal(f[2].signaux.length, 3);
});

test('valorisation en une ligne : avertissement « tendue », mention « attractive »', () => {
  assert.equal(ligneValorisation(null), null);
  const t = ligneValorisation({ statut: 'tendue', ligne: 'PER 24,4 · moyenne 2022–2025 27,5 (4 exercices) · écart au secteur +102 %', texte: 'valorisation tendue' });
  assert.equal(t.badge, '⚠ Valorisation tendue');
  assert.match(t.texte, /^PER 24,4 · moyenne .* · écart au secteur \+102 %$/);
  assert.equal(ligneValorisation({ statut: 'attractive', ligne: 'x' }).badge, 'Valorisation attractive');
  const n = ligneValorisation({ statut: 'neutre', ligne: 'x' });
  assert.equal(n.badge, null);
  assert.equal(n.classe, 'sf-valo--neutre');
});
