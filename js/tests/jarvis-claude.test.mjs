import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import Anthropic from '../../relais/node_modules/@anthropic-ai/sdk/index.mjs';
import { traiter } from '../../relais/worker.js';
import { demanderClaude, choisirModele, cout, coutMaximal, MODELES_CLAUDE } from '../../relais/claude.js';
import { Memoire } from '../../relais/memoire.js';
import { positionsPartageables, sansMontants, suiteDe } from '../menu-index.js';
import { positionsEnPourcent } from '../jarvis-prive.js';
import { portefeuillesExemple } from '../portefeuilles-exemple.js';
import { TexteContinu, evenements } from '../jarvis-parole-logique.js';

const RACINE = new URL('../../', import.meta.url);
const lus = []; // fichiers du site demandés par le relais
globalThis.fetch = async (u) => { const f = String(u).replace('https://s.test/app/', ''); lus.push(f); return existsSync(new URL(f, RACINE)) ? new Response(readFileSync(new URL(f, RACINE))) : new Response('', { status: 404 }); };
const INDEX = JSON.parse(readFileSync(new URL('data/menu-index.json', RACINE), 'utf8')).donnees;

/** Mémoire de Cloudflare simulée. */
function memoireFausse() {
  const m = new Map(), objet = new Memoire({ storage: { get: async (k) => m.get(k), put: async (k, v) => { m.set(k, v); }, delete: async (k) => m.delete(k) } });
  let file = Promise.resolve(); // comme chez Cloudflare : une opération à la fois
  return { m, MEMOIRE: { idFromName: (n) => n, get: () => ({ fetch: (u, o) => (file = file.then(() => objet.fetch(new Request(u, o)))) }) } };
}

/** Serveur Claude simulé, au format réel du flux. `tours` : [{ texte }, { outil: [nom, entrée] }] ou { statut } ou { coupe }. */
function claudeFaux(tours) {
  const appels = [];
  const fetch = async (u, o) => {
    assert.equal(String(u), 'https://api.anthropic.com/v1/messages');
    const corps = JSON.parse(o.body), t = tours[Math.min(appels.length, tours.length - 1)];
    appels.push(corps);
    if (t.statut) return Response.json({ type: 'error', error: { type: 'x', message: 'non' } }, { status: t.statut });
    const ev = [['message_start', { message: { id: 'm', type: 'message', role: 'assistant', model: corps.model, content: [], stop_reason: null, stop_sequence: null, usage: { input_tokens: 1000, cache_creation_input_tokens: 0, cache_read_input_tokens: 2000, output_tokens: 1 } } }]];
    if (t.outil) ev.push(['content_block_start', { index: 0, content_block: { type: 'tool_use', id: 'o1', name: t.outil[0], input: {} } }], ['content_block_delta', { index: 0, delta: { type: 'input_json_delta', partial_json: JSON.stringify(t.outil[1]) } }], ['content_block_stop', { index: 0 }]);
    else { ev.push(['content_block_start', { index: 0, content_block: { type: 'text', text: '' } }]); for (const m of t.texte.match(/.{1,12}/gs) ?? []) ev.push(['content_block_delta', { index: 0, delta: { type: 'text_delta', text: m } }]); if (!t.coupe) ev.push(['content_block_stop', { index: 0 }]); }
    if (!t.coupe) ev.push(['message_delta', { delta: { stop_reason: t.arret ?? (t.outil ? 'tool_use' : 'end_turn'), stop_sequence: null }, usage: { output_tokens: 100 } }], ['message_stop', {}]);
    return new Response(ev.map(([type, x]) => `event: ${type}\ndata: ${JSON.stringify({ type, ...x })}\n\n`).join(''), { headers: { 'Content-Type': 'text/event-stream' } });
  };
  return { appels, claude: (env, x, f) => demanderClaude(env, x, f, (o) => new Anthropic({ ...o, fetch })) };
}

