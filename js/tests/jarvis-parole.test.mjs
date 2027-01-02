import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Oreille, garder, demandeArret, wav, enBase64, nombresInconnus, phrasesReponse, FluxVoix, Decoupeur, origineReflexion, raisonEchec } from '../jarvis-parole-logique.js';
import { sousTitres, enveloppe, VoixJarvis } from '../jarvis-audio.js';
import { Lecteur, phrases } from '../jarvis-logique.js';
import { traiter, memeCode, CONSIGNE, GEMINI } from '../../relais/worker.js';

test('WAV mono 16 kHz 16 bits et base64', () => {
  const o = wav(new Float32Array([0, 1, -1, 2]));
  const v = new DataView(o.buffer);
  assert.equal(o.length, 52);
  assert.equal(v.getUint32(24, true), 16000);
  assert.equal(v.getInt16(46, true), 32767);
  assert.equal(v.getInt16(50, true), 32767);
  assert.deepEqual([...Buffer.from(enBase64(o), 'base64')], [...o]);
});

test('nombres absents des données : signalés ; arrondis et petits entiers acceptés', () => {
  const d = 'Nasdaq −12,7 % ; 27 264.36 pts ; score 63.7';
  assert.deepEqual(nombresInconnus('Le Nasdaq perd 12,7 %, score 64, à 27 264 points, 3 idées.', d), []);
  assert.deepEqual(nombresInconnus('Il perd 15,2 %.', d), ['15,2']);
  assert.deepEqual(nombresInconnus('Il perd 15,2 %.', ''), []);
});

test('sous-titres : dans l’ordre, du début à la fin, sans couper les décimales', () => {
  const s = sousTitres('Le Nasdaq est 12.7 % sous son sommet. Voilà pour le calme. Ensuite, les actions.', 10);
  assert.deepEqual(s.map((x) => x.texte), ['Le Nasdaq est 12.7 % sous son sommet.', 'Voilà pour le calme.', 'Ensuite, les actions.']);
  assert.equal(s[0].debut, 0);
  assert.ok(s[1].debut > 3 && s[2].debut < 10);
  assert.deepEqual(enveloppe(new Float32Array(1280), 16000), [0, 0]);
  assert.equal(phrasesReponse('Un. Deux ? Trois').length, 3);
});

test('voix : seul le texte exact est préparé', async () => {
  const lus = [];
  class Lecture { constructor() { Lecture.un = this; this.currentTime = 0; } play() { return Promise.resolve(); } pause() {} }
  const decode = async () => ({ duration: 2, sampleRate: 16000, getChannelData: () => new Float32Array(32000).fill(0.1) });
  let n = 0;
  const v = new VoixJarvis({ Lecture, decode, adresse: () => `blob:${n++}`, liberer() {}, charger: async (u) => { lus.push(u); return { ok: true, json: async () => ({ clips: [{ texte: 'A', fichier: `${'a'.repeat(20)}.mp3` }, { texte: 'B', fichier: '../x.mp3' }] }), arrayBuffer: async () => new ArrayBuffer(1) }; } });
  await v.preparer(['A', 'B', 'C']);
  assert.deepEqual([v.a('A'), v.a('B'), v.a('C')], [true, false, false]);
  assert.equal(lus.length, 2);
  // Lecture : fin signalée, blocage visible, échec distinct
  let fini = 0, echec = 0;
  assert.equal(v.jouer('A', { surFin: () => fini++, surEchec: () => echec++ }), true);
  assert.equal(v.avance, 0);
  Lecture.un.currentTime = 1;
  assert.ok(v.avance > 0.2 && v.lireNiveau() > 0.3);
  Lecture.un.onended();
  assert.deepEqual([fini, echec, v.lireNiveau()], [1, 0, null]);
  Lecture.un.play = () => Promise.reject(Object.assign(new Error(), { name: 'NotAllowedError' }));
  v.jouer('A', { surFin: () => fini++, surEchec: () => echec++ });
  await new Promise((ok) => { setTimeout(ok, 5); });
  assert.deepEqual([fini, echec], [1, 1]);
});

