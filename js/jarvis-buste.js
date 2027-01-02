/* ==========================================================================
   Visage de Jarvis : silhouette de face, entièrement calculée (aucune image importée).
   Contour bleu lumineux, lignes de niveau dans la tête, courbes qui tournent autour des épaules,
   particules qui s'échappent du contour. Quand il parle, une lumière orange
   se déplace dans le visage, fait onduler les lignes et descend dans le cou.
   Netteté : tout est tracé par la carte graphique à partir de distances au contour (champBuste), donc
   à la résolution exacte de l'écran, quelle que soit la taille.
   Repère : x à droite, y vers le haut ; 1 = sommet du crâne, −1,1 = bas des épaules. Symétrique en x.
   ========================================================================== */

export const ETATS_JARVIS = ['veille', 'ecoute', 'reflexion', 'parole'];
const TEINTES = { veille: 0x0a7dff, ecoute: 0x12a8ff, reflexion: 0x4a62ff, parole: 0x0a7dff };
const PARTICULES = 1900;
const LIGNES_TETE = 38, LIGNES_TORSE = 15;
/** Lumière de la voix : centre et rayons, au milieu du visage. */
export const HALO = { x: 0, y: 0.27, rx: 0.3, ry: 0.3 };

// Moitié droite du contour (x ≥ 0) : tête du sommet au menton, puis cou et épaule
const TETE = [[0, 1], [0.1, 0.988], [0.195, 0.95], [0.277, 0.885], [0.34, 0.795], [0.382, 0.685], [0.403, 0.565], [0.409, 0.49], [0.411, 0.462], [0.424, 0.455], [0.423, 0.4], [0.416, 0.31], [0.39, 0.19], [0.338, 0.075], [0.27, -0.03], [0.19, -0.115], [0.1, -0.168], [0, -0.185]];
const TORSE = [[0.285, 0.04], [0.276, -0.06], [0.272, -0.15], [0.29, -0.235], [0.345, -0.315], [0.45, -0.385], [0.6, -0.45], [0.75, -0.515], [0.88, -0.605], [0.98, -0.73], [1.045, -0.87], [1.085, -1.02], [1.1, -1.26]];

/** Courbe lisse (Catmull-Rom) passant par les points : [[x, y]…]. */
function lisser(pts, n = 8) {
  const res = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [a, b, c, d] = [pts[i - 1] ?? pts[i], pts[i], pts[i + 1], pts[i + 2] ?? pts[i + 1]];
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t;
      res.push([0, 1].map((e) => 0.5 * (2 * b[e] + (c[e] - a[e]) * t + (2 * a[e] - 5 * b[e] + 4 * c[e] - d[e]) * t2 + (3 * b[e] - a[e] - 3 * c[e] + d[e]) * t3)));
    }
  }
  res.push(pts[pts.length - 1]);
  res[0] = pts[0];
  return res;
}

let courbes = null;
/** { tete, torse } : contours lissés, moitié droite. */
export const contours = () => (courbes ??= { tete: lisser(TETE), torse: lisser(TORSE) });

function distance(courbe, x, y) {
  let m = Infinity;
  for (let i = 1; i < courbe.length; i++) {
    const [ax, ay] = courbe[i - 1], dx = courbe[i][0] - ax, dy = courbe[i][1] - ay;
    const t = Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
    m = Math.min(m, (ax + t * dx - x) ** 2 + (ay + t * dy - y) ** 2);
  }
  return Math.sqrt(m);
}

/** Abscisse de la courbe à la hauteur y (y décroît le long de la courbe) ; −1 hors de la courbe. */
function largeur(courbe, y) {
  for (let i = 1; i < courbe.length; i++) {
    const [ax, ay] = courbe[i - 1], [bx, by] = courbe[i];
    if (y <= ay && y >= by) return ay === by ? ax : ax + ((ay - y) / (ay - by)) * (bx - ax);
  }
  return -1;
}

