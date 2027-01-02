/* ==========================================================================
   Claude pour Jarvis : choix du modèle, coût, outils, réponse en continu. N'écrit rien dans les journaux.
   Noms et tarifs : platform.claude.com/docs (pages « Models overview » et « Pricing »), lus le 02/01/2027.
   ========================================================================== */

import Anthropic from '@anthropic-ai/sdk';
import { demandeReflexion, estPublique } from '../js/menu-index.js';

/** Prix en dollars par million de tokens (donc en millionièmes de dollar par token). Haiku : tarif des demandes de moins de 100 000 tokens. */
export const MODELES_CLAUDE = {
  haiku: { id: 'claude-haiku-5-5', entree: 0.1, ecriture: 0.125, lecture: 0.01, sortie: 0.5, max: 1500 },
  sonnet: { id: 'claude-sonnet-5-6', entree: 2, ecriture: 2.5, lecture: 0.1, sortie: 10, max: 1800 },
};
const TOURS_MAX = 3; // une réponse, plus deux lectures de rubriques au besoin
const CONTEXTE_MAX = 60_000; // caractères

/** Sonnet pour une analyse, une comparaison ou un avis ; Haiku pour le reste. */
export const choisirModele = (question) => (demandeReflexion(question) ? 'sonnet' : 'haiku');

/** Coût réel d'un appel, en millionièmes de dollar. */
export const cout = (m, u) => Math.ceil((u.input_tokens ?? 0) * m.entree + (u.cache_creation_input_tokens ?? 0) * m.ecriture + (u.cache_read_input_tokens ?? 0) * m.lecture + (u.output_tokens ?? 0) * m.sortie);
/** Coût au pire : un token pour 2 caractères (le français en demande environ 3) et la réponse la plus longue possible. */
export const coutMaximal = (m, caracteres) => Math.ceil((caracteres / 2 + 400) * m.ecriture + m.max * m.sortie);

const outils = (index) => [
  { name: 'lire_rubrique', description: 'Lit le résumé public et daté d’une rubrique de l’application. À utiliser seulement si l’information manque dans DONNÉES.', strict: true,
    input_schema: { type: 'object', properties: { rubrique: { type: 'string', enum: index.filter(estPublique).map((r) => r.id) } }, required: ['rubrique'], additionalProperties: false } },
  { name: 'ouvrir_page', description: 'Ouvre une page de l’application sur l’écran de la personne. Seulement si elle demande à voir ou à ouvrir quelque chose.', strict: true,
    input_schema: { type: 'object', properties: { rubrique: { type: 'string', enum: index.filter((r) => r.route).map((r) => r.id) } }, required: ['rubrique'], additionalProperties: false } },
];

/**
 * Répond en continu. Renvoie { texte, modele, cout, depense, lues, arret } ; `arret` : 'plafond' ou 'panne' si Claude n'a pas pu finir.
 * - lire(id) : résumé public d'une rubrique ; surTexte(morceau), surOuvrir(id) ;
 * - portefeuille : [{ nom, poids }] déjà contrôlé, ou null ; fabrique : client de remplacement pour les tests.
 */