test('lecteur : enregistrement joué d’un seul tenant, sinon phrases lues par le téléphone', () => {
  class U { constructor(t) { this.text = t; } }
  const dits = [], joues = [];
  const synthese = { getVoices: () => [{ lang: 'fr-FR', localService: true, name: 'T' }], speak: (u) => { dits.push(u); u.onstart?.(); }, cancel() {} };
  const cartes = [{ voix: ['Privé.'], prive: true }, { voix: ['Une phrase longue.', 'Une autre phrase.'] }];
  let refuse = false;
  const voixJarvis = { avance: 1, couper() {}, jouer(t, o) { if (refuse) return false; joues.push(t); o.surLigne(t); this.fin = o.surFin; return true; } };
  const vues = [];
  const l = new Lecteur({ synthese, Enonce: U, voixJarvis, surPhrase: (p) => vues.push(p.texte) });
  const liste = phrases(cartes, () => true);
  assert.deepEqual(liste.map((p) => Boolean(p.son)), [false, true]); // la carte privée n'est jamais enregistrée
  l.demarrer(liste);
  dits.at(-1).onend();
  assert.deepEqual(joues, ['Une phrase longue. Une autre phrase.']);
  voixJarvis.fin();
  assert.equal(l.actif, false);
  refuse = true; dits.length = 0;
  l.demarrer(liste.slice(1));
  assert.equal(dits[0].volume, 0); // autorisation de la voix dans le geste
  assert.equal(dits[1].text, 'Une phrase longue.');
  l.arreter();
});

/** Simule des volumes toutes les 50 ms ; renvoie les signes et leur moment. */
function ecouter(volumes) {
  const o = new Oreille(), r = [];
  volumes.forEach((v, i) => { const s = o.mesurer(v, i * 0.05); if (s) r.push([s, Math.round(i * 5) / 100]); });
  return { o, r };
}
const plage = (s, v) => Array.from({ length: Math.round(s / 0.05) }, (_, i) => v * (0.8 + 0.4 * ((i * 7) % 5) / 5));

test('oreille : début et fin de parole, pauses courtes, bruits brefs et fond bruyant', () => {
  const phrase = ecouter([...plage(1, 0.003), ...plage(1, 0.1), ...plage(0.7, 0.003), ...plage(1, 0.1), ...plage(2, 0.003)]);
  assert.deepEqual(phrase.r.map((x) => x[0]), ['debut', 'fin']); // une hésitation de 0,7 s ne coupe pas la phrase
  assert.ok(Math.abs(phrase.o.debut - 1) < 0.1);
  assert.ok(phrase.r[1][1] > 4.4 && phrase.r[1][1] < 4.8);
  assert.deepEqual(ecouter([...plage(1, 0.003), ...plage(0.1, 0.3), ...plage(3, 0.003)]).r, []); // claquement
  assert.deepEqual(ecouter(plage(10, 0.009)).r, []); // fond régulier
  assert.deepEqual(ecouter([...plage(3, 0.011), ...plage(1, 0.15), ...plage(2, 0.011)]).r.map((x) => x[0]), ['debut', 'fin']);
  assert.equal(garder(new Float32Array(16000 * 5), 2).length, 16000 * 3.5);
});

test('« stop » et « au revoir » arrêtent l’écoute, pas une vraie question', () => {
  for (const t of ['Stop.', 'Au revoir Jarvis !', 'Merci, c’est tout.', 'Ok, arrête-toi']) assert.ok(demandeArret(t), t);
  for (const t of ['Faut-il arrêter d’acheter ?', 'Stop ou encore sur le Nasdaq ?', 'C’est tout pour les actions ?' + ' Et l’or ?']) assert.ok(!demandeArret(t), t);
});

test('voix du téléphone : son muet en boucle pendant qu’elle parle, arrêté avant le son suivant', () => {
  const faits = [];
  class Lecture { play() { faits.push(`joue ${this.src}${this.loop ? ' en boucle' : ''}`); return Promise.resolve(); } pause() { faits.push('pause'); } }
  let n = 0;
  const v = new VoixJarvis({ Lecture, adresse: () => `u${++n}`, liberer: () => {} });
  v.tenir();
  v.tenir(); // déjà en cours
  assert.ok(v.jouer({ url: 'son', duree: 1, volumes: null }));
  v.tenir(); // jamais par-dessus sa voix
  v.couper();
  v.couper();
  assert.deepEqual(faits, ['joue u1 en boucle', 'pause', 'joue son', 'pause']);
});

