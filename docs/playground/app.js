// Tonic playground page: editor, wizard, prompt box and player. The worker does the music.
import { EditorView, basicSetup, python, oneDark, setDiagnostics, keymap, Prec } from "./vendor/codemirror.js";

const $ = id => document.getElementById(id);
const STYLES = { pop: "Pop", rock: "Rock", lofi: "Lo-fi", edm: "EDM / house", hiphop: "Hip-hop", jazz: "Jazz",
  cinematic: "Cinematic", ambient: "Ambient", folk: "Folk / acoustic", indian: "Indian classical" };
const MOODS = ["happy", "sad", "calm", "energetic", "dark", "romantic"];
const LEADS = [["", "Style's choice"], ["acoustic_grand", "Piano"], ["electric_piano_1", "Electric piano"],
  ["overdrive_guitar", "Electric guitar"], ["nylon_guitar", "Nylon guitar"], ["violin", "Violin"],
  ["flute", "Flute"], ["alto_sax", "Saxophone"], ["trumpet", "Trumpet"], ["saw_lead", "Synth lead"],
  ["music_box", "Music box"], ["marimba", "Marimba"], ["harmonica", "Harmonica"], ["sitar", "Sitar"],
  ["bansuri", "Bansuri"], ["santoor", "Santoor"], ["sarangi", "Sarangi"], ["choir_aahs", "Choir"]];
const COLOURS = ["#7c9cff", "#5be3b0", "#ffcf6e", "#ff8fb1", "#b69cff", "#6fd3ff", "#ffa26e"];
const STORE = "tonic-playground-code";

// ---------- worker
const worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
let ready = false, running = false, queued = false, nextId = 1;
const waiting = new Map();
const post = msg => new Promise(res => { const id = nextId++; waiting.set(id, res); worker.postMessage({ ...msg, id }); });

worker.onmessage = ({ data }) => {
  if (data.type === "status") showStatus(data.text, data.progress);
  else if (data.type === "ready") {
    ready = true; $("runBtn").disabled = false;
    showStatus(`Ready (Tonic ${data.version}). Press Run or Ctrl+Enter.`, null);
    if (pendingStart) { const f = pendingStart; pendingStart = null; f(); }
  } else if (data.type === "fatal") {
    showStatus("The playground could not start.", null);
    showError(`${data.error}\n\nThe playground needs a recent Chrome, Edge, Firefox or Safari.`);
  } else if (data.type === "code") {
    waiting.get(data.id)?.(data); waiting.delete(data.id);
  } else if (data.type === "result") showResult(data.result, data.wav);
};

// ---------- editor
let view, fallback;
function makeEditor(doc) {
  try {
    view = new EditorView({
      doc, parent: $("editor"),
      extensions: [basicSetup, python(), oneDark, EditorView.lineWrapping,
        Prec.highest(keymap.of([{ key: "Mod-Enter", run: () => { runNow(); return true; } }])),
        EditorView.updateListener.of(u => { if (u.docChanged) changed(); })],
    });
  } catch (e) {
    fallback = document.createElement("textarea");
    fallback.value = doc; fallback.spellcheck = false;
    fallback.addEventListener("input", changed);
    fallback.addEventListener("keydown", e => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) runNow(); });
    $("editor").append(fallback);
  }
}
const getCode = () => view ? view.state.doc.toString() : fallback.value;
function setCode(code) {
  if (view) view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: code } });
  else fallback.value = code;
  changed(true);
}
function markError(line, message) {
  if (!view) return;
  if (!line || line > view.state.doc.lines) { view.dispatch(setDiagnostics(view.state, [])); return; }
  const l = view.state.doc.line(line);
  view.dispatch(setDiagnostics(view.state, [{ from: l.from, to: l.to, severity: "error", message }]));
  view.dispatch({ effects: EditorView.scrollIntoView(l.from, { y: "center" }) });
}

let timer = null;
function changed(fromCode = false) {
  localStorage.setItem(STORE, getCode());
  if (!fromCode) $("understood").textContent = "";
  clearTimeout(timer);
  if ($("autoRun").checked && ready) timer = setTimeout(runNow, fromCode ? 50 : 1400);
}

// ---------- run and show
function runNow() {
  clearTimeout(timer);
  if (!ready) return;
  if (running) { queued = true; return; }
  running = true; $("runBtn").disabled = true;
  worker.postMessage({ type: "run", code: getCode() });
}

