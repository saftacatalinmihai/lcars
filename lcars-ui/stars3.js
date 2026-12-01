/* stars3.js — the star chart in three dimensions (docs/design/star-chart-3d.md).

   A plain script: the console's stellar cartography (S, in 3D) puts a
   <script> for it in the page the first time it charts in depth, and the
   deck loads it with its own (slice 5: its platforms' sky and the chart
   stepped into are laid out and drawn by this file). It defines one global,
   `lcarsStars3`, and needs nothing of either page: THREE is handed to
   starView3 by the caller, which has imported it as a module.

   - starLayout3: index.html's starLayout with a third axis. Self-contained,
     because it is also the whole source of the worker that runs it
     (starWorker3 builds the worker from the functions' own text, so the
     worker and the main-thread fallback cannot drift).
   - starBall3: the layout into a unit ball, opened up so clusters stay apart
     but can be flown among; starPack3 / starUnpack3: the int16 packing the
     kept layout (`lay3` in the `lcars-stars` store) is written in.
   - starView3: the renderer and the focus-and-orbit rig (design A3, A4): one
     THREE.Points for the stars, one for the selection and hits, a camera
     that always looks at a focus. Draws only when asked (render): a still
     chart costs no frames at all. */
(function (G) {
"use strict";

const S3 = { K: 12, EPOCHS: 200, WARM: 50, NEG: 5, PROBE: 4, A: 1.577, B: 0.8951, SEED: 0x5ca1ab1e };
const Q = 2000;          // the int16 packing: a unit ball's coordinate times this

function s3rng(seed) {                    // mulberry32, index.html's starRng
  let a = seed >>> 0;
  const f = () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  f.state = () => a;                          // for s3pull, which goes on from here inline
  return f;
}

// index.html's starLayout, with z: n unit vectors of d, packed in X, to n
// points in space. Yields when over() says the slice is spent; progress(0..1).
// Warm as starLayout is: `warm` = { x, y, z, free } (NaN where a star has no
// kept place, free[i] 1 where it may move): no principal components, only
// the free stars' neighbours searched, only they pulled, S3.WARM rounds.
function* starLayout3(n, d, X, over, progress, warm) {
  const x = new Float32Array(n), y = new Float32Array(n), z = new Float32Array(n);
  const rnd = s3rng(S3.SEED), k = Math.min(S3.K, n - 1);
  if (n < 5 || k < 2) {
    for (let i = 0; i < n; i++) { x[i] = 6 * Math.cos(i * 2.4); y[i] = 6 * Math.sin(i * 2.4); z[i] = (i % 3) - 1; }
    return { x, y, z };
  }
  const dot = (a, ao, b, bo) => { let s = 0; for (let t = 0; t < d; t++) s += a[ao + t] * b[bo + t]; return s; };
  const free = warm ? Uint8Array.from(warm.free) : null;
  if (warm) {
    x.set(warm.x); y.set(warm.y); z.set(warm.z);
    for (let i = 0; i < n; i++) if (x[i] !== x[i]) free[i] = 1;
  } else {
    // 1. the first three principal components, by power iteration
    const mean = new Float32Array(d);
    for (let i = 0; i < n; i++) for (let t = 0; t < d; t++) mean[t] += X[i * d + t] / n;
    const comps = [], outs = [x, y, z];
    for (let c = 0; c < 3; c++) {
      let v = new Float32Array(d);
      for (let t = 0; t < d; t++) v[t] = Math.sin(t * (c + 1) * 1.7) + 0.5;
      for (let it = 0; it < 16; it++) {
        const w = new Float32Array(d);
        for (let i = 0; i < n; i++) {
          if ((i & 255) === 0 && over()) { progress(0.1 * (c * 16 + it) / 48); yield; }
          const b = i * d;
          let s = 0;
          for (let t = 0; t < d; t++) s += (X[b + t] - mean[t]) * v[t];
          for (let t = 0; t < d; t++) w[t] += (X[b + t] - mean[t]) * s;
        }
        for (const p of comps) { const dp = dot(w, 0, p, 0); for (let t = 0; t < d; t++) w[t] -= dp * p[t]; }
        const nn = Math.sqrt(dot(w, 0, w, 0)) || 1;
        for (let t = 0; t < d; t++) w[t] /= nn;
        v = w;
      }
      comps.push(v);
      for (let i = 0; i < n; i++) { let s = 0; for (let t = 0; t < d; t++) s += (X[i * d + t] - mean[t]) * v[t]; outs[c][i] = s; }
    }
    let ext = 0;
    for (let i = 0; i < n; i++) ext = Math.max(ext, Math.abs(x[i]), Math.abs(y[i]), Math.abs(z[i]));
    const sc0 = ext > 0 ? 10 / ext : 1;
    for (let i = 0; i < n; i++) for (const o of outs) o[i] = o[i] * sc0 + (rnd() - 0.5) * 0.01;
  }
  progress(0.1);
  // 2. every star's k nearest by cosine, searched in the buckets round the
  //    pivots nearest it (index.html's step 2, unchanged)
  const nb = new Int32Array(n * k).fill(-1), ns = new Float32Array(n * k).fill(-2);
  const lo = new Float32Array(n).fill(-2), lop = new Int32Array(n);
  const offer = (i, j, s) => {
    if (s <= lo[i]) return;
    const b = i * k;
    for (let t = 0; t < k; t++) if (nb[b + t] === j) return;
    nb[b + lop[i]] = j; ns[b + lop[i]] = s;
    let m = 0;
    for (let t = 1; t < k; t++) if (ns[b + t] < ns[b + m]) m = t;
    lo[i] = ns[b + m]; lop[i] = m;
  };
  const M = Math.max(1, Math.round(Math.sqrt(n))), P = Math.min(M, S3.PROBE);
  const PV = new Float32Array(M * d);
  for (let c = 0; c < M; c++) PV.set(X.subarray(Math.floor(c * n / M) * d, Math.floor(c * n / M) * d + d), c * d);
  const near = new Int32Array(n * P), score = new Float32Array(P);
  const assign = function* () {
    for (let i = 0; i < n; i++) {
      if ((i & 63) === 0 && over()) yield;
      const bn = i * P;
      score.fill(-3);
      for (let c = 0; c < M; c++) {
        const s = dot(X, i * d, PV, c * d);
        if (s <= score[P - 1]) continue;
        let at = P - 1;
        while (at > 0 && score[at - 1] < s) { score[at] = score[at - 1]; near[bn + at] = near[bn + at - 1]; at--; }
        score[at] = s; near[bn + at] = c;
      }
    }
  };
  yield* assign();
  // the pivots moved to their buckets' middles and all sorted again; not warm
  // (index.html's starLayout says why)
  if (!free) {
    PV.fill(0);
    for (let i = 0; i < n; i++) { const bc = near[i * P] * d; for (let t = 0; t < d; t++) PV[bc + t] += X[i * d + t]; }
    for (let c = 0; c < M; c++) {
      let s = 0;
      for (let t = 0; t < d; t++) s += PV[c * d + t] * PV[c * d + t];
      s = s > 0 ? 1 / Math.sqrt(s) : 0;
      for (let t = 0; t < d; t++) PV[c * d + t] *= s;
    }
    yield* assign();
  }
  progress(0.22);
  const bucket = [];
  for (let c = 0; c < M; c++) bucket.push([]);
  for (let i = 0; i < n; i++) bucket[near[i * P]].push(i);
  for (let i = 0; i < n; i++) {
    if ((i & 15) === 0 && over()) { progress(0.22 + 0.38 * i / n); yield; }
    if (free && !free[i]) continue;
    for (let p = 0; p < P; p++) for (const j of bucket[near[i * P + p]]) {
      if (j === i) continue;
      const s = dot(X, i * d, X, j * d);
      offer(i, j, s);
      if (!free || free[j]) offer(j, i, s);
    }
  }
  progress(0.6);
  // warm: a star with no kept place where its nearest placed ones are
  if (free) {
    for (let pass = 0, left = 1; pass < 4 && left; pass++) {
      left = 0;
      for (let i = 0; i < n; i++) {
        if (x[i] === x[i]) continue;
        let wx = 0, wy = 0, wz = 0, ws = 0;
        for (let t = 0; t < k; t++) {
          const j = nb[i * k + t];
          if (j < 0 || x[j] !== x[j]) continue;
          const w = Math.pow(Math.max(0.01, ns[i * k + t]), 8);
          wx += x[j] * w; wy += y[j] * w; wz += z[j] * w; ws += w;
        }
        const r = ws ? 1 / ws : 0;
        if (ws || pass === 3) { x[i] = wx * r + (rnd() - 0.5) * 0.3; y[i] = wy * r + (rnd() - 0.5) * 0.3; z[i] = wz * r + (rnd() - 0.5) * 0.3; }
        else left++;
      }
    }
  }
  // 3. UMAP's fuzzy neighbourhoods, made symmetric
  const target = Math.log2(k), wt = new Map();
  for (let i = 0; i < n; i++) {
    if ((i & 255) === 0 && over()) yield;
    if (free && !free[i]) continue;
    const b = i * k;
    let rho = Infinity;
    for (let t = 0; t < k; t++) if (nb[b + t] >= 0) rho = Math.min(rho, 1 - ns[b + t]);
    let lo2 = 0, hi = Infinity, sig = 1;
    for (let it = 0; it < 64; it++) {
      let sum = 0;
      for (let t = 0; t < k; t++) if (nb[b + t] >= 0) sum += Math.exp(-Math.max(0, 1 - ns[b + t] - rho) / sig);
      if (Math.abs(sum - target) < 1e-5) break;
      if (sum > target) { hi = sig; sig = (lo2 + hi) / 2; } else { lo2 = sig; sig = hi === Infinity ? sig * 2 : (lo2 + hi) / 2; }
    }
    for (let t = 0; t < k; t++) { const j = nb[b + t]; if (j >= 0) wt.set(i * n + j, Math.exp(-Math.max(0, 1 - ns[b + t] - rho) / sig)); }
  }
  const ehs = [], ets = [], ew = [];
  for (const [key, a] of wt) {
    const i = Math.floor(key / n), j = key - i * n, b = wt.get(j * n + i) || 0, w = a + b - a * b;
    ehs.push(i); ets.push(j); ew.push(w);
    if (!b) { ehs.push(j); ets.push(i); ew.push(w); }
  }
  const eh = Int32Array.from(ehs), et = Int32Array.from(ets);
  progress(0.65);
  // 4. the springs pulled, in three dimensions
  const E = eh.length;
  let wmax = 0;
  for (let e = 0; e < E; e++) wmax = Math.max(wmax, ew[e]);
  const every = new Float32Array(E), next = new Float32Array(E), everyNeg = new Float32Array(E), nextNeg = new Float32Array(E);
  for (let e = 0; e < E; e++) { every[e] = next[e] = wmax / ew[e]; everyNeg[e] = nextNeg[e] = every[e] / S3.NEG; }
  // the rounds in s3pull (index.html's starPull, with z): a plain function
  // V8 optimises once; the strangers go on from rnd's state
  const rs = Uint32Array.of(rnd.state()), EP = free ? S3.WARM : S3.EPOCHS;
  for (let ep = 0; ep < EP; ep++) {
    const alpha = 1 - ep / EP;
    for (let e0 = 0; e0 < E; e0 += 1024) {
      s3pull(x, y, z, n, eh, et, every, next, everyNeg, nextNeg, ep, alpha, e0, Math.min(E, e0 + 1024), rs, free);
      if (over()) { progress(0.65 + 0.35 * ep / EP); yield; }
    }
  }
  return { x, y, z };
}

// one round of starLayout3's springs, edges e0 to e1: index.html's
// starPull with z (the strangers' mulberry32 inline on rs[0]; warm, only a
// free star moves; d2^b by Math.pow, which Chromium does faster than exp-log)
function s3pull(x, y, z, n, eh, et, every, next, everyNeg, nextNeg, ep, alpha, e0, e1, rs, free) {
  const A = S3.A, B = S3.B;
  let a = rs[0];
  for (let e = e0; e < e1; e++) {
    if (next[e] > ep) continue;
    const i = eh[e], j = et[e], fi = !free || free[i] === 1;
    let dx = x[i] - x[j], dy = y[i] - y[j], dz = z[i] - z[j], d2 = dx * dx + dy * dy + dz * dz;
    if (d2 > 0) {
      const pw = Math.pow(d2, B), g = (-2 * A * B * pw / d2) / (A * pw + 1);
      let gx = g * dx, gy = g * dy, gz = g * dz;
      gx = (gx > 4 ? 4 : gx < -4 ? -4 : gx) * alpha; gy = (gy > 4 ? 4 : gy < -4 ? -4 : gy) * alpha; gz = (gz > 4 ? 4 : gz < -4 ? -4 : gz) * alpha;
      if (fi) { x[i] += gx; y[i] += gy; z[i] += gz; }
      if (!free || free[j] === 1) { x[j] -= gx; y[j] -= gy; z[j] -= gz; }
    }
    next[e] += every[e];
    const neg = Math.floor((ep - nextNeg[e]) / everyNeg[e]);
    if (fi) for (let p = 0; p < neg; p++) {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      const m = Math.floor(((t ^ (t >>> 14)) >>> 0) / 4294967296 * n);
      if (m === i) continue;
      dx = x[i] - x[m]; dy = y[i] - y[m]; dz = z[i] - z[m]; d2 = dx * dx + dy * dy + dz * dz;
      let gx = 4, gy = 4, gz = 4;
      if (d2 > 0) {
        const g = 2 * B / ((0.001 + d2) * (A * Math.pow(d2, B) + 1));
        gx = g * dx; gy = g * dy; gz = g * dz;
        gx = gx > 4 ? 4 : gx < -4 ? -4 : gx; gy = gy > 4 ? 4 : gy < -4 ? -4 : gy; gz = gz > 4 ? 4 : gz < -4 ? -4 : gz;
      }
      x[i] += gx * alpha; y[i] += gy * alpha; z[i] += gz * alpha;
    }
    nextNeg[e] += neg * everyNeg[e];
  }
  rs[0] = a;
}

/* Into a unit ball (the deck's chartLay): the 98th percentile of the
   distance from the middle is 1. UMAP packs each cluster tight and leaves
   the ball mostly empty, which reads as a few blobs far off; each star keeps
   its direction from the middle, and its distance moves part way toward its
   rank's place in an evenly filled ball, so clusters stay apart and in order
   but open up enough to be among. Returns Float32Array(n * 3). */
function starBall3(x, y, z) {
  const n = x.length, pos = new Float32Array(n * 3);
  if (!n) return pos;
  let mx = 0, my = 0, mz = 0;
  for (let i = 0; i < n; i++) { mx += x[i] / n; my += y[i] / n; mz += z[i] / n; }
  const dist = new Float32Array(n);
  for (let i = 0; i < n; i++) dist[i] = Math.hypot(x[i] - mx, y[i] - my, z[i] - mz);
  const order = Array.from({ length: n }, (_, i) => i).sort((a, b) => dist[a] - dist[b]);
  const R = dist[order[Math.floor(n * 0.98)]] || 1;
  const rank = new Float32Array(n);
  order.forEach((i, k) => { rank[i] = Math.cbrt((k + 0.5) / n); });
  for (let i = 0; i < n; i++) {
    const d = dist[i] || 1e-6, want = 0.4 * Math.min(1.2, d / R) + 0.6 * rank[i];
    pos[i * 3] = (x[i] - mx) / d * want; pos[i * 3 + 1] = (y[i] - my) / d * want; pos[i * 3 + 2] = (z[i] - mz) / d * want;
  }
  return pos;
}
// unit-ball coordinates (scaled by `s`, default 1) to the kept int16 and back
function starPack3(pos, s) {
  const k = Q / (s || 1), q = new Int16Array(pos.length);
  for (let i = 0; i < pos.length; i++) q[i] = Math.max(-32000, Math.min(32000, Math.round(pos[i] * k)));
  return q;
}
function starUnpack3(q, s) {
  const k = (s || 1) / Q, pos = new Float32Array(q.length);
  for (let i = 0; i < q.length; i++) pos[i] = q[i] * k;
  return pos;
}

/* The layout off the main thread, null where a worker cannot be had (the
   caller then runs starLayout3 a slice a frame). Posts {p} as it goes and
   {done, x, y, z} at the end, the arrays transferred. */
function starWorker3() {
  if (typeof Worker !== "function" || typeof Blob !== "function" ||
      typeof URL === "undefined" || !URL.createObjectURL) return null;
  const src = `const S3 = ${JSON.stringify(S3)};\n${s3rng}\n${starLayout3}\n${s3pull}
onmessage = ev => {
  const { n, d, X, warm } = ev.data;
  let next = performance.now() + 150, p = 0;
  const job = starLayout3(n, d, X, () => performance.now() > next, v => { p = v; }, warm);
  let r;
  while (!(r = job.next()).done) if (performance.now() > next) { postMessage({ p }); next = performance.now() + 150; }
  postMessage({ p: 1, done: true, x: r.value.x, y: r.value.y, z: r.value.z }, [r.value.x.buffer, r.value.y.buffer, r.value.z.buffer]);
};`;
  try {
    const url = URL.createObjectURL(new Blob([src], { type: "text/javascript" }));
    const w = new Worker(url);
    URL.revokeObjectURL(url);
    return w;
  } catch (e) { return null; }
}

/* ---------- the view ----------
   starView3(THREE, canvas, opts) -> view, or throws when WebGL2 cannot be
   had (the caller keeps its 2D chart). opts.lost() is called once if the
   context is lost later; the view is then dead and the caller falls back.
   opts.renderer: a WebGLRenderer the caller owns and draws its own scene
   with (the deck's), borrowed rather than a second context made (a phone
   keeps few): the view then never sizes it nor disposes it, and draws into
   it only on render().

   The lift (setLift): the focus drawn that many CSS pixels above the
   middle, by the camera's view offset, so a star flown to sits in the open
   sky above a card that covers the lower half of a phone's chart. It eases
   with a flight, or on its own over FLY_MS.

   The rig (design A4): the camera always looks at a focus from `dist` away,
   at a yaw and a pitch. One finger orbits (orbit), a pinch dollies toward
   the focus on a log scale and never through it (dolly), two fingers pan
   the focus in the screen's plane (pan). A flight (flyTo) eases the focus
   and the distance over FLY_MS and ends a little off the star, so its
   neighbours are round it; any touch stops it (stop).

   Per frame the main thread does a camera matrix and two uniforms; the
   colours, sizes and dimming are attributes set when they change. Picking
   projects every star on a tap only, never per frame.

   The chart in time (docs/design/star-chart-time.md): each star's birth on
   the play clock (`born`, setBirth) and its age from the first entry to the
   last as 0..1 (`ad`, setAges) are attributes written once when the mode
   starts; the clock is one uniform (setClock) and the age ramp another
   (setAge). A star not born yet is put off the screen at size 0, so it
   costs no fragment; a newborn is a bright white point that settles into
   its colour over `tau`. Off, `now` is NOW_OFF and `born` all 0, and the
   flash term is exactly 0: the picture is today's to the bit. */
const FLY_MS = 600;
const PICK_PX = 22;
const NEAR_PX = 2 * PICK_PX;   // a desk's near miss (the deck): no star, but not open sky either
const DIM = 0.18;           // a dimmed star's brightness, as the 2D chart's
const MARKS = 25;           // the selection and the hits, at most
const FOV = 55;
const LINES = 8;            // the selected star's nearest, drawn
const NAME_PX = [13, 30];   // a constellation's name on the screen, its least and most height in CSS pixels
const NOW_OFF = 1e30;       // the clock when the chart is not in time: every star born long ago

function starView3(THREE, canvas, opts) {
  opts = opts || {};
  const shared = opts.renderer || null;
  let renderer = shared;
  if (!shared) {
    const gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "low-power" });
    if (!gl) throw new Error("no WebGL2");
    renderer = new THREE.WebGLRenderer({ canvas, context: gl, antialias: false });
    renderer.setClearColor(0x000000, 1);
  }
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);
  const camera = new THREE.PerspectiveCamera(FOV, 1, 0.01, 1000);
  let n = 0, pos = null, radius = 1, w = 1, h = 1, dpr = 1, dead = false;
  const focus = new THREE.Vector3(), rig = { yaw: 0.6, pitch: 0.35, dist: 3 };
  let fly = null, lift = 0, liftT = 0, liftAt = NaN;
  // a gesture or a key takes over from a flight: the lift goes to where it was going
  const halt = () => { fly = null; lift = liftT; };

  // the stars: the deck's additive point without its twinkle, a dim
  // attribute (1 lit, DIM dimmed), and a fog past the focus so a cloud of
  // thousands has a front and a back
  const geo = new THREE.BufferGeometry();
  const mat = new THREE.ShaderMaterial({
    uniforms: { px: { value: 1 }, fd: { value: 3 }, fr: { value: 3 }, cap: { value: 12 },
                now: { value: NOW_OFF }, tau: { value: 0.6 }, age: { value: 0 },
                // the age ramp, cool to warm: the page's --blue, --purple, --orange, --amber
                r0: { value: new THREE.Color(0x99ccff) }, r1: { value: new THREE.Color(0xcc99cc) },
                r2: { value: new THREE.Color(0xff9900) }, r3: { value: new THREE.Color(0xffcc66) } },
    transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    vertexShader: `uniform float px, fd, fr, cap, now, tau, age; uniform vec3 r0, r1, r2, r3;
      attribute vec3 col; attribute float sz, dim, born, ad;
      varying vec3 vC;
      void main(){
        float a = now - born;
        // not born yet: off the screen, no fragments
        if (a < 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; vC = vec3(0.0); return; }
        float fl = exp(-a / tau);
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        float z = max(0.001, -mv.z);
        float fog = clamp(1.0 - (z - fd) / fr, 0.28, 1.0);
        vec3 c = col;
        if (age > 0.5) c = ad < 0.5 ? mix(r0, r1, ad * 2.0) : ad < 0.9 ? mix(r1, r2, (ad - 0.5) / 0.4) : mix(r2, r3, (ad - 0.9) / 0.1);
        vC = mix(c, vec3(1.0), fl * 0.6) * dim * fog * (1.0 + 1.8 * fl);
        gl_PointSize = clamp(sz * px / z * (1.0 + 1.6 * fl), 1.5, cap * (1.0 + fl));
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `varying vec3 vC;
      void main(){
        vec2 q = gl_PointCoord - 0.5; float r = length(q) * 2.0;
        if (r > 1.0) discard;
        float core = smoothstep(0.5, 0.0, r), halo = (1.0 - r) * 0.45;
        gl_FragColor = vec4(vC * (core * 1.1 + halo * 0.6), 1.0);
      }`,
  });
  const pts = new THREE.Points(geo, mat);
  pts.frustumCulled = false;
  scene.add(pts);

  // the selection and the hits: rings, drawn over the stars
  const mgeo = new THREE.BufferGeometry();
  const mpos = new Float32Array(MARKS * 3), mcol = new Float32Array(MARKS * 3), msz = new Float32Array(MARKS);
  mgeo.setAttribute("position", new THREE.BufferAttribute(mpos, 3));
  mgeo.setAttribute("col", new THREE.BufferAttribute(mcol, 3));
  mgeo.setAttribute("sz", new THREE.BufferAttribute(msz, 1));
  mgeo.setDrawRange(0, 0);
  const mmat = new THREE.ShaderMaterial({
    uniforms: { px: { value: 1 } },
    transparent: true, depthWrite: false, depthTest: false,
    vertexShader: `uniform float px; attribute vec3 col; attribute float sz; varying vec3 vC;
      void main(){
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vC = col;
        gl_PointSize = clamp(sz * px / max(0.001, -mv.z), 14.0, 40.0);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `varying vec3 vC;
      void main(){
        float r = length(gl_PointCoord - 0.5) * 2.0;
        float a = smoothstep(0.62, 0.72, r) * (1.0 - smoothstep(0.86, 0.98, r));
        if (a <= 0.01) discard;
        gl_FragColor = vec4(vC, a);
      }`,
  });
  const marks = new THREE.Points(mgeo, mmat);
  marks.frustumCulled = false;
  marks.renderOrder = 1;
  scene.add(marks);

  // the selected star's nearest, as lines from it (design A5)
  const lgeo = new THREE.BufferGeometry(), lpos = new Float32Array(LINES * 2 * 3);
  lgeo.setAttribute("position", new THREE.BufferAttribute(lpos, 3));
  lgeo.setDrawRange(0, 0);
  const lmat = new THREE.LineBasicMaterial({ color: 0xff9900, transparent: true, opacity: 0.5,
                                             depthTest: false, depthWrite: false, toneMapped: false });
  const lines = new THREE.LineSegments(lgeo, lmat);
  lines.frustumCulled = false;
  scene.add(lines);

  // the constellations' names, sprites at their middles in space; each
  // frame faded by its distance from the camera, so the near ones lead
  let names = [];
  const dropNames = () => {
    for (const sp of names) { scene.remove(sp); sp.material.map.dispose(); sp.material.dispose(); }
    names = [];
  };

  const onLost = ev => {
    ev.preventDefault();
    if (dead) return;
    dead = true;
    if (opts.lost) opts.lost();
  };
  canvas.addEventListener("webglcontextlost", onLost);

  const clampDist = d => Math.max(radius * 0.02, Math.min(radius * 8, d));
  function place() {
    // the lift, as a view offset: the image moved up, the focus with it
    // (only when it changed: setViewOffset remakes the projection)
    if (lift !== liftAt) {
      liftAt = lift;
      if (Math.abs(lift) < 0.5) camera.clearViewOffset();
      else camera.setViewOffset(w, h, 0, lift, w, h);
    }
    const cp = Math.cos(rig.pitch);
    camera.position.set(focus.x + rig.dist * cp * Math.sin(rig.yaw), focus.y + rig.dist * Math.sin(rig.pitch),
                        focus.z + rig.dist * cp * Math.cos(rig.yaw));
    camera.lookAt(focus);
    camera.updateMatrixWorld();
    // pixels per unit at a depth of 1 (the shaders divide by the depth);
    // the fog starts at the focus and is whole a radius beyond it
    const ppu = h * dpr * 0.5 / Math.tan(THREE.MathUtils.degToRad(FOV / 2));
    mat.uniforms.px.value = ppu * radius * 0.006;
    mmat.uniforms.px.value = ppu * radius * 0.02;
    mat.uniforms.fd.value = rig.dist;
    mat.uniforms.fr.value = radius * 1.4;
    mat.uniforms.cap.value = 12 * dpr;
    // a name keeps between NAME_PX's sizes on the screen: a sprite's own
    // perspective would fill the view with one passed close by, and leave
    // the far ones unreadable specks
    const upp = 2 * Math.tan(THREE.MathUtils.degToRad(FOV / 2)) / h;   // units per pixel at a depth of 1
    for (const sp of names) {
      const d = camera.position.distanceTo(sp.userData.at);
      // the chart in time fades a name in as its constellation fills (setNameAlpha)
      const al = sp.userData.alpha === undefined ? 1 : sp.userData.alpha;
      sp.material.opacity = Math.max(0.12, Math.min(0.85, (radius * 3 - d) / (radius * 2))) * al;
      sp.visible = al > 0.01;
      const hgt = Math.max(NAME_PX[0] * upp * d, Math.min(NAME_PX[1] * upp * d, radius * 0.05));
      sp.scale.set(sp.userData.aspect * hgt, hgt, 1);
      sp.position.set(sp.userData.at.x, sp.userData.at.y + hgt * 0.8, sp.userData.at.z);
    }
  }
  // a flight to a point, ending `d1` from it
  function flyAt(to, d1, now, still) {
    fly = { t0: now, f0: focus.clone(), f1: to, d0: rig.dist, d1: clampDist(d1), l0: lift };
    if (still) view.step(now + FLY_MS);
  }

  const view = {
    get n() { return n; },
    get dead() { return dead; },
    get flying() { return !!fly; },
    rig, focus,
    /* pos: Float32Array(n*3); col: Float32Array(n*3) 0..1; sz: Float32Array(n) */
    setData(p, col, sz) {
      n = p.length / 3; pos = p;
      geo.setAttribute("position", new THREE.BufferAttribute(p, 3));
      geo.setAttribute("col", new THREE.BufferAttribute(col, 3));
      geo.setAttribute("sz", new THREE.BufferAttribute(sz, 1));
      geo.setAttribute("dim", new THREE.BufferAttribute(new Float32Array(n).fill(1), 1));
      geo.setAttribute("born", new THREE.BufferAttribute(new Float32Array(n), 1));
      geo.setAttribute("ad", new THREE.BufferAttribute(new Float32Array(n), 1));
      mat.uniforms.now.value = NOW_OFF;
      let r2 = 0;
      for (let i = 0; i < n; i++) r2 = Math.max(r2, p[i * 3] ** 2 + p[i * 3 + 1] ** 2 + p[i * 3 + 2] ** 2);
      radius = Math.sqrt(r2) || 1;
    },
    // the colours again (Float32Array(n*3), 0..1), the places kept
    setColors(col) {
      geo.setAttribute("col", new THREE.BufferAttribute(col, 3));
    },
    // dim(i) -> true to dim star i
    setDim(fn) {
      const a = geo.getAttribute("dim");
      if (!a) return;
      for (let i = 0; i < n; i++) a.array[i] = fn(i) ? DIM : 1;
      a.needsUpdate = true;
    },
    /* The chart in time. setBirth(Float32Array n) each star's birth on the
       play clock, or null for none (all 0); setAges(Float32Array n) each
       one's age, 0 the first entry and 1 the last; both written once when a
       mode starts, never per frame. setClock(t, tau): the clock (null: off,
       every star as today) and the flash's length, both in the play's
       seconds. setAge(on): the age ramp for the colours. setNameAlpha(a):
       each name's alpha, in setLabels' order (at most a few dozen). */
    setBirth(b) {
      const a = geo.getAttribute("born");
      if (!a) return;
      if (b) a.array.set(b); else a.array.fill(0);
      a.needsUpdate = true;
    },
    setAges(v) {
      const a = geo.getAttribute("ad");
      if (!a) return;
      a.array.set(v);
      a.needsUpdate = true;
    },
    setClock(t, tau) {
      mat.uniforms.now.value = t === null || t === undefined ? NOW_OFF : t;
      if (tau) mat.uniforms.tau.value = tau;
    },
    setAge(on) { mat.uniforms.age.value = on ? 1 : 0; },
    setNameAlpha(a) {
      for (let k = 0; k < names.length; k++) names[k].userData.alpha = a ? a[k] : undefined;
      if (!a) for (const sp of names) sp.visible = true;
    },
    // the attributes' versions, for a check that nothing is written per frame
    get versions() { return ["position", "col", "sz", "dim", "born", "ad"].map(k => { const a = geo.getAttribute(k); return a ? a.version : -1; }); },
    // [[index, "#rrggbb"], ...], the selection last so it is drawn on top
    setMarks(list) {
      const c = new THREE.Color();
      const m = Math.min(MARKS, list.length);
      for (let k = 0; k < m; k++) {
        const i = list[k][0];
        mpos[k * 3] = pos[i * 3]; mpos[k * 3 + 1] = pos[i * 3 + 1]; mpos[k * 3 + 2] = pos[i * 3 + 2];
        c.set(list[k][1]);
        mcol[k * 3] = c.r; mcol[k * 3 + 1] = c.g; mcol[k * 3 + 2] = c.b;
        msz[k] = list[k][2] || 1;
      }
      for (const nm of ["position", "col", "sz"]) mgeo.getAttribute(nm).needsUpdate = true;
      mgeo.setDrawRange(0, m);
    },
    resize(cw, ch, r) {
      w = Math.max(1, cw); h = Math.max(1, ch); dpr = Math.min(2, r || 1);
      if (shared) dpr = renderer.getPixelRatio();
      else {
        renderer.setPixelRatio(dpr);
        renderer.setSize(w, h, false);
      }
      camera.aspect = w / h;
      camera.clearViewOffset();
      liftAt = NaN;                       // the offset again, at the new size
      camera.updateProjectionMatrix();
    },
    // the whole cloud in the frame: the middle, and far enough back that the
    // ball's 96% radius fits the narrower side
    fit() {
      halt();
      focus.set(0, 0, 0);
      if (n) {
        let sx = 0, sy = 0, sz = 0;
        for (let i = 0; i < n; i++) { sx += pos[i * 3]; sy += pos[i * 3 + 1]; sz += pos[i * 3 + 2]; }
        focus.set(sx / n, sy / n, sz / n);
      }
      const half = Math.tan(THREE.MathUtils.degToRad(FOV / 2)) * Math.min(1, w / h);
      rig.dist = clampDist(radius * 0.92 / half);
    },
    orbit(dx, dy) {
      halt();
      rig.yaw -= dx * 0.006;
      rig.pitch = Math.max(-1.5, Math.min(1.5, rig.pitch + dy * 0.006));
    },
    // f > 1 farther, < 1 closer: multiplied, so a pinch feels the same near
    // and far, and clamped short of the focus
    dolly(f) {
      halt();
      rig.dist = clampDist(rig.dist * f);
    },
    // the focus moved with the fingers, in the screen's plane, by pixels
    pan(dx, dy) {
      halt();
      place();
      const upp = 2 * rig.dist * Math.tan(THREE.MathUtils.degToRad(FOV / 2)) / h;
      const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0);
      const up = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
      focus.addScaledVector(right, -dx * upp).addScaledVector(up, dy * upp);
    },
    flyTo(i, now, still) {
      if (i < 0 || i >= n) return;
      // a little off the star: close enough that it leads, far enough that
      // its neighbours are in the frame round it
      flyAt(new THREE.Vector3(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]), radius * 0.22, now, still);
    },
    // a flight that frames these stars: their bounding sphere (the middle,
    // and the farthest of them from it) fills the narrower side
    frame(idx, now, still) {
      idx = idx.filter(i => i >= 0 && i < n);
      if (!idx.length) return;
      if (idx.length === 1) { view.flyTo(idx[0], now, still); return; }
      const c = new THREE.Vector3();
      for (const i of idx) c.x += pos[i * 3] / idx.length, c.y += pos[i * 3 + 1] / idx.length, c.z += pos[i * 3 + 2] / idx.length;
      let r = 0;
      for (const i of idx) r = Math.max(r, Math.hypot(pos[i * 3] - c.x, pos[i * 3 + 1] - c.y, pos[i * 3 + 2] - c.z));
      const half = Math.sin(THREE.MathUtils.degToRad(FOV / 2)) * Math.min(1, w / h);
      flyAt(c, Math.max(radius * 0.12, r * 1.25 / half), now, still);
    },
    // flight under the keys (W A S D Q E): the focus and the camera moved
    // together along the view, across it and up it, by a share of the
    // distance to the focus, so a step feels the same near and far
    move(fwd, right, up) {
      halt();
      place();
      const step = Math.max(radius * 0.01, rig.dist * 0.12);
      const f = new THREE.Vector3().subVectors(focus, camera.position).normalize();
      const r = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0);
      const u = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
      focus.addScaledVector(f, fwd * step).addScaledVector(r, right * step).addScaledVector(u, up * step);
    },
    // a key for where the camera is, to tell a frame that moved from one that did not
    camKey() {
      return [focus.x, focus.y, focus.z, rig.yaw, rig.pitch, rig.dist].map(v => v.toFixed(4)).join(",");
    },
    // from star i to each of `to` (at most LINES), or none
    setLines(i, to) {
      const m = i >= 0 ? Math.min(LINES, to.length) : 0;
      for (let k = 0; k < m; k++) {
        const j = to[k];
        lpos.set([pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2], pos[j * 3], pos[j * 3 + 1], pos[j * 3 + 2]], k * 6);
      }
      lgeo.getAttribute("position").needsUpdate = true;
      lgeo.setDrawRange(0, m * 2);
    },
    // [{text, at: [x, y, z], col: "#rrggbb"}]: the constellations' names
    setLabels(list) {
      dropNames();
      if (typeof document === "undefined") return;
      for (const l of list) {
        const c = document.createElement("canvas"), g = c.getContext("2d");
        if (!g) continue;
        const font = "600 44px Antonio, 'Arial Narrow', sans-serif", text = String(l.text).toUpperCase();
        g.font = font;
        c.width = Math.ceil(g.measureText(text).width) + 24; c.height = 64;
        g.font = font; g.textBaseline = "middle";
        g.fillStyle = l.col || "#ff9900"; g.fillText(text, 12, 33);
        const t = new THREE.CanvasTexture(c);
        t.colorSpace = THREE.SRGBColorSpace;
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: false, depthWrite: false, toneMapped: false }));
        sp.userData.at = new THREE.Vector3(l.at[0], l.at[1], l.at[2]);
        sp.userData.aspect = c.width / c.height;
        sp.position.copy(sp.userData.at);
        sp.renderOrder = 2;
        scene.add(sp);
        names.push(sp);
      }
    },
    get labels() { return names.length; },
    get lines() { return lgeo.drawRange.count / 2; },
    /* The stars within `far` of the camera, in front of it and on the
       screen, nearest first, at most `max`: [{i, x, y, d}] in CSS pixels.
       For the titles' overlay (design A3), run every few frames, never per
       star per frame. */
    near(max, far, ok) {
      if (!n) return [];
      place();
      const m = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).elements;
      const cx = camera.position.x, cy = camera.position.y, cz = camera.position.z, f2 = far * far, out = [];
      for (let i = 0; i < n; i++) {
        const px = pos[i * 3], py = pos[i * 3 + 1], pz = pos[i * 3 + 2];
        const d2 = (px - cx) ** 2 + (py - cy) ** 2 + (pz - cz) ** 2;
        if (d2 > f2) continue;
        const cw = m[3] * px + m[7] * py + m[11] * pz + m[15];
        if (cw <= 0.01) continue;
        const sx = (m[0] * px + m[4] * py + m[8] * pz + m[12]) / cw, sy = (m[1] * px + m[5] * py + m[9] * pz + m[13]) / cw;
        if (sx < -1 || sx > 1 || sy < -1 || sy > 1) continue;
        if (ok && !ok(i)) continue;
        out.push({ i, x: (sx + 1) * 0.5 * w, y: (1 - sy) * 0.5 * h, d: Math.sqrt(d2) });
      }
      out.sort((a, b) => a.d - b.d);
      return out.slice(0, max);
    },
    get radius() { return radius; },
    stop() { halt(); },
    /* The focus drawn `px` CSS pixels above the middle (the lift, above),
       eased there with the flight under way, or over FLY_MS on its own;
       `still` puts it there at once (reduced motion). */
    setLift(px, now, still) {
      liftT = Math.max(0, Math.min(h * 0.5, px || 0));
      if (liftT === lift && !fly) return;
      if (fly) { fly.l0 = lift; fly.t0l = now; }
      else fly = { t0: now, f0: focus.clone(), f1: focus.clone(), d0: rig.dist, d1: rig.dist, l0: lift };
      if (still) view.step(now + FLY_MS * 2);
    },
    get lift() { return lift; },
    // the flight's next frame; true while it goes on
    step(now) {
      if (!fly) return false;
      const t = Math.min(1, (now - fly.t0) / FLY_MS);
      const e = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
      focus.lerpVectors(fly.f0, fly.f1, e);
      rig.dist = Math.exp(Math.log(fly.d0) + (Math.log(fly.d1) - Math.log(fly.d0)) * e);
      // the lift on its own clock when it was asked for mid-flight
      const tl = fly.t0l === undefined ? t : Math.min(1, (now - fly.t0l) / FLY_MS);
      const el = tl < 0.5 ? 4 * tl * tl * tl : 1 - Math.pow(-2 * tl + 2, 3) / 2;
      lift = fly.l0 + (liftT - fly.l0) * el;
      if (t >= 1 && tl >= 1) fly = null;
      return !!fly;
    },
    render() {
      if (dead) return;
      place();
      // the deck's renderer may have been drawing into its composer's target
      if (shared) renderer.setRenderTarget(null);
      renderer.render(scene, camera);
    },
    // the nearest star drawn within PICK_PX of (x, y) in CSS pixels (or
    // `px`: the deck's near miss), the front-most of near-equals; ok(i)
    // false skips a star (deleted)
    pick(x, y, ok, px) {
      if (!n) return -1;
      place();
      const m = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).elements;
      const R2 = (px || PICK_PX) * (px || PICK_PX);
      let best = -1, bd = R2, bz = Infinity;
      for (let i = 0; i < n; i++) {
        const px = pos[i * 3], py = pos[i * 3 + 1], pz = pos[i * 3 + 2];
        const cw = m[3] * px + m[7] * py + m[11] * pz + m[15];
        if (cw <= 0.01) continue;                      // behind the camera
        const sx = (m[0] * px + m[4] * py + m[8] * pz + m[12]) / cw;
        const sy = (m[1] * px + m[5] * py + m[9] * pz + m[13]) / cw;
        const dx = (sx + 1) * 0.5 * w - x, dy = (1 - sy) * 0.5 * h - y, d = dx * dx + dy * dy;
        if (d > R2) continue;
        // within 4 px of the best, the nearer to the camera wins
        if (d < bd - 16 || (d < bd + 16 && cw < bz)) {
          if (ok && !ok(i)) continue;
          best = i; bd = d; bz = cw;
        }
      }
      return best;
    },
    // a star's place on the screen in CSS pixels, or null behind the camera
    project(i) {
      place();
      const v = new THREE.Vector3(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]).project(camera);
      if (v.z > 1) return null;
      return { x: (v.x + 1) * 0.5 * w, y: (1 - v.y) * 0.5 * h };
    },
    dispose() {
      canvas.removeEventListener("webglcontextlost", onLost);
      geo.dispose(); mat.dispose(); mgeo.dispose(); mmat.dispose(); lgeo.dispose(); lmat.dispose();
      dropNames();
      if (shared) { dead = true; return; }      // the deck's own: not ours to give back
      renderer.dispose();
      // a phone keeps few WebGL contexts: give this one back now, not when
      // the canvas is collected
      if (!dead) { try { renderer.forceContextLoss(); } catch (e) {} }
      dead = true;
    },
  };
  return view;
}

G.lcarsStars3 = { S3, Q, NOW_OFF, FLY_MS, PICK_PX, NEAR_PX, DIM, s3rng, starLayout3, starBall3, starPack3, starUnpack3, starWorker3, starView3 };
})(typeof globalThis !== "undefined" ? globalThis : self);
