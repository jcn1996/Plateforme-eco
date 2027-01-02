/* ==========================================================================
   Visage de Jarvis : silhouette humaine originale et futuriste, entièrement calculée (aucun modèle
   importé). Tête sans traits dessinés par des lignes de niveau, contour bleu lumineux d'où se
   détachent des particules, ondes circulaires derrière. Quand il parle, un halo orange s'allume au
   centre du visage, fait onduler les lignes et envoie des filaments dorés dans le cou.
   Tête et épaules sont deux surfaces faites de coupes horizontales. La même géométrie sert à :
   - la version 3D ;
   - la version à plat (traits SVG), en mode léger.
   Repère : x à droite, y vers le haut, z vers l'avant ; le buste tient dans une sphère de rayon 1.
   ========================================================================== */

export const ETATS_JARVIS = ['veille', 'ecoute', 'reflexion', 'parole'];
const TEINTES = { veille: 0x1f8fff, ecoute: 0x35c6ff, reflexion: 0x5f7bff, parole: 0x1f8fff };

const COLONNES = 112;       // points par coupe
const ECHELLE = 0.66, DECALAGE_Y = 0.36;
const ECLATS = 1500;        // particules qui se détachent du contour
/** Centre du halo de la voix, au milieu du visage (repère du buste). */
export const HALO = { x: 0, y: -0.2 * ECHELLE + DECALAGE_Y, rx: 0.4 * ECHELLE, ry: 0.5 * ECHELLE };

/** Interpolation douce (Hermite monotone simplifiée) dans une table [[y, valeur]…] triée par y décroissant. */
function profil(table, y) {
  if (y >= table[0][0]) return table[0][1];
  for (let i = 1; i < table.length; i++) {
    const [y1, v1] = table[i];
    if (y >= y1) {
      const [y0, v0] = table[i - 1];
      const t = (y0 - y) / (y0 - y1);
      const pente = (a, b) => (b[1] - a[1]) / (b[0] - a[0] || 1);
      const m0 = i > 1 ? (pente(table[i - 2], table[i - 1]) + pente(table[i - 1], table[i])) / 2 : pente(table[0], table[1]);
      const m1 = i < table.length - 1 ? (pente(table[i - 1], table[i]) + pente(table[i], table[i + 1])) / 2 : pente(table[i - 1], table[i]);
      const h = y1 - y0, t2 = t * t, t3 = t2 * t;
      return (2 * t3 - 3 * t2 + 1) * v0 + (t3 - 2 * t2 + t) * h * m0 + (-2 * t3 + 3 * t2) * v1 + (t3 - t2) * h * m1;
    }
  }
  return table[table.length - 1][1];
}

// Tête : demi-largeur, profondeur avant, profondeur arrière selon la hauteur (1 = sommet du crâne, −1 = dessous du menton)
const LARGEUR = [[1, 0.01], [0.96, 0.24], [0.86, 0.42], [0.68, 0.57], [0.42, 0.655], [0.15, 0.665], [-0.1, 0.64], [-0.35, 0.6], [-0.6, 0.52], [-0.8, 0.4], [-0.93, 0.26], [-1, 0.03]];
const AVANT = [[1, 0.01], [0.96, 0.28], [0.86, 0.49], [0.68, 0.64], [0.42, 0.72], [0.15, 0.72], [-0.1, 0.69], [-0.35, 0.685], [-0.6, 0.68], [-0.8, 0.64], [-0.93, 0.52], [-1, 0.3]];
const ARRIERE = [[1, 0.01], [0.96, 0.3], [0.86, 0.55], [0.68, 0.74], [0.42, 0.85], [0.15, 0.86], [-0.1, 0.78], [-0.35, 0.6], [-0.6, 0.4], [-0.8, 0.2], [-0.93, 0.05], [-1, -0.1]];
// Cou et épaules
const L_COU = [[-0.55, 0.36], [-1.0, 0.36], [-1.15, 0.42], [-1.28, 0.62], [-1.4, 0.95], [-1.54, 1.2], [-1.75, 1.37], [-2.1, 1.46]];
const P_COU = [[-0.55, 0.3], [-1.05, 0.31], [-1.3, 0.34], [-1.5, 0.42], [-1.7, 0.48], [-2.1, 0.54]];

