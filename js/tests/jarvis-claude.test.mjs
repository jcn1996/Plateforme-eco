import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import Anthropic from '../../relais/node_modules/@anthropic-ai/sdk/index.mjs';
import { traiter, transcrireCloudflare } from '../../relais/worker.js';
import { demanderClaude, demandeHaiku, cout, coutMaximal, HAIKU_CARACTERES, MODELES_CLAUDE } from '../../relais/claude.js';
import { Memoire } from '../../relais/memoire.js';
import { cibleOrdre, positionsPartageables, quiRepond, sansMontants, suiteDe } from '../menu-index.js';
import { positionsEnPourcent } from '../jarvis-prive.js';
import { portefeuillesExemple } from '../portefeuilles-exemple.js';
import { reponseChiffre } from '../../relais/chiffres.js';
import { condenser } from '../../relais/condense.js';
import { alertesActuelles } from '../sante.js';
import { TexteContinu, evenements, ligneCout } from '../jarvis-parole-logique.js';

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
  const ia = { transcrire: async (e, a) => ({ question: Buffer.from(a, 'base64').toString(), essais: [] }), repondre: async (e, x) => { google.push(x); return options.geminiEnPanne ? { statut: 503, essais: [] } : { reponse: 'Réponse de secours.', modele: 'gemini', essais: [] }; }, parler: () => assert.fail('voix') };
  const poser = async (corps, chemin = '/question') => {
    const r = await traiter(new Request(`https://r.test${chemin}`, { method: 'POST', headers: { Origin: 'https://s.test', 'X-Jarvis-Code': 'x' }, body: JSON.stringify(corps) }), env, ia, { claude: c.claude }); const t = await r.text(); assert.ok(!t.includes('secret-claude')); return { r, t, x: t.startsWith('{') ? JSON.parse(t) : null };
  };
  return { poser, google, appels: c.appels, m };
}
const POSITIONS = [{ nom: 'Air Liquide', poids: 31.4 }, { nom: 'ETF Monde', poids: 68.6 }];

const AVIS = 'Faut-il acheter du Nasdaq ?';
test('qui répond : Gemini pour le simple, Haiku pour un avis ou un portefeuille, Sonnet seulement sur « analyse approfondie »', () => {
  for (const q of ['Comment va la bourse ?', 'Quoi de neuf en géopolitique ?', 'Que disent les dirigeants ?']) assert.equal(quiRepond(q), 'gemini', q);
  for (const q of ['Compare l’or et le pétrole', 'Qu’en penses-tu ?', AVIS, 'Analyse le risque', 'Développe', 'Ton avis sur la France ?']) assert.equal(quiRepond(q), 'haiku', q);
  for (const q of ['Fais une analyse approfondie de l’or', 'Analyse approfondie', 'Une analyse plus approfondie du risque']) assert.equal(quiRepond(q), 'sonnet', q);
  assert.equal(quiRepond('Comment ça va ?', { positions: true }), 'haiku');
  assert.equal(cout(MODELES_CLAUDE.haiku, { input_tokens: 1e6, output_tokens: 1e6 }), 600_000); // 0,10 $ + 0,50 $
  assert.equal(cout(MODELES_CLAUDE.sonnet, { input_tokens: 1e6, output_tokens: 1e6, cache_read_input_tokens: 1e6 }), 12_100_000);
  assert.ok(coutMaximal(MODELES_CLAUDE.haiku, HAIKU_CARACTERES) < 500); // moins de 0,0005 $ au pire
});

test('routage de bout en bout : rien chez Claude pour une question simple, Haiku court, Sonnet sur demande', async () => {
  const un = relaisFaux([{ texte: 'Voici mon avis.' }]);
  for (const texte of ['Comment va la bourse ?', 'Que dit la géopolitique ?', 'Comment va la France ?']) { const { x } = await un.poser({ texte }); assert.deepEqual([x.modele, x.cout, x.signal, x.depense, x.plafond], ['gemini', 0, undefined, 0, 0.1], texte); }
  for (const texte of ['Combien vaut mon portefeuille ?', 'Quelle est ma plus grosse ligne ?']) assert.deepEqual((await un.poser({ texte })).x, { question: texte, locale: 'prive' });
  assert.deepEqual([un.appels.length, un.google.length], [0, 3]);
  const { x } = await un.poser({ texte: AVIS });
  assert.ok(x.cout > 0 && x.depense > 0);
  const [a] = un.appels;
  assert.deepEqual([a.model, a.max_tokens, a.tools, a.thinking.type, a.stream], ['claude-haiku-5-5', 200, undefined, 'disabled', true]);
  await un.poser({ texte: 'Développe', historique: [{ q: AVIS, r: 'Non.' }] });
  assert.equal(un.appels[1].max_tokens, 600);
  await un.poser({ texte: 'Analyse approfondie de l’or' });
  assert.equal(un.appels[2].model, 'claude-sonnet-5-6');
  const prives = INDEX.filter((r) => r.type !== 'public').map((r) => r.resume).filter(Boolean);
  assert.ok(!lus.some((f) => prives.includes(f)));
  // Détail du jour : compteurs seulement
  const u = (await un.poser({}, '/etat')).x.usage;
  assert.deepEqual(Object.entries(u.lignes).map(([k, v]) => [k, v.n]), [['Gemini (gratuit)', 3], ['Conversation (Haiku)', 2], ['Analyse approfondie (Sonnet)', 1]]);
  assert.ok(u.lignes['Conversation (Haiku)'].entree === 6000 && !JSON.stringify(u).includes('Nasdaq'));
});

