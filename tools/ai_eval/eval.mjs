// Measure a model on the playground's requests: generate, let Tonic check, retry with the error (2 times).
//   node eval.mjs onnx-community/Qwen2.5-Coder-0.5B-Instruct [q4] [cpu|dml] [only-id]
import { pipeline, env } from "@huggingface/transformers";
import { spawn } from "node:child_process";
import * as readline from "node:readline";
import * as fs from "node:fs";

const [model, dtype = "q4", device = "cpu", only] = process.argv.slice(2);
env.cacheDir = process.env.HF_JS_CACHE ?? "./.hf";
const py = spawn("python", ["checker.py"], { stdio: ["pipe", "pipe", "inherit"] });
const lines = readline.createInterface({ input: py.stdout })[Symbol.asyncIterator]();
const ask = async q => { py.stdin.write(JSON.stringify(q) + "\n"); return JSON.parse((await lines.next()).value); };

const { cases } = await ask({ op: "cases" });
let t = performance.now();
const gen = await pipeline("text-generation", model, { dtype, device });
console.log(`loaded ${model} (${dtype}, ${device}) in ${((performance.now() - t) / 1000).toFixed(0)} s`);
const results = [];
for (const c of cases) {
  if (only && c.id !== only) continue;
  let msgs = c.messages, tries = [], tokens = 0, secs = 0;
  for (let attempt = 0; attempt < 3; attempt++) {
    t = performance.now();
    const out = await gen(msgs, { max_new_tokens: 1400, do_sample: false, repetition_penalty: 1.05 });
    const reply = out[0].generated_text.at(-1).content;
    const dt = (performance.now() - t) / 1000; secs += dt;
    tokens += gen.tokenizer.encode(reply).length;
    const j = await ask({ op: "check", id: c.id, reply });
    tries.push({ ok: j.ok, done: j.done, error: j.error, line: j.line, seconds: dt, code: j.code });
    if (j.ok) break;
    msgs = [...msgs, ...j.retry];
  }
  const last = tries.at(-1);
  const r = { id: c.id, kind: c.kind, request: c.request, start_done: c.start_done, ok: last.ok, done: last.done,
              attempts: tries.length, seconds: secs, tok_s: tokens / secs, tries };
  results.push(r);
  console.log(`${c.id.padEnd(6)} ${last.done ? "DONE" : last.ok ? "ok  " : "FAIL"} after ${tries.length}  ` +
    `${secs.toFixed(0)} s ${(tokens / secs).toFixed(1)} tok/s  ${c.request}${last.ok ? "" : "  | " + last.error}`);
}
const n = results.length, s = k => results.filter(k).length;
console.log(`\n${model}: runs ${s(r => r.ok)}/${n}, does what was asked ${s(r => r.done)}/${n} ` +
  `(new ${s(r => r.done && r.kind === "new")}/${s(r => r.kind === "new")}, edit ${s(r => r.done && r.kind === "edit")}/${s(r => r.kind === "edit")}); ` +
  `first try runs ${s(r => r.tries[0].ok)}/${n}; keyword reader alone ${s(r => r.start_done)}/${n}`);
fs.mkdirSync("results", { recursive: true });
fs.writeFileSync(`results/${model.split("/").pop()}-${dtype}.json`, JSON.stringify(results, null, 1));
py.stdin.end();