const g = (d, s) => Math.exp(-(d * d) / (2 * s * s));
const g2 = (x, y, x0, y0, sx, sy) => g(x - x0, sx) * g(y - y0, sy);

/** Relief très adouci du visage (arête du nez, orbites, menton) : une présence, pas un portrait. */
function relief(x, y) {
  const a = Math.abs(x);
  return 0.085 * g2(x, y, 0, -0.2, 0.09, 0.2) - 0.05 * g2(a, y, 0.25, 0.04, 0.14, 0.1)
    + 0.03 * g2(x, y, 0, -0.62, 0.16, 0.07) + 0.035 * g2(x, y, 0, -0.87, 0.14, 0.08);
}

/** Hauteurs des coupes de la tête : plus serrées sur le visage (yeux, nez, bouche). */
function coupesTete() {
  const res = [];
  let y = 1;
  while (y > -1) { res.push(y); y -= y > 0.94 ? 0.02 : 0.034; }
  res.push(-1);
  return res;
}

let memoire = null;
/** { positions, normales, fondu, index (triangles), lignes (segments), coupes, colonnes }. */
export function geometrieBuste() {
  if (memoire) return memoire;
  const positions = [], fondu = [], index = [], lignes = [], coupes = [];
  // Azimut : 0 = face ; plus de points à l'avant qu'à l'arrière
  const azimuts = Array.from({ length: COLONNES }, (_, j) => { const u = (j / COLONNES) * 2 - 1; return Math.PI * (0.55 * u + 0.45 * u ** 3); });
  const surface = (ys, point) => {
    const debut = coupes.length;
    ys.forEach((y) => {
      coupes.push(positions.length / 3);
      for (const phi of azimuts) {
        const p = point(y, phi);
        positions.push(p.x * ECHELLE, p.y * ECHELLE + DECALAGE_Y, p.z * ECHELLE);
        fondu.push(p.fondu ?? 1);
      }
    });
    for (let i = 0; i < ys.length; i++) {
      const a = coupes[debut + i], b = coupes[debut + i + 1];
      for (let j = 0; j < COLONNES; j++) {
        const k = (j + 1) % COLONNES;
        lignes.push(a + j, a + k);
        if (i < ys.length - 1) index.push(a + j, b + j, a + k, a + k, b + j, b + k);
      }
    }
  };
  surface(coupesTete(), (y, phi) => {
    const s = Math.sin(phi), c = Math.cos(phi);
    const l = profil(LARGEUR, y);
    let x = l * Math.sign(s) * Math.abs(s) ** 0.92;
    let z = (c > 0 ? profil(AVANT, y) : profil(ARRIERE, y)) * Math.sign(c) * Math.abs(c) ** 0.92;
    const face = Math.max(0, c) ** 0.5;
    z += relief(x, y) * face;
    // Oreilles
    const o = g(Math.abs(phi) - 1.75, 0.13) * g(y + 0.08, 0.13);
    x += Math.sign(s) * 0.085 * o;
    return { x, y, z: z + 0.04 };
  });
  const ysCou = Array.from({ length: 34 }, (_, i) => -0.6 - i * 0.045);
  surface(ysCou, (y, phi) => {
    const s = Math.sin(phi), c = Math.cos(phi);
    const l = profil(L_COU, y), p = profil(P_COU, y);
    const z = p * c + -0.12;
    return { x: l * s, y, z, fondu: Math.min(1, Math.max(0, (2.05 + y) / 0.5)) };
  });

  // Normales : moyenne des triangles voisins
  const n = new Float32Array(positions.length);
  for (let i = 0; i < index.length; i += 3) {
    const [a, b, c] = [index[i] * 3, index[i + 1] * 3, index[i + 2] * 3];
    const ux = positions[b] - positions[a], uy = positions[b + 1] - positions[a + 1], uz = positions[b + 2] - positions[a + 2];
    const vx = positions[c] - positions[a], vy = positions[c + 1] - positions[a + 1], vz = positions[c + 2] - positions[a + 2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    for (const k of [a, b, c]) { n[k] += nx; n[k + 1] += ny; n[k + 2] += nz; }
  }
  for (let i = 0; i < n.length; i += 3) {
    const l = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1;
    n[i] /= l; n[i + 1] /= l; n[i + 2] /= l;
  }
  memoire = { positions, normales: n, fondu, index, lignes, coupes, colonnes: COLONNES };
  return memoire;
}

/** Version à plat : tracés SVG (repère de la sphère de rayon 1, y vers le bas) des lignes tournées vers l'avant. */
export function traitsBuste() {
  const b = geometrieBuste();
  const res = [];
  b.coupes.forEach((debut, i) => {
    let d = '', leve = true;
    for (let j = 0; j < b.colonnes; j++) {
      const k = (debut + j) * 3;
      if (b.normales[k + 2] < 0.04 || b.fondu[debut + j] < 0.15) { leve = true; continue; }
      // Légère plongée : les lignes de niveau épousent le relief
      const y = b.positions[k + 1] * 0.97 - b.positions[k + 2] * 0.24 + 0.08;
      d += `${leve ? 'M' : 'L'}${b.positions[k].toFixed(3)} ${(-y).toFixed(3)}`;
      leve = false;
    }
    if (d.includes('L')) res.push(d);
  });
  return res;
}

/* ------------------------------------------------------------------ version 3D */

/** Déformation commune : le halo de la voix fait onduler les lignes du visage. */
const DEFORMER = /* glsl */`
  uniform float uTemps;
  uniform float uVoix;      // 0..1 : intensité simulée de la voix
  uniform vec4 uHalo;       // centre (x, y) et rayons du halo
  float chaleur(vec3 p, float nz) {
    vec2 d = (p.xy - uHalo.xy) / uHalo.zw;
    return exp(-dot(d, d) * 1.5) * smoothstep(0.0, 0.5, nz);
  }
  vec3 deformer(vec3 p, float h) {
    p.y += h * uVoix * 0.026 * (sin(p.x * 26.0 + uTemps * 9.0) + 0.6 * sin(p.x * 47.0 - uTemps * 13.0));
    p.z += h * uVoix * 0.05;
    return p;
  }`;

const VS = /* glsl */`
  attribute float aFondu;
  uniform float uTaille;
  uniform float uGonfle;
  varying vec3 vN;
  varying vec3 vV;
  varying vec3 vP;
  varying float vFondu;
  varying float vH;
  ${DEFORMER}
  void main() {
    vH = chaleur(position, normal.z);
    vec3 p = deformer(position, vH) + normal * uGonfle;
    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    vN = normalize(normalMatrix * normal);
    vV = normalize(-mv.xyz);
    vP = position;
    vFondu = aFondu;
    gl_Position = projectionMatrix * mv;
    gl_PointSize = uTaille * (1.0 + vH * uVoix * 0.8);
  }`;

const COMMUN = /* glsl */`
  uniform vec3 uTeinte;
  uniform float uTemps;
  uniform float uBalayage;  // réflexion : une bande de lumière monte et descend
  uniform float uOndes;     // écoute : ondes qui parcourent la silhouette
  uniform float uParole;    // 0..1 : présence du halo orange
  uniform float uVoix;
  uniform float uForce;
  varying vec3 vN;
  varying vec3 vV;
  varying vec3 vP;
  varying float vFondu;
  varying float vH;
  float incidence() { return dot(normalize(vN), normalize(vV)); }
  float anime() {
    float bande = exp(-pow((vP.y - sin(uTemps * 2.1) * 0.85) * 8.0, 2.0)) * uBalayage;
    float ondes = pow(0.5 + 0.5 * sin(length(vP.xy - vec2(0.0, 0.25)) * 18.0 + uTemps * 6.0), 5.0) * uOndes;
    return 1.3 * bande + 0.8 * ondes;
  }
  /** Lumière orange de la voix : cœur jaune, bord orange. */
  vec3 voix() {
    vec3 c = mix(vec3(1.0, 0.24, 0.01), vec3(1.0, 0.72, 0.18), smoothstep(0.45, 1.0, vH));
    return c * smoothstep(0.1, 0.75, vH) * uParole * (0.75 + 0.6 * uVoix);
  }
  /** Filaments dorés continus dans le cou et le haut du torse, parcourus par la voix. */
  vec3 filaments() {
    float zone = smoothstep(-0.28, -0.36, vP.y) * smoothstep(-0.95, -0.62, vP.y) * smoothstep(0.0, 0.2, vN.z);
    float e = 0.15 * smoothstep(-0.74, -0.3, vP.y) + 0.012 * sin(vP.y * 42.0) + 0.008 * sin(vP.y * 95.0);
    float x = abs(vP.x);
    float coeur = exp(-pow((x - e) * 95.0, 2.0)) + 0.5 * exp(-pow((x - e * 1.7 - 0.006) * 120.0, 2.0)) + 0.4 * exp(-pow((x - e * 0.45) * 120.0, 2.0));
    float lueur = exp(-pow((x - e) * 20.0, 2.0)) * 0.22;
    float flux = 0.6 + 0.4 * sin(vP.y * 22.0 + uTemps * 9.0);
    return (vec3(1.0, 0.62, 0.16) * coeur * 1.3 + vec3(1.0, 0.35, 0.03) * lueur) * zone * flux * uParole;
  }`;

/** Volume sombre : cache l'arrière, liseré bleu intense sur le contour. */
const FS_VOLUME = /* glsl */`${COMMUN}
  void main() {
    float bord = 1.0 - clamp(incidence(), 0.0, 1.0);
    vec3 c = vec3(0.006, 0.016, 0.04) + uTeinte * (0.95 * pow(bord, 3.2) + 0.05 * anime()) * uForce;
    c += mix(uTeinte, vec3(1.0), 0.55) * pow(bord, 9.0) * 0.9 * uForce;
    c += voix() * 0.6 + filaments();
    gl_FragColor = vec4(c * vFondu, 0.95 * vFondu);
    #include <colorspace_fragment>
  }`;

/** Halo autour de la silhouette (coque gonflée, face arrière) : visible même sans flou lumineux. */
const FS_AURA = /* glsl */`${COMMUN}
  void main() {
    float d = clamp(-incidence(), 0.0, 1.0);
    gl_FragColor = vec4(uTeinte * pow(d, 2.2) * 1.5 * uForce * vFondu, 1.0);
    #include <colorspace_fragment>
  }`;

const FS_LIGNES = /* glsl */`${COMMUN}
  void main() {
    float i = incidence();
    float bord = pow(1.0 - clamp(i, 0.0, 1.0), 2.0);
    vec3 c = uTeinte * (0.3 + 0.9 * bord + anime()) * (1.0 - 0.85 * smoothstep(0.1, 0.5, vH) * uParole);
    c += voix() * 1.5;
    gl_FragColor = vec4(c * uForce * smoothstep(-0.05, 0.1, i) * vFondu, 1.0);
    #include <colorspace_fragment>
  }`;

const FS_POINTS = /* glsl */`${COMMUN}
  void main() {
    float a = smoothstep(0.5, 0.1, length(gl_PointCoord - 0.5));
    float bord = pow(1.0 - clamp(incidence(), 0.0, 1.0), 2.5);
    vec3 c = mix(uTeinte, vec3(1.0), 0.35 * bord) * (0.08 + 1.1 * bord + 0.6 * anime()) + voix() * 0.9;
    gl_FragColor = vec4(c * a * uForce * vFondu, 1.0);
    #include <colorspace_fragment>
  }`;

/** Éclats : naissent sur le contour, s'éloignent et s'éteignent. */
const VS_ECLATS = /* glsl */`
  attribute vec3 aSens;
  attribute vec3 aHasard;   // phase, vitesse, portée
  uniform float uTemps;
  uniform float uTaille;
  uniform float uVoix;
  varying float vVie;
  void main() {
    float vie = fract(aHasard.x + uTemps * (0.05 + 0.09 * aHasard.y));
    float loin = (0.02 + 0.3 * aHasard.z * aHasard.z) * (1.0 + 0.5 * uVoix);
    vec3 p = position + aSens * vie * loin;
    p.y += vie * vie * 0.06;
    p.x += sin(uTemps * 0.9 + aHasard.x * 40.0) * 0.012 * vie;
    vVie = (1.0 - vie) * smoothstep(0.0, 0.08, vie);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
    gl_PointSize = uTaille * (0.8 + 1.1 * aHasard.y);
  }`;
const FS_ECLATS = /* glsl */`
  uniform vec3 uTeinte;
  uniform float uForce;
  varying float vVie;
  void main() {
    float a = smoothstep(0.5, 0.1, length(gl_PointCoord - 0.5));
    gl_FragColor = vec4(mix(uTeinte, vec3(0.75, 0.93, 1.0), 0.4 * vVie) * a * vVie * 1.3 * uForce, 1.0);
    #include <colorspace_fragment>
  }`;

/** Ondes circulaires derrière la silhouette ; elles convergent à l'écoute, s'élargissent avec la voix. */
const VS_ONDES = /* glsl */`
  varying vec2 vUv;
  void main() { vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const FS_ONDES = /* glsl */`
  uniform vec3 uTeinte;
  uniform float uTemps;
  uniform float uOndes;
  uniform float uParole;
  uniform float uVoix;
  uniform float uForce;
  varying vec2 vUv;
  void main() {
    float r = length(vUv);
    float k = r * 9.0 + uTemps * (uOndes * 0.9 - uParole * 0.7);
    float d = abs(fract(k) - 0.5) / fwidth(r * 9.0);
    float trait = 1.0 - smoothstep(0.3, 1.4, d);
    float n = floor(k);
    float tirets = mix(1.0, step(0.35, fract(atan(vUv.y, vUv.x) * 14.0 / 6.2832 * (1.0 + mod(n, 3.0)) + uTemps * 0.03 * (mod(n, 2.0) * 2.0 - 1.0))), step(0.5, mod(n, 2.0)));
    float fondu = smoothstep(0.35, 0.55, r) * smoothstep(1.0, 0.72, r);
    gl_FragColor = vec4(uTeinte * trait * tirets * fondu * (0.3 + 0.4 * uOndes + 0.3 * uVoix) * uForce, 1.0);
    #include <colorspace_fragment>
  }`;

/** Points de départ et directions des éclats : tirés sur le contour (normale de profil), tirage reproductible. */
function semerEclats(b) {
  const bords = [];
  for (let i = 0; i < b.fondu.length; i++) if (Math.abs(b.normales[i * 3 + 2]) < 0.3 && b.fondu[i] > 0.25) bords.push(i);
  let graine = 11;
  const hasard = () => ((graine = (graine * 16807) % 2147483647) / 2147483647);
  const position = new Float32Array(ECLATS * 3), sens = new Float32Array(ECLATS * 3), alea = new Float32Array(ECLATS * 3);
  for (let i = 0; i < ECLATS; i++) {
    const k = bords[Math.floor(hasard() * bords.length)] * 3;
    for (let c = 0; c < 3; c++) {
      position[3 * i + c] = b.positions[k + c] + (hasard() - 0.5) * 0.015;
      sens[3 * i + c] = b.normales[k + c] + (hasard() - 0.5) * 0.7;
      alea[3 * i + c] = hasard();
    }
  }
  return { position, sens, alea };
}

/**
 * Buste 3D à ajouter au groupe de la bulle centrale. `additif` et `transparent` : mélanges de la scène du réseau ;
 * `couche` : calque des objets qui reçoivent le flou lumineux.
 * Renvoie { objet, definirEtat(etat), definirRatio(r), animer(temps, secondes, lumiere), phrase() }.
 */
export function creerBuste(THREE, { additif, transparent, couche = null }) {
  const b = geometrieBuste();
  const attributs = { position: [b.positions, 3], normal: [b.normales, 3], aFondu: [b.fondu, 1] };
  const tampons = Object.fromEntries(Object.entries(attributs).map(([k, [v, n]]) => [k, new THREE.Float32BufferAttribute(v, n)]));
  const geometrie = (index) => {
    const geo = new THREE.BufferGeometry();
    for (const [k, t] of Object.entries(tampons)) geo.setAttribute(k, t);
    if (index) geo.setIndex(index);
    return geo;
  };
  const u = {
    uTeinte: { value: new THREE.Color(TEINTES.veille) }, uTemps: { value: 0 }, uBalayage: { value: 0 }, uOndes: { value: 0 },
    uParole: { value: 0 }, uVoix: { value: 0 }, uForce: { value: 1 }, uTaille: { value: 2 },
    uHalo: { value: new THREE.Vector4(HALO.x, HALO.y, HALO.rx, HALO.ry) },
  };
  const materiau = (fragmentShader, { vertexShader = VS, gonfle = 0, ...reste } = {}) => new THREE.ShaderMaterial({
    vertexShader, fragmentShader, uniforms: { ...u, uGonfle: { value: gonfle } }, extensions: { derivatives: true }, ...reste,
  });
  const geoVolume = geometrie(b.index);
  const volume = new THREE.Mesh(geoVolume, transparent(THREE, materiau(FS_VOLUME)));
  Object.assign(volume.material, { depthWrite: true, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 2 });
  const aura = new THREE.Mesh(geoVolume, additif(THREE, materiau(FS_AURA, { gonfle: 0.1, side: THREE.BackSide })));
  const lignes = new THREE.LineSegments(geometrie(b.lignes), additif(THREE, materiau(FS_LIGNES)));
  const points = new THREE.Points(geometrie(null), additif(THREE, materiau(FS_POINTS)));
  const semis = semerEclats(b);
  const geoEclats = new THREE.BufferGeometry();
  geoEclats.setAttribute('position', new THREE.BufferAttribute(semis.position, 3));
  geoEclats.setAttribute('aSens', new THREE.BufferAttribute(semis.sens, 3));
  geoEclats.setAttribute('aHasard', new THREE.BufferAttribute(semis.alea, 3));
  const eclats = new THREE.Points(geoEclats, additif(THREE, materiau(FS_ECLATS, { vertexShader: VS_ECLATS })));
  eclats.frustumCulled = false;
  const ondes = new THREE.Mesh(new THREE.PlaneGeometry(3.1, 3.1), additif(THREE, materiau(FS_ONDES, { vertexShader: VS_ONDES })));
  ondes.position.set(0, 0.15, -0.6);

  ondes.renderOrder = 2; aura.renderOrder = 3; volume.renderOrder = 4; lignes.renderOrder = 5; points.renderOrder = 6; eclats.renderOrder = 7;
  if (couche != null) for (const o of [lignes, eclats]) o.layers.enable(couche);
  const silhouette = new THREE.Group(); // tourne doucement ; les ondes restent de face
  silhouette.add(aura, volume, lignes, points, eclats);
  const objet = new THREE.Group();
  objet.add(ondes, silhouette);

  const cible = new THREE.Color(TEINTES.veille);
  let etat = 'veille', accent = 0;
  const vers = (x, c, v) => { x.value += (c - x.value) * v; };
  return {
    objet,
    definirEtat(e) { etat = ETATS_JARVIS.includes(e) ? e : 'veille'; cible.setHex(TEINTES[etat]); },
    definirRatio(r) { u.uTaille.value = Math.max(1.2, r * 0.8); },
    phrase() { accent = 1; },
    animer(t, s, lumiere) {
      const v = 1 - Math.exp(-s * 5);
      const parle = etat === 'parole';
      u.uTeinte.value.lerp(cible, v);
      u.uTemps.value = t;
      vers(u.uBalayage, etat === 'reflexion' ? 1 : 0, v);
      vers(u.uOndes, etat === 'ecoute' ? 1 : 0, v);
      vers(u.uParole, parle ? 1 : 0, v);
      // Syllabes irrégulières : l'iPhone ne donne pas le volume de la voix, le mouvement est donc simulé
      const syllabe = Math.max(0, Math.sin(t * 15.5) * 0.55 + Math.sin(t * 9.3 + 1.3) * 0.45 + Math.sin(t * 3.1) * 0.25);
      vers(u.uVoix, parle ? Math.min(1, 0.2 + syllabe) : 0, 1 - Math.exp(-s * 16));
      accent *= Math.exp(-s * 2.5);
      const souffle = 0.5 + 0.5 * Math.sin((t * 2 * Math.PI) / 4.5);
      u.uForce.value = lumiere * (0.88 + 0.14 * souffle + 0.2 * accent);
      silhouette.rotation.y = Math.sin(t * 0.42) * 0.16;
      silhouette.rotation.x = Math.sin(t * 0.31) * 0.03 + (etat === 'reflexion' ? -0.06 : 0);
      objet.scale.setScalar(1 + 0.008 * souffle);
    },
  };
}