/** Relais complet : vrais résumés du dépôt, Gemini et Claude simulés ; `google` reçoit tout ce qui part chez Google. */
function relaisFaux(tours, options = {}) {
  const google = [], c = claudeFaux(tours), { m, MEMOIRE } = memoireFausse();
  const env = { ORIGINE: 'https://s.test', SITE: 'https://s.test/app', GEMINI_API_KEY: 'g', ANTHROPIC_API_KEY: 'secret-claude', JARVIS_CODE: 'x', MEMOIRE, LIMITE: { limit: async () => ({ success: true }) }, ...options };
  const ia = { transcrire: async (e, a) => ({ question: Buffer.from(a, 'base64').toString(), essais: [] }), repondre: async (e, x) => { google.push(x); return { reponse: 'Réponse de secours.', modele: 'gemini', essais: [] }; }, parler: () => assert.fail('voix') };
  const poser = async (corps, chemin = '/question') => {
    const r = await traiter(new Request(`https://r.test${chemin}`, { method: 'POST', headers: { Origin: 'https://s.test', 'X-Jarvis-Code': 'x' }, body: JSON.stringify(corps) }), env, ia, { claude: c.claude }); const t = await r.text(); assert.ok(!t.includes('secret-claude')); return { r, t, x: t.startsWith('{') ? JSON.parse(t) : null };
  };
  return { poser, google, appels: c.appels, m };
}
const POSITIONS = [{ nom: 'Air Liquide', poids: 31.4 }, { nom: 'ETF Monde', poids: 68.6 }];

test('modèle : Haiku par défaut, Sonnet pour analyse, comparaison et avis ; coûts au tarif officiel', () => {
  for (const q of ['Comment va la bourse ?', 'Quel est le niveau de risque ?', 'Quoi de neuf ?']) assert.equal(choisirModele(q), 'haiku', q);
  for (const q of ['Compare l’or et le pétrole', 'Qu’en penses-tu ?', 'Faut-il acheter du Nasdaq ?', 'Analyse le risque', 'Ton avis sur la France ?']) assert.equal(choisirModele(q), 'sonnet', q);
  assert.equal(cout(MODELES_CLAUDE.haiku, { input_tokens: 1e6, output_tokens: 1e6 }), 600_000); // 0,10 $ + 0,50 $
  assert.equal(cout(MODELES_CLAUDE.sonnet, { input_tokens: 1e6, output_tokens: 1e6, cache_read_input_tokens: 1e6 }), 12_100_000);
  assert.ok(coutMaximal(MODELES_CLAUDE.haiku, 20_000) < 2_500);
});

test('10 questions : 8 publiques répondues par Claude avec des résumés publics, 2 personnelles jamais envoyées', async () => {
  const { poser, google, appels } = relaisFaux([{ texte: 'Le calme règne. Rien à signaler.' }]);
  const publiques = ['Comment va la bourse ?', 'Quel est le niveau de risque ?', 'Où en est l’inflation ?', 'Que dit la géopolitique ?', 'Combien coûte l’or ?', 'Quelles sont vos recommandations ?', 'Comment va la France ?', 'Le robot démo gagne-t-il ?'];
  for (const texte of publiques) { const { x } = await poser({ texte }); assert.match(x.reponse, /^Le calme/, texte); assert.equal(x.signal, undefined); assert.ok(x.cout > 0 && x.depense > 0 && x.plafond === 0.1); }
  for (const texte of ['Combien vaut mon portefeuille ?', 'Quelle est ma plus grosse ligne ?']) { const { x } = await poser({ texte }); assert.deepEqual(x, { question: texte, locale: 'prive' }); }
  assert.equal(appels.length, 8);
  assert.equal(google.length, 0);
  const prives = INDEX.filter((r) => r.type !== 'public').map((r) => r.resume).filter(Boolean);
  assert.ok(!lus.some((f) => prives.includes(f)));
  const a = appels[0];
  assert.equal(a.model, 'claude-haiku-5-5');
  assert.equal(a.stream, true);
  assert.deepEqual(a.output_config, { effort: 'low' });
  assert.deepEqual(a.system[0].cache_control, { type: 'ephemeral' });
  assert.ok(appels.every((x) => x.system[0].text === a.system[0].text)); // partie fixe identique : relue au prix du cache
});