export async function demanderClaude(env, { question, historique, contexte, portefeuille, profil, index, consigne, memoire, jour, plafond, modele: voulu }, { lire, surTexte, surOuvrir }, fabrique = (o) => new Anthropic(o)) {
  const client = fabrique({ apiKey: env.ANTHROPIC_API_KEY, maxRetries: 0, timeout: 25_000 });
  const system = [
    // Partie fixe, mise en cache 5 minutes : la suite d'une conversation la relit à prix réduit
    { type: 'text', text: [consigne, `PLAN DE L’APPLICATION :\n${index.map((r) => `- ${r.id} : ${r.nom}, ${r.description}${estPublique(r) ? '' : ' (privé : vous ne pouvez pas le lire)'}`).join('\n')}`, profil ? `FICHE DE PROFIL (ses préférences, à suivre sans la citer) :\n${profil}` : null].filter(Boolean).join('\n\n'), cache_control: { type: 'ephemeral' } },
  ];
  const messages = historique.flatMap((h) => [{ role: 'user', content: h.q }, { role: 'assistant', content: h.r }]);
  messages.push({ role: 'user', content: [
    `DONNÉES (synthèse publique des agents) :\n${contexte}\nFIN DES DONNÉES`,
    portefeuille ? `SES POSITIONS (partagées avec son accord ; poids en % du total, aucun montant) :\n${portefeuille.map((l) => `${l.nom} : ${String(l.poids).replace('.', ',')} %`).join('\n')}` : null,
    `Question : ${question}`].filter(Boolean).join('\n\n') });

  const tools = outils(index), bilan = { texte: '', modele: null, cout: 0, depense: 0, lues: [], arret: null };
  let cle = voulu ?? choisirModele(question);
  for (let tour = 0; tour < TOURS_MAX; tour++) {
    const taille = JSON.stringify([system, messages, tools]).length;
    if (taille > CONTEXTE_MAX * 2) { bilan.arret = 'panne'; return bilan; }
    let reserve = coutMaximal(MODELES_CLAUDE[cle], taille), r = await memoire.reserver(jour, reserve, plafond);
    // Plus assez pour Sonnet : Haiku, vingt fois moins cher, avant d'abandonner (jamais au milieu d'une réponse)
    if (!r.ok && cle === 'sonnet' && tour === 0) { cle = 'haiku'; reserve = coutMaximal(MODELES_CLAUDE[cle], taille); r = await memoire.reserver(jour, reserve, plafond); }
    bilan.depense = r.depense;
    if (!r.ok) { bilan.arret = 'plafond'; return bilan; }
    const m = MODELES_CLAUDE[cle];
    let message, commence = false;
    try {
      const flux = client.messages.stream({
        model: m.id, max_tokens: m.max, system, messages, tools,
        tool_choice: tour === TOURS_MAX - 1 ? { type: 'none' } : { type: 'auto' },
        output_config: { effort: 'low' }, // conversation à voix haute : la rapidité d'abord
      });
      flux.on('streamEvent', () => { commence = true; });
      flux.on('text', (t) => { bilan.texte += t; surTexte(t); });
      message = await flux.finalMessage();
    } catch (e) {
      // Refusé d'emblée par Claude : rien n'est facturé. Coupé en route ou sans réponse : coût inconnu, la réserve entière reste comptée.
      if (!commence && e instanceof Anthropic.APIError && e.status) bilan.depense = (await memoire.regler(jour, reserve, 0)).depense;
      bilan.arret = 'panne';
      return bilan;
    }
    const reel = cout(m, message.usage);
    bilan.cout += reel;
    bilan.modele = m.id;
    bilan.depense = (await memoire.regler(jour, reserve, reel)).depense;
    if (message.stop_reason === 'refusal') { if (!bilan.texte) { bilan.texte = 'Je ne peux pas répondre à cette question.'; surTexte(bilan.texte); } return bilan; }
    if (message.stop_reason !== 'tool_use') { if (!bilan.texte.trim()) bilan.arret = 'panne'; return bilan; }

    messages.push({ role: 'assistant', content: message.content });
    messages.push({ role: 'user', content: await Promise.all(message.content.filter((b) => b.type === 'tool_use').map(async (b) => {
      const resultat = (content, is_error = false) => ({ type: 'tool_result', tool_use_id: b.id, content, is_error });
      const rubrique = index.find((x) => x.id === b.input?.rubrique);
      // Verrou : vérifié ici aussi, quoi que demande l'IA
      if (b.name === 'lire_rubrique') {
        if (!estPublique(rubrique)) return resultat('Rubrique privée ou inconnue : lecture refusée.', true);
        const d = await lire(rubrique);
        if (!d) return resultat('Donnée absente : le dire, ne rien inventer.');
        bilan.lues.push(rubrique.id);
        return resultat(JSON.stringify(d));
      }
      if (b.name === 'ouvrir_page' && rubrique?.route) { surOuvrir(rubrique.id); return resultat(`Page « ${rubrique.nom} » ouverte à l’écran.`); }
      return resultat('Demande impossible.', true);
    })) });
    if (bilan.texte && !/\s$/.test(bilan.texte)) { bilan.texte += ' '; surTexte(' '); }
  }
  return bilan;
}
