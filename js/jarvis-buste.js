/* ==========================================================================
   Visage de Jarvis : buste humain original, entièrement calculé (aucun modèle importé).
   Tête et épaules sont deux surfaces faites de coupes horizontales ; le relief du visage (nez,
   orbites, lèvres, menton…) est ajouté par de petites bosses. La même géométrie sert à :
   - la version 3D (particules, lignes de niveau et volume sombre qui cache l'arrière) ;
   - la version à plat (traits SVG), en mode léger.
   Repère : x à droite, y vers le haut, z vers l'avant ; le buste tient dans une sphère de rayon 1.
   ========================================================================== */

export const ETATS_JARVIS = ['veille', 'ecoute', 'reflexion', 'parole'];
const TEINTES = { veille: 0x2f9dff, ecoute: 0x58c8ff, reflexion: 0x6f86ff, parole: 0xff7a12 };

const COLONNES = 112;       // points par coupe
const ECHELLE = 0.64, DECALAGE_Y = 0.3;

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
const LARGEUR = [[1, 0.01], [0.96, 0.24], [0.86, 0.42], [0.68, 0.57], [0.42, 0.655], [0.15, 0.665], [-0.1, 0.64], [-0.35, 0.585], [-0.6, 0.48], [-0.8, 0.34], [-0.93, 0.2], [-1, 0.03]];
const AVANT = [[1, 0.01], [0.96, 0.28], [0.86, 0.49], [0.68, 0.64], [0.42, 0.72], [0.15, 0.72], [-0.1, 0.69], [-0.35, 0.685], [-0.6, 0.68], [-0.8, 0.64], [-0.93, 0.52], [-1, 0.3]];
const ARRIERE = [[1, 0.01], [0.96, 0.3], [0.86, 0.55], [0.68, 0.74], [0.42, 0.85], [0.15, 0.86], [-0.1, 0.78], [-0.35, 0.6], [-0.6, 0.4], [-0.8, 0.2], [-0.93, 0.05], [-1, -0.1]];
// Cou et épaules
const L_COU = [[-0.55, 0.33], [-1.05, 0.33], [-1.25, 0.37], [-1.42, 0.56], [-1.55, 0.86], [-1.7, 1.07], [-1.9, 1.17], [-2.1, 1.2]];
const P_COU = [[-0.55, 0.3], [-1.05, 0.31], [-1.3, 0.33], [-1.5, 0.4], [-1.7, 0.47], [-2.1, 0.52]];

const g = (d, s) => Math.exp(-(d * d) / (2 * s * s));
const g2 = (x, y, x0, y0, sx, sy) => g(x - x0, sx) * g(y - y0, sy);

/** Relief du visage : avancée (z) ajoutée à la face avant au point (x, y). */
function relief(x, y) {
  const a = Math.abs(x);
  let z = 0;
  // Nez : arête qui avance du front à la pointe, puis s'arrête net
  const t = (0.1 - y) / 0.5;
  if (t > 0) {
    const h = t <= 1 ? 0.05 + 0.2 * t ** 1.3 : 0.25 * Math.exp(-(((t - 1) / 0.13) ** 2));
    z += h * Math.min(1, t * 5) * g(x, 0.045 + 0.04 * Math.min(1, t));
  }
  z += 0.075 * g2(a, y, 0.105, -0.37, 0.042, 0.045);                     // ailes du nez
  z -= 0.13 * g2(a, y, 0.255, 0.03, 0.115, 0.075);                       // orbites
  z += 0.075 * g2(a, y, 0.255, 0.015, 0.075, 0.045);                     // paupières
  z += 0.055 * g2(a, y, 0.25, 0.17, 0.15, 0.045);                        // arcades
  z += 0.05 * g2(a, y, 0.4, -0.18, 0.12, 0.1);                           // pommettes
  z -= 0.035 * g2(a, y, 0.36, -0.52, 0.1, 0.14);                         // joues
  z += 0.06 * g2(x, y, 0, -0.565, 0.125, 0.026) + 0.065 * g2(x, y, 0, -0.665, 0.11, 0.032); // lèvres
  z -= 0.05 * g2(x, y, 0, -0.612, 0.15, 0.012);                          // ligne de la bouche
  z -= 0.03 * g2(x, y, 0, -0.75, 0.12, 0.03);                            // creux sous la lèvre
  z += 0.06 * g2(x, y, 0, -0.87, 0.12, 0.07);                            // menton
  return z;
}

/** Hauteurs des coupes de la tête : plus serrées sur le visage (yeux, nez, bouche). */
function coupesTete() {
  const res = [];
  let y = 1;
  while (y > -1) { res.push(y); y -= y > 0.9 ? 0.02 : y > 0.28 ? 0.045 : y > -0.5 ? 0.028 : y > -0.72 ? 0.016 : 0.03; }
  res.push(-1);
  return res;
}

