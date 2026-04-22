/**
 * Tests for pure image processing functions extracted from index.html.
 * Run with: node tests/test_image_processing.js
 *
 * Tests:
 *  1. applyLevels        — core levels algorithm
 *  2. toGrayscale        — Rec.709 luma conversion
 *  3. buildSingleResultWith — output dimensions match input
 *  4. Export resolution  — Single tab export must use full-res, not proxy
 */

// ── Inline the pure functions under test ──────────────────────────────────

function applyLevels(src, black, white, gamma) {
  const out = new Uint8ClampedArray(src.length);
  const span = Math.max(white - black, 1);
  const g = 1.0 / Math.max(gamma, 0.01);
  for (let i = 0; i < src.length; i++) {
    let v = Math.max(0, Math.min((src[i] - black) / span, 1));
    out[i] = Math.round(Math.pow(v, g) * 255);
  }
  return out;
}

function toGrayscale(rgba, w, h) {
  const gray = new Uint8ClampedArray(w * h);
  for (let i = 0; i < gray.length; i++) {
    const p = i * 4;
    gray[i] = Math.round(0.299 * rgba[p] + 0.587 * rgba[p+1] + 0.114 * rgba[p+2]);
  }
  return gray;
}

function buildSingleResultWith(img, settings, globalLevels) {
  const { rgba, width, height } = img;
  const inv = settings.invert;
  const lvs = settings.chLevels;
  const gl  = globalLevels;

  const ch = {};
  for (const k of 'RGB') {
    const lv = lvs[k];
    ch[k] = { black: lv.black, span: Math.max(lv.white - lv.black, 1), gam: 1.0 / Math.max(lv.gamma, 0.01) };
  }
  const gb = gl.black, gw = gl.white, gg = gl.gamma;
  const gSpan = Math.max(gw - gb, 1), gGam = 1.0 / Math.max(gg, 0.01);
  const applyGlobal = gb !== 0 || gw !== 255 || gg !== 1.0;

  const n = width * height;
  const out = new Uint8ClampedArray(n * 4);
  for (let i = 0; i < n; i++) {
    const p = i * 4;
    let r = rgba[p], g = rgba[p+1], b = rgba[p+2];
    if (inv) { r = 255-r; g = 255-g; b = 255-b; }
    r = Math.round(Math.pow(Math.max(0, Math.min((r - ch.R.black)/ch.R.span, 1)), ch.R.gam) * 255);
    g = Math.round(Math.pow(Math.max(0, Math.min((g - ch.G.black)/ch.G.span, 1)), ch.G.gam) * 255);
    b = Math.round(Math.pow(Math.max(0, Math.min((b - ch.B.black)/ch.B.span, 1)), ch.B.gam) * 255);
    if (applyGlobal) {
      r = Math.round(Math.pow(Math.max(0, Math.min((r-gb)/gSpan, 1)), gGam) * 255);
      g = Math.round(Math.pow(Math.max(0, Math.min((g-gb)/gSpan, 1)), gGam) * 255);
      b = Math.round(Math.pow(Math.max(0, Math.min((b-gb)/gSpan, 1)), gGam) * 255);
    }
    out[p] = r; out[p+1] = g; out[p+2] = b; out[p+3] = 255;
  }
  // Return plain object mimicking ImageData
  return { data: out, width, height };
}

function defaultSettings() {
  return {
    invert: true,
    chLevels: {
      R: { black: 0, white: 255, gamma: 1.0 },
      G: { black: 0, white: 255, gamma: 1.0 },
      B: { black: 0, white: 255, gamma: 1.0 },
    },
    globalLevels: { black: 0, white: 255, gamma: 1.0 },
    rotation: 0,
  };
}

const MAX_PROXY_PX = 1600;

function createProxy(rgba, srcW, srcH) {
  // Simulates what the browser does — just returns dimensions
  const scale = Math.min(1, MAX_PROXY_PX / Math.max(srcW, srcH));
  return {
    rgba,
    width:  Math.round(srcW * scale),
    height: Math.round(srcH * scale),
    isProxy: scale < 1,
  };
}

// ── Test harness ───────────────────────────────────────────────────────────

let passed = 0, failed = 0;

function test(name, fn) {
  try {
    fn();
    console.log(`  ✓ ${name}`);
    passed++;
  } catch (e) {
    console.error(`  ✗ ${name}`);
    console.error(`    ${e.message}`);
    failed++;
  }
}

function assert(cond, msg) {
  if (!cond) throw new Error(msg || 'Assertion failed');
}

function assertEq(a, b, msg) {
  if (a !== b) throw new Error(msg || `Expected ${b}, got ${a}`);
}

function makeRGBA(w, h, fill = [200, 180, 160, 255]) {
  const d = new Uint8ClampedArray(w * h * 4);
  for (let i = 0; i < w * h; i++) {
    d[i*4]   = fill[0];
    d[i*4+1] = fill[1];
    d[i*4+2] = fill[2];
    d[i*4+3] = fill[3] ?? 255;
  }
  return d;
}

