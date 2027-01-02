/* ==========================================================================
   Mémoire privée du relais (Durable Object de Cloudflare, offre gratuite) : hors du dépôt public.
   - dépense Claude du jour (heure de Paris), en millionièmes de dollar : chaque appel RÉSERVE d'abord son coût maximal,
     puis le coût réel remplace la réserve. Le plafond ne peut donc pas être dépassé, même avec deux questions à la fois ;
   - détail du jour et de la veille : nombre d'appels, tokens et coût par usage (aucun contenu) ;
   - réponses PUBLIQUES du jour, sous une empreinte illisible, pour ne pas payer deux fois la même ; effacées le lendemain ;
   - fiche de profil. Aucune question ni position n'est gardée, ni aucune réponse sur un portefeuille.
   ========================================================================== */

export const jourParis = (d = new Date()) => d.toLocaleDateString('sv-SE', { timeZone: 'Europe/Paris' });

export class Memoire {
  constructor(etat) { this.stock = etat.storage; }

  async fetch(requete) {
    const x = await requete.json(), cle = `depense:${x.jour}`;
    let depense = x.jour ? (await this.stock.get(cle)) ?? 0 : 0, ok = true;
    if (x.action === 'reserver') {
      ok = depense + x.montant <= x.plafond;
      if (ok) await this.stock.put(cle, depense += x.montant);
    } else if (x.action === 'regler') {
      await this.stock.put(cle, depense = Math.max(0, depense - x.reserve + x.reel));
      if (x.usage) await this.compter(x.jour, x.usage, x.reel);
    } else if (x.action === 'noter') {
      await this.compter(x.jour, x.usage, 0);
    } else if (x.action === 'ecrire') {
      if (x.valeur) await this.stock.put(x.cle, x.valeur); else await this.stock.delete(x.cle);
    } else if (x.action === 'lire') {
      return Response.json({ valeur: (await this.stock.get(x.cle)) ?? null });
    }
    return Response.json({ ok, depense });
  }

  /** usage : { nom, entree, sortie } ; seuls des compteurs sont gardés. */
  async compter(jour, { nom, entree = 0, sortie = 0 }, cout) {
    let u = await this.stock.get('usage');
    if (u?.jour !== jour) u = { jour, lignes: {}, veille: u ? { jour: u.jour, lignes: u.lignes } : null };
    const l = (u.lignes[nom] ??= { n: 0, entree: 0, sortie: 0, cout: 0 });
    l.n += 1; l.entree += entree; l.sortie += sortie; l.cout += cout;
    await this.stock.put('usage', u);
  }
}

/** Accès depuis le relais. Sans mémoire, pas de compteur : Claude n'est alors jamais appelé. */
export function memoire(env) {
  if (!env.MEMOIRE) return null;
  const stub = env.MEMOIRE.get(env.MEMOIRE.idFromName('jarvis'));
  const dire = (x) => stub.fetch('https://memoire/', { method: 'POST', body: JSON.stringify(x) }).then((r) => r.json());
  return {
    reserver: (jour, montant, plafond) => dire({ action: 'reserver', jour, montant, plafond }),
    regler: (jour, reserve, reel, usage) => dire({ action: 'regler', jour, reserve, reel, usage }),
    noter: (jour, nom) => dire({ action: 'noter', jour, usage: { nom } }),
    depense: (jour) => dire({ action: 'depense', jour }).then((r) => r.depense),
    lire: (cle) => dire({ action: 'lire', cle }).then((r) => r.valeur),
    ecrire: (cle, valeur) => dire({ action: 'ecrire', cle, valeur }),
  };
}