/** Hauteurs du haut et du bas de la tête à l'abscisse x. */
function hauteurs(tete, x) {
  let haut = null, bas = null;
  for (let i = 1; i < tete.length; i++) {
    const [ax, ay] = tete[i - 1], [bx, by] = tete[i];
    if ((ax - x) * (bx - x) > 0 || ax === bx) continue;
    const y = ay + ((x - ax) / (bx - ax)) * (by - ay);
    haut ??= y;
    bas = y;
  }
  return haut == null ? [0.43, 0.43] : [haut, bas];
}

export const CHAMP_BUSTE = { nx: 112, ny: 200, x1: 1.3, y0: -1.2, y1: 1.2 };
let champ = null;
/**
 * Grille (moitié droite) lue par la carte graphique, 4 valeurs par point :
 * distance signée à la tête, niveau de ligne dans la tête (0 menton, 1 sommet), distance signée au torse, niveau de ligne dans le torse.
 */
export function champBuste() {
  if (champ) return champ;
  const { nx, ny, x1, y0, y1 } = CHAMP_BUSTE;
  const { tete, torse } = contours();
  const donnees = new Float32Array(nx * ny * 4);
  const px = x1 / (nx - 1), py = (y1 - y0) / (ny - 1);
  const dedans = new Uint8Array(nx * ny);
  const limites = Array.from({ length: nx }, (_, i) => hauteurs(tete, Math.min(0.4235, i * px)));
  for (let j = 0; j < ny; j++) {
    const y = y0 + j * py, lTete = largeur(tete, y), lTorse = largeur(torse, y);
    for (let i = 0; i < nx; i++) {
      const x = i * px, k = (j * nx + i) * 4;
      const [haut, bas] = limites[i];
      donnees[k] = distance(tete, x, y) * (x < lTete ? -1 : 1);
      donnees[k + 1] = Math.min(1.2, Math.max(-0.2, (y - bas) / Math.max(0.05, haut - bas)));
      donnees[k + 2] = distance(torse, x, y) * (x < lTorse ? -1 : 1);
      dedans[j * nx + i] = i > 0 && x < lTorse ? 1 : 0;
    }
  }
  // Torse : membrane tendue entre le contour et l'axe du corps ; ses niveaux tournent autour de chaque épaule
  const m = new Float32Array(nx * ny);
  const rx = 1 / (px * px), ry = 1 / (py * py), total = 2 * (rx + ry);
  for (let tour = 0; tour < 260; tour++) {
    for (let j = 0; j < ny - 1; j++) {
      for (let i = 1; i < nx - 1; i++) {
        const k = j * nx + i;
        if (!dedans[k]) continue;
        const bas = j ? m[k - nx] : m[k + nx]; // bord du bas libre : les courbes y arrivent d'aplomb
        m[k] += 1.88 * ((rx * (m[k - 1] + m[k + 1]) + ry * (bas + m[k + nx]) + 1) / total - m[k]);
      }
    }
  }
  const max = m.reduce((a, b) => Math.max(a, b), 1e-9);
  for (let k = 0; k < m.length; k++) donnees[4 * k + 3] = Math.max(0, m[k] / max) ** 0.55;
  champ = donnees;
  return champ;
}

const inter = (a, b, t) => a + (b - a) * t;
/** Version à plat : chemins SVG (y vers le bas), contours d'abord. */
export function traitsBuste() {
  const { tete, torse } = contours();
  const f = (n) => n.toFixed(3);
  const chemin = (pts) => `M${pts.map(([x, y]) => `${f(x)} ${f(-y)}`).join('L')}`;
  const symetrique = (pts) => [...pts].reverse().map(([x, y]) => [-x, y]);
  const visible = torse.filter(([x, y]) => x > largeur(tete, y) && y > -1.06);
  const res = [chemin([...symetrique(visible), ...visible]), `${chemin([...tete, ...symetrique(tete)])}Z`]; // torse, puis tête par-dessus
  for (let n = 1; n < 20; n++) {
    const pts = [];
    for (let i = -20; i <= 20; i++) { const x = (i / 20) * 0.415; const [h, b] = hauteurs(tete, Math.abs(x)); pts.push([x, inter(b, h, n / 20)]); }
    res.push(chemin(pts));
  }
  const epaule = visible.filter(([, y]) => y < -0.36);
  for (const t of [0.84, 0.68, 0.52, 0.36, 0.2]) for (const s of [1, -1]) res.push(chemin(epaule.map(([x, y]) => [s * inter(0.56, x, t), inter(-1.06, y, t)])));
  return res;
}