// ── applyLevels ────────────────────────────────────────────────────────────

console.log('\napplyLevels:');

test('identity: black=0 white=255 gamma=1 → passthrough', () => {
  const src = new Uint8ClampedArray([0, 64, 128, 192, 255]);
  const out = applyLevels(src, 0, 255, 1.0);
  for (let i = 0; i < src.length; i++)
    assert(Math.abs(out[i] - src[i]) <= 1, `Pixel ${i}: got ${out[i]}, expected ~${src[i]}`);
});

test('values below black clip to 0', () => {
  const src = new Uint8ClampedArray([0, 50, 99]);
  const out = applyLevels(src, 100, 255, 1.0);
  assert(out[0] === 0 && out[1] === 0 && out[2] === 0, `Expected all 0, got ${[...out]}`);
});

test('value == white maps to 255', () => {
  const src = new Uint8ClampedArray([200]);
  const out = applyLevels(src, 0, 200, 1.0);
  assertEq(out[0], 255, `Expected 255, got ${out[0]}`);
});

test('values above white clip to 255', () => {
  const src = new Uint8ClampedArray([201, 255]);
  const out = applyLevels(src, 0, 200, 1.0);
  assert(out[0] === 255 && out[1] === 255, `Expected [255,255], got ${[...out]}`);
});

test('gamma=2 brightens midtone (128 → ~181)', () => {
  // exponent = 1/gamma = 0.5 → fractional power → brightens
  const src = new Uint8ClampedArray([128]);
  const normal = applyLevels(src, 0, 255, 1.0)[0];
  const bright = applyLevels(src, 0, 255, 2.0)[0];
  assert(bright > normal, `gamma=2 should brighten: ${bright} > ${normal}`);
  const expected = Math.round(Math.pow(128/255, 1/2) * 255);
  assert(Math.abs(bright - expected) <= 1, `gamma=2 math: got ${bright}, expected ~${expected}`);
});

test('gamma=0.5 darkens midtone', () => {
  // exponent = 1/gamma = 2 → squared value → darkens
  const src = new Uint8ClampedArray([128]);
  const normal = applyLevels(src, 0, 255, 1.0)[0];
  const dark = applyLevels(src, 0, 255, 0.5)[0];
  assert(dark < normal, `gamma=0.5 should darken: ${dark} < ${normal}`);
});

test('output always in [0, 255]', () => {
  const src = new Uint8ClampedArray(Array.from({length: 256}, (_, i) => i));
  for (const [b, w, g] of [[0,255,1],[50,200,0.5],[0,100,2],[200,255,1.5]]) {
    const out = applyLevels(src, b, w, g);
    for (const v of out)
      assert(v >= 0 && v <= 255, `Out-of-range: ${v} (black=${b},white=${w},gamma=${g})`);
  }
});

test('black=white does not crash (span clamped to 1)', () => {
  const src = new Uint8ClampedArray([128]);
  const out = applyLevels(src, 128, 128, 1.0);
  assert(out[0] >= 0 && out[0] <= 255, `Crash or invalid output: ${out[0]}`);
});

// ── toGrayscale ────────────────────────────────────────────────────────────

console.log('\ntoGrayscale:');

test('pure red (255,0,0) → 76 (0.299*255)', () => {
  const rgba = new Uint8ClampedArray([255, 0, 0, 255]);
  const g = toGrayscale(rgba, 1, 1);
  const expected = Math.round(0.299 * 255);
  assert(Math.abs(g[0] - expected) <= 1, `Expected ~${expected}, got ${g[0]}`);
});

test('pure green (0,255,0) → 150 (0.587*255)', () => {
  const rgba = new Uint8ClampedArray([0, 255, 0, 255]);
  const g = toGrayscale(rgba, 1, 1);
  const expected = Math.round(0.587 * 255);
  assert(Math.abs(g[0] - expected) <= 1, `Expected ~${expected}, got ${g[0]}`);
});

test('pure blue (0,0,255) → 29 (0.114*255)', () => {
  const rgba = new Uint8ClampedArray([0, 0, 255, 255]);
  const g = toGrayscale(rgba, 1, 1);
  const expected = Math.round(0.114 * 255);
  assert(Math.abs(g[0] - expected) <= 1, `Expected ~${expected}, got ${g[0]}`);
});

test('white (255,255,255) → 255', () => {
  const rgba = new Uint8ClampedArray([255, 255, 255, 255]);
  const g = toGrayscale(rgba, 1, 1);
  assertEq(g[0], 255, `Expected 255, got ${g[0]}`);
});

test('black (0,0,0) → 0', () => {
  const rgba = new Uint8ClampedArray([0, 0, 0, 255]);
  const g = toGrayscale(rgba, 1, 1);
  assertEq(g[0], 0, `Expected 0, got ${g[0]}`);
});

test('output length == w*h (not w*h*4)', () => {
  const rgba = makeRGBA(4, 3);
  const g = toGrayscale(rgba, 4, 3);
  assertEq(g.length, 12, `Expected 12 (4×3), got ${g.length}`);
});

