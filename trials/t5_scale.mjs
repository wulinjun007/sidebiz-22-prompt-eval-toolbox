// t5：百倍放大的实测数据（只测，不改代码）
import { createRequire } from "module"; import fs from "fs";
const require = createRequire(import.meta.url);
const K = require("../lib/promptkit-core.js");
const TB = JSON.parse(fs.readFileSync(new URL("../samples/toolbox.json", import.meta.url)));
const t = TB.templates[0]; const base = Object.values(t.sample_outputs);
const runs = [];
for (const n of [100, 1000, 10000]) {
  const cases = Array.from({ length: n }, (_, i) => ({ id: "c" + i, output: base[i % base.length] }));
  const t0 = performance.now(); const res = K.evaluate(cases, t.assertions); const ms = performance.now() - t0;
  const t1 = performance.now(); const csv = K.toCSV(res); const ms2 = performance.now() - t1;
  runs.push({ cases: n, assertions: t.assertions.length, evalMs: Math.round(ms), csvMs: Math.round(ms2), csvKB: Math.round(csv.length * 2 / 1024) });
}
// 用户自写正则的回溯风险：(a+)+$ 对 "aaa…b"
const redos = [];
for (const len of [16, 20, 22, 24]) {
  const s = "a".repeat(len) + "b"; const t0 = performance.now();
  K.checkOne(s, { type: "regex", value: "(a+)+$" }); redos.push({ len, ms: Math.round(performance.now() - t0) });
}
const big = "id,资料\n" + Array.from({ length: 20000 }, (_, i) => i + ',"第' + i + '句,含逗号"').join("\n");
const t0 = performance.now(); const rows = K.parseCSV(big); const csvParseMs = Math.round(performance.now() - t0);
const out = { summary: { runs, redos, csvParse: { rows: rows.length, ms: csvParseMs }, node: process.version, at: new Date().toISOString() } };
fs.writeFileSync(new URL("./t5_out.json", import.meta.url), JSON.stringify(out, null, 1));
console.log(JSON.stringify(out.summary));