/* -------------------------------------------------------------------- relais */
const ENV = () => ({ ORIGINE: 'https://site.test', SITE: 'https://site.test/app', GEMINI_API_KEY: 'cle-secrete', JARVIS_CODE: 'code-très-long', MODELES: 'a:low,b:minimal', MODELES_VOIX: 'v,w', VOIX: 'X', LIMITE: { limit: async () => ({ success: true }) } });
const demande = (corps, { chemin = '/question', code = encodeURIComponent('code-très-long'), origine = 'https://site.test', method = 'POST' } = {}) => new Request(`https://relais.test${chemin}`, { method, headers: { Origin: origine, 'X-Jarvis-Code': code }, body: method === 'POST' ? JSON.stringify(corps) : undefined });

test('relais : origine, code, limite, taille', async () => {
  const jamais = { repondre: () => assert.fail('IA appelée'), parler: () => assert.fail('IA appelée') };
  const statut = async (r, env = ENV()) => (await traiter(r, env, jamais)).status;
  assert.equal(await statut(demande({ texte: 'x' }, { origine: 'https://autre.test' })), 403);
  assert.equal(await statut(demande({ texte: 'x' }, { code: 'faux' })), 401);
  assert.equal(await statut(demande({ texte: 'x' }, { code: '' })), 401);
  assert.equal(await statut(demande({ texte: 'x' }), { ...ENV(), LIMITE: { limit: async () => ({ success: false }) } }), 429);
  assert.equal(await statut(demande({ texte: 'x' }), { ...ENV(), JARVIS_CODE: undefined }), 503);
  assert.equal(await statut(demande({ audio: 'A'.repeat(2_100_000) })), 413);
  assert.equal(await statut(demande({})), 400);
  assert.equal(await statut(demande({}, { chemin: '/ordre' })), 400);
  assert.equal(await statut(demande(null, { method: 'OPTIONS' })), 204);
  assert.equal(await memeCode('', undefined), false);
});

const INDEX = [
  { id: 'accueil', nom: 'Accueil', synonymes: [], noms: [], resume: 'data/jarvis/accueil.json', type: 'public' },
  { id: 'risque', nom: 'Risque', synonymes: ['stress'], noms: [], resume: 'data/jarvis/risque.json', type: 'public' },
  { id: 'secret', nom: 'Journal intime', synonymes: [], noms: [], resume: 'data/jarvis/secret.json' }, // non classée
];
const fichiers = (u) => (String(u).endsWith('menu-index.json') ? Response.json({ donnees: INDEX }) : Response.json({ donnees: { rubrique: String(u).split('/').pop(), date: '2027-01-02', contenu: '64' } }));

test('relais : question → Gemini, modèle suivant si quota, clé jamais renvoyée', async () => {
  const vrai = globalThis.fetch, appels = [];
  globalThis.fetch = async (u, o) => {
    if (String(u).endsWith('.json')) return fichiers(u);
    const corps = JSON.parse(o.body);
    appels.push({ ...corps, cle: o.headers['x-goog-api-key'] });
    if (corps.model === 'a') return new Response('quota', { status: 429 });
    return Response.json({ steps: [{ type: 'thought' }, { type: 'model_output', content: [{ type: 'text', text: corps.system_instruction === CONSIGNE ? '{"reponse":"64 sur 100."}' : '{"question":"Le risque ?"}' }] }] });
  };
  try {
    const r = await traiter(demande({ audio: 'QUJD', historique: [{ q: 'avant', r: 'oui' }] }), ENV());
    const t = await r.text();
    assert.equal(r.status, 200);
    const { essais, ...x } = JSON.parse(t);
    assert.deepEqual(x, { question: 'Le risque ?', reponse: '64 sur 100.', modele: 'b', rubriques: ['risque'], cout: 0 });
    assert.deepEqual(essais.map((e) => [e.modele, e.statut]), [['a', 429], ['b', 200]]);
    assert.ok(!t.includes('cle-secrete'));
    assert.equal(r.headers.get('Access-Control-Allow-Origin'), 'https://site.test');
    assert.deepEqual(appels.map((a) => a.model), ['a', 'b', 'a', 'b']); // transcription, puis réponse
    assert.deepEqual(appels[1].input, [{ type: 'audio', data: 'QUJD', mime_type: 'audio/wav' }]); // le son seul, sans donnée
    const a = appels[3];
    assert.equal(a.cle, 'cle-secrete');
    assert.equal(a.store, false);
    assert.equal(a.generation_config.thinking_level, 'minimal');
    assert.equal(a.system_instruction, CONSIGNE);
    assert.deepEqual(a.input.at(-1), { type: 'text', text: 'Question : Le risque ?' });
    assert.ok(a.input[0].text.includes('"contenu":"64"'));
    const q = await traiter(demande({ texte: 'x' }), { ...ENV(), MODELES: 'a' });
    assert.equal(q.status, 429);
    assert.match((await q.json()).erreur, /quota/);
  } finally { globalThis.fetch = vrai; }
});

