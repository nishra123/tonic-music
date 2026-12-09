// Tonic playground: mixing and mastering in plain JavaScript (runs in a Web Worker, and in Node for tests).
// A browser version of the desktop chain (engine.render): SoundFont stem + synthesized tabla stem -> mix ->
// trim -> tone + glue compression (per master preset) -> loudness to target LUFS -> peak limiter -> WAV.

export const SR = 48000;
export const SF2_GAIN = 10 ** (-6.5 / 20);   // SpessaSynth renders ~6.5 dB hotter than FluidSynth at -g 0.45

// ------------------------------------------------------------------ biquads (RBJ cookbook)

function biquad(type, f, q, gainDb, sr) {
  const A = 10 ** (gainDb / 40), w = (2 * Math.PI * f) / sr, c = Math.cos(w), s = Math.sin(w);
  const al = s / (2 * q);
  let b0, b1, b2, a0, a1, a2;
  if (type === "hp") { b0 = (1 + c) / 2; b1 = -(1 + c); b2 = b0; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === "lp") { b0 = (1 - c) / 2; b1 = 1 - c; b2 = b0; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === "peak") { b0 = 1 + al * A; b1 = -2 * c; b2 = 1 - al * A; a0 = 1 + al / A; a1 = -2 * c; a2 = 1 - al / A; }
  else if (type === "highshelf") {
    const sq = 2 * Math.sqrt(A) * al;
    b0 = A * ((A + 1) + (A - 1) * c + sq); b1 = -2 * A * ((A - 1) + (A + 1) * c); b2 = A * ((A + 1) + (A - 1) * c - sq);
    a0 = (A + 1) - (A - 1) * c + sq; a1 = 2 * ((A - 1) - (A + 1) * c); a2 = (A + 1) - (A - 1) * c - sq;
  } else throw new Error(type);
  return [b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0];
}

function filter(x, [b0, b1, b2, a1, a2]) {
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) {
    const v = x[i], y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
    x2 = x1; x1 = v; y2 = y1; y1 = y; x[i] = y;
  }
}

// ------------------------------------------------------------------ FFT convolution (reverb)

function fft(re, im, inv) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = (2 * Math.PI / len) * (inv ? 1 : -1), wr = Math.cos(ang), wi = Math.sin(ang);
    for (let i = 0; i < n; i += len) {
      let cr = 1, ci = 0;
      for (let k = 0; k < len / 2; k++) {
        const a = i + k, b = a + len / 2;
        const tr = re[b] * cr - im[b] * ci, ti = re[b] * ci + im[b] * cr;
        re[b] = re[a] - tr; im[b] = im[a] - ti; re[a] += tr; im[a] += ti;
        const nr = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = nr;
      }
    }
  }
  if (inv) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
}

/** Convolve a signal with an impulse response (overlap-add). Returns a new array of x.length. */
function convolve(x, ir) {
  let n = 1; while (n < 2 * ir.length) n <<= 1;
  const block = n - ir.length + 1;
  const hr = new Float64Array(n), hi = new Float64Array(n);
  hr.set(ir); fft(hr, hi, false);
  const out = new Float32Array(x.length);
  const re = new Float64Array(n), im = new Float64Array(n);
  for (let start = 0; start < x.length; start += block) {
    re.fill(0); im.fill(0);
    const len = Math.min(block, x.length - start);
    for (let i = 0; i < len; i++) re[i] = x[start + i];
    fft(re, im, false);
    for (let i = 0; i < n; i++) {
      const r = re[i] * hr[i] - im[i] * hi[i]; im[i] = re[i] * hi[i] + im[i] * hr[i]; re[i] = r;
    }
    fft(re, im, true);
    const end = Math.min(n, x.length - start);
    for (let i = 0; i < end; i++) out[start + i] += re[i];
  }
  return out;
}

function hallIR(seed) {                                    // the desktop's computed hall: noise * exp(-3.2 t), 2.6 s
  let s = seed >>> 0;
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296) * 2 - 1;
  const n = Math.round(2.6 * SR), ir = new Float32Array(n);
  for (let i = 0; i < n; i++) ir[i] = rnd() * Math.exp(-3.2 * i / SR);
  filter(ir, biquad("hp", 180, 0.707, 0, SR)); filter(ir, biquad("lp", 6500, 0.707, 0, SR));
  let e = 0; for (const v of ir) e += v * v;
  const k = 1 / Math.sqrt(e); for (let i = 0; i < n; i++) ir[i] *= k;   // unit energy
  return ir;
}

// ------------------------------------------------------------------ WAV in / out

