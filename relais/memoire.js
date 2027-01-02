/* ==========================================================================
   Mémoire privée du relais (Durable Object de Cloudflare, offre gratuite) : hors du dépôt public.
   - dépense Claude du jour (heure de Paris), en millionièmes de dollar : chaque appel RÉSERVE d'abord son coût maximal,
     puis le coût réel remplace la réserve. Le plafond ne peut donc pas être dépassé, même avec deux questions à la fois ;
   - fiche de profil. Aucune question, réponse ni position n'est gardée.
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
    } else if (x.action === 'ecrire') {
      if (x.valeur) await this.stock.put(x.cle, x.valeur); else await this.stock.delete(x.cle);
    } else if (x.action === 'lire') {
      return Response.json({ valeur: (await this.stock.get(x.cle)) ?? null });
    }
    return Response.json({ ok, depense });
  }
}

/** Accès depuis le relais. Sans mémoire, pas de compteur : Claude n'est alors jamais appelé. */
export function memoire(env) {
  if (!env.MEMOIRE) return null;
  const stub = env.MEMOIRE.get(env.MEMOIRE.idFromName('jarvis'));
  const dire = (x) => stub.fetch('https://memoire/', { method: 'POST', body: JSON.stringify(x) }).then((r) => r.json());
  return {
    reserver: (jour, montant, plafond) => dire({ action: 'reserver', jour, montant, plafond }),
    regler: (jour, reserve, reel) => dire({ action: 'regler', jour, reserve, reel }),
    depense: (jour) => dire({ action: 'depense', jour }).then((r) => r.depense),
    lire: (cle) => dire({ action: 'lire', cle }).then((r) => r.valeur),
    ecrire: (cle, valeur) => dire({ action: 'ecrire', cle, valeur }),
  };
}