test('Gemini en panne : Haiku répond, signalé ; les deux en panne : erreur claire', async () => {
  const un = relaisFaux([{ texte: 'Calme.' }], { geminiEnPanne: true });
  const { x } = await un.poser({ texte: 'Comment va la bourse ?' });
  assert.deepEqual([x.reponse, x.modele, x.signal], ['Calme.', 'claude-haiku-5-5', 'gemini']);
  assert.ok((await relaisFaux([{ statut: 500 }], { geminiEnPanne: true }).poser({ texte: 'Comment va la bourse ?' })).x.erreur);
});

test('voix transcrite chez Cloudflare : Google au quota n’empêche plus de répondre ; secours si Cloudflare échoue ou tarde', async () => {
  const audio = Buffer.from('Question de secours ?').toString('base64'), recus = [];
  const AI = (rendre) => ({ run: async (m, x) => { recus.push([m, x]); return rendre(); } });
  const un = relaisFaux([{ texte: 'Calme.' }], { geminiEnPanne: true, AI: AI(() => ({ text: ' Comment va la bourse ? ' })) });
  const { x } = await un.poser({ audio });
  assert.deepEqual([x.question, x.reponse, x.signal], ['Comment va la bourse ?', 'Calme.', 'gemini']);
  assert.deepEqual([recus[0][0], recus[0][1].audio, recus[0][1].language], ['@cf/openai/whisper-large-v3-turbo', audio, 'fr']);
  const ordre = (rendre) => relaisFaux([], { AI: AI(rendre) }).poser({ audio, ordres: true }).then((r) => r.x.question);
  assert.equal(await ordre(() => { throw new Error('quota'); }), 'Question de secours ?');
  assert.equal(await ordre(() => ({})), 'Question de secours ?');
  for (const t of ['', 'Sous-titres réalisés par la communauté d’Amara.org', 'Merci d’avoir regardé cette vidéo !']) assert.equal(await ordre(() => ({ text: t })), ''); // silence
  assert.equal(await transcrireCloudflare({ AI: { run: () => new Promise(() => {}) } }, audio, 20), null);
  assert.equal(await transcrireCloudflare({}, audio), null);
});