test('outils : lecture d’une rubrique publique, refus d’une privée, page ouverte', async () => {
  const un = relaisFaux([{ outil: ['lire_rubrique', { rubrique: 'geopolitique' }] }, { texte: 'Deux conflits suivis.' }]);
  const { x } = await un.poser({ texte: 'Comment va la bourse ?' });
  assert.ok(x.rubriques.includes('geopolitique'));
  const retour = un.appels[1].messages.at(-1).content[0];
  assert.equal(retour.is_error, false);
  assert.ok(retour.content.includes('"rubrique"'));
  const deux = relaisFaux([{ outil: ['lire_rubrique', { rubrique: 'mes-portefeuilles' }] }, { texte: 'Je ne peux pas.' }]);
  await deux.poser({ texte: 'Comment va la bourse ?' });
  assert.equal(deux.appels[1].messages.at(-1).content[0].is_error, true);
  const permis = deux.appels[0].tools.find((t) => t.name === 'lire_rubrique').input_schema.properties.rubrique.enum;
  assert.ok(permis.length > 15 && !permis.includes('mes-portefeuilles'));
  const trois = relaisFaux([{ outil: ['ouvrir_page', { rubrique: 'risque' }] }, { texte: 'Voilà la page.' }]);
  const { t } = await trois.poser({ texte: 'Comment va la bourse ?', flux: true });
  assert.ok(t.includes('data: {"ouvrir":"risque"}'));
  // Jamais plus de trois appels, et le dernier ne peut plus demander d'outil
  const sans = relaisFaux([{ outil: ['lire_rubrique', { rubrique: 'risque' }] }]);
  await sans.poser({ texte: 'Comment va la bourse ?' });
  assert.deepEqual(sans.appels.map((a) => a.tool_choice.type), ['auto', 'auto', 'none']);
});

test('plafond : jamais dépassé, même à plusieurs ; ensuite Gemini répond et c’est signalé', async () => {
  const un = relaisFaux([{ texte: 'Oui.' }], { PLAFOND_JOUR: '0.0018' });
  const r = await Promise.all(Array.from({ length: 12 }, () => un.poser({ texte: 'Comment va la bourse ?' })));
  const gemini = r.filter((y) => y.x.signal === 'plafond');
  assert.deepEqual(r.map((y) => y.x.signal ?? 'claude').sort().filter((v, i, l) => l.indexOf(v) === i), ['claude', 'plafond']);
  assert.ok(gemini.length > 0 && un.appels.length > 0 && gemini.length + un.appels.length === 12);
  assert.ok(gemini.every((y) => y.x.modele === 'gemini' && y.x.cout === 0));
  assert.ok([...un.m.values()].every((v) => v <= 1800));
  // Plus assez pour Sonnet : Haiku prend le relais avant Gemini
  const deux = relaisFaux([{ texte: 'Oui.' }], { PLAFOND_JOUR: '0.01' });
  await deux.poser({ texte: 'Faut-il acheter de l’or ?' });
  assert.deepEqual(deux.appels.map((a) => a.model), ['claude-haiku-5-5']);
  // Sans compteur : Claude n'est pas appelé
  const trois = relaisFaux([{ texte: 'Oui.' }], { MEMOIRE: undefined });
  assert.equal((await trois.poser({ texte: 'Comment va la bourse ?' })).x.signal, 'indisponible');
  assert.equal(trois.appels.length, 0);
});

