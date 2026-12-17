// t2：下载用的 Python 脚本和网页核心逻辑逐项对比
import { createRequire } from "module"; import fs from "fs"; import { execFileSync } from "child_process"; import os from "os"; import path from "path";
const require = createRequire(import.meta.url);
const K = require("../lib/promptkit-core.js");
const TB = JSON.parse(fs.readFileSync(new URL("../samples/toolbox.json", import.meta.url)));
const SC = new URL("../scripts/", import.meta.url).pathname;
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "pk22-"));
const checks = []; const ok = (name, cond, extra) => checks.push({ name, pass: !!cond, ...(extra || {}) });
for (const t of TB.templates) {
  const tplF = path.join(tmp, t.id + ".txt"), csvF = path.join(tmp, t.id + ".csv"), pj = path.join(tmp, t.id + ".prompts.jsonl");
  fs.writeFileSync(tplF, t.template); fs.writeFileSync(csvF, t.csv + "\n");
  const log = execFileSync("python3", [SC + "render_prompts.py", tplF, csvF, pj], { encoding: "utf8" });
  const py = fs.readFileSync(pj, "utf8").trim().split("\n").map(JSON.parse);
  const js = K.renderAll(t.template, K.parseCSV(t.csv));
  ok(t.id + " 渲染：Python 与网页逐字一致", py.length === js.length && py.every((p, i) => p.prompt === js[i].prompt), { pyLog: log.trim() });
  const oj = path.join(tmp, t.id + ".out.jsonl"), aj = path.join(tmp, t.id + ".asserts.json");
  fs.writeFileSync(oj, Object.entries(t.sample_outputs).map(([id, output]) => JSON.stringify({ id, output })).join("\n"));
  fs.writeFileSync(aj, JSON.stringify(t.assertions));
  execFileSync("python3", [SC + "check_outputs.py", oj, aj, path.join(tmp, t.id + ".report")], { encoding: "utf8" });
  const csv = K.parseCSV(fs.readFileSync(path.join(tmp, t.id + ".report.csv"), "utf8"));
  const jsRes = K.evaluate(Object.entries(t.sample_outputs).map(([id, output]) => ({ id, output })), t.assertions);
  const jsFlat = jsRes.rows.flatMap(r => r.checks.map(c => r.id + ":" + c.type + ":" + (c.pass ? "PASS" : "FAIL")));
  const pyFlat = csv.map(r => r.id + ":" + r.assertion + ":" + r.pass);
  ok(t.id + " 断言：Python 与网页逐项一致（" + jsFlat.length + " 项）", JSON.stringify(jsFlat) === JSON.stringify(pyFlat));
  ok(t.id + " Markdown 报告生成", fs.readFileSync(path.join(tmp, t.id + ".report.md"), "utf8").includes("全部断言通过"));
}
// 负样本：缺变量的行要被列出
const tplF = path.join(tmp, "neg.txt"), csvF = path.join(tmp, "neg.csv");
fs.writeFileSync(tplF, "{{a}} {{b}}"); fs.writeFileSync(csvF, "id,a\nn1,x\n");
const log = execFileSync("python3", [SC + "render_prompts.py", tplF, csvF, path.join(tmp, "neg.jsonl")], { encoding: "utf8" });
ok("负样本：Python 列出缺变量的用例", log.includes("n1") && log.includes("b"), { negative: true });
const passed = checks.filter(c => c.pass).length;
const py = execFileSync("python3", ["-V"], { encoding: "utf8" }).trim();
fs.writeFileSync(new URL("./t2_out.json", import.meta.url), JSON.stringify({ summary: { checks: checks.length, passed, python: py, at: new Date().toISOString() }, checks }, null, 1));
console.log("t2", passed + "/" + checks.length, py);
for (const c of checks) if (!c.pass) console.log("FAIL", c.name);
