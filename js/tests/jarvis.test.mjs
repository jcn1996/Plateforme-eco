/* Jarvis : carte des portefeuilles, texte lu, choix de la voix, lecteur (node --test). */
import test from 'node:test';
import assert from 'node:assert/strict';
import { cartePortefeuilles, pourVoix, choisirVoix, phrases, Lecteur, sonMuet, voixToujoursLocale } from '../jarvis-logique.js';
import { portefeuillesExemple } from '../portefeuilles-exemple.js';
import { traitsBuste, champBuste, CHAMP_BUSTE } from '../jarvis-buste.js';

const ligne = (x) => ({ id: 'l', nom: 'X', type: 'action', quantite: 10, prix_revient: 100, devise: 'EUR', valeur: 1200, date_valeur: '2026-12-30', ...x });
const etat = (...lignes) => ({ portefeuilles: [{ id: 'p', nom: 'PEA', lignes, reference: { date: '2026-11-01', valeur: 1000 }, historique: [] }] });

test('portefeuilles : la voix ne dit que des pourcentages, les montants sont affichés', () => {
  const c = cartePortefeuilles(etat(ligne()));
  assert.equal(c.prive, true);
  assert.deepEqual(c.voix, ["Vos portefeuilles sont à +20,0 % par rapport au prix d'achat."]);
  assert.doesNotMatch(c.voix.join(' '), /€|1.?200/);
  assert.match(c.faits[0].texte, /1.200.€/);
  assert.match(c.faits[2].texte, /\+20,0 % depuis le 1er novembre 2026/);
  assert.equal(c.date_donnee, '2026-12-30');
});

test('portefeuilles : données manquantes signalées, jamais inventées', () => {
  assert.equal(cartePortefeuilles({ portefeuilles: [] }).disponible, false);
  assert.equal(cartePortefeuilles(null).disponible, false);
  const c = cartePortefeuilles(etat(ligne({ prix_revient: null }), ligne({ quantite: null, valeur: null, prix_revient: null })));
  assert.match(c.voix[0], /non calculable/);
  assert.ok(c.faits.some((f) => f.libelle === 'À compléter' && /1 ligne/.test(f.texte)));
  const partiel = cartePortefeuilles(etat(ligne(), ligne({ prix_revient: null })));
  assert.match(partiel.voix[0], /calcul sur 50 % de leur valeur/);
});

test('portefeuilles : l’exemple fictif passe', () => {
  const pfs = portefeuillesExemple();
  const c = cartePortefeuilles({ portefeuilles: pfs });
  assert.equal(c.disponible, true);
  assert.doesNotMatch(c.voix.join(' '), /€/);
});

test('pourVoix : signes et abréviations en toutes lettres', () => {
  assert.equal(pourVoix('Z-score d\'Altman de −1,03 : zone (sous 1,8).'), 'Z-score d\'Altman de moins 1,03 : zone, sous 1,8.');
  assert.equal(pourVoix('27\u202f264 pts, +6,0 %'), '27264 pts, plus 6,0 pour cent');
  assert.equal(pourVoix('Peloton Interactive, Inc. : début'), 'Peloton Interactive : début');
  assert.equal(pourVoix('note 70/100'), 'note 70 sur 100');
});

test('choisirVoix : français de France et sur l’appareil d’abord', () => {
  const v = [{ name: 'en', lang: 'en-US', localService: true }, { name: 'serveur', lang: 'fr-FR', localService: false }, { name: 'Amélie', lang: 'fr-CA', localService: true }, { name: 'Thomas', lang: 'fr-FR', localService: true }];
  assert.equal(choisirVoix(v).name, 'Thomas');
  assert.equal(choisirVoix(v.slice(0, 2)).name, 'serveur');
  assert.equal(choisirVoix(v.slice(0, 2), { locale: true }), null);
  assert.equal(choisirVoix([]), null);
});

/** Fausse synthèse vocale : chaque énoncé se termine à la demande. */
function fausse(voix = [{ name: 'T', lang: 'fr-FR', localService: true }]) {
  const s = { dits: [], annule: 0, getVoices: () => voix, speak(u) { s.dits.push(u); }, cancel() { s.annule++; } };
  return s;
}
class Enonce { constructor(t) { this.text = t; } }
const cartes = [{ voix: ['a1', 'a2'], prive: true }, { voix: ['b1'] }];

