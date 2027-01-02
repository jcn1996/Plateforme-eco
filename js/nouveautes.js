/* ==========================================================================
   « Quoi de neuf ? » : ce qui a changé depuis la dernière visite (sans affichage, testé avec node --test).
   Un instantané des données publiques des agents est gardé sur l'appareil, puis comparé au suivant.
   Aucune donnée de portefeuille réel. Une donnée absente d'un côté ou de l'autre n'est pas comparée.
   ========================================================================== */

import { variation } from './outils.js';
import { nomCourt } from './panneaux-logique.js';

const PAUSE_MS = 30 * 60e3; // au-delà de 30 minutes sans ouvrir l'appli, c'est une nouvelle visite
const MAX = 3;
const SEUIL_BOURSE = 2; // en %
const TITRES = { marches: 'Marchés', risque: 'Risque', macro: 'Économie', geopolitique: 'Géopolitique', matieres: 'Matières premières', trader: 'Trader démo', entreprises: 'Entreprises', pays: 'Pays', inities: 'Dirigeants', anticipation: 'Point d’entrée', alternatives: 'Activité réelle', backtest: 'Backtest' };

const noms = (liste, cle) => (Array.isArray(liste) ? Object.fromEntries(liste.map((x) => [x[cle], x.nom])) : null);

/** Ce qui est comparé d'une visite à l'autre (null : donnée pas lue). `agents` : nœuds du réseau. */
export function instantane(sources, agents = []) {
  const s = (f) => sources[`data/${f}.json`];
  const m = s('risque')?.mondial, zone = s('macro')?.cycle?.zones?.[0], lignes = s('chef')?.liste?.lignes;
  const sp = Array.isArray(s('marches')) ? s('marches').find((x) => x.symbole === '^GSPC') : null;
  const grave = (s('geopolitique')?.evenements ?? []).filter((e) => e.gravite >= 5)[0];
  const connus = agents.filter((a) => a.etat);
  return {
    palier: m?.palier ? { nom: m.palier, date: m.date_donnees } : null,
    phase: zone?.phase ?? null,
    liste: noms(lignes, 'id'),
    categories: Array.isArray(lignes) ? Object.fromEntries(lignes.map((l) => [l.id, l.categorie])) : null,
    forts: noms(s('signaux_forts')?.lignes, 'cle'),
    anticipation: noms(s('anticipation')?.retenus, 'cle'),
    sp: sp?.valeur > 0 ? { valeur: sp.valeur, date: String(sp.heure ?? '').slice(0, 10) } : null,
    evenement: s('geopolitique') ? { id: grave?.id ?? null, titre: grave?.titre ?? '' } : null,
    faits: s('pertinence')?.faits ? Object.fromEntries(s('pertinence').faits.map((f) => [f.id, { agent: f.agent, texte: f.texte, note: f.note, date: f.date, fin: f.perime_le, neuf: f.criteres.nouveaute.points > 0 }])) : null,
    pannes: connus.length ? Object.fromEntries(connus.filter((a) => a.etat === 'panne').map((a) => [a.cle, a.nom])) : null,
  };
}

/** Visite en cours : `base` est l'état vu à la visite précédente (null à la première). */
export function visite(memo, maintenant, t) {
  const nouvelle = !memo?.vu || t - memo.vu > PAUSE_MS;
  const base = nouvelle ? memo?.courant ?? null : memo.base ?? null;
  // Une donnée illisible aujourd'hui ne fait pas oublier celle de la fois précédente
  const courant = Object.fromEntries(Object.entries(maintenant).map(([k, v]) => [k, v ?? memo?.courant?.[k] ?? null]));
  return { base, courant, vu: t };
}

const citer = (l) => (l.length === 1 ? nomCourt(l[0]) : `${nomCourt(l[0])} et ${l.length - 1} autre${l.length > 2 ? 's' : ''}`);

