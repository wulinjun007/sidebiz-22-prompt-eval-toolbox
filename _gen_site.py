# -*- coding: utf-8 -*-
# 生成 index.html / styles.css / media/*.svg / report.md / README.md。内容在 _content.py 和 _sections.py。
import json, html, sys, re
from pathlib import Path
from datetime import datetime, timedelta, timezone
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import importlib, _content, _sections
importlib.reload(_content); importlib.reload(_sections)
from _content import R as RAW_REPOS, EXCLUDED
from _sections import S, RISKS, MODELS, EXTRA
E = html.escape
BG, PANEL, CREAM, INK, GREEN, AMBER, GREY = "#151515", "#1f1f1f", "#ece4d2", "#141414", "#38d26b", "#e8b04a", "#a8a294"
MONO = "JetBrains Mono,IBM Plex Mono,Noto Sans Mono CJK SC,Noto Sans CJK SC,PingFang SC,monospace"
SLUG = "sidebiz-22-prompt-eval-toolbox"
LIVE = "https://wulinjun007.github.io/" + SLUG + "/"
REPO = "https://github.com/wulinjun007/" + SLUG
SH = timezone(timedelta(hours=8))
def J(p):
    f = ROOT / p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
def sh(t):
    try: return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(SH).strftime("%Y-%m-%d %H:%M")
    except Exception: return t or ""
RAWJ = J("samples/raw-info.json"); RAWI = {x["info"]["full"]: x for x in RAWJ["repos"]}
T1, T2, T3, T4, T5, T6 = (J("trials/t%d_out.json" % i) for i in range(1, 7))
FR = J("trials/first_run_findings.json") or []
HC, T6L = J("trials/head_check.json"), J("trials/t6_live_out.json")
ROUNDS = J("iterations/rounds.json") or []
TB = J("samples/toolbox.json")
repos = []
for r in RAW_REPOS:
    name, fit, collab, track, maint, status, mech, borrow, ev, cmd, lic = r
    ri = RAWI[name]; info = ri["info"]; cm = ri["commit"]
    repos.append(dict(name=name, full=info["full"], stars=info["stars"], lic=lic, spdx=info["license"], sha=cm["sha"][:7], date=sh(cm["date"])[:10], fit=fit, collab=collab, track=track, maint=maint,
                      score=fit + collab + track + maint, status=status, mech=mech, borrow=borrow, ev=ev, cmd=cmd))
repos.sort(key=lambda x: (-x["score"], -x["stars"]))
for i, r in enumerate(repos, 1): r["rank"] = i
QF, QT = sh(RAWJ["queriedFrom"]), sh(RAWJ["queriedTo"])
(ROOT / "samples/ranked-repos.json").write_text(json.dumps({"queried": QF + " – " + QT[11:] + "（上海时间）", "via": RAWJ["via"], "repos": repos, "excluded": [{"name": a, "reason": b} for a, b in EXCLUDED]}, ensure_ascii=False, indent=1), encoding="utf-8")

def wrap(t, n):
    toks = re.findall(r'[A-Za-z0-9_.\-/+:()=×@#%]+ ?|.', t); out, cur, w = [], "", 0.0
    for tk in toks:
        tw = sum(0.6 if ord(c) < 128 else 1 for c in tk)
        if w + tw > n and cur: out.append(cur.rstrip()); cur, w = "", 0.0
        cur += tk; w += tw
    if cur: out.append(cur.rstrip())
    return out
def tiles(x, y, text, size=26, fill=CREAM, col=INK, fs=15):
    o = []
    for i, ch in enumerate(text):
        xx = x + i * (size + 3)
        o.append(f'<rect x="{xx}" y="{y}" width="{size}" height="{size + 6}" rx="3" fill="{fill}"/><line x1="{xx}" y1="{y + (size + 6) / 2}" x2="{xx + size}" y2="{y + (size + 6) / 2}" stroke="{BG}" stroke-width="1.2"/>'
                 f'<text x="{xx + size / 2}" y="{y + size / 2 + 8}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{col}">{E(ch)}</text>')
    return "".join(o)
def lamp(st): return GREEN if st == "实测通过" else (AMBER if st == "实测受限" else GREY)
def svg_open(w, h, title): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{E(title)}" font-family="{MONO}"><title>{E(title)}</title><rect width="{w}" height="{h}" rx="10" fill="{BG}"/>'

