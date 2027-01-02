/* ==========================================================================
   Scène de l'accueil : le visage de Jarvis, seul (js/jarvis-buste.js).
   - Version 3D (Three.js, déjà chargé pour le globe), rendue à la résolution exacte de l'écran ;
     cadence surveillée : sous 40 images/s, la densité de pixels baisse.
   - Version à plat (SVG, sans animation) : mode léger, « réduire les animations », ou WebGL indisponible.
   Le visage est un vrai bouton (clavier, lecteur d'écran) ; les agents sont des panneaux (js/panneaux.js).
   ========================================================================== */

import { creerBuste, traitsBuste, HALO } from './jarvis-buste.js';

const CADRE = { l: 2.5, h: 2.4, y: 0.07 }; // place occupée par le dessin, en rayons du visage
const DISTANCE = 10, CHAMP = 40;            // caméra : distance au visage, champ vertical (degrés)
const DENSITES = [3, 2, 1.5];               // pixels physiques par pixel CSS, du plus net au plus léger
const RAYON_MAX = 260;

/** Mélange additif qui laisse l'alpha intact (le canevas reste transparent, la lumière s'ajoute). */
function additif(THREE, m) {
  return Object.assign(m, {
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  });
}

/** Mélange « verre » (alpha prémultiplié) : laisse passer 1 − alpha de ce qu'il y a derrière. */
function transparent(THREE, m) {
  return Object.assign(m, {
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
  });
}