/**
 * Trois changements au plus : { agent, titre, texte, date }. `jour` : AAAA-MM-JJ.
 * Informations notées par agents/jarvis/pertinence.py : les mieux notées d'abord, une par agent ; une panne garde toujours sa place.
 * Sans ces notes (première visite après la mise à jour, fichier absent) : ordre fixe ci-dessous.
 */
export function comparer(avant, apres, jour = '') {
  if (!avant) return [];
  const r = [];
  const deux = (k) => avant[k] != null && apres[k] != null;
  const ajouts = (k) => (deux(k) ? Object.entries(apres[k]).filter(([id]) => !(id in avant[k])).map(([id, nom]) => ({ id, nom })) : []);
  const retraits = (k) => (deux(k) ? Object.entries(avant[k]).filter(([id]) => !(id in apres[k])).map(([id, nom]) => ({ id, nom })) : []);
  const agentListe = (l, e) => ({ matieres: 'matieres', pays: 'pays' })[e.categories?.[l[0].id]] ?? 'entreprises';

  if (deux('palier') && avant.palier.nom !== apres.palier.nom) r.push({ agent: 'risque', titre: 'Risque', texte: `Le risque passe de ${avant.palier.nom} à ${apres.palier.nom}.`, date: apres.palier.date });
  const pannes = ajouts('pannes');
  if (pannes.length) r.push({ agent: pannes[0].id, titre: 'Panne', texte: pannes.length > 1 ? `${pannes.length} agents sont tombés en panne.` : `L’agent ${pannes[0].nom} est en panne.` });
  if (deux('faits')) {
    const panne = r.filter((x) => x.titre === 'Panne'), vus = new Set();
    const neufs = Object.entries(apres.faits).filter(([id, f]) => !(id in avant.faits) && f.neuf && f.fin >= jour).map(([, f]) => f).sort((a, b) => b.note - a.note).filter((f) => !vus.has(f.agent) && vus.add(f.agent));
    return [...neufs.slice(0, MAX - panne.length).map((f) => ({ agent: f.agent, titre: TITRES[f.agent] ?? '', texte: f.texte, date: f.date })), ...panne];
  }
  const entrees = ajouts('liste'), sorties = retraits('liste');
  if (entrees.length) r.push({ agent: agentListe(entrees, apres), titre: 'Liste d’investissement', texte: `Dans la liste : ${citer(entrees.map((x) => x.nom))}.` });
  if (sorties.length) r.push({ agent: agentListe(sorties, avant), titre: 'Liste d’investissement', texte: `Sortie de la liste : ${citer(sorties.map((x) => x.nom))}.` });
  const forts = ajouts('forts');
  if (forts.length) r.push({ agent: 'entreprises', titre: 'Signal d’achat fort', texte: `Nouveau signal d’achat fort : ${citer(forts.map((x) => x.nom))}.` });
  if (deux('sp') && avant.sp.date !== apres.sp.date) {
    const v = (apres.sp.valeur / avant.sp.valeur - 1) * 100;
    if (Math.abs(v) >= SEUIL_BOURSE) r.push({ agent: 'marches', titre: 'S&P 500', texte: `Le S&P 500 a fait ${variation(v, 1)}.`, date: apres.sp.date });
  }
  if (deux('phase') && avant.phase !== apres.phase) r.push({ agent: 'macro', titre: 'Économie américaine', texte: `L’économie américaine passe en phase ${apres.phase.toLowerCase()}.` });
  if (deux('evenement') && apres.evenement.id && avant.evenement.id !== apres.evenement.id) r.push({ agent: 'geopolitique', titre: 'Géopolitique', texte: `${apres.evenement.titre}.` });
  const cas = ajouts('anticipation');
  if (cas.length) r.push({ agent: 'anticipation', titre: 'Point d’entrée', texte: `Nouveau point d’entrée : ${citer(cas.map((x) => x.nom))}.` });
  const reparees = retraits('pannes');
  if (reparees.length) r.push({ agent: reparees[0].id, titre: 'Panne réparée', texte: reparees.length > 1 ? `${reparees.length} agents sont réparés.` : `L’agent ${reparees[0].nom} est réparé.` });
  return r.slice(0, MAX);
}
