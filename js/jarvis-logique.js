/* ==========================================================================
   Jarvis : logique sans affichage (testée avec node --test).
   - carte « Mes portefeuilles », calculée sur l'appareil : elle n'est ni écrite, ni envoyée ;
   - ordre du briefing : les cartes de data/jarvis_matin.json, avec la phrase sur les portefeuilles avant le risque du jour ;
   - préparation du texte pour la voix (signes, abréviations) ;
   - choix de la voix française ; lecteur phrase par phrase (voix, ou minuterie sans voix).
   ========================================================================== */

import { construireReferences, enrichir, performance } from './portefeuilles-analyse.js';
import { variation, euros } from './outils.js';
import { sousTitres } from './jarvis-audio.js';

const MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
export function jourLong(iso) {
  const [a, m, j] = String(iso).slice(0, 10).split('-').map(Number);
  return `${j === 1 ? '1er' : j} ${MOIS[m - 1]} ${a}`;
}

/* ------------------------------------------------------------------ portefeuilles (sur l'appareil) */

const carteSimple = (voix, disponible) => ({
  id: 'portefeuilles', type: 'portefeuilles', agent: 'chef', titre: 'Mes portefeuilles', voix: [voix], faits: [],
  date_donnee: null, source: 'Calcul sur cet appareil', route: { type: 'mes-portefeuilles' }, disponible, prive: true,
});

/**
 * Carte des portefeuilles réels. La voix ne dit que des pourcentages ; les montants sont seulement affichés.
 * - etat : contenu d'IndexedDB (js/portefeuilles-donnees.js) ; publics : { entreprises, pays, chef, series }.
 * Aucune requête par titre n'est faite ici : elle révélerait les sociétés détenues.
 */
export function cartePortefeuilles(etat, { entreprises = [], pays = [], chef = null, series = {} } = {}) {
  const pfs = (etat?.portefeuilles ?? []).filter((p) => p.lignes?.length);
  if (!pfs.length) return carteSimple('Aucun portefeuille enregistré sur cet appareil.', false);
  const toutes = { ...series, ...(etat.series_synchro ?? {}) };
  const fx = toutes['EURUSD=X'];
  const refs = construireReferences({ entreprises, pays, chef, series: toutes, eurusd: fx?.length ? fx[fx.length - 1][1] : null });
  const calculs = pfs.map((p) => {
    const e = enrichir(p.lignes, refs);
    return { p, e, perf: performance(e, refs, p.reference, p.historique ?? []) };
  });
  const total = calculs.reduce((s, c) => s + c.e.total, 0);
  const lignes = calculs.flatMap((c) => c.e.lignes);
  const sansValeur = lignes.filter((x) => x.valeur == null).length;
  if (!(total > 0)) return carteSimple('Portefeuilles : aucune valeur connue pour vos lignes.', false);

  // Plus-value latente : sur les seules lignes dont le prix de revient est connu
  const avec = lignes.filter((x) => x.cout != null && x.valeur != null);
  const cout = avec.reduce((s, x) => s + x.cout, 0);
  const gain = avec.reduce((s, x) => s + x.valeur, 0) - cout;
  const gainPct = cout > 0 ? (gain / cout) * 100 : null;
  const couverture = (avec.reduce((s, x) => s + x.valeur, 0) / total) * 100;
  const dates = lignes.filter((x) => x.valeur != null).map(dateValeur).filter(Boolean).sort();
  const sansDate = lignes.filter((x) => x.valeur != null).length - dates.length;

  const voix = [gainPct == null
    ? 'Portefeuilles : plus-value non calculable, les prix de revient manquent.'
    : `Vos portefeuilles sont à ${variation(gainPct, 1)} par rapport au prix d'achat${couverture < 99 ? `, calcul sur ${Math.round(couverture)} % de leur valeur` : ''}.`];
  const faits = [
    { libelle: 'Valeur totale', texte: euros(total) },
    { libelle: 'Plus-value latente', texte: gainPct == null ? 'non calculable' : `${gain >= 0 ? '+' : '−'}${euros(Math.abs(gain))} (${variation(gainPct, 1)})` },
    ...calculs.map(({ p, e, perf }) => ({
      libelle: p.nom,
      texte: [euros(e.total), perf.depuis_import != null ? `${variation(perf.depuis_import, 1)} depuis le ${jourLong(perf.date_import)}` : null].filter(Boolean).join(' · '),
    })),
  ];
  if (sansValeur) faits.push({ libelle: 'À compléter', texte: `${sansValeur} ligne${sansValeur > 1 ? 's' : ''} sans valeur connue, non comptée${sansValeur > 1 ? 's' : ''}` });
  if (dates.length && dates[0] !== dates[dates.length - 1]) faits.push({ libelle: 'Valeurs datées', texte: `du ${jourLong(dates[0])} au ${jourLong(dates[dates.length - 1])}` });
  if (sansDate) faits.push({ libelle: 'Sans date', texte: `${sansDate} ligne${sansDate > 1 ? 's' : ''} sans date de valeur` });
  // Date de la carte : la valeur la plus ancienne (prudence)
  return { ...carteSimple('', true), voix, faits, date_donnee: dates[0] ?? null };
}

