/* 翻牌评估台：模板填充 + 断言评估。不调用模型、不读取凭据、不上传任何内容。 */
(function () {
  "use strict";
  var K = window.PromptKit, TB = window.TOOLBOX, $ = function (id) { return document.getElementById(id); };
  var TYPES = { contains: "包含", not_contains: "不包含", regex: "匹配正则", not_regex: "不匹配正则", min_chars: "最少字数", max_chars: "最多字数", sections: "小节按顺序出现", json_keys: "JSON 字段齐全", score_range: "分数范围（标签:最小-最大）", no_placeholder: "没有残留 {{变量}}" };
  var state = { tpl: null, prompts: [], asserts: [], last: null };

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function flap(text, cls) { return '<span class="flap ' + (cls || "") + '">' + esc(text) + "</span>"; }
  function download(name, text, type) {
    var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: type || "text/plain;charset=utf-8" }));
    a.download = name; document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }
  function say(msg) { $("live").textContent = msg; }

  function loadTemplate(id) {
    var t = TB.templates.filter(function (x) { return x.id === id; })[0]; state.tpl = t;
    $("tpl").value = t.template; $("csv").value = t.csv;
    state.asserts = t.assertions.map(function (a) { return { type: a.type, value: a.value }; });
    $("result").innerHTML = ""; $("exports").hidden = true;
    renderAsserts(); onTplChange(); renderPrompts();
    say("已载入模板：" + t.name);
  }

  function onTplChange() {
    var v = K.extractVars($("tpl").value);
    $("vars").innerHTML = v.length ? v.map(function (x) { return flap(x, "var"); }).join("") : '<span class="muted">没有 {{变量}}</span>';
    $("lint").innerHTML = K.lintTemplate($("tpl").value).map(function (l) {
      return "<li><span class=\"lamp " + (l.ok ? "on" : "off") + "\" aria-hidden=\"true\"></span><b>" + esc(l.rule) + "</b>：" + (l.ok ? "通过" : "未通过") + "<span class=\"muted\">（" + esc(l.note) + "）</span></li>";
    }).join("");
  }

  function renderPrompts() {
    var rows = K.parseCSV($("csv").value);
    state.prompts = K.renderAll($("tpl").value, rows);
    var bad = state.prompts.filter(function (p) { return p.missing.length; }).length;
    $("promptSummary").textContent = "共 " + state.prompts.length + " 条用例，缺变量 " + bad + " 条";
    $("prompts").innerHTML = state.prompts.map(function (p, i) {
      return '<details class="row"><summary>' + flap(p.id, "id") + (p.missing.length ? flap("缺 " + p.missing.join("、"), "warn") : flap("就绪", "ok")) +
        '<span class="muted">' + p.prompt.length + ' 字</span></summary><pre>' + esc(p.prompt) + '</pre><button type="button" class="btn small" data-copy="' + i + '">复制这条提示词</button></details>';
    }).join("");
    renderOutputs();
  }

  function renderOutputs() {
    var so = (state.tpl && state.tpl.sample_outputs) || {};
    $("outs").innerHTML = state.prompts.map(function (p, i) {
      var v = so[p.id] || "";
      return '<div class="out"><label for="out' + i + '">' + flap(p.id, "id") + ' 的模型输出' + (v ? '<span class="tag">人工编写的示例输出</span>' : "") + '</label><textarea id="out' + i + '" rows="5" data-id="' + esc(p.id) + '">' + esc(v) + "</textarea></div>";
    }).join("");
  }

  function renderAsserts() {
    $("asserts").innerHTML = state.asserts.map(function (a, i) {
      var opts = Object.keys(TYPES).map(function (k) { return '<option value="' + k + '"' + (k === a.type ? " selected" : "") + ">" + TYPES[k] + "</option>"; }).join("");
      return '<li><label class="sr" for="at' + i + '">第 ' + (i + 1) + ' 条断言类型</label><select id="at' + i + '" data-i="' + i + '" data-k="type">' + opts + '</select>' +
        '<label class="sr" for="av' + i + '">第 ' + (i + 1) + ' 条断言的值</label><input id="av' + i + '" data-i="' + i + '" data-k="value" value="' + esc(a.value) + '" placeholder="值">' +
        '<button type="button" class="btn small ghost" data-del="' + i + '" aria-label="删除第 ' + (i + 1) + ' 条断言">删除</button></li>';
    }).join("");
  }

  function run() {
    var cases = Array.prototype.map.call(document.querySelectorAll("#outs textarea"), function (t) { return { id: t.getAttribute("data-id"), output: t.value }; });
    if (!cases.length) { say("先渲染用例"); return; }
    var res = K.evaluate(cases, state.asserts); state.last = res;
    var s = res.summary;
    var html = '<div class="board-head">' + flap("全部通过 " + s.allPass + "/" + s.cases, s.allPass === s.cases ? "ok" : "warn") + flap(s.rate + "%", "big") + "</div>";
    html += '<table class="board"><caption class="sr">每条用例的断言结果</caption><thead><tr><th scope="col">用例</th><th scope="col">状态</th><th scope="col">通过</th><th scope="col">未通过的原因</th></tr></thead><tbody>';
    res.rows.forEach(function (r) {
      var bad = r.checks.filter(function (c) { return !c.pass; }).map(function (c) { return esc(TYPES[c.type] || c.type) + "：" + esc(c.detail); }).join("<br>") || '<span class="muted">—</span>';
      html += "<tr><td>" + flap(r.id, "id") + "</td><td>" + (r.pass ? flap("通过", "ok") : flap("未通过", "warn")) + "</td><td>" + r.passed + "/" + r.total + "</td><td>" + bad + "</td></tr>";
    });
    html += "</tbody></table><h4>每条断言拦下了几条</h4><ul class=\"per\">";
    res.perAssert.forEach(function (p) { html += "<li>" + esc(TYPES[p.type] || p.type) + (p.value ? "「" + esc(p.value) + "」" : "") + "：通过 " + p.passed + "/" + p.total + "</li>"; });
    html += "</ul>";
    $("result").innerHTML = html; $("exports").hidden = false;
    say("检查完成：全部断言通过 " + s.allPass + " 条，共 " + s.cases + " 条");
  }

  document.addEventListener("click", function (e) {
    var t = e.target;
    if (t.matches("[data-copy]")) {
      var p = state.prompts[+t.getAttribute("data-copy")];
      (navigator.clipboard ? navigator.clipboard.writeText(p.prompt) : Promise.reject()).then(function () { say("已复制 " + p.id); }, function () { say("浏览器不允许复制，请手动选中"); });
    }
    if (t.matches("[data-del]")) { state.asserts.splice(+t.getAttribute("data-del"), 1); renderAsserts(); }
  });
  document.addEventListener("change", function (e) {
    var t = e.target; if (!t.hasAttribute("data-k")) return;
    state.asserts[+t.getAttribute("data-i")][t.getAttribute("data-k")] = t.value;
  });
  document.addEventListener("input", function (e) {
    var t = e.target; if (t.getAttribute("data-k") === "value") state.asserts[+t.getAttribute("data-i")].value = t.value;
  });

  function init() {
    $("pick").innerHTML = TB.templates.map(function (t) { return '<option value="' + t.id + '">' + esc(t.name) + "</option>"; }).join("");
    $("pick").addEventListener("change", function () { loadTemplate(this.value); });
    $("tpl").addEventListener("input", onTplChange);
    $("btnRender").addEventListener("click", function () { renderPrompts(); say($("promptSummary").textContent); });
    $("btnAdd").addEventListener("click", function () { state.asserts.push({ type: "contains", value: "" }); renderAsserts(); });
    $("btnRun").addEventListener("click", run);
    $("btnJsonl").addEventListener("click", function () { download("prompts.jsonl", state.prompts.map(function (p) { return JSON.stringify({ id: p.id, prompt: p.prompt }); }).join("\n") + "\n"); });
    $("btnCsv").addEventListener("click", function () { state.last && download("report.csv", "\uFEFF" + K.toCSV(state.last), "text/csv;charset=utf-8"); });
    $("btnMd").addEventListener("click", function () { state.last && download("report.md", K.toMarkdown(state.last, state.tpl.name + " · 评估结果")); });
    $("btnJson").addEventListener("click", function () { state.last && download("report.json", JSON.stringify({ template: state.tpl.id, assertions: state.asserts, result: state.last }, null, 1), "application/json"); });
    $("btnAsserts").addEventListener("click", function () { download("assertions.json", JSON.stringify(state.asserts, null, 1), "application/json"); });
    loadTemplate(TB.templates[0].id);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