let memoire = null;
/** { positions, normales, bouche, yeux, fondu, index (triangles), lignes (segments), coupes, colonnes }. */
export function geometrieBuste() {
  if (memoire) return memoire;
  const positions = [], bouche = [], yeux = [], fondu = [], index = [], lignes = [], coupes = [];
  // Azimut : 0 = face ; plus de points à l'avant qu'à l'arrière
  const azimuts = Array.from({ length: COLONNES }, (_, j) => { const u = (j / COLONNES) * 2 - 1; return Math.PI * (0.55 * u + 0.45 * u ** 3); });
  const surface = (ys, point, pasLignes) => {
    const debut = coupes.length;
    ys.forEach((y) => {
      coupes.push(positions.length / 3);
      for (const phi of azimuts) {
        const p = point(y, phi);
        positions.push(p.x * ECHELLE, p.y * ECHELLE + DECALAGE_Y, p.z * ECHELLE);
        bouche.push(p.bouche ?? 0); yeux.push(p.yeux ?? 0); fondu.push(p.fondu ?? 1);
      }
    });
    for (let i = 0; i < ys.length; i++) {
      const a = coupes[debut + i], b = coupes[debut + i + 1];
      for (let j = 0; j < COLONNES; j++) {
        const k = (j + 1) % COLONNES;
        if (i % pasLignes === 0) lignes.push(a + j, a + k);
        if (i < ys.length - 1) {
          index.push(a + j, b + j, a + k, a + k, b + j, b + k);
          if (j % 8 === 0) lignes.push(a + j, b + j);
        }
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
    const lointain = face * g(x, 0.24);
    // Mâchoire : tout ce qui est sous la ligne de la bouche descend quand Jarvis parle
    const bas = y < -0.612 ? Math.min(1, (-0.612 - y) / 0.03) : 0;
    return { x, y, z: z + 0.04, bouche: bas * (y < -0.95 ? 0.6 : 1) * Math.max(lointain, 0.25 * face), yeux: face * g2(Math.abs(x), y, 0.255, 0.015, 0.05, 0.022) };
  }, 2);
  const ysCou = Array.from({ length: 34 }, (_, i) => -0.6 - i * 0.045);
  surface(ysCou, (y, phi) => {
    const s = Math.sin(phi), c = Math.cos(phi);
    const l = profil(L_COU, y), p = profil(P_COU, y);
    const z = p * c + (y > -1.3 ? -0.12 : -0.12 - 0.05 * Math.min(1, (-1.3 - y) / 0.3));
    // Clavicules
    const cl = y < -1.35 ? 0.05 * g(y + 1.52 - 0.1 * Math.abs(s), 0.05) * Math.max(0, c) : 0;
    return { x: l * s, y, z: z + cl, fondu: Math.min(1, Math.max(0, (2.0 + y) / 0.55)) };
  }, 2);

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
  memoire = { positions, normales: n, bouche, yeux, fondu, index, lignes, coupes, colonnes: COLONNES };
  return memoire;
}

/** Version à plat : tracés SVG (repère de la sphère de rayon 1, y vers le bas) des lignes tournées vers l'avant. */
export function traitsBuste() {
  const b = geometrieBuste();
  const res = [];
  b.coupes.forEach((debut, i) => {
    if (i % 2) return;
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

const VS = /* glsl */`
  attribute float aBouche;
  attribute float aYeux;
  attribute float aFondu;
  uniform float uBouche;
  uniform float uTaille;
  varying vec3 vN;
  varying vec3 vV;
  varying float vY;
  varying float vYeux;
  varying float vFondu;
  void main() {
    vec3 p = position;
    p.y -= aBouche * uBouche * 0.062;
    p.z -= aBouche * uBouche * 0.018;
    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    vN = normalize(normalMatrix * normal);
    vV = normalize(-mv.xyz);
    vY = position.y;
    vYeux = aYeux;
    vFondu = aFondu;
    gl_Position = projectionMatrix * mv;
    gl_PointSize = uTaille * (1.0 + aYeux * 0.9);
  }`;

const COMMUN = /* glsl */`
  uniform vec3 uTeinte;
  uniform float uTemps;
  uniform float uBalayage;  // réflexion : une bande de lumière monte et descend
  uniform float uOndes;     // écoute : ondes qui convergent vers le visage
  uniform float uForce;
  varying vec3 vN;
  varying vec3 vV;
  varying float vY;
  varying float vYeux;
  varying float vFondu;
  float eclairage() {
    vec3 n = normalize(vN);
    float face = max(0.0, dot(n, normalize(vec3(-0.35, 0.45, 0.85))));
    float bord = pow(1.0 - clamp(dot(n, normalize(vV)), 0.0, 1.0), 2.2);
    float bande = exp(-pow((vY - sin(uTemps * 2.1) * 0.85) * 9.0, 2.0)) * uBalayage;
    float ondes = pow(0.5 + 0.5 * sin(abs(vY - 0.2) * 16.0 + uTemps * 6.0), 6.0) * uOndes;
    return (0.16 + 0.84 * face * face + 0.55 * bord + 1.3 * bande + 0.5 * ondes) * vFondu;
  }`;

const FS_VOLUME = /* glsl */`${COMMUN}
  void main() {
    float bord = pow(1.0 - clamp(dot(normalize(vN), normalize(vV)), 0.0, 1.0), 3.0);
    vec3 c = vec3(0.008, 0.02, 0.05) + uTeinte * (0.1 * eclairage() + 0.35 * bord * vFondu) * uForce;
    float a = 0.93 * vFondu;
    gl_FragColor = vec4(c * vFondu, a);
    #include <colorspace_fragment>
  }`;

const FS_LIGNES = /* glsl */`${COMMUN}
  void main() {
    gl_FragColor = vec4(uTeinte * eclairage() * 0.5 * uForce, 1.0);
    #include <colorspace_fragment>
  }`;

const FS_POINTS = /* glsl */`${COMMUN}
  void main() {
    float a = smoothstep(0.5, 0.12, length(gl_PointCoord - 0.5));
    vec3 c = mix(uTeinte, vec3(1.0), 0.06 + 0.7 * vYeux) * (eclairage() * 0.85 + vYeux * 1.5);
    gl_FragColor = vec4(c * a * uForce, 1.0);
    #include <colorspace_fragment>
  }`;

/**
 * Buste 3D à ajouter au groupe de la bulle centrale. `additif` et `transparent` : mélanges de la scène du réseau.
 * Renvoie { objet, definirEtat(etat), definirRatio(r), animer(temps, secondes, lumiere), phrase() }.
 */
export function creerBuste(THREE, { additif, transparent }) {
  const b = geometrieBuste();
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(b.positions, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(b.normales, 3));
  for (const [nom, v] of [['aBouche', b.bouche], ['aYeux', b.yeux], ['aFondu', b.fondu]]) geo.setAttribute(nom, new THREE.Float32BufferAttribute(v, 1));
  geo.setIndex(b.index);
  const geoLignes = new THREE.BufferGeometry();
  for (const nom of Object.keys(geo.attributes)) geoLignes.setAttribute(nom, geo.getAttribute(nom));
  geoLignes.setIndex(b.lignes);
  const geoPoints = new THREE.BufferGeometry(); // sans index : chaque point n'est dessiné qu'une fois
  for (const nom of Object.keys(geo.attributes)) geoPoints.setAttribute(nom, geo.getAttribute(nom));

  const teinte = new THREE.Color(TEINTES.veille);
  const cible = new THREE.Color(TEINTES.veille);
  const u = {
    uTeinte: { value: teinte }, uTemps: { value: 0 }, uBalayage: { value: 0 }, uOndes: { value: 0 },
    uForce: { value: 1 }, uBouche: { value: 0 }, uTaille: { value: 2 },
  };
  const materiau = (fragmentShader) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader, uniforms: u });
  const volume = new THREE.Mesh(geo, transparent(THREE, materiau(FS_VOLUME)));
  Object.assign(volume.material, { depthWrite: true, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 2 });
  const lignes = new THREE.LineSegments(geoLignes, additif(THREE, materiau(FS_LIGNES)));
  const points = new THREE.Points(geoPoints, additif(THREE, materiau(FS_POINTS)));
  volume.renderOrder = 3; lignes.renderOrder = 4; points.renderOrder = 5; // devant les liens du réseau
  const objet = new THREE.Group();
  objet.add(volume, lignes, points);

  let etat = 'veille', accent = 0;
  const vers = (x, c, v) => { x.value += (c - x.value) * v; };
  return {
    objet,
    definirEtat(e) { etat = ETATS_JARVIS.includes(e) ? e : 'veille'; cible.setHex(TEINTES[etat]); },
    definirRatio(r) { u.uTaille.value = Math.max(1.3, r * 0.95); },
    phrase() { accent = 1; },
    animer(t, s, lumiere) {
      const v = 1 - Math.exp(-s * 5);
      teinte.lerp(cible, v);
      u.uTemps.value = t;
      vers(u.uBalayage, etat === 'reflexion' ? 1 : 0, v);
      vers(u.uOndes, etat === 'ecoute' ? 1 : 0, v);
      // Bouche : syllabes irrégulières ; l'iPhone ne donne pas le volume de la voix, le mouvement est donc simulé
      const syllabe = Math.max(0, Math.sin(t * 15.5) * 0.55 + Math.sin(t * 9.3 + 1.3) * 0.45 + Math.sin(t * 3.1) * 0.25);
      vers(u.uBouche, etat === 'parole' ? Math.min(1, syllabe * 1.15) : 0, 1 - Math.exp(-s * 22));
      accent *= Math.exp(-s * 2.5);
      const souffle = 0.5 + 0.5 * Math.sin((t * 2 * Math.PI) / 4.5);
      u.uForce.value = lumiere * ((etat === 'veille' ? 0.82 + 0.16 * souffle : 1.05) + 0.3 * accent);
      const vif = etat === 'parole' ? 1.5 : 1;
      objet.rotation.y = Math.sin(t * 0.42 * vif) * 0.3 + (etat === 'parole' ? Math.sin(t * 1.9) * 0.045 : 0);
      objet.rotation.x = 0.06 + Math.sin(t * 0.31) * 0.03 + (etat === 'parole' ? Math.sin(t * 2.6) * 0.03 : etat === 'reflexion' ? -0.08 : 0);
      objet.scale.setScalar(1 + 0.008 * souffle);
    },
  };
}