test('relais : /voix transmet le son ; aucun code du relais n’écrit dans les journaux', async () => {
  const vrai = globalThis.fetch, appels = [];
  globalThis.fetch = async (u, o) => { const c = JSON.parse(o.body); appels.push(c); return c.model === 'v' ? new Response('', { status: 429 }) : new Response('{"steps":[]}'); };
  try {
    const r = await traiter(demande({ texte: 'Bonjour' }, { chemin: '/voix' }), ENV());
    assert.equal(await r.text(), '{"steps":[]}');
    assert.deepEqual(appels.map((a) => a.model), ['v', 'w']);
    assert.equal(appels[1].input[0].content[0].text, 'Bonjour');
  } finally { globalThis.fetch = vrai; }
  for (const f of ['worker', 'claude', 'memoire', 'briefing', 'chiffres', 'condense']) assert.ok(!/console\./.test(readFileSync(new URL(`../../relais/${f}.js`, import.meta.url), 'utf8')), f);
});

test('flux de la voix : son reconstitué même coupé au milieu d’un octet ou d’une ligne', () => {
  const pcm = new Int16Array([0, 16384, -16384, 32767, 5, 6]), o = new Uint8Array(pcm.buffer);
  const ligne = (b) => `event: step.delta\ndata: ${JSON.stringify({ index: 0, delta: { type: 'audio', data: Buffer.from(b).toString('base64') }, event_type: 'step.delta' })}\n\n`;
  const sse = `event: interaction.created\ndata: {"id":"x"}\n\n${ligne(o.slice(0, 5))}${ligne(o.slice(5))}event: done\ndata: [DONE]\n\n`;
  for (const pas of [1, 7, 1000]) {
    const f = new FluxVoix(), recu = [];
    for (let i = 0; i < sse.length; i += pas) recu.push(...f.lire(sse.slice(i, i + pas)));
    assert.deepEqual(recu, [...pcm].map((v) => v / 32768));
    assert.equal(f.erreur, false);
  }
  const f = new FluxVoix();
  f.lire('data: {"event_type":"error","error":{"code":"x"}}\n');
  assert.equal(f.erreur, true);
});

test('découpeur : premier morceau dès la première pause, rien de perdu, coupé dans le silence', () => {
  const hz = 1000, son = (s, v) => new Float32Array(s * hz).fill(v);
  const d = new Decoupeur({ hz }), suite = [son(0.5, 0.2), son(0.3, 0), son(1, 0.2), son(0.3, 0), son(3, 0.2), son(0.3, 0), son(1, 0.2)];
  const m = [];
  for (const s of suite) { d.ajouter(s); for (let x = d.prendre(); x; x = d.prendre()) m.push(x); }
  m.push(d.prendre(true));
  assert.equal(m.length, 3);
  assert.ok(m[0].length > 1800 && m[0].length < 2100);
  for (const x of m.slice(0, -1)) assert.equal(x.at(-1), 0);
  assert.deepEqual([...m.flatMap((x) => [...x])], [...suite.flatMap((x) => [...x])]);
});