test('panne : Gemini prend le relais ; refus non facturé, coupure comptée au maximum', async () => {
  const un = relaisFaux([{ statut: 529 }]);
  const { x } = await un.poser({ texte: 'Comment va la bourse ?' });
  assert.deepEqual([x.signal, x.modele, x.depense], ['panne', 'gemini', 0]);
  const deux = relaisFaux([{ texte: 'Le calme règne', coupe: true }]);
  const y = (await deux.poser({ texte: 'Comment va la bourse ?' })).x;
  assert.match(y.reponse, /^Le calme/);
  assert.equal(y.coupe, true);
  assert.ok(y.depense > 0);
  assert.equal(deux.google.length, 0);
});

test('partage : positions en % pour Claude seul, jamais pour Gemini, rien de gardé', async () => {
  const q = 'Faut-il alléger mon portefeuille de 25 000 euros ?', passe = [{ q: 'La bourse ?', r: 'Calme.' }, { q: 'Mon portefeuille est-il équilibré ?', r: 'Trop d’Air Liquide.', p: true }];
  const un = relaisFaux([{ texte: 'Allégez un peu.' }]);
  const { x } = await un.poser({ texte: q, partage: true, positions: POSITIONS, historique: passe });
  const envoi = JSON.stringify(un.appels[0].messages);
  assert.equal(x.prive, true);
  assert.ok(envoi.includes('Air Liquide : 31,4 %') && !envoi.includes('25 000') && envoi.includes('Trop d’Air Liquide'));
  assert.equal(un.appels[0].model, 'claude-sonnet-5-6');
  assert.ok(![...un.m.keys(), ...un.m.values()].some((v) => /Air/.test(String(v))));
  // Interrupteur absent, champ de trop, plafond ou panne : rien ne part, réponse sur l'appareil
  for (const [corps, o, tours] of [[{ positions: POSITIONS }], [{ partage: true, positions: [{ ...POSITIONS[0], montant: 5 }] }], [{ partage: true, positions: POSITIONS }, { PLAFOND_JOUR: '0.000001' }], [{ partage: true, positions: POSITIONS }, {}, [{ statut: 500 }]]]) {
    const z = relaisFaux(tours ?? [{ texte: 'Non.' }], o);
    const rep = (await z.poser({ texte: q, ...corps })).x;
    assert.equal(rep.locale, 'prive');
    assert.equal(rep.reponse, undefined);
    assert.equal(z.google.length, 0);
    if (!tours) assert.equal(z.appels.length, 0);
  }
  // Question publique ensuite, Claude en panne : Gemini ne reçoit ni positions ni échange personnel
  const g = relaisFaux([{ statut: 500 }]);
  await g.poser({ texte: 'Comment va la bourse ?', partage: true, positions: POSITIONS, historique: passe });
  assert.deepEqual(g.google[0].historique.map((h) => h.q), ['La bourse ?']);
  assert.ok(!/Air Liquide :|31,4/.test(JSON.stringify(g.google)));
  // Relance « et pourquoi ? » après un échange personnel : rendue au téléphone
  assert.equal((await g.poser({ texte: 'Et pourquoi ?', suitePrivee: true })).x.locale, 'suite');
});

test('positions partageables : noms et poids seulement ; montants retirés', () => {
  assert.equal(positionsPartageables([{ nom: 'X', poids: 5, compte: '123' }]), null);
  assert.equal(positionsPartageables([{ nom: 'X', poids: 500 }]), null);
  assert.equal(positionsPartageables([]), null);
  assert.deepEqual(positionsPartageables([{ nom: 'PEA 12345678901 Total FR0000120271 10 000 €', poids: 12.345 }]), [{ nom: 'PEA Total [montant]', poids: 12.3 }]);
  assert.equal(sansMontants('J’ai 10 000 euros et 12 %'), 'J’ai [montant] et 12 %');
  const p = positionsEnPourcent({ portefeuilles: portefeuillesExemple() }, {});
  if (p) { assert.ok(p.every((l) => Object.keys(l).join() === 'nom,poids')); assert.ok(p.reduce((s, l) => s + l.poids, 0) < 101); }
  assert.ok(suiteDe('Et pourquoi ?') && suiteDe('Développe') && !suiteDe('Comment va la bourse ?'));
});

