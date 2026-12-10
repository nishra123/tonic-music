// The playground's AI: a small code model that runs in the visitor's browser (WebGPU, else WebAssembly).
// The model files come from Hugging Face once and stay in the browser's cache. Prompts and code never leave the page.
import { pipeline, TextStreamer, env } from "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2";

env.allowLocalModels = false;
let gen = null, loaded = null;

async function hasWebGPU() {
  try { return !!(navigator.gpu && await navigator.gpu.requestAdapter()); } catch { return false; }
}

async function load({ model, dtypeGpu = "q4f16", dtypeCpu = "q4" }) {
  if (loaded === model) return postMessage({ type: "loaded", model, device: gen.device });
  const gpu = await hasWebGPU();
  const device = gpu ? "webgpu" : "wasm";
  // Testing only: ?ai=local:NAME loads models/NAME/ next to this page (one q4f16 file, used on both devices).
  const local = model.startsWith("local:");
  env.allowLocalModels = local; env.allowRemoteModels = !local; env.localModelPath = "models/";
  if (local) dtypeCpu = dtypeGpu;
  gen = await pipeline("text-generation", local ? model.slice(6) : model, {
    dtype: gpu ? dtypeGpu : dtypeCpu, device,
    progress_callback: p => {
      if (p.status === "progress_total") postMessage({ type: "progress", loaded: p.loaded, total: p.total });
    },
  });
  gen.device = device;
  loaded = model;
  postMessage({ type: "loaded", model, device });
}

async function generate({ id, messages, max_new_tokens = 1400 }) {
  let n = 0;
  const t0 = performance.now();
  const streamer = new TextStreamer(gen.tokenizer, {
    skip_prompt: true, skip_special_tokens: true,
    callback_function: text => postMessage({ type: "token", id, text }),
    token_callback_function: () => { n++; },
  });
  const out = await gen(messages, { max_new_tokens, do_sample: false, repetition_penalty: 1.05, streamer,
                                    tokenizer_encode_kwargs: { enable_thinking: false } });
  const secs = (performance.now() - t0) / 1000;
  postMessage({ type: "reply", id, text: out[0].generated_text.at(-1).content, tokens: n, seconds: secs });
}

onmessage = async ({ data }) => {
  try {
    if (data.type === "load") await load(data);
    else if (data.type === "generate") await generate(data);
  } catch (e) {
    postMessage({ type: "error", id: data.id, error: String(e.message || e) });
  }
};