test('relais : voix en flux, son entier si le flux est refusé, rien de plus si le quota est atteint', async () => {
  const vrai = globalThis.fetch;
  const essai = async (reponses) => {
    const appels = [];
    globalThis.fetch = async (u, o) => { const c = JSON.parse(o.body); appels.push(`${c.model}${c.stream ? '+flux' : ''}`); return reponses(c); };
    const r = await traiter(demande({ texte: 'Bonjour', flux: true }, { chemin: '/voix' }), ENV());
    return [r.status, r.headers.get('Content-Type'), appels];
  };
  try {
    assert.deepEqual(await essai(() => new Response('data: {}\n\n', { headers: { 'Content-Type': 'text/event-stream; charset=utf-8' } })), [200, 'text/event-stream', ['v+flux']]);
    assert.deepEqual(await essai((c) => (c.stream ? new Response('', { status: 400 }) : Response.json({ steps: [] }))), [200, 'application/json', ['v+flux', 'w+flux', 'v']]);
    const [statut, , appels] = await essai(() => new Response('', { status: 429 }));
    assert.deepEqual([statut, appels], [429, ['v+flux', 'w+flux']]);
  } finally { globalThis.fetch = vrai; }
});

test('relais : un modèle lent est doublé, la première bonne réponse gagne, l’autre est abandonné', async () => {
  const vrai = globalThis.fetch;
  const essai = async (delais, options) => {
    const appels = [], coupes = [];
    globalThis.fetch = (u, o) => {
      const m = JSON.parse(o.body).model, [ms, statut] = delais[m];
      appels.push(m);
      return new Promise((ok, ko) => {
        const t = setTimeout(() => ok(statut === 200 ? Response.json({ steps: [{ type: 'model_output', content: [{ type: 'text', text: `{"reponse":"${m}"}` }] }] }) : new Response('', { status: statut })), ms);
        o.signal.addEventListener('abort', () => { clearTimeout(t); coupes.push(m); ko(o.signal.reason); });
      });
    };
    const debut = Date.now();
    const x = await GEMINI.repondre({ ...ENV(), MODELES: 'a:minimal,b:minimal,c:low' }, { texte: 'x', contexte: '{}', historique: [] }, { relance: 60, limite: 400, ...options });
    return { x, appels, coupes, ms: Date.now() - debut };
  };
  try {
    const rapide = await essai({ a: [10, 200] });
    assert.deepEqual([rapide.x.reponse, rapide.appels], ['a', ['a']]); // pas d'appel de plus quand le premier est rapide
    const lent = await essai({ a: [2000, 200], b: [20, 200] });
    assert.deepEqual([lent.x.reponse, lent.appels, lent.x.essais[0].statut], ['b', ['a', 'b'], 'en cours']);
    assert.ok(lent.coupes.includes('a') && lent.ms < 300);
    assert.equal((await essai({ a: [100, 200], b: [500, 200] })).x.reponse, 'a'); // le premier peut encore gagner
    const echecs = await essai({ a: [5, 503], b: [5, 429], c: [5, 200] });
    assert.ok(echecs.x.reponse === 'c' && echecs.ms < 60);
    assert.equal((await essai({ a: [5, 503], b: [5, 503], c: [5, 429] })).x.statut, 429);
    assert.deepEqual((await essai({ a: [5, 401] })).appels, ['a']);
    const panne = await essai({ a: [5, 503], b: [5, 503], c: [5, 503] }, { reprise: 20 });
    assert.deepEqual([panne.appels, panne.x.statut], [['a', 'b', 'c', 'a', 'b', 'c'], 503]); // panne passagère : un second tour, pas plus
    assert.equal(raisonEchec(panne.x), ' (a : 503 ; b : 503 ; c : 503)');
    assert.equal(raisonEchec(null), '');
    assert.equal((await essai({ a: [9e3, 200], b: [9e3, 200], c: [9e3, 200] })).x.reponse, undefined); // butoir
  } finally { globalThis.fetch = vrai; }
  assert.equal(origineReflexion({ modele: 'gemini-b', essais: [{ modele: 'gemini-a', statut: 503 }] }, 7000), ' par b ; a : 503');
  assert.equal(origineReflexion({ modele: 'gemini-b', essais: [{ modele: 'gemini-a', statut: 503 }] }, 2000), ' par b');
  assert.equal(origineReflexion({}, 9000), '');
});