test('fiche de profil : gardée par le relais, donnée à Claude, jamais à Gemini', async () => {
  const un = relaisFaux([{ texte: 'Oui.' }, { statut: 500 }]);
  assert.equal((await un.poser({ texte: 'Je garde mon sang-froid' }, '/profil')).x.profil, 'Je garde mon sang-froid');
  assert.equal((await un.poser({}, '/profil')).x.profil, 'Je garde mon sang-froid');
  await un.poser({ texte: 'Comment va la bourse ?' });
  assert.ok(un.appels[0].system[0].text.includes('Je garde mon sang-froid'));
  await un.poser({ texte: 'Comment va la bourse ?' });
  assert.ok(un.google.length === 1 && !JSON.stringify(un.google).includes('sang-froid'));
  const { x } = await un.poser({}, '/etat');
  assert.ok(x.claude && x.depense > 0 && x.plafond === 0.1);
});

test('réponse en continu : première phrase seule, puis le reste d’un bloc ; rien de perdu ; nombres non coupés', async () => {
  const t = new TexteContinu({ patience: 20 });
  t.ajouter('Le Nasdaq perd 12.');
  assert.equal(t.pret(), 0);
  t.ajouter('7 % aujourd’hui. Le');
  assert.equal(await t.segment(0), 'Le Nasdaq perd 12.7 % aujourd’hui.');
  const suite = t.segment(1);
  t.ajouter(' reste tient bon. Patience. Fin');
  t.ajouter(' de la réponse.');
  t.finir();
  assert.equal(await suite, 'Le reste tient bon. Patience. Fin de la réponse.');
  assert.equal(await t.segment(2), null);
  // Réponse finie aussitôt : une seule demande de voix
  const u = new TexteContinu();
  u.ajouter('Première phrase de la réponse. Deux');
  const seul = u.segment(0);
  u.ajouter('ième phrase.');
  u.finir();
  assert.equal(await seul, 'Première phrase de la réponse. Deuxième phrase.');
  assert.equal(await u.segment(1), null);
  // Long développement : rien ne dépasse la limite du relais, rien ne manque
  const l = new TexteContinu({ patience: 1 }), long = 'Une phrase de longueur moyenne pour le test. '.repeat(50).trim(), lus2 = [];
  l.ajouter(long);
  l.finir();
  for (let i = 0, s; (s = await l.segment(i)); i++) { assert.ok(s.length <= 850); lus2.push(s); }
  assert.equal(lus2.join(' '), long);
  const o = new TextEncoder().encode('data: {"texte":"é"}\n\ndata: {"fin":1}\n\n'), recus = [];
  const flux = new ReadableStream({ start(c) { for (const b of o) c.enqueue(new Uint8Array([b])); c.close(); } });
  for await (const e of evenements(flux.getReader())) recus.push(e);
  assert.deepEqual(recus, [{ texte: 'é' }, { fin: 1 }]);
});

