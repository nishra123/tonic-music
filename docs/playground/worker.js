// Tonic playground worker: Python (Pyodide) runs the song script, JavaScript makes the sound.
// Everything happens on the visitor's machine: the code they type is never sent anywhere.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
import { BasicMIDI, SoundBankLoader, SpessaSynthProcessor, SpessaSynthSequencer } from "./vendor/spessasynth.js";
import * as D from "./dsp.js";

const HOME = "/tonic";
const CACHE = "tonic-playground-v1";
let py = null, bank = null, assets = null;

const say = (type, data = {}) => postMessage({ type, ...data });
const status = (text, progress = null) => say("status", { text, progress });

async function cached(url, label) {
  // The SoundFont is 32 MB: keep it in the browser's cache after the first visit.
  const cache = "caches" in self ? await caches.open(CACHE) : null;
  const hit = cache && await cache.match(url);
  if (hit) return new Uint8Array(await hit.arrayBuffer());
  const res = await fetch(url);
  if (!res.ok) throw new Error(`could not download ${label} (${res.status})`);
  const total = Number(res.headers.get("content-length")) || 0;
  const reader = res.body.getReader(), parts = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value); got += value.length;
    if (total) status(`Downloading ${label}: ${(got / 1e6).toFixed(0)} of ${(total / 1e6).toFixed(0)} MB (once)`, got / total);
  }
  const bytes = new Uint8Array(got);
  let o = 0; for (const p of parts) { bytes.set(p, o); o += p.length; }
  if (cache) await cache.put(url, new Response(bytes, { headers: { "content-type": "application/octet-stream" } }));
  return bytes;
}

async function sha256(bytes) {
  const h = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, "0")).join("");
}

async function start() {
  assets = await (await fetch("assets.json", { cache: "no-cache" })).json();
  status("Starting Python in your browser…", 0.05);
  const pyReady = loadPyodide({ env: { HOME: "/home/pyodide", TONIC_HOME: HOME, TONIC_CACHE: HOME + "/cache" } });
  const sf2 = await cached(assets.sf2, "the instrument sounds");
  if (assets.sf2_sha256 && await sha256(sf2) !== assets.sf2_sha256) {
    await caches.delete(CACHE);
    throw new Error("the instrument sounds downloaded wrongly; reload the page to try again");
  }
  py = await pyReady;
  status("Installing Tonic…", 0.85);
  await py.loadPackage("micropip");
  const micropip = py.pyimport("micropip");
  const wheel = new Uint8Array(await (await fetch(assets.wheel, { cache: "no-cache" })).arrayBuffer());
  py.FS.writeFile("/tmp/" + assets.wheel, wheel);              // same name after a rebuild: never a stale copy
  await micropip.install(["emfs:/tmp/" + assets.wheel, "mido"]);
  py.FS.mkdirTree(HOME + "/soundfonts/generaluser");
  py.FS.mkdirTree(HOME + "/cache");
  try {                                   // tuned tabla samples survive between visits (IndexedDB)
    py.FS.mount(py.FS.filesystems.IDBFS, {}, HOME + "/cache");
    await syncfs(true);
  } catch { /* private windows may refuse IndexedDB: the samples are then made again next visit */ }
  py.FS.writeFile(HOME + "/soundfonts/generaluser/GeneralUser-GS.sf2", sf2);
  py.runPython(`
import base64, json
from tonicmusic import web, __version__
from tonicmusic.compose import make, Choices
from tonicmusic.prompt import read

def _b64(b):
    return base64.b64encode(b).decode() if b else None

def js_build(code, section=None):
    r = web.build(code, section or None)
    if r.get("ok"):
        r["midi"] = _b64(r["midi"])
        r["sf2_midi"] = _b64(r["sf2_midi"])
    return json.dumps(r)

def js_compose(choices_json):
    return make(Choices(**json.loads(choices_json)))

from tonicmusic import ai

def js_ai_messages(request, code):
    return json.dumps(ai.messages(request, code))

def js_ai_check(reply, check=None, start=None):
    return json.dumps(ai.check_reply(reply, check, start))

def js_prompt(text, seed=1):
    c = read(text)
    c.seed = int(seed)
    return json.dumps({"code": make(c), "notes": c.notes, "style": c.style, "mood": c.mood})
`);
  status("Loading the instrument sounds…", 0.95);
  bank = SoundBankLoader.fromArrayBuffer(sf2.buffer);
  say("ready", { version: py.globals.get("__version__") });
}

