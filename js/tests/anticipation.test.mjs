// Tests de l'écran « Anticipation » et du badge « point d'entrée » (logique sans navigateur) : node --test js/tests/
// Données de test uniquement (jamais les vrais config/ et data/).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pointEntree, classeStatut, texteBadge, parStatut, STATUTS_ENTREE } from '../anticipation.js';

const ANT = {
  points_entree: {
    entreprises: {
      AAA: { nom: 'Alpha', statut: 'Début de retournement', raison: 'MM200 franchie', retenu: true, signaux: ['achats_groupes'] },
      BBB: { nom: 'Bêta', statut: 'Étiré', raison: '+22 % au-dessus de la MM200', signaux: [] },
      ZZZ: { nom: 'Zêta', statut: null, raison: 'aucun des quatre cas', signaux: [] },
    },
    pays: { FR: { nom: 'France', statut: 'Délaissé à surveiller', raison: 'sous la MM200', signaux: ['pays_retournement_cli', 'compression'] } },
    matieres: { or: { nom: 'Or', statut: null, signaux: ['or_achats_consecutifs'] } },
  },
};

test('quatre statuts, une classe chacun', () => {
  assert.deepEqual(Object.keys(STATUTS_ENTREE), ['Délaissé à surveiller', 'Début de retournement', 'Bonne thèse, attendre un repli', 'Étiré']);
  assert.equal(classeStatut('Étiré'), 'pe-badge--etire');
  assert.equal(classeStatut(null), '');
});

test('texte du badge : statut, signaux, cas retenu ; rien sans statut ni signal', () => {
  assert.equal(texteBadge(pointEntree(ANT, 'entreprises', 'AAA')), 'Début de retournement · 1 signal d’anticipation · cas retenu');
  assert.equal(texteBadge(pointEntree(ANT, 'pays', 'FR')), 'Délaissé à surveiller · 2 signaux d’anticipation');
  assert.equal(texteBadge(pointEntree(ANT, 'matieres', 'or')), 'Sans statut · 1 signal d’anticipation');
  assert.equal(texteBadge(pointEntree(ANT, 'entreprises', 'ZZZ')), null);
  assert.equal(texteBadge(pointEntree(ANT, 'entreprises', 'INCONNU')), null);
  assert.equal(pointEntree(null, 'pays', 'FR'), null);
});

test('actifs regroupés par statut', () => {
  const g = parStatut(ANT);
  assert.deepEqual(g['Étiré'].map((x) => x.cle), ['BBB']);
  assert.deepEqual(g['Délaissé à surveiller'].map((x) => [x.categorie, x.cle]), [['pays', 'FR']]);
  assert.equal(g['Bonne thèse, attendre un repli'].length, 0);
});