test('briefing du matin : une rédaction par jour, dans le plafond, sans fiche de profil', async () => {
  const { redigerBriefing } = await import('../../relais/briefing.js');
  const appels = [], sujets = [{ id: 'matin', type: 'matin', mots: 28, faits: ['la Bourse : −0,9 %'] }, { id: 'piste-1', type: 'piste', mots: 19, faits: ['Nom : Inde'] }];
  let reponse = () => Response.json({ id: 'm', type: 'message', role: 'assistant', model: 'x', content: [{ type: 'text', text: '{"matin":"Un.","piste-1":"Deux."}' }], stop_reason: 'end_turn', usage: { input_tokens: 1000, output_tokens: 500 } });
  const client = (o) => new Anthropic({ ...o, fetch: async (u, x) => { appels.push(JSON.parse(x.body)); return reponse(); } });
  const neuf = (plafond = '0.10') => {
    const { m, MEMOIRE } = memoireFausse(), env = { ORIGINE: 'https://s.test', PLAFOND_JOUR: plafond, GEMINI_API_KEY: 'g', ANTHROPIC_API_KEY: 'secret-claude', JARVIS_CODE: 'x', MEMOIRE, LIMITE: { limit: async () => ({ success: true }) } };
    return { m, demander: (corps, code = 'x') => traiter(new Request('https://r.test/briefing', { method: 'POST', headers: { Origin: 'https://s.test', 'X-Jarvis-Code': code }, body: JSON.stringify(corps) }), env, {}, { rediger: (e, x) => redigerBriefing(e, x, client) }) };
  };
  const a = neuf();
  a.m.set('profil', 'PROFIL-PRIVE');
  assert.equal((await a.demander({ sujets }, 'faux')).status, 401);
  for (const faux of [undefined, [], [{ id: '__proto__', type: 'x', mots: 9, faits: ['a'] }], [{ id: 'matin', type: 'matin', mots: 9, faits: [] }], [sujets[0], sujets[0]]]) assert.equal((await a.demander({ sujets: faux })).status, 400);
  const x = await (await a.demander({ sujets })).json();
  assert.deepEqual([x.textes, x.modele, x.cout, x.depense], [{ matin: 'Un.', 'piste-1': 'Deux.' }, 'claude-sonnet-5-6', 0.007, 0.007]);
  assert.ok(!JSON.stringify(appels).includes('PROFIL-PRIVE'));
  // Redemandé : rien de plus à payer ; un sujet dont les faits ont changé n'est pas rendu
  const y = await (await a.demander({ sujets: [sujets[0], { ...sujets[1], faits: ['Nom : Brésil'] }] })).json();
  assert.deepEqual([y.textes, y.depense, appels.length], [{ matin: 'Un.' }, 0.007, 1]);
  // Presque au plafond : Haiku ; plafond atteint : aucun appel
  assert.equal((await (await neuf('0.01').demander({ sujets })).json()).modele, 'claude-haiku-5-5');
  const avant = appels.length, z = await (await neuf('0.000001').demander({ sujets })).json();
  assert.deepEqual([z.textes, z.signal, appels.length], [null, 'plafond', avant]);
  // Refus du serveur : rien compté ; réponse illisible : comptée, non gardée
  reponse = () => Response.json({ type: 'error', error: { type: 'x', message: 'x' } }, { status: 529 });
  const b = neuf();
  assert.deepEqual(await (await b.demander({ sujets })).json(), { textes: null, signal: 'panne', depense: 0, plafond: 0.1 });
  reponse = () => Response.json({ id: 'm', type: 'message', role: 'assistant', model: 'x', content: [{ type: 'text', text: '{"mat' }], stop_reason: 'max_tokens', usage: { input_tokens: 1000, output_tokens: 500 } });
  const t = await (await b.demander({ sujets })).json();
  assert.deepEqual([t.signal, t.depense, b.m.has('briefing')], ['panne', 0.007, false]);
});

test('briefing : la phrase sur les portefeuilles est ajoutée sur l’appareil, avant le risque', async () => {
  const { ordonner, redactionDe } = await import('../jarvis-logique.js');
  const c = (...t) => ({ cartes: t.map((type) => ({ type })) }), p = { type: 'portefeuilles' }, types = (b) => ordonner(b, p).map((x) => x.type);
  assert.deepEqual(types(c('matin', 'piste', 'risque')), ['matin', 'piste', 'portefeuilles', 'risque']);
  assert.deepEqual(types(c('nasdaq', 'risque')), ['portefeuilles', 'nasdaq', 'risque']);
  assert.deepEqual(types(null), ['portefeuilles']);
  assert.match(redactionDe({ redaction: 'claude', cartes: [] }), /Claude/);
  assert.match(redactionDe({ redaction: 'règles', ...c('matin') }), /sans IA/);
});
