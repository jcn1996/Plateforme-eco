import test from 'node:test';
import assert from 'node:assert/strict';
import { noterAvis, phraseTouchees, positionsTouchees, pourClaude } from '../brief.js';
import { ordreBrief } from '../jarvis-parole-logique.js';
import { Lecteur, ordonner } from '../jarvis-logique.js';

const ligne = (nom, ticker, entreprise) => ({ ligne: { nom, ticker }, profil: { entreprise } });
const parties = [{ titre: 'Signaux', lignes: [{ titre: 'Dell', symbole: 'DELL', texte: '4 signes.' }, { titre: 'Bilan', texte: 'x' }] }, { titre: 'Pistes', lignes: [{ titre: 'Argan', symbole: 'AGX', texte: 'Maintenue.' }] }];

test('positions touchées : par symbole ou par société reconnue, une fois par partie', () => {
  const t = positionsTouchees([ligne('Dell Tech', 'dell'), ligne('Dell Tech', 'dell'), ligne('Argan', 'XX.PA', { ticker: 'AGX' }), ligne('Autre', null)], parties);
  assert.deepEqual(t.map((x) => [x.nom, x.partie]), [['Dell Tech', 'Signaux'], ['Argan', 'Pistes']]);
  assert.equal(phraseTouchees(t), 'Le brief cite 2 de vos positions : Dell Tech, Argan.');
  assert.match(phraseTouchees([]), /Aucune/);
});

test('copier pour Claude : poids seulement si demandé, jamais de montant', () => {
  assert.doesNotMatch(pourClaude('# Brief'), /Mes positions/);
  const t = pourClaude('# Brief', [{ nom: 'Dell', poids: 12.34, valeur: 98765 }]);
  assert.match(t, /- Dell : 12,3 %/);
  assert.doesNotMatch(t, /98765/);
});

test('avis : retoucher efface, 90 jours gardés', () => {
  let a = noterAvis({}, '2027-01-05', 'hier', 1);
  assert.deepEqual(a, { '2027-01-05': { hier: 1 } });
  assert.deepEqual(noterAvis(a, '2027-01-05', 'hier', 1)['2027-01-05'], {});
  for (let i = 0; i < 100; i++) a = noterAvis(a, `2027-02-${String(i).padStart(3, '0')}`, 'hier', -1);
  assert.equal(Object.keys(a).length, 90);
});

test('« passe », « développe », « stop »', () => {
  for (const [t, o] of [['Passe.', 'passe'], ['Jarvis, passe à la suite', 'passe'], ['Développe !', 'developpe'], ['Développer', 'developpe'], ['Stop', 'stop'], ['La Bourse passe sous sa moyenne', null]]) assert.equal(ordreBrief(t), o, t);
});

test('développe : remplace la fin de la carte, puis reprend la suite', () => {
  const dits = [];
  const l = new Lecteur({ synthese: null, surPhrase: (p) => dits.push(p.texte) });
  l.demarrer([{ carte: 0, texte: 'a' }, { carte: 0, texte: 'b' }, { carte: 1, texte: 'c' }]);
  assert.equal(l.developper(['d1', 'd2']), true);
  assert.deepEqual([dits, l.file.map((p) => p.texte)], [['a', 'd1'], ['d2', 'c']]);
  l.passer();
  assert.deepEqual(dits.at(-1), 'c');
  assert.equal(l.developper([]), false);
  l.arreter();
});

test('mes portefeuilles : juste après les pistes', () => {
  assert.deepEqual(ordonner({ cartes: ['verdict', 'pistes', 'alertes'].map((type) => ({ type })) }, { type: 'portefeuilles' }).map((c) => c.type), ['verdict', 'pistes', 'portefeuilles', 'alertes']);
});