export function readWavMono(buf) {
  const v = new DataView(buf.buffer ?? buf, buf.byteOffset ?? 0, buf.byteLength);
  let p = 12, fmt = null;
  while (p + 8 <= v.byteLength) {
    const id = String.fromCharCode(v.getUint8(p), v.getUint8(p + 1), v.getUint8(p + 2), v.getUint8(p + 3));
    const size = v.getUint32(p + 4, true);
    if (id === "fmt ") fmt = { ch: v.getUint16(p + 10, true), bits: v.getUint16(p + 22, true), tag: v.getUint16(p + 8, true) };
    if (id === "data") {
      const bps = fmt.bits / 8, n = Math.floor(size / (bps * fmt.ch)), out = new Float32Array(n);
      for (let i = 0; i < n; i++) {
        const o = p + 8 + i * bps * fmt.ch;
        if (fmt.tag === 3) out[i] = v.getFloat32(o, true);
        else if (bps === 3) { let x = v.getUint8(o) | (v.getUint8(o + 1) << 8) | (v.getInt8(o + 2) << 16); out[i] = x / 8388608; }
        else if (bps === 2) out[i] = v.getInt16(o, true) / 32768;
      }
      return out;
    }
    p += 8 + size + (size & 1);
  }
  throw new Error("no audio data in WAV");
}

export function writeWav(L, R, bits = 24) {
  const n = L.length, bps = bits / 8, data = n * 2 * bps;
  const buf = new ArrayBuffer(44 + data), v = new DataView(buf);
  const str = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  str(0, "RIFF"); v.setUint32(4, 36 + data, true); str(8, "WAVE"); str(12, "fmt ");
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 2, true); v.setUint32(24, SR, true);
  v.setUint32(28, SR * 2 * bps, true); v.setUint16(32, 2 * bps, true); v.setUint16(34, bits, true);
  str(36, "data"); v.setUint32(40, data, true);
  const full = bits === 24 ? 8388607 : 32767;
  let o = 44;
  for (let i = 0; i < n; i++) for (const ch of [L, R]) {
    const d = bits === 16 ? (Math.random() - Math.random()) : 0;      // TPDF dither at 16-bit
    const s = Math.max(-full - 1, Math.min(full, Math.round(ch[i] * full + d)));
    if (bits === 24) { v.setUint8(o, s & 255); v.setUint8(o + 1, (s >> 8) & 255); v.setInt8(o + 2, s >> 16); o += 3; }
    else { v.setInt16(o, s, true); o += 2; }
  }
  return new Uint8Array(buf);
}

// ------------------------------------------------------------------ synthesized tabla (one-shot SFZ events)

/** events: [seconds, sample, gain, group, off_by]; samples: name -> Float32Array (mono, 48 kHz). */
export function renderSamples(events, samples, length, reverb) {
  const dry = new Float32Array(length), fade = Math.round(0.06 * SR);
  const voices = [];
  for (const [t, name, gain, group, offBy] of events) {
    const start = Math.round(t * SR);
    for (const vc of voices) if (vc.offBy === group && vc.end > start) vc.end = start;   // choke
    voices.push({ start, data: samples[name], gain, offBy, end: Infinity });
  }
  for (const vc of voices) {
    const stop = Math.min(vc.start + vc.data.length, length, vc.end === Infinity ? Infinity : vc.end + fade);
    for (let i = vc.start; i < stop; i++) {
      const env = i >= vc.end ? 1 - (i - vc.end) / fade : 1;
      dry[i] += vc.data[i - vc.start] * vc.gain * env;
    }
  }
  const out = [Float32Array.from(dry), Float32Array.from(dry)];
  if (reverb > 0) {                                          // the desktop's hall, 22 ms pre-delay
    const wet = 0.5 * reverb, pre = Math.round(0.022 * SR);
    [hallIR(1), hallIR(2)].forEach((ir, c) => {
      const r = convolve(dry, ir);
      for (let i = pre; i < length; i++) out[c][i] += r[i - pre] * wet;
    });
  }
  return out;
}

// ------------------------------------------------------------------ mastering

const PRESETS = {      // the desktop MASTERS: tone filters, glue compressor, stereo width
  clean:     { eq: [["hp", 25, 0.707, 0]] },
  warm:      { eq: [["hp", 30, 0.707, 0], ["peak", 120, 0.9, 1.5], ["peak", 3200, 1.2, -1.2]],
               comp: { thr: 0.125, ratio: 2, att: 25, rel: 250 } },
  cinematic: { eq: [["hp", 28, 0.707, 0], ["peak", 300, 1, -2], ["peak", 4500, 1, 1.2], ["highshelf", 10000, 0.707, 2]],
               comp: { thr: 0.15, ratio: 1.8, att: 30, rel: 300 }, width: 1.15 },
  loud:      { eq: [["hp", 32, 0.707, 0], ["peak", 250, 1, -1.5], ["highshelf", 9000, 0.707, 1.5]],
               comp: { thr: 0.1, ratio: 3.5, att: 10, rel: 150 } },
  lofi:      { eq: [["hp", 60, 0.707, 0], ["lp", 9000, 0.707, 0], ["peak", 900, 1, 1.5]],
               comp: { thr: 0.12, ratio: 3, att: 15, rel: 200 } },
};