function showStatus(text, progress) {
  $("status").querySelector(".msg").textContent = text;
  $("status").classList.toggle("idle", progress == null);
  $("status").querySelector("i").style.width = `${Math.round((progress ?? 0) * 100)}%`;
}
function showError(text, line) {
  $("error").hidden = false;
  $("error").innerHTML = "";
  const b = document.createElement("b");
  b.textContent = line ? `Line ${line}: ` : "Problem: ";
  $("error").append(b, document.createTextNode(text));
}

let lastUrl = null;
function showResult(r, wav) {
  running = false; $("runBtn").disabled = false;
  $("log").textContent = r.log || ""; $("logBox").hidden = !r.log;
  if (!r.ok) {
    showStatus("Fix the line in red, then it plays again.", null);
    showError(r.error, r.line);
    markError(r.line, r.error);
  } else {
    $("error").hidden = true; markError(null);
    const m = r.measured;
    showStatus(`Done in ${(m.ms / 1000).toFixed(1)} s.`, null);
    if (lastUrl) for (const u of lastUrl) URL.revokeObjectURL(u);
    const wavUrl = URL.createObjectURL(new Blob([wav], { type: "audio/wav" }));
    const midUrl = URL.createObjectURL(new Blob([Uint8Array.from(atob(r.midi), c => c.charCodeAt(0))], { type: "audio/midi" }));
    const pyUrl = URL.createObjectURL(new Blob([getCode()], { type: "text/x-python" }));
    lastUrl = [wavUrl, midUrl, pyUrl];
    const audio = $("audio"), wasPlaying = !audio.paused, at = audio.currentTime;
    audio.src = wavUrl;
    if (wasPlaying || autoplayNext) { audio.currentTime = wasPlaying ? Math.min(at, m.seconds - 1) : 0; audio.play().catch(() => {}); }
    autoplayNext = false;
    const slug = (r.title || "song").toLowerCase().replace(/\W+/g, "_").replace(/^_|_$/g, "") || "song";
    $("dlWav").href = wavUrl; $("dlWav").download = slug + ".wav";
    $("dlMid").href = midUrl; $("dlMid").download = slug + ".mid";
    $("dlPy").href = pyUrl; $("dlPy").download = slug + ".py";
    $("songTitle").textContent = r.title;
    $("facts").textContent = `${fmt(r.seconds)} · ${r.master} master · ${m.lufs.toFixed(1)} LUFS, peak ${m.peak.toFixed(1)} dBFS`;
    const tl = $("timeline"); tl.innerHTML = "";
    const total = r.sections.reduce((a, s) => Math.max(a, s.start + s.length), 0) || 1;
    r.sections.forEach((s, i) => {
      const d = document.createElement("div");
      d.style.flex = s.length; d.style.background = COLOURS[i % COLOURS.length];
      d.textContent = s.name; d.title = `${s.name}: ${fmt(s.start)} – ${fmt(s.start + s.length)}, ${Math.round(s.bpm)} BPM`;
      d.onclick = () => { audio.currentTime = s.start; audio.play(); };
      tl.append(d);
    });
    $("instruments").innerHTML = "";
    for (const inst of r.instruments) {
      const li = document.createElement("li");
      li.textContent = `${inst.name}: ${inst.what}${inst.note ? " (" + inst.note + ")" : ""}`;
      $("instruments").append(li);
    }
    $("player").hidden = false;
  }
  if (queued) { queued = false; runNow(); }
}
const fmt = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;

// ---------- starting points
let pendingStart = null, autoplayNext = false;
function whenReady(f) { if (ready) f(); else { pendingStart = f; showStatus("Getting ready… your song plays as soon as it is.", 0.1); } }

async function fromPrompt(text) {
  whenReady(async () => {
    const r = await post({ type: "prompt", text, seed: Math.floor(Math.random() * 1000) });
    autoplayNext = true;
    setCode(r.code);
    runNow();
    $("understood").textContent = "Understood: " + r.notes.join(" · ");
    if ($("aiOn").checked) await aiApply(text, r.code, "starter");
  });
}

