/* Brief du matin, version écrite (#/brief) : toutes les parties, avec dates et sources (data/jarvis_matin.json, brief/dernier.md ; agents/jarvis/matin.py).
   Les positions touchées, la copie avec les poids et les avis « Utile / Pas utile » restent sur l'appareil : rien n'est envoyé. */
import { el } from './outils.js';
import { lireEtat, chargerSeriesPubliques } from './portefeuilles-donnees.js';
import { lirePreference, memoriserPreference } from './interface.js';
import { symboleLigne } from './portefeuilles-analyse.js';
import { enrichies, positionsEnPourcent } from './jarvis-prive.js';

const CLE_AVIS = 'salle-controle:brief-avis', JOURS_AVIS = 90;
let donnees, promesse = null, luA = 0, ecrit = null;

export const briefCharge = () => donnees;

export function chargerBrief() {
  if (!promesse || Date.now() - luA > 5 * 60 * 1000) {
    luA = Date.now();
    fetch('brief/dernier.md', { cache: 'no-cache' }).then((r) => (r.ok ? r.text() : null)).then((t) => { ecrit = t; }).catch(() => {}); // prêt avant le toucher : l'iPhone refuse une copie tardive
    promesse = fetch('data/jarvis_matin.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null)).then((j) => (j?.donnees?.parties ? j.donnees : null)).catch(() => null)
      .then((x) => { donnees = x ?? donnees ?? null; if (!x) promesse = null; return donnees; });
  }
  return promesse;
}

/** Positions détenues citées dans le brief : [{ nom, partie, texte }]. `lignes` : lignes enrichies de l'appareil. */
export function positionsTouchees(lignes, parties) {
  const res = [], cites = (parties ?? []).flatMap((p) => p.lignes.filter((l) => l.symbole).map((l) => ({ ...l, partie: p.titre })));
  for (const nom of new Set((lignes ?? []).map((x) => x.ligne.nom))) {
    const miennes = lignes.filter((x) => x.ligne.nom === nom);
    const symboles = new Set(miennes.flatMap((x) => [symboleLigne(x.ligne), x.entreprise?.ticker, x.profil?.entreprise?.ticker]).filter(Boolean).map((s) => s.toUpperCase()));
    const vus = new Set();
    for (const l of cites) if (symboles.has(l.symbole.toUpperCase()) && !vus.has(l.partie)) { vus.add(l.partie); res.push({ nom, partie: l.partie, texte: l.texte || l.titre }); }
  }
  return res;
}

/** Phrase lue à la suite des portefeuilles ; aucun montant. */
export const phraseTouchees = (t) => {
  const noms = [...new Set(t.map((x) => x.nom))];
  return noms.length ? `Le brief cite ${noms.length > 1 ? `${noms.length} de vos positions` : 'une de vos positions'} : ${noms.slice(0, 3).join(', ')}.` : 'Aucune de vos positions n’est citée dans le brief.';
};

/** Texte à coller dans Claude ; les poids n'y sont que si la case est cochée, jamais de montant. */
export function pourClaude(texte, positions = null) {
  return ['Voici mon brief du matin. Dis-moi ce qui compte vraiment, ce qui te paraît fragile, et ce que tu vérifierais.', texte.trim(),
    positions?.length ? `## Mes positions, en % du total\n\n${positions.map((p) => `- ${p.nom} : ${Number(p.poids).toFixed(1).replace('.', ',')} %`).join('\n')}` : null].filter(Boolean).join('\n\n');
}

export function lireAvis() {
  try { return JSON.parse(lirePreference(CLE_AVIS, '{}')) ?? {}; } catch { return {}; }
}

/** Avis d'un jour : { partie: 1 | -1 } ; retoucher le même bouton l'efface. Les 90 derniers jours sont gardés. */
export function noterAvis(avis, date, partie, valeur) {
  const jour = { ...(avis[date] ?? {}) };
  if (jour[partie] === valeur) delete jour[partie]; else jour[partie] = valeur;
  return Object.fromEntries(Object.entries({ ...avis, [date]: jour }).sort(([a], [b]) => a.localeCompare(b)).slice(-JOURS_AVIS));
}

const jourFr = (d) => String(d).slice(0, 10).split('-').reverse().join('/');

function boutonsAvis(date, partie) {
  const zone = el('div', { class: 'br-avis', role: 'group', 'aria-label': 'Cette partie vous est-elle utile ?' });
  const rendre = () => {
    const a = lireAvis()[date]?.[partie];
    zone.replaceChildren(...[[1, 'Utile'], [-1, 'Pas utile']].map(([v, t]) => el('button', { type: 'button', class: a === v ? 'est-actif' : '', 'aria-pressed': String(a === v), onclick: () => { memoriserPreference(CLE_AVIS, JSON.stringify(noterAvis(lireAvis(), date, partie, v))); rendre(); } }, t)));
  };
  rendre();
  return zone;
}

function dessinerLigne(l, nav) {
  const source = [l.source, l.date ? `données du ${jourFr(l.date)}` : null].filter(Boolean).join(' · ');
  const nom = l.route && nav ? el('button', { class: 'lien', type: 'button', onclick: () => nav.ouvrir(l.route) }, l.titre) : el('strong', {}, l.titre);
  return el('li', {}, nom, l.texte ? el('p', {}, l.texte) : null,
    l.details.length || source ? el('details', {}, el('summary', {}, l.details.length ? 'Détail et source' : 'Source'), l.details.length ? el('ul', {}, l.details.map((d) => el('li', {}, d))) : null,
      source || l.url ? el('p', { class: 'br-source' }, /^https:\/\//.test(l.url ?? '') ? el('a', { href: l.url, target: '_blank', rel: 'noopener noreferrer' }, `${source || 'Source'} ↗`) : source) : null) : null);
}

/** `nav` : { ouvrir(route), ecouter(), publics() }. */
export function ecranBrief(b, nav) {
  const entete = el('header', {}, el('div', { class: 'fiche-surtitre' }, 'Jarvis'), el('h2', { class: 'fiche-titre' }, b?.titre_jour ? `Brief du ${b.titre_jour}` : 'Brief du matin'));
  if (b === undefined) return [entete, el('p', { class: 'sante-ligne' }, 'Chargement…')];
  if (!b) return [entete, el('p', { class: 'sante-ligne' }, 'Pas encore de brief : le prochain sera prêt un matin de semaine à 7 h 30, ou samedi matin pour le bilan.')];
  const ancien = (Date.now() - Date.parse(b.date)) / 86400000 > 3.5;
  const etat = el('p', { class: 'br-etat', role: 'status' }), coche = el('input', { type: 'checkbox' });
  let positions = null;
  coche.addEventListener('change', async () => {
    positions = null;
    if (!coche.checked) { etat.textContent = ''; return; }
    try {
      const [e, series] = await Promise.all([lireEtat(), chargerSeriesPubliques()]);
      positions = positionsEnPourcent(e, { ...nav.publics(), series });
    } catch { /* stockage illisible */ }
    if (!positions?.length) { coche.checked = false; etat.textContent = 'Aucune position avec une valeur connue sur cet appareil.'; } else etat.textContent = `${positions.length} position${positions.length > 1 ? 's' : ''} sera copiée avec son poids, sans montant.`.replace(/^(\d+) positions sera copiée avec son/, '$1 positions seront copiées avec leur');
  });
  const copier = () => {
    const texte = ecrit ?? b.parties.map((p) => `## ${p.titre}\n\n${p.lignes.map((l) => `- ${l.titre}${l.texte ? ` : ${l.texte}` : ''}`).join('\n')}`).join('\n\n');
    navigator.clipboard.writeText(pourClaude(texte, coche.checked ? positions : null)).then(() => { etat.textContent = 'Copié : collez-le dans Claude.'; }, () => { etat.textContent = 'Copie refusée par le navigateur.'; });
  };
  const touchees = el('div', {});
  Promise.all([lireEtat(), chargerSeriesPubliques()]).then(([e, series]) => {
    if (!e?.portefeuilles?.some((p) => p.lignes?.length)) return;
    const t = positionsTouchees(enrichies(e, { ...nav.publics(), series }).lignes, b.parties);
    touchees.append(el('section', { class: 'carte br-partie' }, el('h3', {}, 'Mes positions touchées'), t.length ? el('ul', {}, t.map((x) => el('li', {}, el('strong', {}, x.nom), el('p', {}, `${x.partie} : ${x.texte}`)))) : el('p', {}, phraseTouchees(t)), el('p', { class: 'br-source' }, 'Calculé sur cet appareil, rien n’est envoyé.')));
  }).catch(() => {});
  const partie = (p) => el('section', { class: `carte br-partie br-partie--${p.id}` }, el('h3', {}, p.titre), el('ul', {}, p.lignes.map((l) => dessinerLigne(l, nav))), boutonsAvis(b.date, p.id));
  const rang = b.parties.findIndex((p) => p.id === 'alertes');
  return [entete,
    ancien ? el('p', { class: 'br-ancien' }, `Attention : ce brief date du ${jourFr(b.date)}.`) : null,
    el('div', { class: 'br-actions' }, el('button', { class: 'bouton bouton--accent', type: 'button', onclick: () => nav.ecouter() }, '▶ Écouter'), el('button', { class: 'bouton', type: 'button', onclick: copier }, 'Copier pour Claude')),
    el('label', { class: 'br-poids' }, coche, 'Ajouter le poids de mes positions'), etat,
    ...b.parties.slice(0, rang < 0 ? undefined : rang).map(partie), touchees, ...(rang < 0 ? [] : b.parties.slice(rang).map(partie)),
    el('p', { class: 'br-source' }, `Écrit le ${jourFr(b.date)} à ${b.heure}. `, el('a', { href: 'brief/dernier.md', target: '_blank', rel: 'noopener' }, 'Version texte'))].filter(Boolean);
}