test('Haiku : 2 000 tokens au plus, 4 derniers échanges, la question et les données gardent leur place', () => {
  const gros = ['conseils', 'investir', 'accueil'].map((i) => JSON.parse(readFileSync(new URL(`data/jarvis/${i}.json`, RACINE), 'utf8')).donnees);
  const historique = Array.from({ length: 6 }, (_, i) => ({ q: `Question ${i} ${'x'.repeat(390)}`, r: 'y'.repeat(800) }));
  const portefeuille = Array.from({ length: 60 }, (_, i) => ({ nom: `Société numéro ${i} au nom assez long`, poids: 1.6 }));
  for (const o of [{}, { portefeuille }, { profil: 'z'.repeat(2000) }, { portefeuille, profil: 'z'.repeat(2000), developper: true }]) {
    const d = demandeHaiku({ question: 'q'.repeat(600), historique, resumes: gros, ...o });
    const n = d.system.length + d.messages.reduce((s, m) => s + m.content.length, 0);
    assert.ok(n <= HAIKU_CARACTERES && HAIKU_CARACTERES < 4400, String(n));
    assert.ok(d.messages.length <= 9 && d.messages.at(-1).content.endsWith('q'.repeat(600)));
    assert.match(d.messages.at(-1).content, /## Recommandations de Jarvis \(\d{4}-/);
  }
  const d = demandeHaiku({ question: 'Et l’or ?', historique: Array.from({ length: 6 }, (_, i) => ({ q: `Q${i}`, r: 'Oui.' })), resumes: gros });
  assert.deepEqual(d.messages.filter((m) => m.role === 'user').slice(0, -1).map((m) => m.content), ['Q2', 'Q3', 'Q4', 'Q5']);
  const p = demandeHaiku({ question: 'x', historique: [], resumes: gros, portefeuille }).messages[0].content;
  assert.match(p, /autres lignes : [\d,]+ %/);
});

test('condensé : les lignes qui parlent de la question d’abord, date gardée, omission dite', () => {
  const r = [{ rubrique: 'Matières', date: '2027-01-02', contenu: Array.from({ length: 40 }, (_, i) => ({ nom: i === 33 ? 'Or' : `Métal ${i}`, cours: i })) }];
  const t = condenser(r, 'Faut-il acheter de l’or ?', 300);
  assert.ok(t.length <= 300 && t.startsWith('## Matières (2027-01-02)') && t.includes('nom Or, cours 33') && /omis/.test(t));
});

test('chiffres simples sans IA ; au moindre mot inconnu, l’IA répond', async () => {
  const fiches = { marches: { date: '2027-01-02', contenu: { cotations: [{ nom: 'Or', valeur: 3588.9, unite: '$/once', variation: 1.56, heure: '2026-12-31T21:59:55Z' }, { nom: 'Nasdaq 100', valeur: 27264.36, unite: 'pts', variation: -1.06, heure: '2026-12-31T22:15:59Z' }] } },
    matieres: { contenu: [{ nom: 'Cuivre', cours: 5.98, unite: '$/livre', date_cours: '2026-12-31', variation_1m: 8.68 }] },
    macro: { date: '2027-01-02', contenu: { banques_centrales: [{ nom: 'Fed', taux: 4.125, prochaine_reunion: { date: '2027-01-27' } }] } },
    risque: { date: '2027-01-02', contenu: { score_sur_100: 64, palier: 'Vigilance', explication: 'Score : 64/100 au 31/12/2026' } } };
  const dire = (q, t = Date.parse('2027-01-02T12:00Z')) => reponseChiffre(q, async (id) => fiches[id] ?? null, t);
  assert.equal((await dire('Combien vaut l’or ?')).texte, 'Or : 3 588,9 dollars l’once, +1,6 % sur la dernière séance, au 31 décembre.');
  assert.match((await dire('Quel est le cours du Nasdaq aujourd’hui ?')).texte, /^Nasdaq 100 : 27 264,36 points, −1,1 %/);
  assert.match((await dire('Prix du cuivre')).texte, /\+8,7 % en un mois/);
  assert.equal((await dire('Quel est le taux de la Fed ?')).texte, 'Le taux directeur de la Fed est de 4,125 %, au 2 janvier. Prochaine réunion le 27 janvier.');
  assert.deepEqual(await dire('Quel est le niveau de risque ?'), { texte: 'Le risque est à 64 sur 100, palier Vigilance, au 31 décembre.', rubriques: ['risque'] });
  assert.match((await dire('Combien vaut l’or ?', Date.parse('2027-02-01'))).texte, /ancienne/);
  for (const q of ['Combien vaudra l’or dans un an ?', 'Pourquoi le prix de l’or monte ?', 'Quel est le niveau de risque en Chine ?', 'Quel est le prix du cobalt ?', 'Comment va l’or ?', 'Quel est le taux de l’or ?']) assert.equal(await dire(q), null, q);
  const un = relaisFaux([{ texte: 'Non.' }]);
  const { x } = await un.poser({ texte: 'Combien vaut l’or ?' });
  assert.deepEqual([x.modele, x.cout, un.appels.length, un.google.length], ['script', 0, 0, 0]);
});

test('réponse identique réutilisée : rien de repayé ; jamais pour un portefeuille ni d’un jour sur l’autre', async () => {
  const un = relaisFaux([{ texte: 'Patience.' }]);
  const a = (await un.poser({ texte: AVIS })).x, b = (await un.poser({ texte: 'faut il acheter du nasdaq' })).x;
  assert.deepEqual([b.reponse, b.reprise, b.cout, b.depense, un.appels.length], ['Patience.', true, 0, a.depense, 1]);
  assert.ok(!JSON.stringify(un.m.get('reponses')).includes('Nasdaq ?')); // la question n'est pas gardée
  await un.poser({ texte: 'Et pourquoi ?', historique: [{ q: 'L’or ?', r: 'Un.' }] });
  await un.poser({ texte: 'Et pourquoi ?', historique: [{ q: 'Le risque ?', r: 'Deux.' }] });
  assert.equal(un.appels.length, 3); // même relance, autre conversation
  un.m.get('reponses').jour = '2020-01-01';
  await un.poser({ texte: AVIS });
  assert.equal(un.appels.length, 4);
  const p = { texte: 'Faut-il alléger mon portefeuille ?', partage: true, positions: POSITIONS }, avant = JSON.stringify(un.m.get('reponses'));
  await un.poser(p); await un.poser(p);
  assert.equal(un.appels.length, 6);
  assert.equal(JSON.stringify(un.m.get('reponses')), avant);
});

test('coût affiché ; réécoute du briefing sans IA ; panne réparée retirée des alertes', () => {
  assert.equal(ligneCout({ modele: 'claude-haiku-5-5', cout: 0.00031, depense: 0.012 }), 'Haiku · 0,0003 $ · aujourd’hui 0,0120 $');
  assert.equal(ligneCout({ modele: 'script', cout: 0 }), 'Sans IA · 0,0000 $');
  for (const q of ['Réécoute le briefing', 'Jarvis, relance le brief du matin s’il te plaît', 'Lis-moi le briefing']) assert.equal(cibleOrdre(q), 'briefing', q);
  assert.equal(cibleOrdre('Que dit le briefing ?'), null);
  const al = [{ id: 'panne-trader', panne: true }, { id: 'x' }], sain = { agent: 'trader', sante: { a_la_demande: true, dernier_statut: 'ok' } };
  assert.deepEqual(alertesActuelles(al, [sain]).map((a) => a.id), ['x']);
  assert.equal(alertesActuelles(al, []).length, 2); // santé pas encore lue
  assert.equal(alertesActuelles(al, [{ agent: 'trader', sante: null }]).length, 2); // vraiment en panne
});

test('outils (Sonnet) : lecture d’une rubrique publique, refus d’une privée, page ouverte', async () => {
  const Q = 'Analyse approfondie de la bourse';
  const un = relaisFaux([{ outil: ['lire_rubrique', { rubrique: 'geopolitique' }] }, { texte: 'Deux conflits suivis.' }]);
  const { x } = await un.poser({ texte: Q });
  assert.ok(x.rubriques.includes('geopolitique'));
  assert.deepEqual(un.appels[0].output_config, { effort: 'low' });
  assert.deepEqual(un.appels[0].system[0].cache_control, { type: 'ephemeral' });
  const retour = un.appels[1].messages.at(-1).content[0];
  assert.equal(retour.is_error, false);
  assert.ok(retour.content.includes('"rubrique"'));
  const deux = relaisFaux([{ outil: ['lire_rubrique', { rubrique: 'mes-portefeuilles' }] }, { texte: 'Je ne peux pas.' }]);
  await deux.poser({ texte: Q });
  assert.equal(deux.appels[1].messages.at(-1).content[0].is_error, true);
  const permis = deux.appels[0].tools.find((t) => t.name === 'lire_rubrique').input_schema.properties.rubrique.enum;
  assert.ok(permis.length > 15 && !permis.includes('mes-portefeuilles'));
  const trois = relaisFaux([{ outil: ['ouvrir_page', { rubrique: 'risque' }] }, { texte: 'Voilà la page.' }]);
  const { t } = await trois.poser({ texte: Q, flux: true });
  assert.ok(t.includes('data: {"ouvrir":"risque"}'));
  // Jamais plus de trois appels, et le dernier ne peut plus demander d'outil
  const sans = relaisFaux([{ outil: ['lire_rubrique', { rubrique: 'risque' }] }]);
  await sans.poser({ texte: Q });
  assert.deepEqual(sans.appels.map((a) => a.tool_choice.type), ['auto', 'auto', 'none']);
});

test('plafond : jamais dépassé, même à plusieurs ; ensuite Gemini répond et c’est signalé', async () => {
  const un = relaisFaux([{ texte: 'Oui.' }], { PLAFOND_JOUR: '0.0009' });
  const r = await Promise.all(Array.from({ length: 12 }, (_, i) => un.poser({ texte: `Faut-il acheter du Nasdaq, essai ${i} ?` })));
  const gemini = r.filter((y) => y.x.signal === 'plafond');
  assert.ok(gemini.length > 0 && un.appels.length > 0 && gemini.length + un.appels.length === 12);
  assert.ok(gemini.every((y) => y.x.modele === 'gemini' && y.x.cout === 0));
  assert.ok([...un.m].filter(([k]) => k.startsWith('depense:')).every(([, v]) => v <= 900));
  // Plus assez pour Sonnet : Haiku prend le relais avant Gemini
  const deux = relaisFaux([{ texte: 'Oui.' }], { PLAFOND_JOUR: '0.01' });
  await deux.poser({ texte: 'Analyse approfondie de l’or' });
  assert.deepEqual(deux.appels.map((a) => a.model), ['claude-haiku-5-5']);
  // Sans compteur : Claude n'est pas appelé
  const trois = relaisFaux([{ texte: 'Oui.' }], { MEMOIRE: undefined });
  assert.equal((await trois.poser({ texte: AVIS })).x.signal, 'indisponible');
  assert.equal(trois.appels.length, 0);
});

test('panne : Gemini prend le relais ; refus non facturé, coupure comptée au maximum', async () => {
  const un = relaisFaux([{ statut: 529 }]);
  const { x } = await un.poser({ texte: AVIS });
  assert.deepEqual([x.signal, x.modele, x.depense], ['panne', 'gemini', 0]);
  const deux = relaisFaux([{ texte: 'Le calme règne', coupe: true }]);
  const y = (await deux.poser({ texte: AVIS })).x;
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
  assert.equal(un.appels[0].model, 'claude-haiku-5-5');
  assert.ok(!/Air/.test(JSON.stringify([...un.m])));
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
  await un.poser({ texte: AVIS });
  assert.ok(un.appels[0].system.includes('Je garde mon sang-froid'));
  await un.poser({ texte: 'Ton avis sur l’or ?' });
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
  assert.deepEqual([x.textes, x.modele, x.cout, x.depense], [{ matin: 'Un.', 'piste-1': 'Deux.' }, 'claude-haiku-5-5', 0.00035, 0.00035]);
  assert.ok(!JSON.stringify(appels).includes('PROFIL-PRIVE'));
  // Redemandé : rien de plus à payer ; un sujet dont les faits ont changé n'est pas rendu
  const y = await (await a.demander({ sujets: [sujets[0], { ...sujets[1], faits: ['Nom : Brésil'] }] })).json();
  assert.deepEqual([y.textes, y.depense, appels.length], [{ matin: 'Un.' }, 0.00035, 1]);
  const autre = neuf();
  autre.m.set('briefing', { jour: new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris' }).format(new Date()), textes: { verdict: 'Ancien.' }, faits: {} });
  assert.deepEqual([(await (await autre.demander({ sujets })).json()).textes?.matin, appels.length], ['Un.', 2]); // autre brief : rédigé
  appels.pop();
  // Plafond atteint : aucun appel
  const avant = appels.length, z = await (await neuf('0.000001').demander({ sujets })).json();
  assert.deepEqual([z.textes, z.signal, appels.length], [null, 'plafond', avant]);
  // Refus du serveur : rien compté ; réponse illisible : comptée, non gardée
  reponse = () => Response.json({ type: 'error', error: { type: 'x', message: 'x' } }, { status: 529 });
  const b = neuf();
  assert.deepEqual(await (await b.demander({ sujets })).json(), { textes: null, signal: 'panne', depense: 0, plafond: 0.1 });
  reponse = () => Response.json({ id: 'm', type: 'message', role: 'assistant', model: 'x', content: [{ type: 'text', text: '{"mat' }], stop_reason: 'max_tokens', usage: { input_tokens: 1000, output_tokens: 500 } });
  const t = await (await b.demander({ sujets })).json();
  assert.deepEqual([t.signal, t.depense, b.m.has('briefing')], ['panne', 0.00035, false]);
});

test('briefing : la phrase sur les portefeuilles est ajoutée sur l’appareil, avant le risque', async () => {
  const { ordonner, redactionDe } = await import('../jarvis-logique.js');
  const c = (...t) => ({ cartes: t.map((type) => ({ type })) }), p = { type: 'portefeuilles' }, types = (b) => ordonner(b, p).map((x) => x.type);
  assert.deepEqual(types(c('matin', 'piste', 'risque')), ['matin', 'piste', 'portefeuilles', 'risque']);
  assert.deepEqual(types(c('nasdaq', 'risque')), ['portefeuilles', 'nasdaq', 'risque']);
  assert.deepEqual(types(null), ['portefeuilles']);
  assert.deepEqual(types(c('verdict', 'hier', 'pistes', 'alertes')), ['verdict', 'hier', 'pistes', 'portefeuilles', 'alertes']);
  assert.match(redactionDe({ redaction: 'claude', cartes: [] }), /Claude/);
  assert.match(redactionDe({ redaction: 'règles', ...c('matin') }), /sans IA/);
});