function compress([L, R], { thr, ratio, att, rel }) {
  const a = Math.exp(-1 / (att * 0.001 * SR)), r = Math.exp(-1 / (rel * 0.001 * SR));
  const tDb = 20 * Math.log10(thr), knee = 6;
  let env = 0;
  for (let i = 0; i < L.length; i++) {
    const p = (L[i] * L[i] + R[i] * R[i]) / 2;                // RMS detector, linked stereo
    env = p > env ? a * env + (1 - a) * p : r * env + (1 - r) * p;
    const lvl = 10 * Math.log10(env + 1e-12), over = lvl - tDb;
    let red = 0;
    if (over > knee / 2) red = over * (1 - 1 / ratio);
    else if (over > -knee / 2) red = ((over + knee / 2) ** 2 / (2 * knee)) * (1 - 1 / ratio);
    const g = 10 ** (-red / 20);
    L[i] *= g; R[i] *= g;
  }
}

/** Integrated loudness, ITU-R BS.1770-4 (K-weighting, 400 ms blocks, -70 / -10 LU gates). */
export function lufs([L, R]) {
  const k = (x) => {
    const y = Float32Array.from(x);
    filter(y, biquad("highshelf", 1681.97, 0.7072, 3.99984, SR));   // stage 1: head
    filter(y, biquad("hp", 38.135, 0.5003, 0, SR));                // stage 2: RLB
    return y;
  };
  const kl = k(L), kr = k(R), blk = Math.round(0.4 * SR), hop = Math.round(0.1 * SR), z = [];
  for (let s = 0; s + blk <= kl.length; s += hop) {
    let e = 0;
    for (let i = s; i < s + blk; i++) e += kl[i] * kl[i] + kr[i] * kr[i];
    z.push(e / blk);
  }
  const L_ = (m) => -0.691 + 10 * Math.log10(m);
  const abs = z.filter((m) => L_(m) > -70);
  if (!abs.length) return -70;
  const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
  const rel = L_(mean(abs)) - 10;
  const g = abs.filter((m) => L_(m) > rel);
  return L_(mean(g.length ? g : abs));
}

function limit([L, R], ceilingDb) {
  const c = 10 ** (ceilingDb / 20), look = Math.round(0.005 * SR), relK = Math.exp(-1 / (0.08 * SR));
  const n = L.length, need = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const p = Math.max(Math.abs(L[i]), Math.abs(R[i]));
    need[i] = p > c ? c / p : 1;
  }
  // gain = min of required gain over the look-ahead window, released smoothly
  const gmin = new Float32Array(n), dq = [];
  for (let i = n - 1; i >= 0; i--) {
    while (dq.length && need[dq[dq.length - 1]] >= need[i]) dq.pop();
    dq.push(i);
    while (dq[0] > i + look) dq.shift();
    gmin[i] = need[dq[0]];
  }
  let g = 1;
  for (let i = 0; i < n; i++) {
    g = gmin[i] < g ? gmin[i] : relK * g + (1 - relK) * Math.min(1, gmin[i]);
    if (g > gmin[i]) g = gmin[i];
    L[i] *= g; R[i] *= g;
  }
}

function trim([L, R]) {
  const on = (i) => Math.max(Math.abs(L[i]), Math.abs(R[i]));
  let a = 0, b = L.length - 1;
  while (a < b && on(a) < 10 ** (-75 / 20)) a++;
  while (b > a && on(b) < 10 ** (-70 / 20)) b--;
  return [L.slice(a, b + 1), R.slice(a, b + 1)];
}

export function master(stereo, preset, target) {
  const p = PRESETS[preset] ?? PRESETS.clean;
  let [L, R] = trim(stereo);
  for (const [t, f, q, g] of p.eq) { const c = biquad(t, f, q, g, SR); filter(L, c); filter(R, c); }
  if (p.comp) compress([L, R], p.comp);
  if (p.width) for (let i = 0; i < L.length; i++) {
    const m = (L[i] + R[i]) / 2, s = ((L[i] - R[i]) / 2) * p.width; L[i] = m + s; R[i] = m - s;
  }
  for (let pass = 0; pass < 3; pass++) {                    // loudness to target, then the peak limiter
    const gain = 10 ** ((target - lufs([L, R])) / 20);
    for (let i = 0; i < L.length; i++) { L[i] *= gain; R[i] *= gain; }
    limit([L, R], -2.0);
  }
  const fadeN = Math.min(L.length, Math.round(0.05 * SR));   // no click at the very end
  for (let i = 0; i < fadeN; i++) { const g = i / fadeN; L[L.length - 1 - i] *= g; R[R.length - 1 - i] *= g; }
  return [L, R];
}

export function peakDb([L, R]) {
  let p = 0; for (let i = 0; i < L.length; i++) p = Math.max(p, Math.abs(L[i]), Math.abs(R[i]));
  return 20 * Math.log10(p + 1e-12);
}