const syncfs = populate => new Promise(res => py.FS.syncfs(populate, () => res()));
const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

function synthesize(midiBytes, seconds) {
  const midi = BasicMIDI.fromArrayBuffer(midiBytes.buffer.slice(midiBytes.byteOffset, midiBytes.byteOffset + midiBytes.byteLength));
  const synth = new SpessaSynthProcessor(D.SR, { eventsEnabled: false });
  synth.soundBankManager.addSoundBank(bank, "main");
  synth.setSystemParameter("autoAllocateVoices", true);
  const seq = new SpessaSynthSequencer(synth);
  seq.loadNewSongList([midi]); seq.play();
  const n = Math.ceil(D.SR * (Math.max(midi.duration, seconds) + 3));
  const L = new Float32Array(n), R = new Float32Array(n);
  const step = 128, report = Math.round(D.SR / step);
  for (let f = 0, k = 0; f < n; f += step, k++) {
    seq.processTick();
    synth.process(L, R, f, Math.min(step, n - f));
    if (k % report === 0) status("Playing the instruments…", 0.1 + 0.6 * f / n);
  }
  for (let i = 0; i < n; i++) { L[i] *= D.SF2_GAIN; R[i] *= D.SF2_GAIN; }
  return [L, R];
}

async function run(code, section) {
  const t0 = performance.now();
  const tabla = /\.tabla\(/.test(code) && !py.FS.analyzePath(HOME + "/cache/tabla").exists;
  status(tabla ? "Tuning the tabla to your Sa (about 15 s, only the first time)…" : "Reading your code…", 0.05);
  const r = JSON.parse(py.globals.get("js_build")(code, section ?? null));
  if (!r.ok) return say("result", { result: r });
  if (/\.tabla\(/.test(code)) syncfs(false);
  let L, R;
  if (r.sf2_midi) [L, R] = synthesize(unb64(r.sf2_midi), r.seconds);
  else { const n = Math.ceil(D.SR * (r.seconds + 3)); L = new Float32Array(n); R = new Float32Array(n); }
  for (const part of r.sfz_parts) {
    status(`Playing ${part.name}…`, 0.75);
    const samples = {};
    for (const e of part.events) samples[e[1]] ??= D.readWavMono(py.FS.readFile(part.dir + "/" + e[1]));
    const [a, b] = D.renderSamples(part.events, samples, L.length, part.reverb);
    for (let i = 0; i < L.length; i++) { L[i] += a[i]; R[i] += b[i]; }
  }
  status("Mixing and mastering…", 0.9);
  const out = D.master([L, R], r.master, r.lufs);
  const wav = D.writeWav(out[0], out[1], 16);
  r.measured = { lufs: D.lufs(out), peak: D.peakDb(out), seconds: out[0].length / D.SR,
                 ms: Math.round(performance.now() - t0) };
  delete r.sf2_midi; delete r.sfz_parts;
  say("result", { result: r, wav }, );
}

let busy = Promise.resolve();
const ready = start().catch(e => { say("fatal", { error: String(e.message || e) }); throw e; });

onmessage = ({ data }) => {
  busy = busy.then(async () => {
    try {
      await ready;
      if (data.type === "run") await run(data.code, data.section);
      else if (data.type === "compose")
        say("code", { id: data.id, code: py.globals.get("js_compose")(JSON.stringify(data.choices)) });
      else if (data.type === "ai_messages")
        say("code", { id: data.id, messages: JSON.parse(py.globals.get("js_ai_messages")(data.request, data.code)) });
      else if (data.type === "ai_check")
        say("code", { id: data.id, ...JSON.parse(py.globals.get("js_ai_check")(data.reply, data.check ?? null, data.start ?? null)) });
      else if (data.type === "prompt")
        say("code", { id: data.id, ...JSON.parse(py.globals.get("js_prompt")(data.text, data.seed ?? 1)) });
    } catch (e) {
      say("result", { result: { ok: false, error: String(e.message || e), line: null, log: "" } });
    }
  });
};