test('lecteur : ordre, suite ajoutée en cours de route, fin', () => {
  const s = fausse(); const vus = []; let fin = null;
  const l = new Lecteur({ synthese: s, Enonce, surPhrase: (p) => vus.push(p.texte), surFin: (r) => { fin = r; } });
  l.attendreSuite();
  l.demarrer([{ carte: -1, texte: 'intro' }]);
  l.attendreSuite();
  assert.equal(s.dits.length, 1, 'première phrase prononcée tout de suite (geste exigé par l’iPhone)');
  s.dits[0].onend();
  assert.equal(fin, null, 'attend la suite');
  l.completer(phrases(cartes));
  s.dits[1].onend(); s.dits[2].onend(); s.dits[3].onend();
  assert.deepEqual(vus, ['intro', 'a1', 'a2', 'b1']);
  assert.equal(fin, 'fini');
});

test('lecteur : arrêt, passage à la carte suivante, événements tardifs ignorés', () => {
  const s = fausse(); const vus = []; let fin = null;
  const l = new Lecteur({ synthese: s, Enonce, surPhrase: (p) => vus.push(p.texte), surFin: (r) => { fin = r; } });
  l.demarrer(phrases(cartes));
  l.passer();
  assert.deepEqual(vus, ['a1', 'b1']);
  s.dits[0].onend(); // fin tardive de la phrase coupée
  assert.deepEqual(vus, ['a1', 'b1']);
  l.arreter();
  assert.equal(fin, 'arret');
  s.dits[1].onend();
  assert.equal(vus.length, 2);
});

test('lecteur : une phrase privée n’est jamais confiée à une voix distante', () => {
  const s = fausse([{ name: 'serveur', lang: 'fr-FR', localService: false }]); let muets = 0;
  const l = new Lecteur({ synthese: s, Enonce, surMuet: () => { muets++; } });
  l.demarrer(phrases(cartes));
  assert.equal(s.dits.length, 0);
  assert.equal(muets, 1);
  l.passer();
  assert.deepEqual(s.dits.map((u) => u.text), ['b1']);
  l.arreter();
  const vide = fausse([]);
  const l2 = new Lecteur({ synthese: vide, Enonce });
  l2.demarrer(phrases(cartes));
  assert.equal(vide.dits.length, 0, 'voix inconnue : phrase privée affichée seulement');
  l2.arreter();
});

test('buste : géométrie saine et version à plat', () => {
  const c = champBuste();
  assert.equal(c.length, CHAMP_BUSTE.nx * CHAMP_BUSTE.ny * 4);
  assert.ok(c.every(Number.isFinite));
  const en = (y) => Math.round((y - CHAMP_BUSTE.y0) / (CHAMP_BUSTE.y1 - CHAMP_BUSTE.y0) * (CHAMP_BUSTE.ny - 1)) * CHAMP_BUSTE.nx * 4;
  assert.ok(c[en(0.4)] < -0.2, 'milieu du visage dans la tête');
  assert.ok(c[en(-0.7) + 2] < -0.2 && c[en(-0.7)] > 0, 'poitrine dans le torse, hors de la tête');
  const t = traitsBuste();
  assert.ok(t.length > 20 && t.every((d) => /^M[-\d.]/.test(d) && !/NaN/.test(d)));
});

test('lecteur : voix qui ne démarre pas, second essai puis lecture muette', async () => {
  const s = fausse(); let muets = 0;
  const l = new Lecteur({ synthese: s, Enonce, surMuet: () => { muets++; }, delaiDepart: 10 });
  l.demarrer([{ carte: 0, texte: 'bonjour' }]);
  await new Promise((r) => { setTimeout(r, 60); });
  assert.equal(s.dits.length, 1, 'pause après l’annulation avant de réessayer');
  await new Promise((r) => { setTimeout(r, 200); });
  assert.equal(s.dits.length, 2);
  assert.equal(muets, 1);
  l.arreter();
});

test('lecteur : sur iPhone, la voix est locale même si la liste est vide', () => {
  const s = fausse([]);
  const l = new Lecteur({ synthese: s, Enonce, toujoursLocale: true });
  l.demarrer([{ carte: 0, texte: 'privé', prive: true }]);
  assert.equal(s.dits.length, 1);
  l.arreter();
  assert.equal(voixToujoursLocale({ userAgent: 'Mozilla/5.0 (iPhone)', vendor: 'Apple Computer, Inc.' }), true);
  assert.equal(voixToujoursLocale({ userAgent: 'Linux Android', vendor: 'Google Inc.' }), false);
});

test('son muet : WAV valide', () => {
  const o = sonMuet();
  assert.equal(String.fromCharCode(...o.slice(0, 4)), 'RIFF');
  assert.ok(o.slice(44).every((x) => x === 128));
});