// ---------- the AI (optional): a small model inside this page changes songs from plain words.
// It always starts from a working song, Tonic checks every answer, and a refused answer goes back with the error.
// Measured on 40 requests (tools/ai_eval): Qwen3.5 0.8B fine-tuned for Tonic (tools/ai_train) served 34, the
// original 25, Qwen2.5-Coder 1.5B (1.3 GB) 28, the keyword reader alone 17. Add a model here to offer a choice.
const AI_MODELS = {
  small: { id: "Nishra014/tonic-qwen3.5-0.8b", mb: 490, label: "Tonic AI (Qwen3.5 0.8B)" },
};
const aiSize = () => AI_MODELS[$("aiSize").value] ? $("aiSize").value : "small";
const aiModel = () => new URLSearchParams(location.search).get("ai") ?? AI_MODELS[aiSize()].id;
const AI_TRIES = 3;
const aiMaxTokens = code => Math.round(code.length / 3.2 * 1.4) + 400;     // same as tonicmusic.ai.max_tokens
let aiWorker = null, aiReady = null, aiOnToken = null, aiBusy = false, aiNext = 1;
const aiWait = new Map();
const mb = b => (b / 1e6).toFixed(0);
function startAI() {
  if (aiReady) return aiReady;
  aiWorker = new Worker(new URL("./ai-worker.js", import.meta.url), { type: "module" });
  aiReady = new Promise((res, rej) => {
    aiWorker.onmessage = ({ data }) => {
      if (data.type === "progress")
        showStatus(`Downloading the AI: ${mb(data.loaded)} of ${mb(data.total)} MB (only once)`, data.loaded / data.total);
      else if (data.type === "loaded") res(data);
      else if (data.type === "token") aiOnToken?.(data.text);
      else if (data.type === "reply") { aiWait.get(data.id)?.res(data); aiWait.delete(data.id); }
      else if (data.type === "error") {
        if (aiWait.has(data.id)) { aiWait.get(data.id).rej(new Error(data.error)); aiWait.delete(data.id); }
        else { aiReady = null; rej(new Error(data.error)); }
      }
    };
  });
  aiWorker.postMessage({ type: "load", model: aiModel() });
  return aiReady;
}
const aiGenerate = (messages, max_new_tokens) => new Promise((res, rej) => {
  const id = aiNext++; aiWait.set(id, { res, rej }); aiWorker.postMessage({ type: "generate", id, messages, max_new_tokens });
});

async function aiApply(request, code, what) {
  if (aiBusy) return;
  aiBusy = true; setAiButtons();
  try {
    const info = await startAI();
    let { messages } = await post({ type: "ai_messages", request, code });
    const total = code.split("\n").length;
    let error = null;
    for (let i = 0; i < AI_TRIES; i++) {
      let text = "";
      aiOnToken = t => {
        text += t;
        const n = text.split("\n").length;
        showStatus(`The AI is ${i ? "fixing its version" : "changing the " + (what === "starter" ? "starter song" : "song")}… ` +
          `line ${n} of about ${total}${info.device === "wasm" ? " (no WebGPU here: this is slow)" : ""}`, Math.min(0.97, n / total));
      };
      const rep = await aiGenerate(messages, aiMaxTokens(code));
      const j = await post({ type: "ai_check", reply: rep.text });
      if (j.ok) {
        autoplayNext = true;
        setCode(j.code);
        runNow();
        $("understood").textContent = `The AI changed the ${what === "starter" ? "starter song" : "song"}` +
          `${i ? ` (fixed itself ${i}×)` : ""}. Ctrl+Z undoes it.`;
        return;
      }
      error = j.line ? `line ${j.line}: ${j.error}` : j.error;
      messages = [...messages, ...j.retry];
    }
    showStatus(`The AI's version did not work (${error}). Your song is unchanged.`, null);
  } catch (e) {
    showStatus(`The AI could not run here: ${e.message}`, null);
  } finally {
    aiOnToken = null; aiBusy = false; setAiButtons();
  }
}
function setAiButtons() {
  const on = $("aiOn").checked;
  $("changeBtn").hidden = !on;
  $("aiSize").hidden = !on || Object.keys(AI_MODELS).length < 2;
  $("aiSize").disabled = aiBusy;
  $("changeBtn").disabled = aiBusy;
  $("askBtn").disabled = aiBusy;
}
$("aiOn").checked = localStorage.getItem("tonic-ai") === "on";
$("aiSize").value = localStorage.getItem("tonic-ai-size") ?? "small";
$("aiSize").onchange = () => {
  localStorage.setItem("tonic-ai-size", $("aiSize").value);
  if (aiWorker) { aiWorker.terminate(); aiWorker = null; aiReady = null; }
  const m = AI_MODELS[aiSize()];
  showStatus(`AI: ${m.label} (about ${m.mb} MB, downloaded once when you first use it).`, null);
};
$("aiOn").onchange = () => {
  if ($("aiOn").checked && !localStorage.getItem("tonic-ai-ok")) {
    const m = AI_MODELS[aiSize()];
    const yes = confirm(`Turn on the AI?\n\nIt is a small model (${m.label}) that runs inside this page. ` +
      `It downloads about ${m.mb} MB once and is fastest with a graphics card. Nothing you type is sent anywhere.`);
    if (!yes) { $("aiOn").checked = false; return; }
    localStorage.setItem("tonic-ai-ok", "1");
  }
  localStorage.setItem("tonic-ai", $("aiOn").checked ? "on" : "off");
  setAiButtons();
  if ($("aiOn").checked) startAI().then(() => showStatus("The AI is ready.", null), () => {});
};
$("changeBtn").onclick = () => {
  const t = $("askInput").value.trim();
  if (!t) { $("askInput").focus(); return; }
  whenReady(() => aiApply(t, getCode(), "song"));
};
setAiButtons();
async function fromChoices(choices) {
  whenReady(async () => {
    const r = await post({ type: "compose", choices });
    autoplayNext = true;
    setCode(r.code);
    runNow();
    $("understood").textContent = `Starter song: ${STYLES[choices.style]}, ${choices.mood}`;
  });
}