def repo_svg(r):
    W, H = 720, 300
    o = [svg_open(W, H, f"{r['name']}：{r['score']} 分，{r['status']}")]
    o.append(tiles(20, 18, f"{r['rank']:02d}", 30, fs=18))
    o.append(f'<text x="96" y="40" font-size="19" font-weight="700" fill="{CREAM}">{E(r["name"])}</text>')
    o.append(f'<text x="96" y="62" font-size="12" fill="{GREY}">★ {r["stars"]:,} · {E(r["spdx"] or "?")} · 最新 commit {r["sha"]} {r["date"]}</text>')
    o.append(f'<circle cx="{W - 34}" cy="36" r="9" fill="{lamp(r["status"])}"/><text x="{W - 52}" y="41" text-anchor="end" font-size="14" fill="{CREAM}">{E(r["status"])}</text>')
    y = 96
    for lab, v, mx in (("业务适配", r["fit"], 40), ("本地远程协同", r["collab"], 30), ("运行追踪恢复", r["track"], 20), ("维护许可", r["maint"], 10)):
        o.append(f'<text x="20" y="{y + 12}" font-size="13" fill="{CREAM}">{lab}</text>')
        cells = mx // 2
        for k in range(cells):
            fill = CREAM if k < v // 2 else "#2c2c2c"
            o.append(f'<rect x="{130 + k * 13}" y="{y}" width="11" height="16" rx="2" fill="{fill}"/>')
        o.append(f'<text x="{130 + cells * 13 + 8}" y="{y + 13}" font-size="13" fill="{GREEN}">{v}/{mx}</text>')
        y += 26
    o.append(f'<text x="560" y="140" font-size="48" font-weight="700" fill="{CREAM}" text-anchor="middle">{r["score"]}</text><text x="560" y="164" font-size="12" fill="{GREY}" text-anchor="middle">总分 / 100</text>')
    y = 216
    for ln in wrap("机制：" + r["mech"], 46)[:2]:
        o.append(f'<text x="20" y="{y}" font-size="13" fill="{CREAM}">{E(ln)}</text>'); y += 20
    for ln in wrap("借鉴：" + r["borrow"], 46)[:2]:
        o.append(f'<text x="20" y="{y}" font-size="13" fill="{GREEN}">{E(ln)}</text>'); y += 20
    o.append("</svg>")
    return "".join(o)