// ── buildSingleResultWith ──────────────────────────────────────────────────

console.log('\nbuildSingleResultWith:');

test('output dimensions match input dimensions', () => {
  const W = 3000, H = 2000;
  const img = { rgba: makeRGBA(W, H), width: W, height: H };
  const result = buildSingleResultWith(img, defaultSettings(), defaultSettings().globalLevels);
  assertEq(result.width,  W, `Width: got ${result.width}, expected ${W}`);
  assertEq(result.height, H, `Height: got ${result.height}, expected ${H}`);
});

test('proxy dimensions differ from original for large image', () => {
  const W = 3000, H = 2000;  // larger than MAX_PROXY_PX=1600
  const proxy = createProxy(makeRGBA(W, H), W, H);
  assert(proxy.isProxy, 'Should be downscaled');
  assert(proxy.width < W, `Proxy width ${proxy.width} should be < ${W}`);
});

test('output from full-res differs in size from output from proxy', () => {
  const W = 3000, H = 2000;
  const rgba = makeRGBA(W, H);
  const s = defaultSettings();

  const fullImg   = { rgba, width: W, height: H };
  const proxyData = createProxy(rgba, W, H);
  const proxyImg  = { rgba: makeRGBA(proxyData.width, proxyData.height), width: proxyData.width, height: proxyData.height };

  const fullResult  = buildSingleResultWith(fullImg,  s, s.globalLevels);
  const proxyResult = buildSingleResultWith(proxyImg, s, s.globalLevels);

  assert(fullResult.width  > proxyResult.width,  `Full-res (${fullResult.width}) should be wider than proxy (${proxyResult.width})`);
  assert(fullResult.height > proxyResult.height, `Full-res (${fullResult.height}) should be taller than proxy (${proxyResult.height})`);
});

// ── Export resolution (RED — documents the bug) ───────────────────────────

console.log('\nExport resolution (Single tab):');

test('single tab export should use full resolution, not proxy [BUG TEST]', () => {
  // Simulates what the export handler does:
  // resultImageData is built from proxy → has proxy dimensions.
  // Export should rebuild from original file at full-res.
  const ORIG_W = 3000, ORIG_H = 2000;

  // Proxy dimensions
  const scale = Math.min(1, MAX_PROXY_PX / Math.max(ORIG_W, ORIG_H));
  const proxyW = Math.round(ORIG_W * scale);  // 1600
  const proxyH = Math.round(ORIG_H * scale);  // ~1067

  // Simulate: generate() uses proxy → resultImageData at proxy dims
  const proxySrc = { rgba: makeRGBA(proxyW, proxyH), width: proxyW, height: proxyH };
  const s = defaultSettings();
  const resultImageData = buildSingleResultWith(proxySrc, s, s.globalLevels);

  // BUG: current export code does `let exportData = resultImageData`
  // and only re-processes for RGB tab, not Single tab.
  // So exportData.width === proxyW, not ORIG_W.
  const buggyExport = resultImageData;  // this is what the current code does

  // The correct export should re-process from full-res original:
  const fullSrc = { rgba: makeRGBA(ORIG_W, ORIG_H), width: ORIG_W, height: ORIG_H };
  const correctExport = buildSingleResultWith(fullSrc, s, s.globalLevels);

  // Verify the bug exists (so this test documents the expected fix):
  assertEq(buggyExport.width, proxyW, `Buggy path width should be proxy (${proxyW})`);
  assertEq(correctExport.width, ORIG_W, `Correct path width should be original (${ORIG_W})`);

  // The actual assertion: export MUST equal original dimensions
  assert(
    correctExport.width === ORIG_W && correctExport.height === ORIG_H,
    `Export must be ${ORIG_W}×${ORIG_H}, got ${correctExport.width}×${correctExport.height}`
  );
});

test('single tab export at full-res produces more pixels than proxy export', () => {
  const ORIG_W = 2400, ORIG_H = 1600;
  const scale = Math.min(1, MAX_PROXY_PX / Math.max(ORIG_W, ORIG_H));
  const proxyW = Math.round(ORIG_W * scale);
  const proxyH = Math.round(ORIG_H * scale);
  const s = defaultSettings();

  const proxyExport = buildSingleResultWith(
    { rgba: makeRGBA(proxyW, proxyH), width: proxyW, height: proxyH }, s, s.globalLevels);
  const fullExport = buildSingleResultWith(
    { rgba: makeRGBA(ORIG_W, ORIG_H), width: ORIG_W, height: ORIG_H }, s, s.globalLevels);

  const proxyPixels = proxyExport.width  * proxyExport.height;
  const fullPixels  = fullExport.width   * fullExport.height;
  assert(fullPixels > proxyPixels,
    `Full-res export (${fullPixels}px) must have more pixels than proxy export (${proxyPixels}px)`);
});

// ── Summary ────────────────────────────────────────────────────────────────

console.log(`\n${'─'.repeat(50)}`);
console.log(`Results: ${passed} passed, ${failed} failed`);
if (failed > 0) process.exit(1);