/** Date de la valeur retenue pour une ligne : celle du cours public, sinon celle du courtier. */
function dateValeur(x) {
  const m = /cours du (\d{4}-\d{2}-\d{2})/.exec(x.sourceValeur ?? '');
  return m ? m[1] : /prix de revient/.test(x.sourceValeur ?? '') ? null : x.ligne.date_valeur?.slice(0, 10) ?? null;
}

/* ------------------------------------------------------------------ texte et voix */

/** Texte prêt à être lu : signes et abréviations en toutes lettres (le sous-titre garde le texte d'origine). */
export function pourVoix(texte) {
  return String(texte)
    .replace(/[\u202f\u00a0]/g, ' ')
    .replace(/(\d) (?=\d{3}(?!\d))/g, '$1')         // 27 264 → 27264 : lu comme un seul nombre
    .replace(/[−-](?=\d)/g, 'moins ')
    .replace(/\+(?=\d)/g, 'plus ')
    .replace(/(\d)\/(?=\d)/g, '$1 sur ')
    .replace(/%/g, ' pour cent')
    .replace(/, Inc\.|, Corp\.| Inc\.?(?= :)| Corporation| Incorporated/g, '')
    .replace(/[«»"]/g, '')
    .replace(/\s*\(([^)]*)\)/g, ', $1')
    .replace(/\s+:/g, ' :')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

/**
 * Voix française à utiliser (null : aucune). `locale` : seulement une voix calculée sur l'appareil
 * (exigée pour les portefeuilles : certaines voix envoient le texte à un serveur).
 */
export function choisirVoix(voix, { locale = false } = {}) {
  const note = (v) => (v.localService ? 4 : 0) + (/^fr[-_]FR/i.test(v.lang) ? 2 : 0) + (/premium|enhanced|amélior/i.test(`${v.name} ${v.voiceURI}`) ? 1 : 0);
  return [...(voix ?? [])].filter((v) => /^fr\b|^fr_/i.test(v.lang) && (!locale || v.localService === true)).sort((a, b) => note(b) - note(a))[0] ?? null;
}

/** Briefing du matin : la phrase sur les portefeuilles, calculée ici, se place juste avant le risque du jour ; ancienne synthèse : en tête. */
export function ordonner(briefing, portefeuilles) {
  const cartes = briefing?.cartes ?? [], apres = cartes.findIndex((c) => c.type === 'pistes' || c.type === 'performance');
  if (apres >= 0) return [...cartes.slice(0, apres + 1), portefeuilles, ...cartes.slice(apres + 1)];
  const i = cartes.findIndex((c) => c.type === 'matin') < 0 ? 0 : cartes.findIndex((c) => c.type === 'risque');
  return i < 0 ? [...cartes, portefeuilles] : [...cartes.slice(0, i), portefeuilles, ...cartes.slice(i)];
}

/** Qui a écrit le briefing. */
export const redactionDe = (b) => (b?.redaction === 'claude' ? 'Écrit par Claude ce jour-là, chiffres vérifiés par script.' : (b?.parties || b?.cartes?.some((c) => c.type === 'matin')) ? 'Écrit sans IA ce jour-là.' : '');

/** Suite des phrases du briefing : [{ carte (rang), texte, prive }] ; une carte enregistrée (`son`) est jouée d'un seul tenant. */
export function phrases(cartes, enregistre = () => false) {
  return cartes.flatMap((c, i) => !c.prive && enregistre(c.voix.join(' ')) ? [{ carte: i, texte: c.voix.join(' '), prive: false, son: true }] : c.voix.map((texte) => ({ carte: i, texte, prive: Boolean(c.prive) })));
}

/** iPhone, iPad, Mac : la synthèse vocale de Safari est toujours faite sur l'appareil. */
export const voixToujoursLocale = (nav = globalThis.navigator) => /iPhone|iPad|iPod|Macintosh/.test(nav?.userAgent ?? '') && /Apple/.test(nav?.vendor ?? '');

/** Petit son muet (WAV, 1 s) : joué en boucle pendant le briefing, il place l'iPhone en mode « lecture ». */
export function sonMuet() {
  const n = 8000, o = new Uint8Array(44 + n).fill(128), v = new DataView(o.buffer);
  const texte = (p, t) => [...t].forEach((c, i) => { o[p + i] = c.charCodeAt(0); });
  texte(0, 'RIFF'); v.setUint32(4, 36 + n, true); texte(8, 'WAVEfmt '); v.setUint32(16, 16, true);
  v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, 8000, true); v.setUint32(28, 8000, true);
  v.setUint16(32, 1, true); v.setUint16(34, 8, true); texte(36, 'data'); v.setUint32(40, n, true);
  return o;
}

/** Temps de lecture d'une phrase sans voix (ms). */
export const dureeLecture = (texte) => Math.max(1800, texte.split(/\s+/).length * 400);

/**
 * Lecteur : enchaîne les phrases. La première est prononcée dans le geste de l'utilisateur (exigé par l'iPhone).
 * surPhrase(phrase), surFin(raison : 'fini' | 'arret'), surMuet(phrase) si une phrase n'a pas pu être lue à voix haute.
 * Si la voix ne démarre pas (iPhone : appel perdu après une annulation), un second essai est fait avant de passer en lecture muette.
 */
export class Lecteur {
  constructor({ synthese = globalThis.speechSynthesis, Enonce = globalThis.SpeechSynthesisUtterance, surPhrase = () => {}, surFin = () => {}, surMuet = () => {}, voixJarvis = null, toujoursLocale = voixToujoursLocale(), delaiDepart = 2500 } = {}) {
    Object.assign(this, { synthese: synthese && Enonce ? synthese : null, Enonce, surPhrase, surFin, surMuet, voixJarvis, toujoursLocale, delaiDepart });
    this.actif = false;
    this.jeton = 0;
    this.file = [];
  }

  demarrer(liste) {
    this.arreter();
    this.actif = true;
    this.file = [...liste];
    this.#deverrouiller();
    this.#suivante();
  }

  /** Ajoute la suite (le calcul des portefeuilles se termine pendant la phrase d'introduction). */
  completer(liste) { this.file.push(...liste); this.attente = false; if (this.actif && this.libre) this.#suivante(); }

  /** Tant que la suite n'est pas prête, la fin de la file n'est pas la fin du briefing. */
  attendreSuite() { this.attente = true; }

  arreter() {
    if (!this.actif) return;
    this.#couper();
    this.actif = false;
    this.attente = false;
    this.surFin('arret');
  }

  /** Passe à la première phrase de la carte suivante. */
  passer() {
    if (!this.actif) return;
    const c = this.courante?.carte;
    while (this.file.length && this.file[0].carte === c) this.file.shift();
    this.#couper();
    this.#suivante();
  }

  /** « Développe » : remplace la fin de la carte en cours par son détail. Renvoie false s'il n'y en a pas. */
  developper(textes) {
    const c = this.courante?.carte;
    if (!this.actif || !textes?.length || c == null || c < 0) return false;
    while (this.file.length && this.file[0].carte === c) this.file.shift();
    this.#couper();
    this.file.unshift(...textes.map((texte) => ({ carte: c, texte, prive: false, son: Boolean(this.voixJarvis?.a?.(texte)) })));
    this.#suivante();
    return true;
  }

  #couper() {
    this.jeton++;
    clearTimeout(this.minuteur);
    clearTimeout(this.veille);
    this.enonce = null;
    this.synthese?.cancel();
    this.voixJarvis?.couper();
  }

  /** Dans le geste : autorise la voix du téléphone pour la suite, même si la première phrase est un enregistrement (iPhone). */
  #deverrouiller() {
    if (!this.synthese || (this.file.length && !this.file[0].son)) return;
    const u = new this.Enonce(' ');
    u.volume = 0;
    u.lang = 'fr-FR';
    this.synthese.speak(u);
  }

  #suivante() {
    this.libre = false;
    const p = this.file.shift();
    if (!p) {
      if (this.attente) { this.libre = true; return; }
      this.actif = false;
      this.surFin('fini');
      return;
    }
    this.courante = p;
    const jeton = ++this.jeton;
    const continuer = () => { if (jeton !== this.jeton || !this.actif) return; clearTimeout(this.minuteur); clearTimeout(this.veille); this.enonce = null; this.#suivante(); };
    if (p.son) {
      // Enregistrement de Jarvis ; s'il ne démarre pas ou reste bloqué, la voix du téléphone lit les mêmes phrases
      const secours = () => {
        if (jeton !== this.jeton || !this.actif) return;
        this.voixJarvis?.couper();
        this.file.unshift(...sousTitres(p.texte, 1).map((x) => ({ carte: p.carte, texte: x.texte, prive: false })));
        this.#suivante();
      };
      const lance = this.voixJarvis?.jouer(p.texte, { surLigne: (texte) => this.surPhrase({ ...p, texte }), surFin: continuer, surEchec: secours });
      if (!lance) secours();
      else this.veille = setTimeout(() => { if (this.voixJarvis.avance < 0.2) secours(); }, this.delaiDepart);
      return;
    }
    this.surPhrase(p);
    const muet = () => { this.surMuet(p); clearTimeout(this.minuteur); this.minuteur = setTimeout(continuer, dureeLecture(p.texte)); };
    const liste = this.synthese?.getVoices() ?? [];
    const prive = p.prive && !this.toujoursLocale;
    const voix = choisirVoix(liste, { locale: prive });
    // Liste encore vide au premier appel (iPhone) : voix par défaut en français, sauf pour une phrase privée
    if (!this.synthese || (!voix && (prive || liste.length))) { muet(); return; }
    const parler = (essai) => {
      let parti = false;
      const u = new this.Enonce(pourVoix(p.texte));
      const courant = () => jeton === this.jeton && this.actif && this.enonce === u;
      u.lang = voix?.lang ?? 'fr-FR';
      if (voix) u.voice = voix;
      u.rate = 1.02;
      u.volume = 1;
      u.onstart = () => { parti = true; clearTimeout(this.veille); };
      u.onend = () => { if (courant()) continuer(); };
      const echec = () => {
        if (!courant()) return;
        clearTimeout(this.veille);
        if (essai === 1) { this.enonce = null; this.synthese.cancel(); this.veille = setTimeout(() => { if (jeton === this.jeton && this.actif) parler(2); }, 120); } else { this.enonce = null; this.synthese.cancel(); muet(); }
      };
      u.onerror = echec;
      this.enonce = u; // référence gardée : sinon Safari peut la libérer et ne jamais signaler la fin
      if (this.synthese.paused) this.synthese.resume?.();
      this.synthese.speak(u);
      this.veille = setTimeout(() => { if (!parti && !this.synthese.speaking) echec(); }, this.delaiDepart);
    };
    parler(1);
    // Filet de sécurité : fin jamais signalée par le navigateur
    this.minuteur = setTimeout(() => { if (jeton === this.jeton) { this.synthese.cancel(); continuer(); } }, dureeLecture(p.texte) * 2 + 5000);
  }
}