const VS_ECRAN = /* glsl */`
  varying vec2 vUv;
  void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
/** Copie de la scène (calculée en lumière linéaire) sur le canevas transparent. */
const FS_COMPOSITION = /* glsl */`
  uniform sampler2D tScene;
  varying vec2 vUv;
  void main() {
    vec4 s = texture2D(tScene, vUv);
    gl_FragColor = vec4(s.rgb, 1.0);
    #include <colorspace_fragment>
    gl_FragColor.a = clamp(max(s.a, max(gl_FragColor.r, max(gl_FragColor.g, gl_FragColor.b))), 0.0, 1.0);
  }`;

/** Charge Three.js (null si indisponible : la version à plat prend le relais). */
async function chargerThree() {
  try {
    const THREE = await import('three');
    const essai = document.createElement('canvas');
    return essai.getContext('webgl2') || essai.getContext('webgl') ? THREE : null;
  } catch {
    return null;
  }
}

export class SceneJarvis {
  /** @param {HTMLElement} conteneur ; @param {object} options { mode: '3d' | '2d', surCentre() } */
  constructor(conteneur, { mode = '3d', surCentre = () => {} }) {
    Object.assign(this, { conteneur, mode, actif: false, raf: 0, densite: 0, mesure: { debut: 0, images: 0 }, debut: performance.now(), dernier: 0 });
    this.boucle = (t) => this.#image(t);
    this.fond = Object.assign(document.createElement('div'), { className: 'visage-fond' });
    this.bouton = Object.assign(document.createElement('button'), { className: 'visage-bouton', type: 'button' });
    this.bouton.setAttribute('aria-label', 'Parler à Jarvis');
    this.bouton.addEventListener('click', surCentre);
    conteneur.replaceChildren(this.fond, this.bouton);
    this.observateur = new ResizeObserver(() => this.redimensionner());
    this.observateur.observe(conteneur);
    this.surVisibilite = () => this.#relancer();
    document.addEventListener('visibilitychange', this.surVisibilite);
    // Souris au-dessus du visage : la tête la suit ; elle revient de face quand la souris s'éloigne
    conteneur.addEventListener('pointermove', this.surSouris = (e) => {
      if (e.pointerType !== 'mouse' || !this.trois) return;
      const r = conteneur.getBoundingClientRect();
      this.trois.buste.regarder((e.clientX - r.left - r.width / 2) / (this.rayon * 1.1), (r.top + this.centre - this.rayon * 0.4 - e.clientY) / (this.rayon * 1.1));
    });
    conteneur.addEventListener('pointerleave', this.surSortie = () => this.trois?.buste.regarder(0, 0));
  }

  /** Démarre la scène (3D si possible). Renvoie le mode effectif. */
  async demarrer() {
    const THREE = this.mode === '3d' ? await chargerThree() : null;
    if (THREE) this.#construire3D(THREE); else { this.mode = '2d'; this.#construire2D(); }
    this.conteneur.dataset.mode = this.mode;
    this.redimensionner();
    return this.mode;
  }

  /** Le visage occupe la zone ; le bouton le recouvre (44 px au moins). */
  redimensionner() {
    const { width: l, height: h } = this.conteneur.getBoundingClientRect();
    if (!l || !h) return;
    Object.assign(this, { largeur: l, hauteur: h });
    this.rayon = Math.min(l / CADRE.l, h / CADRE.h, RAYON_MAX);
    this.centre = h / 2 + CADRE.y * this.rayon;
    const [bl, bh] = [Math.max(44, this.rayon * 2), Math.max(44, this.rayon * 2.2)];
    Object.assign(this.bouton.style, { width: `${bl}px`, height: `${bh}px`, left: `${(l - bl) / 2}px`, top: `${(h - bh) / 2}px` });
    if (this.trois) { this.#redimensionner3D(); this.#dessiner(0); } // dessin immédiat : pas d'image vide
    if (this.svg) { this.svg.setAttribute('viewBox', `0 0 ${l} ${h}`); this.svg.firstChild.nextSibling.setAttribute('transform', `translate(${l / 2} ${this.centre}) scale(${this.rayon})`); }
    this.#relancer();
  }

  #construire2D() {
    const mk = (tag, attrs) => { const n = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); return n; };
    const halo = mk('radialGradient', { id: 'jarvis-voix' });
    halo.append(mk('stop', { offset: '0%', 'stop-color': '#ffc24a', 'stop-opacity': '0.9' }), mk('stop', { offset: '45%', 'stop-color': '#ff7a12', 'stop-opacity': '0.6' }), mk('stop', { offset: '100%', 'stop-color': '#ff5a00', 'stop-opacity': '0' }));
    const defs = mk('defs', {});
    defs.append(halo);
    const visage = mk('g', { class: 'jarvis-plat' });
    traitsBuste().forEach((d, i) => visage.append(mk('path', { d, class: i < 2 ? 'jarvis-plat-contour' : '', 'vector-effect': 'non-scaling-stroke' })));
    visage.append(mk('ellipse', { class: 'jarvis-plat-voix', cx: HALO.x, cy: -HALO.y, rx: HALO.rx * 1.25, ry: HALO.ry * 1.25, fill: 'url(#jarvis-voix)' }));
    this.svg = mk('svg', { class: 'visage-toile', 'aria-hidden': 'true' });
    this.svg.append(defs, visage);
    this.fond.replaceChildren(this.svg);
  }

  #construire3D(THREE) {
    const toile = Object.assign(document.createElement('canvas'), { className: 'visage-toile' });
    toile.setAttribute('aria-hidden', 'true');
    this.fond.replaceChildren(toile);
    const rendu = new THREE.WebGLRenderer({ canvas: toile, antialias: false, alpha: true, premultipliedAlpha: true });
    rendu.setClearColor(0x000000, 0);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(CHAMP, 1, 0.1, 100);
    camera.position.z = DISTANCE;
    const buste = creerBuste(THREE, { additif, transparent });
    buste.definirEtat(this.etat ?? 'veille');
    buste.ecouterVoix(() => this.niveauVoix?.() ?? null);
    const cadre = new THREE.Group().add(buste.objet);
    scene.add(cadre);
    const ecran = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      vertexShader: VS_ECRAN, fragmentShader: FS_COMPOSITION, uniforms: { tScene: { value: null } }, depthTest: false, depthWrite: false,
    }));
    ecran.frustumCulled = false;
    // Scène multi-échantillonnée (4 échantillons, WebGL2) : contours sans escalier
    const gl2 = rendu.capabilities.isWebGL2;
    const flottant = gl2 && (rendu.extensions.has('EXT_color_buffer_float') || rendu.extensions.has('EXT_color_buffer_half_float'));
    const cible = new THREE.WebGLRenderTarget(1, 1, { type: flottant ? THREE.HalfFloatType : THREE.UnsignedByteType, samples: gl2 ? 4 : 0 });
    ecran.material.uniforms.tScene.value = cible.texture;
    this.trois = { rendu, scene, camera, cadre, buste, ecran, cible, finale: new THREE.Scene().add(ecran), cameraFinale: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1) };
  }

  #redimensionner3D() {
    const t = this.trois;
    const ratio = Math.min(devicePixelRatio || 1, DENSITES[this.densite]);
    t.rendu.setPixelRatio(ratio);
    t.rendu.setSize(this.largeur, this.hauteur, false);
    t.cible.setSize(Math.max(1, Math.round(this.largeur * ratio)), Math.max(1, Math.round(this.hauteur * ratio)));
    t.camera.aspect = this.largeur / this.hauteur;
    t.camera.updateProjectionMatrix();
    const pxParUnite = (this.hauteur / 2) / (DISTANCE * Math.tan((CHAMP * Math.PI) / 360));
    t.cadre.scale.setScalar(this.rayon / pxParUnite);
    t.cadre.position.y = (this.hauteur / 2 - this.centre) / pxParUnite;
    t.buste.definirRatio(ratio);
  }

  /* ------------------------------------------------------------------ Jarvis */

  /** État du visage : 'veille', 'ecoute', 'reflexion' ou 'parole'. */
  definirEtatJarvis(etat) {
    this.etat = etat;
    this.conteneur.dataset.jarvis = etat;
    this.trois?.buste.definirEtat(etat);
  }

  /** Source du niveau réel de la voix : la lumière orange la suit. */
  ecouterVoix(f) { this.niveauVoix = f; }

  /** Jarvis commence une phrase : bref éclat du visage. */
  accentuer() { this.trois?.buste.phrase(); }

  /* ------------------------------------------------------------------ boucle */

  definirActif(actif) {
    this.actif = actif;
    if (actif) this.redimensionner(); else this.#relancer();
  }

  #relancer() {
    const tourne = this.actif && !document.hidden && this.trois;
    if (tourne && !this.raf) this.raf = requestAnimationFrame(this.boucle);
    else if (!tourne && this.raf) { cancelAnimationFrame(this.raf); this.raf = 0; }
  }

  #image(maintenant) {
    this.raf = 0;
    if (!this.actif || document.hidden || !this.trois) return;
    this.raf = requestAnimationFrame(this.boucle);
    const ecart = maintenant - (this.dernier || maintenant);
    this.dernier = maintenant;
    this.#surveillerCadence(maintenant, ecart);
    this.#dessiner(Math.min(0.05, ecart / 1000 || 1 / 60));
  }

  /** Cadence mesurée sur 2 s ; une reprise après une pause ne compte pas. */
  #surveillerCadence(maintenant, ecart) {
    const m = this.mesure;
    if (!m.debut || ecart > 250) { m.debut = maintenant; m.images = 0; return; }
    m.images += 1;
    if (maintenant - m.debut < 2000) return;
    const ips = (m.images * 1000) / (maintenant - m.debut);
    m.debut = maintenant; m.images = 0;
    if (ips < 40 && this.densite < DENSITES.length - 1 && maintenant - this.debut > 1500) { this.densite += 1; this.#redimensionner3D(); }
  }

  #dessiner(secondes) {
    const t = this.trois;
    t.buste.animer((performance.now() - this.debut) / 1000, secondes, 1);
    t.rendu.setRenderTarget(t.cible);
    t.rendu.render(t.scene, t.camera);
    t.rendu.setRenderTarget(null);
    t.rendu.render(t.finale, t.cameraFinale);
  }

  detruire() {
    this.definirActif(false);
    this.observateur.disconnect();
    this.conteneur.removeEventListener('pointermove', this.surSouris);
    this.conteneur.removeEventListener('pointerleave', this.surSortie);
    document.removeEventListener('visibilitychange', this.surVisibilite);
    if (this.trois) {
      const { rendu, scene, ecran, cible, buste } = this.trois;
      scene.traverse((o) => { o.geometry?.dispose?.(); o.material?.dispose?.(); });
      ecran.geometry.dispose(); ecran.material.dispose(); cible.dispose(); buste.liberer(); rendu.dispose();
    }
    this.trois = this.svg = null;
    this.conteneur.replaceChildren();
  }
}