// ---------- wizard
const pick = { style: "pop", mood: "happy" };
function chips(el, items, key) {
  for (const [value, label] of items) {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = label; b.setAttribute("aria-pressed", value === pick[key]);
    b.onclick = () => { pick[key] = value; for (const x of el.children) x.setAttribute("aria-pressed", x === b); };
    el.append(b);
  }
}
chips($("wStyle"), Object.entries(STYLES), "style");
chips($("wMood"), MOODS.map(m => [m, m[0].toUpperCase() + m.slice(1)]), "mood");
for (const [v, l] of LEADS) $("wLead").append(new Option(l, v));
$("wSecs").oninput = () => { $("wSecsOut").textContent = $("wSecs").value + " s"; };
$("wTempo").oninput = () => { const v = +$("wTempo").value; $("wTempoOut").textContent = v < 40 ? "style's own" : v + " BPM"; };
$("wizForm").addEventListener("submit", e => {
  if (e.submitter?.value !== "go") return;
  const words = $("wPrompt").value.trim();
  if (words) return fromPrompt(words);
  const tempo = +$("wTempo").value;
  fromChoices({ style: pick.style, mood: pick.mood, seconds: +$("wSecs").value, tempo: tempo >= 40 ? tempo : null,
    lead: $("wLead").value || null, drums: $("wDrums").checked, seed: Math.floor(Math.random() * 1000) });
});
$("newBtn").onclick = () => $("wizard").showModal();
$("askForm").onsubmit = e => { e.preventDefault(); const t = $("askInput").value.trim(); if (t) fromPrompt(t); };
$("runBtn").onclick = runNow;

// ---------- share links: the code travels in the URL after #, never to a server
async function pack(text) {
  const s = new Blob([text]).stream().pipeThrough(new CompressionStream("deflate-raw"));
  const b = new Uint8Array(await new Response(s).arrayBuffer());
  return btoa(String.fromCharCode(...b)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
async function unpack(s) {
  const b = Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
  return await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).text();
}
$("shareBtn").onclick = async () => {
  const url = `${location.origin}${location.pathname}#code=${await pack(getCode())}`;
  history.replaceState(null, "", url);
  try { await navigator.clipboard.writeText(url); $("shareBtn").textContent = "Link copied"; }
  catch { $("shareBtn").textContent = "Link in address bar"; }
  setTimeout(() => { $("shareBtn").textContent = "Share link"; }, 2000);
};

// ---------- first load
(async () => {
  let code = null;
  const m = location.hash.match(/code=([\w-]+)/);
  if (m) try { code = await unpack(m[1]); } catch { /* a broken link: fall through */ }
  code ??= localStorage.getItem(STORE);
  makeEditor(code ?? "# Press “New song” or describe one above.\nfrom tonicmusic import *\n");
  if (code) whenReady(runNow);
  else $("wizard").showModal();
})();
