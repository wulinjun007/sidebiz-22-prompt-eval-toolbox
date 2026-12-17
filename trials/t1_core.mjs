// t1：核心逻辑测试（Node）。期望值先手算再写进来。
import { createRequire } from "module"; import fs from "fs";
const require = createRequire(import.meta.url);
const K = require("../lib/promptkit-core.js");
const TB = JSON.parse(fs.readFileSync(new URL("../samples/toolbox.json", import.meta.url)));
const checks = []; let neg = 0;
function ok(name, cond, isNeg = false) { checks.push({ name, pass: !!cond, negative: isNeg }); if (isNeg) neg++; }
ok("extractVars 去重且保序", JSON.stringify(K.extractVars("{{a}}{{ b }}{{a}}{{c:默认}}")) === '["a","b","c"]');
let r = K.render("你好{{名字}}，{{城市:上海}}", { 名字: "小王" });
ok("render 用默认值", r.text === "你好小王，上海" && r.missing.length === 0);
r = K.render("{{a}}-{{b}}", { a: "1", b: "  " });
ok("render 空白算缺值（负样本）", r.missing.join() === "b" && r.text === "1-{{b}}", true);
const rows = K.parseCSV('id,资料\nA,"第一句,带逗号\n第二行"\nB,"他说""好"""\n\n');
ok("parseCSV 引号内逗号和换行", rows.length === 2 && rows[0]["资料"] === "第一句,带逗号\n第二行");
ok("parseCSV 双引号转义", rows[1]["资料"] === '他说"好"');
ok("parseCSV 去 BOM", Object.keys(K.parseCSV("\uFEFFid,x\n1,2")[0])[0] === "id");
const lint = K.lintTemplate(TB.templates[0].template);
ok("lint 首发模板四项全过", lint.every(x => x.ok));
ok("lint 空模板报没有变量（负样本）", !K.lintTemplate("写一份竞品分析")[0].ok, true);
ok("regex 写错不抛异常（负样本）", K.checkOne("x", { type: "regex", value: "(" }).pass === false, true);
ok("score_range 写法错（负样本）", K.checkOne("匹配度 50", { type: "score_range", value: "匹配度" }).pass === false, true);
ok("score_range 找全角冒号", K.checkOne("匹配度：35", { type: "score_range", value: "匹配度:0-100" }).pass === true);
ok("score_range 超范围（负样本）", K.checkOne('{"匹配度": 120}', { type: "score_range", value: "匹配度:0-100" }).pass === false, true);
ok("sections 顺序错算失败（负样本）", K.checkOne("## 交互\n## 功能", { type: "sections", value: "功能,交互" }).pass === false, true);
ok("json_keys 非 JSON（负样本）", K.checkOne("匹配度：35", { type: "json_keys", value: "匹配度" }).pass === false, true);
ok("not_regex：批评里引用原词不算违规", K.checkOne("问题：「赋能」是空话\n改写：重做 HUD", { type: "not_regex", value: "改写[:：][^\\n]*赋能" }).pass === true);
ok("not_regex：改写里还有原词（负样本）", K.checkOne("改写：全面赋能", { type: "not_regex", value: "改写[:：][^\\n]*赋能" }).pass === false, true);
ok("未知断言类型（负样本）", K.checkOne("x", { type: "magic", value: "" }).pass === false, true);
// 三个模板的示例输出：手算的期望（每条用例通过几项）
const EXPECT = { compete: { A: 5, B: 3, C: 4 }, match: { J1: 4, J2: 3, J3: 3 }, copy: { P1: 4, P2: 4 } };
const per = {};
for (const t of TB.templates) {
  const cases = Object.entries(t.sample_outputs).map(([id, output]) => ({ id, output }));
  const res = K.evaluate(cases, t.assertions);
  per[t.id] = Object.fromEntries(res.rows.map(x => [x.id, x.passed]));
  for (const row of res.rows) ok(t.id + "/" + row.id + " 通过 " + EXPECT[t.id][row.id] + " 项", row.passed === EXPECT[t.id][row.id]);
  const pr = K.renderAll(t.template, K.parseCSV(t.csv));
  ok(t.id + " 用例全部渲染无缺变量", pr.every(p => p.missing.length === 0 && !/\{\{/.test(p.prompt)));
}
const res = K.evaluate([{ id: "x", output: 'a,"b"' }], [{ type: "contains", value: 'a,"b"' }]);
ok("toCSV 转义逗号和引号", K.toCSV(res).includes('"a,""b"""'));
ok("toMarkdown 竖线转义", K.toMarkdown(K.evaluate([{ id: "y", output: "" }], [{ type: "contains", value: "a|b" }])).includes("a／b"));
const passed = checks.filter(c => c.pass).length;
const out = { summary: { checks: checks.length, passed, negative: neg, perTemplate: per, at: new Date().toISOString() }, checks };
fs.writeFileSync(new URL("./t1_out.json", import.meta.url), JSON.stringify(out, null, 1));
console.log("t1", passed + "/" + checks.length, "neg", neg, JSON.stringify(per));
for (const c of checks) if (!c.pass) console.log("FAIL", c.name);
