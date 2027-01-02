/* Entrée du relais. Cloudflare n'accepte ici que le service et sa mémoire : aucune autre valeur exportée. */

import { GEMINI, MESSAGES, traiter } from './worker.js';

export { Memoire } from './memoire.js';
export default { fetch: (requete, env, ctx) => traiter(requete, env, GEMINI, { attendre: (p) => ctx.waitUntil(p) }).catch(() => new Response(JSON.stringify({ erreur: MESSAGES[502] }), { status: 502, headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': env.ORIGINE } })) };
