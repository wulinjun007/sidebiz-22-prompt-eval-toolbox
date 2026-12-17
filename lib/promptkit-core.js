/* promptkit-core.js — 提示词模板 + 断言评估（浏览器和 Node 通用，MIT）
 * 不调用任何模型，不读取任何凭据。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.PromptKit = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var VAR_RE = /\{\{\s*([^{}:\s]+)\s*(?::([^{}]*))?\}\}/g;

  function extractVars(tpl) {
    var seen = [], m; VAR_RE.lastIndex = 0;
    while ((m = VAR_RE.exec(tpl || ""))) if (seen.indexOf(m[1]) < 0) seen.push(m[1]);
    return seen;
  }

  // {{名称}} 必填；{{名称:默认值}} 缺值时用默认值
  function render(tpl, vars) {
    vars = vars || {}; var missing = [];
    var text = String(tpl || "").replace(VAR_RE, function (_, k, def) {
      var v = vars[k];
      if (v === undefined || v === null || String(v).trim() === "") {
        if (def !== undefined) return def;
        if (missing.indexOf(k) < 0) missing.push(k);
        return "{{" + k + "}}";
      }
      return String(v);
    });
    return { text: text, missing: missing };
  }

  // RFC4180 风格 CSV：支持引号、引号内逗号和换行、"" 转义
  function parseCSV(src) {
    var rows = [], row = [], cell = "", q = false, s = String(src || "").replace(/^\uFEFF/, "");
    for (var i = 0; i < s.length; i++) {
      var c = s[i];
      if (q) {
        if (c === '"') { if (s[i + 1] === '"') { cell += '"'; i++; } else q = false; }
        else cell += c;
      } else if (c === '"') q = true;
      else if (c === ",") { row.push(cell); cell = ""; }
      else if (c === "\n" || c === "\r") {
        if (c === "\r" && s[i + 1] === "\n") i++;
        row.push(cell); cell = ""; if (row.some(function (x) { return x !== ""; })) rows.push(row); row = [];
      } else cell += c;
    }
    row.push(cell); if (row.some(function (x) { return x !== ""; })) rows.push(row);
    if (!rows.length) return [];
    var head = rows[0].map(function (h) { return h.trim(); });
    return rows.slice(1).map(function (r) { var o = {}; head.forEach(function (h, j) { o[h] = (r[j] || "").trim(); }); return o; });
  }

  function renderAll(tpl, rows) {
    return rows.map(function (r, i) { var x = render(tpl, r); return { id: r.id || "case-" + (i + 1), prompt: x.text, missing: x.missing }; });
  }

  function lintTemplate(tpl) {
    var t = String(tpl || ""), out = [];
    var vars = extractVars(t);
    out.push({ rule: "有变量", ok: vars.length > 0, note: vars.length ? vars.join("、") : "没有 {{变量}}，每次都要手改正文" });
    out.push({ rule: "写了输出格式", ok: /(输出格式|按以下格式|JSON|表格|## )/.test(t), note: "没写格式时，断言很难稳定判断" });
    out.push({ rule: "写了不确定怎么办", ok: /(不确定|未知|无法判断|没有依据)/.test(t), note: "要求模型在没依据时写「未知」，减少编造" });
    out.push({ rule: "长度可控", ok: t.length <= 2500, note: t.length + " 字" });
    return out;
  }

  function numIn(s) { var n = parseFloat(s); return isNaN(n) ? null : n; }

  // 单条断言。返回 {pass, detail}
  function checkOne(output, a) {
    var o = String(output == null ? "" : output), v = a.value == null ? "" : String(a.value);
    switch (a.type) {
      case "contains": return { pass: o.indexOf(v) >= 0, detail: "包含「" + v + "」" };
      case "not_contains": return { pass: o.indexOf(v) < 0, detail: "不含「" + v + "」" };
      case "regex": {
        try { return { pass: new RegExp(v, "m").test(o), detail: "匹配 /" + v + "/" }; }
        catch (e) { return { pass: false, detail: "正则写错了：" + e.message }; }
      }
      case "not_regex": {
        try { return { pass: !new RegExp(v, "m").test(o), detail: "不匹配 /" + v + "/" }; }
        catch (e) { return { pass: false, detail: "正则写错了：" + e.message }; }
      }
      case "min_chars": return { pass: o.length >= numIn(v), detail: o.length + " 字 ≥ " + v };
      case "max_chars": return { pass: o.length <= numIn(v), detail: o.length + " 字 ≤ " + v };
      case "sections": {
        var parts = v.split(/[,，]/).map(function (x) { return x.trim(); }).filter(Boolean), pos = -1, miss = [];
        parts.forEach(function (p) { var k = o.indexOf(p, pos + 1); if (k < 0) miss.push(p); else pos = k; });
        return { pass: miss.length === 0, detail: miss.length ? "缺少或顺序不对：" + miss.join("、") : "小节齐全且按顺序" };
      }
      case "json_keys": {
        var m = o.match(/\{[\s\S]*\}/);
        if (!m) return { pass: false, detail: "没找到 JSON" };
        var obj; try { obj = JSON.parse(m[0]); } catch (e) { return { pass: false, detail: "JSON 解析失败" }; }
        var keys = v.split(/[,，]/).map(function (x) { return x.trim(); }).filter(Boolean);
        var lack = keys.filter(function (k) { return !(k in obj); });
        return { pass: lack.length === 0, detail: lack.length ? "缺字段：" + lack.join("、") : "字段齐全" };
      }
      case "score_range": {
        // value 形如 "匹配度:0-100"：找「匹配度」后面的第一个数字
        var mm = v.match(/^(.*?)[:：]\s*(-?\d+(?:\.\d+)?)\s*-\s*(-?\d+(?:\.\d+)?)$/);
        if (!mm) return { pass: false, detail: "断言写法应为 标签:最小-最大" };
        var re = new RegExp(mm[1].replace(/[.*+?^$()|[\]\\{}]/g, "\\$&") + "[^\\d\\n-]{0,6}(-?\\d+(?:\\.\\d+)?)");
        var g = o.match(re);
        if (!g) return { pass: false, detail: "没找到「" + mm[1] + "」后的分数" };
        var n = parseFloat(g[1]), lo = parseFloat(mm[2]), hi = parseFloat(mm[3]);
        return { pass: n >= lo && n <= hi, detail: mm[1] + " = " + n + "（要求 " + lo + "–" + hi + "）" };
      }
      case "no_placeholder": return { pass: !/\{\{[^}]*\}\}/.test(o), detail: "没有残留 {{变量}}" };
      default: return { pass: false, detail: "不认识的断言类型：" + a.type };
    }
  }

  function evaluate(cases, assertions) {
    var rows = cases.map(function (c) {
      var checks = assertions.map(function (a) { var r = checkOne(c.output, a); return { type: a.type, value: a.value, pass: r.pass, detail: r.detail }; });
      var passed = checks.filter(function (x) { return x.pass; }).length;
      return { id: c.id, passed: passed, total: checks.length, pass: passed === checks.length, checks: checks };
    });
    var perAssert = assertions.map(function (a, j) {
      var p = rows.filter(function (r) { return r.checks[j].pass; }).length;
      return { type: a.type, value: a.value, passed: p, total: rows.length };
    });
    var allPass = rows.filter(function (r) { return r.pass; }).length;
    return { rows: rows, perAssert: perAssert, summary: { cases: rows.length, allPass: allPass, rate: rows.length ? Math.round(allPass / rows.length * 100) : 0 } };
  }

  function csvCell(s) { s = String(s == null ? "" : s); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
  function toCSV(res) {
    var lines = ["id,assertion,value,pass,detail"];
    res.rows.forEach(function (r) { r.checks.forEach(function (c) { lines.push([r.id, c.type, c.value, c.pass ? "PASS" : "FAIL", c.detail].map(csvCell).join(",")); }); });
    return lines.join("\n") + "\n";
  }
  function toMarkdown(res, title) {
    var md = "# " + (title || "提示词评估结果") + "\n\n全部断言通过：" + res.summary.allPass + "/" + res.summary.cases + "（" + res.summary.rate + "%）\n\n| 用例 | 通过 | 未通过的断言 |\n|---|---|---|\n";
    res.rows.forEach(function (r) {
      var bad = r.checks.filter(function (c) { return !c.pass; }).map(function (c) { return c.type + "：" + c.detail; }).join("；") || "—";
      md += "| " + r.id + " | " + r.passed + "/" + r.total + " | " + bad.replace(/\|/g, "／") + " |\n";
    });
    return md;
  }

  return { extractVars: extractVars, render: render, parseCSV: parseCSV, renderAll: renderAll, lintTemplate: lintTemplate, checkOne: checkOne, evaluate: evaluate, toCSV: toCSV, toMarkdown: toMarkdown, VERSION: "1.0.0" };
});