/* ------------------------------------------------------------------ version animée */

const CADRE = { l: 2.7, h: 2.75, y: 0.12 }; // plan qui porte le dessin

/** Souris : autour d'elle, la matière gonfle et se laisse entraîner. `deplace` : sens direct (particules) ; `source` : sens inverse (dessin). */
const SOURIS = /* glsl */`
  uniform vec3 uSouris;     // position, et présence (0 à 1)
  uniform vec2 uElan;       // retard de la matière sur la souris
  uniform float uRide;      // avance des rides qui partent de la souris
  vec2 deplace(vec2 p) {
    vec2 e = p - uSouris.xy;
    float d = length(e);
    return (uElan + 0.5 * e + 0.014 * smoothstep(0.0, 0.16, d) * e / max(d, 0.02) * sin(d * 24.0 - uRide)) * uSouris.z * exp(-d * d / 0.1);
  }
  vec2 source(vec2 p) { return p - deplace(p); }`;

const VS_VISAGE = /* glsl */`
  varying vec2 vP;
  void main() { vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

const FS_VISAGE = /* glsl */`${SOURIS}
  uniform sampler2D tChamp;
  uniform vec3 uTeinte;
  uniform float uPhase;     // avance plus vite quand il parle
  uniform float uBalayage;  // réflexion : une bande de lumière monte et descend
  uniform float uOndes;     // écoute : ondes dans la silhouette
  uniform float uParole;    // 0..1 : présence de la lumière orange
  uniform float uVoix;      // 0..1 : intensité de la voix
  uniform float uForce;
  uniform float uTrait;     // épaisseur des lignes (pixels physiques)
  uniform vec2 uTour;       // léger mouvement de tête
  varying vec2 vP;

  vec4 lire(vec2 p) {
    vec2 n = vec2(${CHAMP_BUSTE.nx}.0, ${CHAMP_BUSTE.ny}.0);
    vec2 q = vec2(abs(p.x) / ${CHAMP_BUSTE.x1}, (p.y - (${CHAMP_BUSTE.y0})) / ${(CHAMP_BUSTE.y1 - CHAMP_BUSTE.y0).toFixed(2)});
    return texture2D(tChamp, (clamp(q, 0.0, 1.0) * (n - 1.0) + 0.5) / n);
  }
  /** Ligne nette au pixel près ; les lignes trop serrées se fondent en une lueur continue. */
  float ligne(float k) {
    float w = fwidth(k);
    float a = 1.0 - smoothstep(uTrait * 0.5, uTrait * 0.5 + 1.0, abs(fract(k) - 0.5) / max(w, 1e-5));
    return mix(a, 0.3, smoothstep(0.22, 0.5, w));
  }
  float contour(float d) {
    float a = abs(d);
    return 1.25 * exp(-pow(a / 0.0165, 2.0)) + 0.5 * exp(-a / 0.034) + 0.15 * exp(-a / 0.11);
  }
  /** Deux nappes de lumière qui glissent l'une dans l'autre : le mouvement est continu, sans à-coup. */
  float chaleur(vec2 p) {
    vec2 q = (p - vec2(${HALO.x.toFixed(2)}, ${HALO.y.toFixed(2)})) / vec2(${HALO.rx.toFixed(2)}, ${HALO.ry.toFixed(2)});
    q += 0.16 * sin(vec2(q.y * 2.6 + uPhase * 0.9, q.x * 2.3 - uPhase * 0.7));
    q += 0.07 * sin(vec2(q.y * 5.3 - uPhase * 1.5, q.x * 4.7 + uPhase * 1.2));
    vec2 a = q - 0.3 * vec2(sin(uPhase * 0.62), cos(uPhase * 0.47));
    vec2 b = q - 0.42 * vec2(cos(uPhase * 0.53 + 1.0), sin(uPhase * 0.71 + 2.0));
    float taille = 1.0 + 0.22 * uVoix;
    return min(1.0, 0.72 * exp(-dot(a, a) * 1.15 / taille) + 0.42 * exp(-dot(b, b) * 2.0 / taille));
  }
  vec3 feu(float h) {
    vec3 c = mix(vec3(0.75, 0.07, 0.0), vec3(1.0, 0.24, 0.01), smoothstep(0.08, 0.45, h));
    return mix(c, vec3(1.0, 0.56, 0.07), smoothstep(0.5, 1.0, h));
  }

  void main() {
    vec2 p = source(vP);
    vec4 F = lire(p);
    float dh = F.r, dt = F.b;
    float aa = fwidth(p.x);
    float tete = 1.0 - smoothstep(-aa, aa, dh);
    float torse = (1.0 - smoothstep(-aa, aa, dt)) * (1.0 - tete);
    float bas = smoothstep(-1.12, -0.72, p.y);
    float pres = uSouris.z * exp(-dot(vP - uSouris.xy, vP - uSouris.xy) / 0.1);
    float anime = 0.7 * pres + 1.4 * uBalayage * exp(-pow((p.y - 0.15 - 0.8 * sin(uPhase * 1.4)) * 7.0, 2.0))
      + 0.9 * uOndes * pow(0.5 + 0.5 * sin(length(p - vec2(0.0, 0.27)) * 15.0 + uPhase * 4.0), 4.0);
    vec3 clair = mix(uTeinte, vec3(0.3, 0.86, 1.0), 0.6);
    vec3 c = vec3(0.0);

    // Tête : lignes de niveau, ondulées par la voix
    float fond = smoothstep(0.0, -0.3, dh);
    vec2 pv = p + uTour * fond;
    float h = chaleur(pv) * smoothstep(-0.01, -0.17, dh);
    float onde = sin(pv.x * 10.0 + uPhase * 1.9) + 0.55 * sin(pv.x * 19.0 - uPhase * 2.7) + 0.3 * sin(pv.x * 31.0 + uPhase * 3.4);
    float v = lire(pv).g + h * uParole * (0.007 + 0.017 * uVoix) * onde;
    float kt = v * ${LIGNES_TETE}.0;
    float grain = 0.66 + 0.34 * sin(pv.x * 260.0 + floor(kt) * 2.4);
    float lt = ligne(kt) * tete;
    float bord = exp(dh / 0.075);
    float eteint = 1.0 - 0.92 * uParole * smoothstep(0.06, 0.4, h);
    c += mix(uTeinte, clair, 0.35 + 0.5 * bord) * lt * grain * (0.34 + 0.75 * bord + anime) * eteint;
    vec3 f = feu(h) * uParole * smoothstep(0.02, 0.4, h) * (0.78 + 0.42 * uVoix) * tete;
    c += f * (0.36 + 0.34 * h) + (f + vec3(0.25, 0.2, 0.05) * h * h * uParole) * lt * 1.3;

    // Torse : courbes autour des épaules, dorées près du cou quand il parle
    float ks = F.a * ${LIGNES_TORSE}.0;
    float ls = ligne(ks + 0.35) * torse;
    float grainS = 0.62 + 0.38 * sin((p.x + p.y) * 190.0 + floor(ks) * 1.9) * sin((p.x - p.y) * 190.0);
    float bordS = exp(dt / 0.08);
    vec3 cs = mix(mix(uTeinte, clair, 0.4), vec3(1.0, 0.5, 0.14), uParole * 0.6 * exp(-pow(p.x / 0.3, 2.0)));
    c += cs * ls * grainS * (0.3 + 0.8 * bordS + anime) * bas;

    // Filaments dorés : deux paires qui descendent du cou et se rejoignent
    float x = abs(p.x);
    float y = p.y;
    float haut = smoothstep(-0.56, -0.2, y);
    float zigzag = haut * (0.010 * sin(y * 47.0 + 1.0) + 0.007 * sin(y * 83.0) + 0.003 * sin(y * 171.0));
    float e1 = abs(x - (0.012 + 0.125 * pow(haut, 0.85) + zigzag));
    float e2 = abs(x - (0.012 + 0.175 * pow(smoothstep(-0.66, -0.22, y), 1.1) - zigzag * 0.9));
    float zone = torse * smoothstep(-1.05, -0.55, y) * smoothstep(-0.2, -0.27, y);
    float flux = 0.62 + 0.38 * sin(y * 13.0 + uPhase * 3.2);
    float coeur = exp(-pow(e1 / 0.0065, 2.0)) + 0.6 * exp(-pow(e2 / 0.005, 2.0));
    float lueur = exp(-e1 / 0.024) + 0.5 * exp(-e2 / 0.02);
    c += (vec3(1.0, 0.56, 0.12) * coeur + vec3(1.0, 0.25, 0.015) * lueur * 0.28) * zone * flux * uParole * (0.75 + 0.45 * uVoix);

    // Contour lumineux, d'un seul trait de la tête aux épaules
    float cT = contour(dh), cS = contour(dt) * smoothstep(-0.01, 0.03, dh) * bas;
    float trait = max(cT, cS);
    c += mix(uTeinte, clair, smoothstep(0.25, 1.2, trait)) * trait * (0.92 + 0.3 * anime);

    float opaque = max(tete, torse * bas) * 0.94;
    c += vec3(0.0015, 0.005, 0.014) * opaque;
    float bordure = smoothstep(1.35, 1.12, abs(vP.x)) * smoothstep(1.49, 1.25, vP.y); // aucune coupure nette au bord du plan
    gl_FragColor = vec4(c * uForce * max(bordure, opaque), opaque);
    #include <colorspace_fragment>
  }`;

/** Particules : naissent sur le contour, s'éloignent et s'éteignent ; gerbe au sommet du crâne. */
const VS_ECLATS = /* glsl */`${SOURIS}
  attribute vec2 aSens;
  attribute vec4 aHasard;   // phase, vitesse, portée, taille
  uniform float uPhase;
  uniform float uTaille;
  uniform float uVoix;
  varying float vVie;
  varying float vGros;
  void main() {
    float vie = fract(aHasard.x + uPhase * (0.025 + 0.05 * aHasard.y));
    float loin = aHasard.z * (1.0 + 0.35 * uVoix);
    vec2 p = position.xy + aSens * loin * (1.0 - (1.0 - vie) * (1.0 - vie));
    p += vec2(sin(uPhase * 0.7 + aHasard.x * 50.0), cos(uPhase * 0.6 + aHasard.y * 40.0)) * 0.012 * vie;
    p += deplace(p);
    vGros = aHasard.w;
    vVie = (1.0 - vie) * smoothstep(0.0, 0.06, vie) * (0.7 + 0.3 * sin(uPhase * 2.0 + aHasard.x * 90.0));
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 0.02, 1.0);
    gl_PointSize = uTaille * (0.9 + 2.3 * aHasard.w * aHasard.w);
  }`;
const FS_ECLATS = /* glsl */`
  uniform vec3 uTeinte;
  uniform float uForce;
  varying float vVie;
  varying float vGros;
  void main() {
    float a = smoothstep(0.5, 0.22, length(gl_PointCoord - 0.5));
    gl_FragColor = vec4(mix(uTeinte, vec3(0.45, 0.88, 1.0), 0.3 + 0.5 * vGros) * a * vVie * 1.25 * uForce, 1.0);
    #include <colorspace_fragment>
  }`;

/** Départs et directions des particules, tirage reproductible. */
function semer() {
  const { tete, torse } = contours();
  const bords = [];
  for (const [courbe, garder] of [[tete, ([, y]) => y > 0.02], [torse, ([x, y]) => x > largeur(tete, y) && y > -1.02]]) {
    for (let i = 1; i < courbe.length; i++) {
      const a = courbe[i - 1], b = courbe[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (l && garder(a)) for (let k = 0; k < Math.ceil(l / 0.01); k++) bords.push([a, b, [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]]);
    }
  }
  let graine = 11;
  const hasard = () => ((graine = (graine * 16807) % 2147483647) / 2147483647);
  const position = new Float32Array(PARTICULES * 3), sens = new Float32Array(PARTICULES * 2), alea = new Float32Array(PARTICULES * 4);
  for (let i = 0; i < PARTICULES; i++) {
    const gerbe = i < PARTICULES * 0.2;
    const s = hasard() < 0.5 ? -1 : 1;
    let x, y, nx, ny, portee;
    if (gerbe) { // au sommet : plus haut vers le milieu
      x = (hasard() + hasard() - 1) * 0.24; y = 0.985 - x * x * 0.9;
      nx = -x * 0.5 + (hasard() - 0.5) * 0.2; ny = 1; portee = 0.3 * hasard() * Math.exp(-((x / 0.12) ** 2)) + 0.07 * hasard();
    } else {
      const [a, b, n] = bords[Math.floor(hasard() * bords.length)], t = hasard();
      x = s * inter(a[0], b[0], t); y = inter(a[1], b[1], t);
      nx = s * n[0] + (hasard() - 0.5) * 0.5; ny = n[1] + (hasard() - 0.5) * 0.5 + 0.1; portee = 0.03 + 0.17 * hasard() ** 2;
    }
    position.set([x, y, 0], 3 * i); sens.set([nx, ny], 2 * i);
    alea.set([hasard(), hasard(), portee, hasard() ** 3], 4 * i);
  }
  return { position, sens, alea };
}

/**
 * Visage animé à ajouter au centre du réseau. `additif` et `transparent` : mélanges de la scène.
 * Renvoie { objet, definirEtat(etat), definirRatio(r), animer(temps, secondes, lumiere), survoler(x, y), quitter(), phrase() }.
 */
export function creerBuste(THREE, { additif, transparent }) {
  const source = champBuste();
  const demi = new Uint16Array(source.length);
  for (let i = 0; i < source.length; i++) demi[i] = THREE.DataUtils.toHalfFloat(source[i]);
  const texture = new THREE.DataTexture(demi, CHAMP_BUSTE.nx, CHAMP_BUSTE.ny, THREE.RGBAFormat, THREE.HalfFloatType);
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  const u = {
    tChamp: { value: texture }, uTeinte: { value: new THREE.Color(TEINTES.veille) }, uPhase: { value: 0 }, uBalayage: { value: 0 }, uOndes: { value: 0 },
    uParole: { value: 0 }, uVoix: { value: 0 }, uForce: { value: 1 }, uTaille: { value: 2 }, uTrait: { value: 1 }, uTour: { value: new THREE.Vector2() },
    uSouris: { value: new THREE.Vector3() }, uElan: { value: new THREE.Vector2() }, uRide: { value: 0 },
  };
  const geometrie = new THREE.PlaneGeometry(CADRE.l, CADRE.h).translate(0, CADRE.y, 0);
  const visage = new THREE.Mesh(geometrie, transparent(THREE, new THREE.ShaderMaterial({ vertexShader: VS_VISAGE, fragmentShader: FS_VISAGE, uniforms: u, extensions: { derivatives: true } })));
  const semis = semer();
  const geoEclats = new THREE.BufferGeometry();
  geoEclats.setAttribute('position', new THREE.BufferAttribute(semis.position, 3));
  geoEclats.setAttribute('aSens', new THREE.BufferAttribute(semis.sens, 2));
  geoEclats.setAttribute('aHasard', new THREE.BufferAttribute(semis.alea, 4));
  const eclats = new THREE.Points(geoEclats, additif(THREE, new THREE.ShaderMaterial({ vertexShader: VS_ECLATS, fragmentShader: FS_ECLATS, uniforms: u })));
  eclats.frustumCulled = false;
  visage.renderOrder = 3; eclats.renderOrder = 4;
  const objet = new THREE.Group();
  objet.add(visage, eclats);

  const cible = new THREE.Color(TEINTES.veille);
  const souris = { x: 0, y: 0, la: false }, traine = { x: 0, y: 0 }; // `traine` : la matière, qui rattrape la souris avec un temps de retard
  let etat = 'veille', accent = 0, lireVoix = () => null;
  const vers = (x, c, v) => { x.value += (c - x.value) * v; };
  return {
    objet,
    definirEtat(e) { etat = ETATS_JARVIS.includes(e) ? e : 'veille'; cible.setHex(TEINTES[etat]); },
    definirRatio(r) { u.uTaille.value = Math.max(1.4, r * 1.05); u.uTrait.value = Math.max(0.7, r * 0.45); },
    phrase() { accent = 1; },
    /** Souris au-dessus du dessin, dans son repère : la structure se déforme autour d'elle et la suit. */
    survoler(x, y) {
      if (u.uSouris.value.z < 0.02) { u.uSouris.value.set(x, y, 0.02); traine.x = x; traine.y = y; } // arrivée : pas de traînée depuis l'ancienne place
      souris.x = x; souris.y = y; souris.la = true;
    },
    /** Souris partie : la structure reprend sa forme. */
    quitter() { souris.la = false; },
    /** Niveau réel de la voix de Jarvis (0 à 1), ou null : intensité simulée. */
    ecouterVoix(f) { lireVoix = f ?? (() => null); },
    animer(t, s, lumiere) {
      const v = 1 - Math.exp(-s * 4);
      const parle = etat === 'parole';
      u.uTeinte.value.lerp(cible, v);
      u.uPhase.value += s * (1 + 0.9 * u.uParole.value + 0.5 * u.uVoix.value);
      vers(u.uBalayage, etat === 'reflexion' ? 1 : 0, v);
      vers(u.uOndes, etat === 'ecoute' ? 1 : 0, v);
      vers(u.uParole, parle ? 1 : 0, v);
      // Voix de Jarvis : volume réel. Voix du téléphone : l'iPhone ne donne pas son volume, intensité simulée, en vagues lentes et lissées
      const voix = 0.5 + 0.26 * Math.sin(t * 5.1) + 0.18 * Math.sin(t * 3.2 + 1.3) + 0.14 * Math.sin(t * 7.7 + 0.4);
      const reel = parle ? lireVoix() : null;
      vers(u.uVoix, parle ? Math.max(0.08, reel ?? voix) : 0, 1 - Math.exp(-s * (reel == null ? 7 : 14)));
      accent *= Math.exp(-s * 2);
      const souffle = 0.5 + 0.5 * Math.sin((t * 2 * Math.PI) / 5);
      u.uForce.value = lumiere * (0.94 + 0.08 * souffle + 0.08 * accent);
      u.uTour.value.set(Math.sin(t * 0.43) * 0.022, Math.sin(t * 0.31 + 1) * 0.014);
      const m = u.uSouris.value, suit = 1 - Math.exp(-s * 16), rattrape = 1 - Math.exp(-s * 3.2);
      m.x += (souris.x - m.x) * suit;
      m.y += (souris.y - m.y) * suit;
      m.z += ((souris.la ? 1 : 0) - m.z) * (1 - Math.exp(-s * (souris.la ? 8 : 3.5)));
      traine.x += (m.x - traine.x) * rattrape;
      traine.y += (m.y - traine.y) * rattrape;
      const ex = m.x - traine.x, ey = m.y - traine.y, k = 0.22 / Math.max(0.22, Math.hypot(ex, ey)); // étirement borné : les lignes ne se croisent pas
      u.uRide.value = (t * 5) % (2 * Math.PI);
      u.uElan.value.set(ex * k, ey * k);
      objet.scale.setScalar(1 + 0.006 * souffle);
    },
    liberer() { texture.dispose(); },
  };
}