def branch_svg():
    W, H = 900, 430
    o = [svg_open(W, H, "三分支：正常、超时、人工退回")]
    def box(x, y, w, t1, t2="", fill=CREAM, col=INK):
        s = f'<rect x="{x}" y="{y}" width="{w}" height="58" rx="6" fill="{fill}"/><line x1="{x}" y1="{y + 29}" x2="{x + w}" y2="{y + 29}" stroke="{BG}" stroke-width="1" opacity=".35"/>'
        s += f'<text x="{x + w / 2}" y="{y + 24}" text-anchor="middle" font-size="15" font-weight="700" fill="{col}">{E(t1)}</text>'
        if t2: s += f'<text x="{x + w / 2}" y="{y + 46}" text-anchor="middle" font-size="12" fill="{col}">{E(t2)}</text>'
        return s
    def arrow(x1, y1, x2, y2, c=CREAM, dash=False):
        d = ' stroke-dasharray="6 5"' if dash else ""
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="2"{d} marker-end="url(#ah)"/>'
    o.append(f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{CREAM}"/></marker></defs>')
    o.append(box(20, 30, 200, "填模板", "CSV 每行一条用例"))
    o.append(box(260, 30, 200, "买家自己的模型", "本页不调用模型"))
    o.append(box(500, 30, 200, "断言检查", "格式和明显问题"))
    o.append(arrow(220, 59, 258, 59)); o.append(arrow(460, 59, 498, 59))
    o.append(f'<text x="20" y="130" font-size="14" fill="{GREEN}" font-weight="700">● 正常</text>')
    o.append(box(500, 145, 200, "全部通过", "导出报告", GREEN)); o.append(box(730, 145, 150, "人工抽查", "至少 1 条（建议值）"))
    o.append(arrow(600, 88, 600, 143, GREEN)); o.append(arrow(700, 174, 728, 174))
    o.append(f'<text x="20" y="250" font-size="14" fill="{AMBER}" font-weight="700">● 超时</text>')
    o.append(box(260, 265, 200, "调用超时 / 失败", "batch_run.sh 记 [调用失败]", AMBER)); o.append(box(20, 265, 200, "重试 1 次", "仍失败：报告里算未通过"))
    o.append(arrow(360, 88, 360, 263, AMBER, True)); o.append(arrow(258, 294, 222, 294))
    o.append(f'<text x="500" y="250" font-size="14" fill="#ff7a59" font-weight="700">● 人工退回</text>')
    o.append(box(730, 265, 150, "抽查发现问题", "无出处 / 事实错", "#ff7a59")); o.append(box(500, 345, 200, "改模板或加断言", "整批重跑"))
    o.append(arrow(805, 203, 805, 263, "#ff7a59", True)); o.append(arrow(805, 323, 702, 368, "#ff7a59")); o.append(f'<polyline points="500,374 8,374 8,59 16,59" fill="none" stroke="{CREAM}" stroke-width="2" stroke-dasharray="6 5" marker-end="url(#ah)"/>')
    o.append("</svg>")
    return "".join(o)

def score_svg():
    W, H = 900, 40 + 26 * len(repos)
    o = [svg_open(W, H, "20 个仓库总分排行")]
    for i, r in enumerate(repos):
        y = 24 + i * 26
        o.append(f'<text x="16" y="{y + 13}" font-size="13" fill="{GREY}">{r["rank"]:02d}</text><text x="48" y="{y + 13}" font-size="13" fill="{CREAM}">{E(r["name"])}</text>')
        x0 = 360; segs = ((r["fit"], CREAM), (r["collab"], "#cfc6b0"), (r["track"], "#a9a190"), (r["maint"], GREEN))
        for v, c in segs:
            o.append(f'<rect x="{x0}" y="{y}" width="{v * 4.6}" height="16" fill="{c}"/>'); x0 += v * 4.6
        o.append(f'<text x="{x0 + 8}" y="{y + 13}" font-size="13" fill="{CREAM}">{r["score"]}</text><circle cx="{W - 20}" cy="{y + 8}" r="6" fill="{lamp(r["status"])}"/>')
    o.append("</svg>")
    return "".join(o)

def tests_svg():
    rows = [("t1 核心逻辑", T1), ("t2 脚本对比", T2), ("t4 两个库", T4), ("t6 页面工具", T6)]
    W, H = 720, 40 + 44 * len(rows)
    o = [svg_open(W, H, "各组测试通过数")]
    for i, (lab, t) in enumerate(rows):
        s = t.get("summary", {}); p, c = s.get("passed", 0), s.get("checks", 0); y = 22 + i * 44
        o.append(f'<text x="20" y="{y + 20}" font-size="15" fill="{CREAM}">{E(lab)}</text>')
        o.append(tiles(200, y, f"{p}/{c}", 24, fs=14))
        o.append(f'<circle cx="{W - 30}" cy="{y + 15}" r="9" fill="{GREEN if p == c and c else AMBER}"/>')
    o.append("</svg>")
    return "".join(o)

(ROOT / "media").mkdir(exist_ok=True)
for r in repos: (ROOT / f"media/repo-{r['rank']:02d}.svg").write_text(repo_svg(r), encoding="utf-8")
(ROOT / "media/branch.svg").write_text(branch_svg(), encoding="utf-8")
(ROOT / "media/scores.svg").write_text(score_svg(), encoding="utf-8")
(ROOT / "media/tests.svg").write_text(tests_svg(), encoding="utf-8")

TBL = [0]
def block(b):
    k = b[0]
    if k == "p": return f"<p>{E(b[1])}</p>"
    if k == "h3": return f"<h3>{E(b[1])}</h3>"
    if k == "ul": return "<ul>" + "".join(f"<li>{E(x)}</li>" for x in b[1]) + "</ul>"
    if k == "ol": return "<ol>" + "".join(f"<li>{E(x)}</li>" for x in b[1]) + "</ol>"
    if k == "table":
        TBL[0] += 1
        return f'<div class="tw" tabindex="0" role="region" aria-label="表格 {TBL[0]}：{E(b[1][0])}等列，可横向滚动"><table><thead><tr>' + "".join(f'<th scope="col">{E(h)}</th>' for h in b[1]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{E(str(c))}</td>" for c in r) + "</tr>" for r in b[2]) + "</tbody></table></div>"
    if k == "raw": return b[1]
    return ""
def H(no, title, lead, sid):
    return f'<section id="{sid}"><div class="sec-head"><span class="no" aria-hidden="true">' + "".join(f'<i>{c}</i>' for c in no) + f'</span><h2><span class="sr">{no} </span>{E(title)}</h2></div><p class="lead">{E(lead)}</p>'
def sec(sid): x = S[sid]; return H(x["no"], x["title"], x["lead"], sid) + "".join(block(b) for b in x["blocks"]) + "</section>"

# GitHub 一节
T3I = {i["repo"]: i for i in T3.get("items", [])}
gh_rows = [[f'{r["rank"]:02d}', r["name"], f'{r["stars"]:,}', r["lic"], f'{r["sha"]} · {r["date"]}', f'{r["fit"]}/{r["collab"]}/{r["track"]}/{r["maint"]}', r["score"], r["status"]] for r in repos]
cards = "".join(f'<figure class="card"><img src="media/repo-{r["rank"]:02d}.svg" alt="{E(r["name"])} 评分卡：{r["score"]} 分，{E(r["status"])}" loading="lazy" width="720" height="300"><figcaption><b>证据：</b>{E(r["ev"])}<br><b>命令：</b><code>{E(r["cmd"])}</code></figcaption></figure>' for r in repos)
top3 = "".join(f'<li><b>{E(i["repo"])}</b>（{E(i["version"])}）· {E(i["status"])}：{E(i["what"])}。<span class="muted">限制：{E(i["limit"])}</span></li>' for i in T3.get("items", []))
fr = "".join(f'<li><b>{E(f["test"])}</b>：期望 {E(f["expected"])}，实际 {E(f["got"])}。原因：{E(f["cause"])} 修复：{E(f["fix"])}</li>' for f in FR)
github = H("03", "GitHub：20 个仓库", f"查询时间 {QF} – {QT[11:]}（上海时间），星数、许可证、最新 commit 都来自 GitHub API，原始记录在 samples/raw-info.json。评分是我的判断：业务适配 40 / 本地远程协同 30 / 运行追踪恢复 20 / 维护许可 10。", "github")
github += '<img class="wide" src="media/scores.svg" alt="20 个仓库总分排行，绿灯是实测通过，琥珀色是实测受限，灰色是只看了源码或文档" loading="lazy">'
github += block(("table", ["#", "仓库", "星数", "许可证", "最新 commit（上海时间）", "适配/协同/追踪/维护", "总分", "标签"], gh_rows))
github += "<h3>Top 3 实测</h3><ul>" + top3 + "</ul>"
github += '<h3>三分支：正常 / 超时 / 人工退回</h3><img class="wide" src="media/branch.svg" alt="流程图：填模板、买家自己的模型、断言检查；正常时人工抽查，超时时重试一次，人工退回时改模板后整批重跑" loading="lazy">'
github += "<h3>最值得移植的机制</h3><p>promptfoo 的「提示词 × 用例 × 断言」矩阵：评估对象是一整批用例，不是单次对话。本页评估器、Python 脚本和 promptfoo 配置用的是同一组断言，买家从网页换到命令行时不用重写。另外两个补充：Fabric 的「一个任务一个文件夹」决定了模板怎么打包；simonw/llm 的本地日志决定了批量调用怎么留记录。</p>"
github += "<h3>首轮失败与修复</h3><ul>" + fr + "</ul>"
github += "<h3>没有纳入</h3><ul>" + "".join(f"<li><b>{E(a)}</b>：{E(b)}</li>" for a, b in EXCLUDED) + "</ul>"
github += '<h3>每个仓库一张卡</h3><div class="cards">' + cards + "</div></section>"

risks = H("07", "20 项风险，对照 HMI 求职主线", "每一项都问一句：会不会影响转岗 HMI 这件正事。", "risks") + block(("table", ["#", "风险", "对 HMI 主线的影响", "处理"], [[i + 1, a, b, c] for i, (a, b, c) in enumerate(RISKS)])) + "</section>"
models = H("08", "20 个思维模型 + 补充", "每个模型只写它在这个方向里具体怎么用。", "models") + block(("table", ["#", "模型", "在这里怎么用"], [[i + 1, a, b] for i, (a, b) in enumerate(MODELS)])) + "<h3>补充模型</h3>" + block(("table", ["模型", "在这里怎么用"], [[a, b] for a, b in EXTRA])) + "</section>"
rounds = H("09", "去 AI 味：5 轮", "每轮先找出真实问题，再改，再检查。完整记录在 iterations/ROUND_LOG.md。", "rounds") + "<ol class=\"rounds\">" + "".join(f'<li><b>R{x["round"]} · {E(x["title"])}</b><br>发现：{E(x["found"])}<br>改动：{E(x["fix"])}<br><span class="muted">结果：{E(x["result"])}</span></li>' for x in ROUNDS) + "</ol></section>"

dl = [("scripts/render_prompts.py", "CSV → prompts.jsonl"), ("scripts/check_outputs.py", "outputs.jsonl → 断言报告"), ("scripts/batch_run.sh", "批量调用模型（受限：要你自己的 key）"), ("scripts/promptfooconfig.yaml", "promptfoo 配置，默认 echo"), ("scripts/llm_compete_template.yaml", "simonw/llm 模板"), ("scripts/compete_cases.csv", "竞品整理卡测试用例"), ("scripts/compete_assertions.json", "断言清单"), ("scripts/compete_outputs.sample.jsonl", "人工编写的示例输出"), ("scripts/README.md", "使用说明")]
tool = H("05", "翻牌评估台", "同一个提示词，填进多条测试资料，再对每条输出跑同一组断言。全部在你的浏览器里运行，不调用模型，本页不上传内容。提示词要你自己贴进模型，那一步的数据去向由你用的模型服务决定。", "tool")
tool += '''<div class="tool">
<div class="step"><h3><span class="flap ok">1</span> 选模板，改模板</h3>
<label for="pick">模板</label><select id="pick"></select>
<label for="tpl">模板正文（{{变量}} 必填，{{变量:默认值}} 可省）</label><textarea id="tpl" rows="12" spellcheck="false"></textarea>
<p class="small">识别到的变量：</p><div id="vars" class="vars"></div>
<p class="small">模板自查：</p><ul id="lint" class="lint"></ul></div>
<div class="step"><h3><span class="flap ok">2</span> 测试资料（CSV，一行一条）</h3>
<label for="csv">CSV，第一行是列名，要和变量名一致</label><textarea id="csv" rows="7" spellcheck="false"></textarea>
<div class="btns"><button type="button" id="btnRender" class="btn">渲染提示词</button><button type="button" id="btnJsonl" class="btn ghost">导出 prompts.jsonl</button>
<button type="button" class="btn ghost" disabled aria-describedby="limitNote">调用模型（受限）</button></div>
<p id="limitNote" class="small muted">调用模型：受限。需要你自己的模型账号和 key，本页不读取、不保存任何凭据。请复制提示词到你自己的模型里运行，再把输出贴到第 3 步。</p>
<p id="promptSummary" class="small"></p><div id="prompts"></div></div>
<div class="step"><h3><span class="flap ok">3</span> 贴回模型输出</h3><p class="small">预填的是人工编写的示例输出，用来演示断言怎么判，不是模型结果。</p><div id="outs"></div></div>
<div class="step"><h3><span class="flap ok">4</span> 断言</h3><ul id="asserts" class="asserts"></ul>
<div class="btns"><button type="button" id="btnAdd" class="btn ghost">加一条断言</button><button type="button" id="btnAsserts" class="btn ghost">导出 assertions.json</button><button type="button" id="btnRun" class="btn">检查</button></div></div>
<div class="step wide-step"><h3><span class="flap ok">5</span> 结果</h3><div id="result" aria-live="off"></div>
<div id="exports" class="btns" hidden><button type="button" id="btnCsv" class="btn ghost">导出 CSV</button><button type="button" id="btnMd" class="btn ghost">导出 Markdown</button><button type="button" id="btnJson" class="btn ghost">导出 JSON</button></div></div>
<p id="live" class="sr" aria-live="polite"></p>
</div>'''
tool += "<h3>自动化小脚本（可下载）</h3><ul class=\"dl\">" + "".join(f'<li><a href="{a}" download>{E(a.split("/")[-1])}</a> · {E(b)}</li>' for a, b in dl) + "</ul>"
tool += '<figure class="ai"><img src="assets/desk-sm.jpg" alt="AI 生成图：黑色桌面上的笔记本清单、排成时刻表的米白卡片和一支绿色荧光笔" width="1152" height="864" loading="lazy"><figcaption><span class="ai-tag">AI 生成</span> 模板 + 用例 + 检查清单，像一块排好的时刻表。</figcaption></figure></section>'

# 验证
s1, s2, s4, s5, s6 = (t.get("summary", {}) for t in (T1, T2, T4, T5, T6))
ax = s6.get("axe", {}); ov = s6.get("overflow", {})
ver_rows = [
 ["t1 核心逻辑（Node）", f'{s1.get("passed")}/{s1.get("checks")}，其中负样本 {s1.get("negative")} 个', "trials/t1_out.json"],
 ["t2 Python 脚本和网页逐项对比", f'{s2.get("passed")}/{s2.get("checks")}（{s2.get("python")}）', "trials/t2_out.json"],
 ["t3 Top 3", f'{T3.get("summary", {}).get("passed")} 个实测通过，{T3.get("summary", {}).get("limited")} 个实测受限', "trials/t3_out.json"],
 ["t4 mustache.js + ajv", f'{s4.get("passed")}/{s4.get("checks")}', "trials/t4_out.json"],
 ["t5 放大测试", "见 06 节，只测不改", "trials/t5_out.json"],
 ["t6 页面工具（Playwright Chromium）", f'{s6.get("passed")}/{s6.get("checks")}', "trials/t6_out.json"],
 ["axe 无障碍检查", f'critical {ax.get("critical", "?")}、serious {ax.get("serious", "?")}（axe-core {s6.get("axeVersion", "?")}）', "trials/t6_out.json"],
 ["手机宽度 375 px 不溢出", f'页面宽 {ov.get("scrollWidth", "?")} px / 视口 {ov.get("innerWidth", "?")} px', "trials/t6_out.json"],
 ["线上 curl HEAD", f'{HC.get("summary", {}).get("ok200")}/{HC.get("summary", {}).get("files")} 个已发布文件返回 200', "trials/head_check.json"],
 ["线上页面复测（同一套 t6）", f'{T6L.get("summary", {}).get("passed")}/{T6L.get("summary", {}).get("checks")}；axe critical / serious 合计 {T6L.get("summary", {}).get("axe", {}).get("critical", 0) + T6L.get("summary", {}).get("axe", {}).get("serious", 0)}', "trials/t6_live_out.json"],
 ["用你自己的模型跑 10 条用例", "受限，等你来跑", "—"],
 ["真实销售数据", "没有。价格都是建议值", "—"],
]
verify = H("10", "验证", "价值和效果的数据只放在这一节。所有测试脚本和结果 JSON 都在仓库 trials/ 里，可以重跑。", "verify") + '<img class="wide" src="media/tests.svg" alt="各组测试通过数" loading="lazy">' + block(("table", ["检查", "结果", "原始记录"], ver_rows)) + '''<h3>口径与限制</h3><ul>
<li>示例输出全部是人工编写的，用来演示断言；评估器没有对任何真实模型输出做过检查。</li>
<li>断言只查格式和明显问题，查不出事实错误。AI 结果需要人工判断。</li>
<li>星数和 commit 是查询当时的数字，之后会变。</li>
<li>Top 3 里 Fabric 只跑到 dry-run；promptfoo 和 simonw/llm 用的是不调用模型的 echo。</li></ul></section>'''

NAV = [("tool", "05 工具"), ("brief", "01 需求"), ("salary", "02 年薪"), ("github", "03 GitHub"), ("principles", "04 七问"), ("scale", "06 百倍"), ("risks", "07 风险"), ("models", "08 模型"), ("rounds", "09 迭代"), ("verify", "10 验证")]
nav = "".join(f'<a href="#{a}">{E(b)}</a>' for a, b in NAV)
board_rows = [("05", "翻牌评估台", "#tool", "可运行"), ("01", "需求与 ①–⑤", "#brief", "已完成"), ("03", "GitHub 20 个仓库", "#github", "已查 commit"), ("10", "验证", "#verify", "见末节")]
board = "".join(f'<tr><td>{a}</td><td><a href="{c}">{E(b)}</a></td><td><span class="lamp on" aria-hidden="true"></span>{E(d)}</td></tr>' for a, b, c, d in board_rows)
title_tiles = "".join(f'<i style="--d:{i * 60}ms">{E(c)}</i>' for i, c in enumerate("提示词评估台"))
index = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>方向 22｜提示词 + 自动化小脚本工具箱：翻牌评估台</title>
<meta name="description" content="竞品整理卡等提示词模板 + 测试用例 + 断言检查，浏览器本地运行，附 Python 脚本。">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22%3E%3Crect width=%2216%22 height=%2216%22 rx=%223%22 fill=%22%23ece4d2%22/%3E%3Crect y=%227.5%22 width=%2216%22 height=%221%22 fill=%22%23151515%22/%3E%3C/svg%3E"><link rel="stylesheet" href="styles.css"></head><body>
<a class="skip" href="#tool">跳到工具</a>
<header class="hero"><div class="hero-in">
<p class="kicker">副业方向 22 · 2026-12-17（上海时间）</p>
<h1><span class="sr">提示词评估台</span><span class="tiles" aria-hidden="true">{title_tiles}</span></h1>
<p class="sub">把零散提示词变成「模板 + 测试用例 + 断言」。首发：竞品整理卡。不调用模型，不读凭据，本页不上传你的资料（你自己贴进模型的内容由模型服务处理）。</p>
<div class="tw"><table class="departures"><caption class="sr">本页内容</caption><thead><tr><th scope="col">站台</th><th scope="col">去向</th><th scope="col">状态</th></tr></thead><tbody>{board}</tbody></table></div>
</div><figure class="hero-img"><img src="assets/hero-sm.jpg" alt="AI 生成图：车站翻牌显示器的特写，米白翻牌上是字母、数字和箭头，下方亮着几盏绿灯" width="1280" height="720"><figcaption><span class="ai-tag">AI 生成</span></figcaption></figure></header>
<nav aria-label="章节">{nav}</nav>
<main>
{tool}
{sec("brief")}
{sec("salary")}
{github}
{sec("principles")}
<section id="hmi-img"><figure class="ai"><img src="assets/cockpit-sm.jpg" alt="AI 生成图：夜间车内中控屏，三张卡片后面各有一个对勾，旁边一盏绿色指示灯" width="1280" height="720" loading="lazy"><figcaption><span class="ai-tag">AI 生成</span> 放到座舱里，同一个问题变成：AI 助手说的话，谁来检查、怎么退回。</figcaption></figure></section>
{sec("scale")}
{risks}
{models}
{rounds}
{verify}
</main>
<footer><p>代码 MIT · <a href="{REPO}">GitHub 仓库</a> · 数据查询于 {QF}（上海时间）· 图片标「AI 生成」的由 AI 生成 · 不含购买入口</p></footer>
<script>window.TOOLBOX = {json.dumps(TB, ensure_ascii=False).replace("</", "<"+chr(92)+"/")};</script>
<script src="lib/promptkit-core.js"></script><script src="app.js"></script>
</body></html>'''
import base64
# 推送通道只支持文本文件，所以三张 AI 生成图压缩后以 data URI 内嵌（原图在本地 media/*-ai.jpg）
index = re.sub(r'src="assets/(\w+)-sm\.jpg"', lambda m: 'src="data:image/jpeg;base64,' + base64.b64encode((ROOT / "assets" / (m.group(1) + "-sm.jpg")).read_bytes()).decode() + '"', index)
(ROOT / "index.html").write_text(index, encoding="utf-8")

css = f''':root{{--bg:{BG};--panel:{PANEL};--cream:{CREAM};--ink:{INK};--green:{GREEN};--amber:{AMBER};--grey:{GREY};--mono:{MONO}}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--cream);font:15px/1.75 var(--mono);-webkit-font-smoothing:antialiased}}
a{{color:var(--green)}}a:focus-visible,button:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible,summary:focus-visible,.tw:focus-visible{{outline:3px solid var(--green);outline-offset:2px}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}
.skip{{position:absolute;left:-999px}}.skip:focus{{left:12px;top:12px;background:var(--cream);color:var(--ink);padding:6px 10px;z-index:9}}
.hero{{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);gap:28px;align-items:center;max-width:1180px;margin:0 auto;padding:44px 20px 24px}}
.kicker{{color:var(--grey);margin:0 0 10px;letter-spacing:.08em}}
.tiles{{display:flex;flex-wrap:wrap;gap:6px}}.tiles i{{font-style:normal;display:inline-grid;place-items:center;width:1.6em;height:1.9em;background:var(--cream);color:var(--ink);border-radius:4px;font-size:clamp(26px,5vw,46px);font-weight:800;position:relative;box-shadow:inset 0 -2px 0 rgba(0,0,0,.25);animation:flip .5s cubic-bezier(.3,.7,.4,1) both;animation-delay:var(--d)}}
.tiles i::after{{content:"";position:absolute;left:0;right:0;top:50%;height:2px;background:var(--bg)}}
@keyframes flip{{from{{transform:rotateX(90deg);opacity:.2}}to{{transform:none;opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.tiles i{{animation:none}}html{{scroll-behavior:auto}}}}
h1{{margin:0 0 14px}}.sub{{font-size:16px;max-width:36em}}
.departures{{width:100%;border-collapse:separate;border-spacing:0 6px;margin-top:14px}}.departures th{{text-align:left;color:var(--grey);font-weight:400;font-size:12px;padding:0 10px}}
.departures td{{background:var(--panel);padding:8px 10px;border-top:1px solid #2a2a2a}}.departures td:first-child{{color:var(--amber);font-weight:700;width:3.5em}}
.hero-img{{margin:0;position:relative}}.hero-img img{{width:100%;height:auto;border-radius:8px;display:block;filter:saturate(.9)}}
.hero-img figcaption{{position:absolute;left:10px;bottom:10px}}
.ai-tag{{display:inline-block;background:var(--cream);color:var(--ink);font-size:12px;font-weight:700;padding:1px 8px;border-radius:3px;margin-right:6px}}
nav{{position:sticky;top:0;z-index:5;display:flex;gap:4px;overflow-x:auto;background:rgba(21,21,21,.96);border-top:1px solid #2a2a2a;border-bottom:1px solid #2a2a2a;padding:8px 12px}}
nav a{{flex:none;color:var(--cream);text-decoration:none;font-size:13px;padding:4px 10px;border:1px solid #333;border-radius:3px}}nav a:hover{{background:var(--cream);color:var(--ink)}}
main{{max-width:1180px;margin:0 auto;padding:0 20px 60px}}
section{{padding:46px 0 10px;border-bottom:1px dashed #2e2e2e}}
.sec-head{{display:flex;align-items:center;gap:14px;flex-wrap:wrap}}.no{{display:flex;gap:4px}}.no i{{font-style:normal;display:inline-grid;place-items:center;width:34px;height:42px;background:var(--cream);color:var(--ink);border-radius:3px;font-weight:800;font-size:22px;position:relative}}
.no i::after{{content:"";position:absolute;left:0;right:0;top:50%;height:2px;background:var(--bg)}}
h2{{font-size:clamp(20px,3vw,28px);margin:0;line-height:1.3}}h3{{color:var(--green);font-size:16px;margin:28px 0 8px}}h4{{margin:18px 0 6px}}
.lead{{color:#cfc8b8;max-width:52em}}.muted{{color:var(--grey)}}.small{{font-size:13px}}
.tw{{overflow-x:auto;max-width:100%}}
table{{border-collapse:collapse;width:100%;font-size:13.5px}}th,td{{border-bottom:1px solid #2c2c2c;padding:8px 10px;text-align:left;vertical-align:top}}thead th{{color:var(--grey);font-weight:400;border-bottom:1px solid #444;white-space:nowrap}}
tbody tr:hover td{{background:#1b1b1b}}
img.wide{{width:100%;height:auto;margin:10px 0;border-radius:8px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,520px),1fr));gap:16px}}.card{{margin:0;background:var(--panel);border-radius:10px;overflow:hidden}}.card img{{width:100%;height:auto;display:block}}.card figcaption{{padding:10px 14px;font-size:12.5px}}
code{{background:#262626;padding:1px 5px;border-radius:3px;word-break:break-all;font-size:12px}}
.tool{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}}.step{{background:var(--panel);border-radius:10px;padding:16px;min-width:0}}.wide-step{{grid-column:1/-1}}
.step h3{{margin-top:0;color:var(--cream)}}label{{display:block;font-size:13px;color:#cfc8b8;margin:10px 0 4px}}
textarea,select,input{{width:100%;background:#101010;color:var(--cream);border:1px solid #3a3a3a;border-radius:4px;padding:8px;font:13px/1.6 var(--mono)}}
.btns{{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}}
.btn{{background:var(--green);color:#0b0b0b;border:0;border-radius:4px;padding:8px 14px;font:700 13px var(--mono);cursor:pointer}}.btn.ghost{{background:transparent;color:var(--cream);border:1px solid #555}}.btn.small{{padding:4px 10px;font-size:12px}}
.btn[disabled]{{opacity:.75;cursor:not-allowed;border-style:dashed}}
.flap{{display:inline-block;background:var(--cream);color:var(--ink);font-weight:700;padding:0 7px;border-radius:3px;margin-right:6px;position:relative;line-height:1.7;font-size:13px}}
.flap::after{{content:"";position:absolute;left:0;right:0;top:50%;height:1px;background:rgba(0,0,0,.35)}}
.flap.ok{{background:var(--green)}}.flap.warn{{background:var(--amber)}}.flap.var{{background:#d8cfb9}}.flap.big{{font-size:18px}}.flap.id{{min-width:2.4em;text-align:center}}.board .flap{{white-space:nowrap}}
.vars{{display:flex;flex-wrap:wrap;gap:4px}}.lint,.asserts,.per{{list-style:none;padding:0;margin:6px 0}}.lint li{{font-size:13px;margin:3px 0}}
.lamp{{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px;vertical-align:middle}}.lamp.on{{background:var(--green);box-shadow:0 0 6px var(--green)}}.lamp.off{{background:var(--amber)}}
.asserts li{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr) auto;gap:6px;margin:6px 0}}
details.row{{border-bottom:1px solid #2c2c2c;padding:6px 0}}details.row summary{{cursor:pointer;list-style:none}}details.row pre{{white-space:pre-wrap;background:#101010;padding:10px;border-radius:4px;font-size:12.5px}}
.out{{margin:8px 0}}.tag{{margin-left:8px;font-size:11px;color:var(--amber);border:1px solid var(--amber);border-radius:3px;padding:0 5px}}
.board-head{{display:flex;gap:6px;align-items:center;margin-bottom:8px}}.board td{{font-size:13px}}
.dl li{{margin:4px 0}}
figure.ai{{margin:20px 0;max-width:760px}}figure.ai img{{width:100%;height:auto;border-radius:8px;display:block}}figure.ai figcaption{{font-size:13px;color:#cfc8b8;margin-top:6px}}
.rounds li{{margin:0 0 14px}}
footer{{max-width:1180px;margin:0 auto;padding:20px;color:var(--grey);font-size:12.5px}}
@media (max-width:860px){{.hero{{grid-template-columns:1fr}}.tool{{grid-template-columns:1fr}}.asserts li{{grid-template-columns:1fr 1fr}}.asserts li button{{grid-column:1/-1;justify-self:start}}}}
'''
(ROOT / "styles.css").write_text(css, encoding="utf-8")

# report.md
def md_table(h, rows): return "| " + " | ".join(h) + " |\n|" + "---|" * len(h) + "\n" + "".join("| " + " | ".join(str(c).replace("|", "／").replace("\n", " ") for c in r) + " |\n" for r in rows)
def md_block(b):
    k = b[0]
    if k == "p": return b[1] + "\n\n"
    if k == "h3": return "### " + b[1] + "\n\n"
    if k == "ul": return "".join("- " + x + "\n" for x in b[1]) + "\n"
    if k == "ol": return "".join(f"{i}. " + x + "\n" for i, x in enumerate(b[1], 1)) + "\n"
    if k == "table": return md_table(b[1], b[2]) + "\n"
    return ""
def md_sec(sid): x = S[sid]; return f"## {x['no']} {x['title']}\n\n{x['lead']}\n\n" + "".join(md_block(b) for b in x["blocks"])
md = f"# 方向 22｜AI 提示词 + 自动化小脚本工具箱：翻牌评估台 — 完整报告\n\n在线页面：{LIVE}\n仓库：{REPO}\n\n> 时间均为上海时间。价格、阈值标「建议值」，判断标「推断」。示例输出全部人工编写，不是模型结果。没有任何销售数据。\n\n"
md += md_sec("brief") + md_sec("salary")
md += f"## 03 GitHub：20 个仓库\n\n查询时间 {QF} – {QT[11:]}（上海时间），来源：{RAWJ['via']}。\n\n" + md_table(["#", "仓库", "星数", "许可证", "最新 commit", "适配/协同/追踪/维护", "总分", "标签", "机制", "借鉴", "证据", "命令"], [[f'{r["rank"]:02d}', r["name"], f'{r["stars"]:,}', r["lic"], f'{r["sha"]} {r["date"]}', f'{r["fit"]}/{r["collab"]}/{r["track"]}/{r["maint"]}', r["score"], r["status"], r["mech"], r["borrow"], r["ev"], "`" + r["cmd"] + "`"] for r in repos])
md += "\n### Top 3 实测\n\n" + "".join(f'- **{i["repo"]}**（{i["version"]}）· {i["status"]}：{i["what"]}。结果：{json.dumps(i["result"], ensure_ascii=False)}。限制：{i["limit"]}\n' for i in T3.get("items", []))
md += "\n重跑：`cd trials && node t1_core.mjs && node t2_scripts.mjs && node t4_libs.mjs && node t5_scale.mjs && python3 t3_collect.py`（t3 的原始命令见 trials/t3/ 下的日志和 scripts/ 里的配置）\n\n### 三分支\n\n见 media/branch.svg：正常 → 人工抽查；超时 → 重试 1 次，仍失败算未通过；人工退回 → 改模板或加断言，整批重跑。\n\n### 最值得移植的机制\n\npromptfoo 的「提示词 × 用例 × 断言」矩阵。网页评估器、Python 脚本、promptfoo 配置共用同一组断言。补充：Fabric 的一个任务一个文件夹；simonw/llm 的本地日志。\n\n### 首轮失败与修复\n\n" + "".join(f'- {f["test"]}：期望 {f["expected"]}，实际 {f["got"]}。原因：{f["cause"]} 修复：{f["fix"]}\n' for f in FR)
md += "\n### 没有纳入\n\n" + "".join(f"- {a}：{b}\n" for a, b in EXCLUDED) + "\n"
md += md_sec("principles")
md += "## 05 网站和工具\n\n- 页面：" + LIVE + "\n- 翻牌评估台：选模板 → 填 CSV 用例 → 渲染提示词 → 贴回输出 → 断言检查 → 导出 CSV / Markdown / JSON。\n- 调用模型：受限（需要你自己的 key，页面不读取凭据）。\n- 脚本：scripts/ 下 9 个文件，见 scripts/README.md。\n- AI 生成图 3 张：压缩版以 data URI 内嵌在 index.html（推送通道只支持文本），原图保存在本地 media/hero-ai.jpg、media/desk-ai.jpg、media/cockpit-ai.jpg，没有推送；页面上都标了「AI 生成」。截图（screenshots/*.png）同样只在本地。\n- 发布：main 和 gh-pages 两个分支，Pages 从 gh-pages 分支发布，不用 Actions。\n\n"
md += md_sec("scale")
md += "## 07 20 项风险\n\n" + md_table(["#", "风险", "对 HMI 主线的影响", "处理"], [[i + 1, a, b, c] for i, (a, b, c) in enumerate(RISKS)]) + "\n"
md += "## 08 20 个思维模型\n\n" + md_table(["#", "模型", "怎么用"], [[i + 1, a, b] for i, (a, b) in enumerate(MODELS)]) + "\n补充：\n\n" + md_table(["模型", "怎么用"], [[a, b] for a, b in EXTRA]) + "\n"
md += "## 09 去 AI 味\n\n" + "".join(f'- R{x["round"]} {x["title"]}：{x["found"]} → {x["fix"]}（{x["result"]}）\n' for x in ROUNDS) + "\n"
md += "## 10 验证\n\n" + md_table(["检查", "结果", "原始记录"], ver_rows)
(ROOT / "report.md").write_text(md, encoding="utf-8")
(ROOT / "README.md").write_text(f"# {SLUG}\n\n方向 22：AI 提示词 + 自动化小脚本工具箱（翻牌评估台）。\n\n- 页面：{LIVE}\n- 完整报告：report.md\n- 脚本：scripts/\n- 测试：trials/\n\n网页工具纯前端，不调用模型，不读取任何凭据。示例输出为人工编写。代码 MIT。\n", encoding="utf-8")
print("ok", len(index), "repos", len(repos), "top3", [r["name"] for r in repos[:3]])
