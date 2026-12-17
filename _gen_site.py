# -*- coding: utf-8 -*-
# 生成 index.html / report.md / README.md / samples/ranked-repos.json。
# 内容在 _content.py（20 个仓库评分）和 _sections.py（正文）；全球坐标数据来自 samples/global-info.json。
# 视觉样式在 styles.css，交互在 site.js（站点动效/筛选）和 app.js（翻牌评估台），三者手写维护，不由本脚本生成。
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
def e(x): return E(str(x), quote=True)
def J(p):
    f = ROOT / p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

SLUG = "sidebiz-22-prompt-eval-toolbox"
LIVE = "https://wulinjun007.github.io/" + SLUG + "/"
REPO = "https://github.com/wulinjun007/" + SLUG
SH = timezone(timedelta(hours=8))
def sh(t):
    try: return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(SH).strftime("%Y-%m-%d %H:%M")
    except Exception: return t or ""

RAWJ = J("samples/raw-info.json"); RAWI = {x["info"]["full"]: x for x in RAWJ["repos"]}
T1, T2, T3, T4, T5 = (J("trials/t%d_out.json" % i) for i in range(1, 6))
T7, T7L = J("trials/t7_out.json"), J("trials/t7_live_out.json")
FR = J("trials/first_run_findings.json") or []
HC = J("trials/head_check.json")
ROUNDS = J("iterations/rounds.json") or []
TB = J("samples/toolbox.json")
GJ = J("samples/global-info.json"); GPROJS = GJ.get("projects", [])

repos = []
for r in RAW_REPOS:
    name, fit, collab, track, maint, status, mech, borrow, ev, cmd, lic = r
    ri = RAWI[name]; info = ri["info"]; cm = ri["commit"]
    repos.append(dict(name=name, full=info["full"], stars=info["stars"], lic=lic, spdx=info["license"],
                      sha=cm["sha"][:7], date=sh(cm["date"])[:10], fit=fit, collab=collab, track=track, maint=maint,
                      score=fit + collab + track + maint, status=status, mech=mech, borrow=borrow, ev=ev, cmd=cmd))
repos.sort(key=lambda x: (-x["score"], -x["stars"]))
for i, r in enumerate(repos, 1): r["rank"] = i
QF, QT = sh(RAWJ["queriedFrom"]), sh(RAWJ["queriedTo"])

(ROOT / "samples/ranked-repos.json").write_text(json.dumps({
    "queried": QF + " – " + QT[11:] + "（上海时间）", "via": RAWJ["via"], "repos": repos,
    "excluded": [{"name": a, "reason": b} for a, b in EXCLUDED]
}, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------------------------------------------------------------- helpers
def compact(n):
    n = int(n)
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)

def status_cls(s):
    return "st-pass" if s == "实测通过" else ("st-limited" if s == "实测受限" else "st-docs")

def table_card(headers, rows, label="数据表", cls="", first_col_num=False):
    head = "".join(f'<th scope="col">{e(h)}</th>' for h in headers)
    body = ""
    for r in rows:
        tds = "".join(f'<td{" class=\"num\"" if first_col_num and i == 0 else ""}>{e(c)}</td>' for i, c in enumerate(r))
        body += f"<tr>{tds}</tr>"
    return (f'<div class="table-card {cls}"><div class="tw" tabindex="0" role="region" aria-label="{e(label)}，可横向滚动">'
            f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></div>')

def sec_head(eyebrow, title_html, lead_html="", cls="", center=False):
    lead = f'<p class="lead">{lead_html}</p>' if lead_html else ""
    return (f'<header class="sec-head {cls}" data-reveal>'
            f'<p class="eyebrow">{e(eyebrow)}</p><h2>{title_html}</h2>{lead}</header>')

def grouped(sid):
    out, cur = [], [None, []]
    for b in S[sid]["blocks"]:
        if b[0] == "h3":
            if cur[0] is not None: out.append((cur[0], cur[1]))
            cur = [b[1], []]
        else:
            cur[1].append(b)
    if cur[0] is not None: out.append((cur[0], cur[1]))
    return out

def gfind(g, key):
    for h, bs in g:
        if key in h: return bs
    raise KeyError(key)

def first_table(bs):
    t = [b for b in bs if b[0] == "table"][0]
    return t[1], t[2]

def first_p(bs):
    return [b for b in bs if b[0] == "p"][0][1]

def first_list(bs, kind="ul"):
    return [b for b in bs if b[0] == kind][0][1]

def bullets(items, cls="bullet-grid"):
    return f'<ul class="{cls}">' + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>"

def load_icon(cls=""):
    return ('<svg class="ico ' + cls + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1"/>'
            '<circle cx="12" cy="12" r="3.5"/></svg>')

def ring_svg(percent, size=120, stroke=10, cls="ring", label=""):
    r = (size - stroke) / 2
    c = 2 * 3.141592653589793 * r
    off = c * (1 - max(0, min(100, percent)) / 100)
    return (f'<svg class="{cls}" viewBox="0 0 {size} {size}" width="{size}" height="{size}" role="img" aria-label="{e(label)}">'
            f'<circle cx="{size/2}" cy="{size/2}" r="{r:.2f}" fill="none" stroke="currentColor" stroke-opacity=".12" stroke-width="{stroke}"/>'
            f'<circle class="ring-fill" cx="{size/2}" cy="{size/2}" r="{r:.2f}" fill="none" stroke="currentColor" stroke-width="{stroke}" '
            f'stroke-linecap="round" stroke-dasharray="{c:.2f}" stroke-dashoffset="{off:.2f}" transform="rotate(-90 {size/2} {size/2})"/></svg>')

# ---------------------------------------------------------------- 01 brief
def render_brief():
    x = S["brief"]; g = grouped("brief")
    _, q_rows = first_table(gfind(g, "4 个问题"))
    rewritten = first_p(gfind(g, "重写后的需求"))
    div_h, div_rows = first_table(gfind(g, "和其他方向怎么分工"))
    _, topic_rows = first_table(gfind(g, "① 三个选题"))
    mvp_bs = gfind(g, "② MVP")
    _, mvp_rows = first_table(mvp_bs); notdo = first_p(mvp_bs)
    price_bs = gfind(g, "③ 定价阶梯")
    _, price_rows = first_table(price_bs); price_note = first_p(price_bs)
    plan_bs = gfind(g, "④ 7 天验证计划")
    _, plan_rows = first_table(plan_bs); plan_lines = first_list(plan_bs)
    fifth_bs = gfind(g, "⑤ 上架标题")
    titles = first_list(fifth_bs, "ol"); _, shot_rows = first_table(fifth_bs); fifth_risks = first_list(fifth_bs)
    confirm = first_list(gfind(g, "需要你本人确认"))

    h = '<section class="sec soft" id="brief">' + '<div class="wrap">'
    h += sec_head("01 · 需求", '先问四个问题，<br>再写<span class="grad-blue">一行字</span>。', e(x["lead"]), "split")

    # Q cards
    h += '<div class="qa-grid">'
    for i, (q, a, basis) in enumerate(q_rows, 1):
        h += (f'<article class="qa-card card" data-reveal style="--delay:{min(i*50,200)}ms">'
              f'<span class="qa-no">Q{i}</span><h3>{e(q)}</h3><p>{e(a)}</p>'
              f'<footer><span class="pill pill-quiet">依据</span><span>{e(basis)}</span></footer></article>')
    h += '</div>'

    # rewritten requirement + blueprint
    bp = ["一句话定位", "核心功能", "交互流程", "异常处理", "资料出处"]
    bp_html = "".join(f'<div class="bp-row"><span class="bp-no">0{i}</span><b>{e(s)}</b>'
                      f'<span class="bp-src">（资料第 N 句）</span></div>'
                      for i, s in enumerate(bp, 1))
    h += ('<div class="statement-grid">'
          '<article class="statement card-dark" data-reveal>'
          '<p class="eyebrow light">重写后的需求</p>'
          f'<p class="statement-text">{e(rewritten)}</p></article>'
          '<article class="blueprint card" data-reveal style="--delay:80ms">'
          '<div class="bp-head"><span class="pill pill-blue">输出格式</span><b>竞品整理卡 · 固定 5 节</b></div>'
          f'{bp_html}<p class="bp-foot">每条结论都要标出处，找不到就写「未知」。</p></article></div>')

    # division
    h += '<h3 class="sub-h" data-reveal>和其他方向怎么分工</h3>'
    h += table_card(div_h, div_rows, "方向分工表")

    # topics
    h += '<h3 class="sub-h" data-reveal>① 三个选题：先做哪一个</h3><div class="topic-grid">'
    for i, r in enumerate(topic_rows):
        name, user_task, now, trigger, privacy, verdict = r
        vcls = "v-go" if verdict == "首发" else "v-later"
        h += (f'<article class="topic-card card" data-reveal style="--delay:{i*60}ms">'
              f'<header><span class="pill {vcls}">{e(verdict)}</span><h4>{e(name)}</h4></header><dl>'
              f'<div><dt>用户和任务</dt><dd>{e(user_task)}</dd></div>'
              f'<div><dt>现在怎么做</dt><dd>{e(now)}</dd></div>'
              f'<div><dt>付费触发点</dt><dd>{e(trigger)}</dd></div>'
              f'<div><dt>隐私风险</dt><dd>{e(privacy)}</dd></div></dl></article>')
    h += '</div>'

    # MVP
    h += '<h3 class="sub-h" data-reveal>② MVP：竞品整理卡</h3><div class="mvp-grid">'
    h += '<div class="spec-card card" data-reveal><dl class="spec-list">' + "".join(
        f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in mvp_rows) + '</dl></div>'
    chips = notdo.replace("不做清单：", "").rstrip("。").split("；")
    h += ('<aside class="notdo-card card-dark" data-reveal style="--delay:80ms"><p class="eyebrow light">不做清单</p>'
          '<ul class="notdo-list">' + "".join(f'<li><span aria-hidden="true">×</span>{e(c)}</li>' for c in chips) + '</ul></aside></div>')

    # pricing
    h += '<h3 class="sub-h" data-reveal>③ 定价阶梯 <small>全部是建议值</small></h3><div class="price-grid">'
    for i, (name, inc, price) in enumerate(price_rows):
        m = re.match(r"([\d.]+)\s*元（(.*?)）", price)
        num, unit = (m.group(1), "元 · " + m.group(2)) if m else (price, "元")
        feat = " featured" if i == 0 else ""
        tag = '<span class="pill pill-blue">先做这个</span>' if i == 0 else ""
        h += (f'<article class="price-card card{feat}" data-reveal style="--delay:{i*60}ms">'
              f'<header><h4>{e(name)}</h4>{tag}</header>'
              f'<p class="price"><b>¥{e(num)}</b><span>{e(unit)}</span></p><p class="price-inc">{e(inc)}</p></article>')
    h += '</div><div class="note-card" data-reveal><span class="pill pill-quiet">售后边界</span><p>' + e(price_note) + '</p></div>'

    # 7-day plan
    h += '<h3 class="sub-h" data-reveal>④ 7 天验证计划</h3><ol class="tl-plan">'
    for day, task, out in plan_rows:
        h += (f'<li data-reveal><span class="tl-day">{e(day)}</span><div class="tl-body"><b>{e(task)}</b>'
              f'<span class="tl-out">产出：{e(out)}</span></div></li>')
    h += '</ol><div class="lines-grid">'
    for i, line in enumerate(plan_lines):
        title, body = (line.split("：", 1) + [""])[:2] if "：" in line else (line, "")
        cls = "ok" if i == 0 else "stop"
        h += f'<div class="line-card {cls}" data-reveal><b>{e(title)}</b><p>{e(body)}</p></div>'
    h += '</div>'

    # ⑤ titles, storyboard, risks, confirm
    h += '<h3 class="sub-h" data-reveal>⑤ 上架标题、演示分镜、风险清单</h3>'
    h += '<div class="listing-grid">' + "".join(
        f'<div class="listing-title card" data-reveal style="--delay:{i*50}ms"><span>0{i+1}</span><p>{e(t)}</p></div>'
        for i, t in enumerate(titles)) + '</div>'
    h += '<div class="story-grid">'
    h += '<div class="shots card" data-reveal><p class="eyebrow">演示分镜 · 60 秒</p><ol>' + "".join(
        f'<li><span class="shot-no">{e(no)}</span><div><b>{e(shot)}</b></div><span class="shot-dur">{e(dur)}</span></li>'
        for no, shot, dur in shot_rows) + '</ol></div>'
    h += ('<div class="fifth-side">'
          '<div class="card risk-mini" data-reveal style="--delay:60ms"><p class="eyebrow">风险清单</p>' + bullets(fifth_risks, "check-dot") + '</div>'
          '<div class="card confirm-card" data-reveal style="--delay:120ms"><p class="eyebrow">需要你本人确认或提供</p><ul class="confirm-list">' +
          "".join(f'<li><i aria-hidden="true"></i>{e(c)}</li>' for c in confirm) + '</ul></div></div>')
    h += '</div>'

    h += '</div></section>'
    return h

# ---------------------------------------------------------------- 02 salary
def render_salary():
    x = S["salary"]
    headers, rows = first_table(x["blocks"]); closing = first_p(x["blocks"])
    h = '<section class="sec dark" id="salary"><div class="wrap">'
    h += sec_head("02 · 年薪", '同一个工具，<br><span class="grad">四种用法</span>。', e(x["lead"]), "split")
    h += ('<div class="ladder-strip" aria-hidden="true" data-reveal>'
          + "".join(f'<i style="--i:{i}"><span>{e(r[0])}</span></i>' for i, r in enumerate(rows))
          + '</div>')
    h += '<div class="tier-grid">'
    for i, r in enumerate(rows):
        band = r[0]
        h += (f'<article class="tier-card" data-reveal style="--delay:{i*70}ms">'
              f'<header><span class="tier-lv">L{i+1}</span><h3>{e(band)}</h3></header><dl>'
              + "".join(f'<div><dt>{e(headers[j])}</dt><dd>{e(r[j])}</dd></div>' for j in range(1, len(r)))
              + '</dl></article>')
    h += '</div><div class="insight-card" data-reveal><span class="pill pill-green">落点</span><p>' + e(closing) + '</p></div>'
    h += '</div></section>'
    return h

# ---------------------------------------------------------------- 03 github
def render_github():
    # status counts
    counts = {}
    for r in repos: counts[r["status"]] = counts.get(r["status"], 0) + 1
    h = '<section class="sec soft" id="github"><div class="wrap">'
    h += sec_head("03 · GitHub", '20 个仓库，<br>按<span class="grad-blue">能不能借</span>打分。',
                  e(S["github_lead"]) if "github_lead" in S else
                  f'查询时间 {QF} – {QT[11:]}（上海时间），星数、许可证、最新 commit 来自 GitHub API，原始记录在 <code>samples/raw-info.json</code>。评分是主观判断：业务适配 40 / 本地远程协同 30 / 运行追踪恢复 20 / 维护许可 10。', "split")
    h += ('<div class="weight-row" data-reveal>'
          '<span class="pill pill-ink">业务适配 40</span><span class="pill pill-blue">本地远程协同 30</span>'
          '<span class="pill pill-teal">运行追踪恢复 20</span><span class="pill pill-green">维护许可 10</span></div>')

    # leaderboard
    h += '<div class="viz-card board-card" data-reveal>'
    h += ('<div class="viz-head"><div><p class="eyebrow">总分排行</p><h3>四个维度，一根条看清</h3>'
          '<p class="viz-sub">条长 = 总分（满分 100），四段颜色对应上方四个维度。点筛选看实测状态。</p></div>'
          '<div class="filters" role="group" aria-label="按实测状态筛选仓库" data-filter-group="#repoBoard">'
          f'<button type="button" class="chip-btn active" data-filter="all" aria-pressed="true">全部 <b>{len(repos)}</b></button>'
          f'<button type="button" class="chip-btn" data-filter="实测通过" aria-pressed="false">实测通过 <b>{counts.get("实测通过",0)}</b></button>'
          f'<button type="button" class="chip-btn" data-filter="实测受限" aria-pressed="false">实测受限 <b>{counts.get("实测受限",0)}</b></button>'
          f'<button type="button" class="chip-btn" data-filter="源码或文档可见" aria-pressed="false">文档可见 <b>{counts.get("源码或文档可见",0)}</b></button>'
          '</div></div>')
    h += '<div class="board-list" id="repoBoard">'
    for r in repos:
        aria = f'业务适配 {r["fit"]}/40，本地远程协同 {r["collab"]}/30，运行追踪恢复 {r["track"]}/20，维护许可 {r["maint"]}/10，总分 {r["score"]}，{r["status"]}'
        h += (f'<div class="lb-row" data-filter-item data-status="{e(r["status"])}">'
              f'<span class="lb-rank">{r["rank"]:02d}</span>'
              f'<span class="lb-name"><b>{e(r["name"])}</b><small>★ {r["stars"]:,} · {e(r["spdx"] or r["lic"])}</small></span>'
              f'<span class="lb-bar" role="img" aria-label="{e(aria)}">'
              f'<i class="seg s1" style="--w:{r["fit"]}%"></i><i class="seg s2" style="--w:{r["collab"]}%"></i>'
              f'<i class="seg s3" style="--w:{r["track"]}%"></i><i class="seg s4" style="--w:{r["maint"]}%"></i></span>'
              f'<b class="lb-score">{r["score"]}</b>'
              f'<span class="lb-status {status_cls(r["status"])}"><i></i>{e(r["status"])}</span></div>')
    h += '</div>'
    gh_rows = [[f'{r["rank"]:02d}', r["name"], f'{r["stars"]:,}', r["lic"], f'{r["sha"]} · {r["date"]}',
                f'{r["fit"]}/{r["collab"]}/{r["track"]}/{r["maint"]}', r["score"], r["status"]] for r in repos]
    h += ('<details class="fold"><summary>查看完整数据表（20 行）</summary>'
          + table_card(["#", "仓库", "星数", "许可证", "最新 commit（上海时间）", "适配/协同/追踪/维护", "总分", "标签"], gh_rows, "20 个仓库完整评分表")
          + '</details></div>')
    h += '<p class="source-line">星数、许可证、最新 commit 查询于 ' + e(QF) + ' – ' + e(QT[11:]) + '（上海时间），来源：GitHub API；之后会变。</p>'

    # top 3
    h += '<h3 class="sub-h" data-reveal>Top 3 实测：能跑的都跑了一遍</h3><div class="top3-grid">'
    items = T3.get("items", [])
    for i, it in enumerate(items):
        res = it.get("result", {})
        chips = "".join(f'<span class="kpi-chip">{e(k)}: {e(v) if not isinstance(v, bool) else ("✓" if v else "✗")}</span>' for k, v in res.items())
        h += (f'<article class="top3-card card" data-reveal style="--delay:{i*60}ms">'
              f'<header><span class="pill {status_cls(it["status"]).replace("st-","p-")}">{e(it["status"])}</span>'
              f'<span class="mono small">{e(it["version"])}</span></header>'
              f'<h4>{e(it["repo"])}</h4><p>{e(it["what"])}</p>'
              f'<div class="kpi-row">{chips}</div><p class="limit"><b>限制</b> {e(it["limit"])}</p></article>')
    h += '</div>'

    # flow / three branches (responsive HTML, no overlapping SVG)
    h += ('<h3 class="sub-h" data-reveal>三分支：正常 / 超时 / 人工退回</h3>'
          '<div class="flow-card viz-card" data-reveal>'
          '<div class="flow-main">'
          '<div class="fnode"><span class="fno">1</span><b>填模板</b><small>CSV 每行一条用例</small></div><span class="farrow" aria-hidden="true">→</span>'
          '<div class="fnode"><span class="fno">2</span><b>买家自己的模型</b><small>本页不调用模型</small></div><span class="farrow" aria-hidden="true">→</span>'
          '<div class="fnode"><span class="fno">3</span><b>断言检查</b><small>格式和明显问题</small></div></div>'
          '<div class="lanes">'
          '<div class="lane lane-ok"><span class="lane-tag"><i></i>正常</span><div class="lane-steps">'
          '<div class="fnode fn-green"><b>全部通过</b><small>导出报告</small></div><span class="farrow" aria-hidden="true">→</span>'
          '<div class="fnode"><b>人工抽查</b><small>至少 1 条（建议值）</small></div></div></div>'
          '<div class="lane lane-warn"><span class="lane-tag"><i></i>超时</span><div class="lane-steps">'
          '<div class="fnode fn-amber"><b>调用超时 / 失败</b><small>batch_run.sh 记 [调用失败]</small></div><span class="farrow" aria-hidden="true">→</span>'
          '<div class="fnode"><b>重试 1 次</b><small>仍失败：报告里算未通过</small></div></div></div>'
          '<div class="lane lane-back"><span class="lane-tag"><i></i>人工退回</span><div class="lane-steps">'
          '<div class="fnode fn-red"><b>抽查发现问题</b><small>无出处 / 事实错</small></div><span class="farrow" aria-hidden="true">→</span>'
          '<div class="fnode"><b>改模板或加断言</b><small>整批重跑，回到第 1 步</small></div></div></div>'
          '</div></div>')

    # mechanisms
    h += '<h3 class="sub-h" data-reveal>最值得移植的三个机制</h3><div class="mech-grid">'
    mechs = [
        ("promptfoo", "提示词 × 用例 × 断言矩阵", "评估对象是一整批用例，不是一次对话。本页评估器、Python 脚本和 promptfoo 配置共用同一组断言。"),
        ("Fabric", "一个任务一个文件夹", "模板、参数、样例放在同一个目录里。竞品整理卡以后就是一个独立 pattern。"),
        ("simonw/llm", "每次调用都留本地日志", "批量调用写进 SQLite，出问题能翻记录。可观测性不用等平台，一个日志文件就够。"),
    ]
    for i, (src, title, txt) in enumerate(mechs):
        h += (f'<article class="mech-card card" data-reveal style="--delay:{i*60}ms"><span class="pill pill-quiet">{e(src)}</span>'
              f'<h4>{e(title)}</h4><p>{e(txt)}</p></article>')
    h += '</div>'

    # first-round failures
    h += '<h3 class="sub-h" data-reveal>首轮失败与修复</h3><div class="finding-grid">'
    for i, f in enumerate(FR):
        h += (f'<article class="finding-card card" data-reveal style="--delay:{i*40}ms">'
              f'<header><b>{e(f["test"])}</b><span class="mono small">期望 {e(f["expected"])} · 实际 {e(f["got"])}</span></header>'
              f'<p><span class="tag-f">原因</span>{e(f["cause"])}</p>'
              f'<p><span class="tag-f tag-fix">修复</span>{e(f["fix"])}</p></article>')
    h += '</div>'

    # excluded
    h += '<h3 class="sub-h" data-reveal>没有纳入</h3><div class="excluded-grid">'
    for name, why in EXCLUDED:
        h += f'<div class="excluded-card card" data-reveal><b>{e(name)}</b><p>{e(why)}</p></div>'
    h += '</div>'

    # repo cards
    h += '<h3 class="sub-h" data-reveal>每个仓库一张卡：机制、借鉴、证据</h3>'
    h += f'<details class="fold repo-fold" data-reveal><summary>展开 20 张仓库卡（已按总分排序）</summary><div class="repo-grid">'
    for r in repos:
        h += (f'<article class="repo-card card" data-reveal>'
              f'<header class="rc-head"><span class="rc-rank">{r["rank"]:02d}</span>'
              f'<div class="rc-title"><h4>{e(r["name"])}</h4>'
              f'<p class="mono small">★ {r["stars"]:,} · {e(r["spdx"] or r["lic"])} · {e(r["sha"])} · {e(r["date"])}</p></div>'
              f'<span class="pill {status_cls(r["status"]).replace("st-","p-")}">{e(r["status"])}</span></header>'
              f'<div class="rc-score"><span class="rc-total"><b>{r["score"]}</b><small>/100</small></span>'
              f'<div class="rc-bars" aria-hidden="true">'
              + "".join(f'<div class="rc-bar"><span>{lab}</span><i><b style="--w:{val/mx*100:.0f}%"></b></i><em>{val}/{mx}</em></div>'
                        for lab, val, mx in (("业务适配", r["fit"], 40), ("协同", r["collab"], 30), ("追踪", r["track"], 20), ("维护", r["maint"], 10)))
              + f'</div></div>'
              f'<div class="rc-text"><p><span class="tag-f">机制</span>{e(r["mech"])}</p>'
              f'<p><span class="tag-f tag-fix">借鉴</span>{e(r["borrow"])}</p></div>'
              f'<details class="fold rc-fold"><summary>实测证据与命令</summary><p><b>证据：</b>{e(r["ev"])}</p>'
              f'<pre><code>{e(r["cmd"])}</code></pre><p class="small muted">许可证：{e(r["lic"])}</p></details></article>')
    h += '</div></details>'
    h += '</div></section>'
    return h

# ---------------------------------------------------------------- global
LAYER_META = [
    ("提示词模板", "tpl", "把提示词当资产：模板、目录、版本"),
    ("结构化输出", "schema", "让模型按结构说话，格式才可断言"),
    ("评估断言", "eval", "把「好不好」拆成可重复执行的检查"),
    ("基准评测", "bench", "公开榜单衡量模型能力，不衡量你的业务输出"),
    ("观测平台", "obs", "上线后的追踪、数据集与人工标注"),
    ("安全红队", "red", "主动找模型的漏洞、越狱与泄露"),
]
STDS = [
    ("OWASP Top 10 for LLM Applications", "应用安全", "提示注入、敏感信息泄露、越权等十类风险。", "对应：红队用例与不做清单。", "https://genai.owasp.org/llm-top-10/"),
    ("NIST AI RMF", "风险管理", "治理、映射、度量、管理四个环节的 AI 风险框架。", "对应：把「断言通过率」当度量，而不是承诺效果。", "https://www.nist.gov/itl/ai-risk-management-framework"),
    ("ISO/IEC 42001", "管理体系", "组织层面的 AI 管理体系标准，强调持续改进。", "对应：版本化、季度重跑、更新说明。", "https://www.iso.org/standard/42001"),
    ("EU AI Act", "合规透明", "按风险分级的合规框架，强调透明与人工监督。", "对应：页面写明 AI 结果需要人工判断。", "https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai"),
]

def render_global():
    gq = sh(GJ.get("queriedAt", ""))
    layers = {}
    for p in GPROJS: layers.setdefault(p["layer"], []).append(p)
    for v in layers.values(): v.sort(key=lambda x: -x["stars"])
    n_countries = len(set(p["region"].split(" · ")[0] for p in GPROJS))
    reg_counts = {"美国": 0, "欧洲": 0, "亚洲": 0}
    for p in GPROJS:
        c = p["region"].split(" · ")[0]
        if c == "美国": reg_counts["美国"] += 1
        elif c in ("德国", "英国", "法国"): reg_counts["欧洲"] += 1
        else: reg_counts["亚洲"] += 1
    total = max(1, len(GPROJS))
    h = '<section class="sec dark global" id="global"><div class="wrap">'
    h += sec_head("GLOBAL · 全球坐标", '同一件事，<br><span class="grad">世界怎么做</span>。',
                  '把视野拉到全球：18 个开源项目分成六层，从写提示词到线上观测，每一层都有人做得比我们深。22 只借最靠近买家的一小块：模板 + 用例 + 断言。星数、许可证、最近提交由 GitHub API 实时抓取。', "split")
    h += ('<div class="stat-row" data-reveal>'
          f'<div class="stat"><b data-count="{len(GPROJS)}">{len(GPROJS)}</b><span>个开源项目</span></div>'
          f'<div class="stat"><b data-count="6">6</b><span>个生态层次</span></div>'
          f'<div class="stat"><b data-count="{n_countries}">{n_countries}</b><span>个国家 / 地区</span></div>'
          f'<div class="stat"><b data-count="4">4</b><span>条标准坐标</span></div></div>')
    h += f'<p class="source-line light">抓取时间：{e(gq)}（上海时间）· 来源：GitHub REST API（repos + 最新 commit）· 原始记录 <code>samples/global-info.json</code></p>'

    # layer stack
    h += '<div class="layer-stack">'
    for lname, lcls, ldesc in LAYER_META:
        ps = layers.get(lname, [])
        if not ps: continue
        h += (f'<section class="layer-row" data-reveal><div class="layer-label"><span class="layer-dot {lcls}"></span>'
              f'<h3>{e(lname)}</h3><p>{e(ldesc)}</p><small>{len(ps)} 个项目</small></div>'
              f'<div class="layer-projs">')
        for p in ps:
            lic = p["license"] if p["license"] != "NOASSERTION" else "复合许可 / 见仓库"
            date = (p["latestCommit"] or "")[:10]
            h += (f'<article class="gproj"><header><a href="{e(p["url"])}" target="_blank" rel="noopener noreferrer">{e(p["full"])} <span aria-hidden="true">↗</span></a>'
                  f'<span class="gstars">★ {compact(p["stars"])}</span></header>'
                  f'<p class="gmeta">{e(p["region"])} · {e(lic)} · 最近提交 {e(date)}</p>'
                  f'<p class="grel">{e(p["rel"])}</p></article>')
        h += '</div></section>'
    h += '</div>'

    # region bar
    segs = "".join(f'<i class="{cls}" style="width:{reg_counts[lab]/total*100:.1f}%"></i>' for lab, cls in (("美国", "r-us"), ("欧洲", "r-eu"), ("亚洲", "r-as")))
    h += ('<div class="viz-card dark-card region-card" data-reveal>'
          '<div class="viz-head"><div><p class="eyebrow light">地域分布</p><h3>18 个项目，7 个国家 / 地区</h3>'
          '<p class="viz-sub light">按团队主要所在地粗分（推断）：美国 12 · 欧洲 3（德 / 英 / 法）· 亚洲 3（印 / 中 / 土）。</p></div></div>'
          f'<div class="region-bar" role="img" aria-label="地域分布：美国 12 个，欧洲 3 个，亚洲 3 个">{segs}</div>'
          '<div class="region-legend"><span><i class="r-us"></i>美国 12</span><span><i class="r-eu"></i>欧洲 3</span><span><i class="r-as"></i>亚洲 3</span></div></div>')

    # standards
    h += '<h3 class="sub-h light" data-reveal>四条标准坐标：写给「不承诺效果」的工具</h3><div class="std-grid">'
    for i, (name, tag, desc, rel, url) in enumerate(STDS):
        h += (f'<article class="std-card" data-reveal style="--delay:{i*50}ms"><span class="pill pill-quiet">{e(tag)}</span>'
              f'<h4><a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(name)} <span aria-hidden="true">↗</span></a></h4>'
              f'<p>{e(desc)}</p><p class="std-rel">{e(rel)}</p></article>')
    h += '</div><p class="source-line light">标准只作坐标参考，不构成合规意见；实施前请对照官方原文。</p>'
    h += '</div></section>'
    return h

# ---------------------------------------------------------------- 04 principles + hmi
def render_principles():
    x = S["principles"]; g = grouped("principles")
    _, rows = first_table(x["blocks"])
    actions = first_list(gfind(g, "结论和行动"))
    h = '<section class="sec" id="principles"><div class="wrap">'
    h += sec_head("04 · 七问", '拆到最底层，<br>看它<span class="grad-blue">靠什么成立</span>。', e(x["lead"]), "split")
    h += '<div class="q7-grid">'
    for i, (q, a) in enumerate(rows):
        title = re.sub(r"^\d+\.\s*", "", q)
        wide = " q7-wide" if i == 6 else ""
        h += (f'<article class="q7-card card{wide}" data-reveal style="--delay:{min(i*40,200)}ms">'
              f'<span class="q7-no">{i+1:02d}</span><h3>{e(title)}</h3><p>{e(a)}</p></article>')
    h += '</div>'
    h += ('<div class="actions-card card-dark" data-reveal><p class="eyebrow light">结论和行动</p><ul class="action-list">'
          + "".join(f'<li><span>{i+1:02d}</span><p>{e(t.replace("行动 " + str(i) + "：", "") if t.startswith("行动 ") else t.replace("结论：", ""))}</p></li>' for i, t in enumerate(actions))
          + '</ul></div>')
    h += '</div></section>'
    # HMI band
    h += ('<section class="sec dark hmi" id="hmi"><div class="wrap hmi-grid">'
          '<div class="hmi-copy" data-reveal><p class="eyebrow light">HMI · 座舱里的同一道题</p>'
          '<h2>AI 助手说的话，<br><span class="grad">谁来检查、怎么退回？</span></h2>'
          '<p class="lead light">评估台里的三分支（正常 / 超时 / 人工退回）可以直接改写成座舱语音助手的输出质量方案：格式断言先行，事实由人复核，失败有兜底。</p>'
          '<ul class="hmi-points"><li><b>格式断言</b><span>目的地、路线、指令是否齐全</span></li>'
          '<li><b>事实复核</b><span>断言查不出事实错误，交给人</span></li>'
          '<li><b>人工兜底</b><span>不确定时不执行，先确认</span></li></ul></div>'
          '<div class="cockpit" role="img" aria-label="示意插画：座舱语音助手说出导航建议后，经过三条检查，其中一条标为需要人工确认" data-reveal>'
          '<div class="cp-top"><span class="cp-dots"><i></i><i></i><i></i></span><span>座舱语音助手 · 示意</span><span class="cp-speed">72 km/h</span></div>'
          '<div class="cp-screen"><div class="cp-ask">“导航到最近的充电站”</div>'
          '<div class="cp-cards">'
          '<div class="cp-card ok"><b>充电站 A</b><small>3.2 km · 空位 6</small><span class="cp-tag">目的地存在 ✓</span></div>'
          '<div class="cp-card warn"><b>充电站 B</b><small>5.8 km · 需绕行</small><span class="cp-tag">路线合理 ?</span></div>'
          '<div class="cp-card hold"><b>充电站 C</b><small>资料不足</small><span class="cp-tag">人工确认</span></div></div>'
          '<div class="cp-foot"><span class="cp-live"><i></i>兜底就绪</span><span>人工确认后再执行 · 不确定就不说</span></div></div></div>'
          '</div><p class="wrap hmi-cap">示意插画，不是真实产品截图；不出现任何品牌标识。</p></section>')
    return h

# ---------------------------------------------------------------- 06 scale
def render_scale():
    x = S["scale"]
    _, rows = first_table(x["blocks"])
    s = T5.get("summary", {}); runs = s.get("runs", []); redos = s.get("redos", [])
    cp = s.get("csvParse", {})
    last = runs[-1] if runs else {"cases": 10000, "evalMs": 29, "csvMs": 63, "csvKB": 4286, "assertions": 5}
    eval_ms, csv_ms, kb = last["evalMs"], last["csvMs"], last["csvKB"]
    redo_max = max([r["ms"] for r in redos] or [327])
    bars = [
        ("评估 10,000 条用例", f'{last["cases"]:,} 条 × {last["assertions"]} 条断言', eval_ms, "b-blue"),
        (f'CSV 解析 {cp.get("rows", 20000):,} 行', "一次解析", cp.get("ms", 33), "b-teal"),
        ("CSV 导出 10,000 行", f'{kb/1024:.1f} MB 文件', csv_ms, "b-ink"),
        ("正则 (a+)+$ 回溯", "24 个 a + 1 个 b", redo_max, "b-red"),
    ]
    mx = max(b[2] for b in bars)
    h = '<section class="sec soft" id="scale"><div class="wrap">'
    h += sec_head("06 · 放大 100 倍", '不改代码，<br>先看<span class="grad-blue">会坏在哪</span>。', e(x["lead"]), "split")
    h += '<div class="scale-grid">'
    # horizontal bars
    h += ('<div class="viz-card" data-reveal><div class="viz-head"><div><p class="eyebrow">实测耗时</p>'
          '<h3>10,000 条用例，时间花在哪</h3><p class="viz-sub">横条等比例，单位毫秒（ms）。红色是买家自写正则的回溯耗时。</p></div></div><div class="hbar-list">')
    for lab, sub, val, cls in bars:
        w = max(2.5, val / mx * 100)
        h += (f'<div class="hbar-row"><div class="hbar-label"><b>{e(lab)}</b><small>{e(sub)}</small></div>'
              f'<div class="hbar-track"><i class="hbar-fill {cls}" style="--w:{w:.1f}%"></i></div>'
              f'<span class="hbar-val">{val} ms</span></div>')
    h += '</div></div>'
    # regex column chart
    h += ('<div class="viz-card" data-reveal style="--delay:80ms"><div class="viz-head"><div><p class="eyebrow">灾难性回溯</p>'
          '<h3>每多 2 个字符，慢 3–4 倍</h3><p class="viz-sub">正则 (a+)+$ 对 n 个 a 加 1 个 b 的耗时，线性刻度，单位 ms。</p></div></div>'
          f'<div class="col-chart" role="img" aria-label="正则回溯耗时：{"，".join(f"{r["len"]} 个 a 约 {r["ms"]} 毫秒" for r in redos)}">')
    for r in redos:
        hpx = max(6, round(r["ms"] / redo_max * 176))
        hot = " hot" if r["ms"] == redo_max else ""
        h += (f'<div class="col{hot}"><span class="col-val">{r["ms"]} ms</span>'
              f'<i style="--h:{hpx}px"></i><span class="col-lab">{r["len"]} 个 a</span></div>')
    h += '</div><p class="viz-foot">16 → 24 个 a：8 ms → 327 ms。买家写错一条正则，页面就可能卡死。</p></div>'
    h += '</div>'
    h += ('<div class="callout-grid">'
          '<div class="callout card" data-reveal><span class="pill pill-amber">先坏的地方</span><h4>页面一次渲染上万行</h4>'
          '<p>评估和 CSV 解析都不是瓶颈。按 t5 推断，真正慢的是把 10,000 行结果一次性塞进表格；先做分页，或只显示失败的行。</p></div>'
          '<div class="callout card" data-reveal style="--delay:60ms"><span class="pill pill-red">最危险的地方</span><h4>没有超时保护的正则</h4>'
          '<p>24 个 a 已经要 327 ms，再长两个字符大约翻 3–4 倍。以后把正则放进 Web Worker 并加超时，或限制写法。</p></div></div>')
    h += '<details class="fold fold-light" open><summary>放大 100 倍：完整对照表</summary>'
    h += table_card(["放大的是什么", "实测或推断", "先坏的地方", "以后怎么改（只写方向）"], rows, "放大 100 倍对照表")
    h += '</details>'
    h += '</div></section>'
    return h

# ---------------------------------------------------------------- 07 risks
def render_risks():
    groups = {"高": [], "中": [], "低": []}
    for i, (risk, impact, fix) in enumerate(RISKS, 1):
        lvl = impact[0] if impact and impact[0] in groups else "中"
        detail = impact.split("：", 1)[1] if "：" in impact else ("影响较低" if lvl == "低" else impact)
        groups[lvl].append((i, risk, detail, fix))
    n = len(RISKS); nh, nm, nl = len(groups["高"]), len(groups["中"]), len(groups["低"])
    h = '<section class="sec" id="risks"><div class="wrap">'
    h += sec_head("07 · 风险", '20 项风险，<br>先看最伤主线的 <span class="grad-red">7 项</span>。', e(S["risks_lead"]) if "risks_lead" in S else "每一项都问一句：会不会影响转岗 HMI 这件正事。按影响程度分成三组，高的放最前面。", "split")
    h += ('<div class="viz-card risk-summary" data-reveal><div class="risk-stats">'
          f'<div class="rs high"><b data-count="{nh}">{nh}</b><span>高影响</span></div>'
          f'<div class="rs mid"><b data-count="{nm}">{nm}</b><span>中影响</span></div>'
          f'<div class="rs low"><b data-count="{nl}">{nl}</b><span>低影响</span></div></div>'
          f'<div class="stack-bar" role="img" aria-label="风险影响构成：高 {nh} 项，中 {nm} 项，低 {nl} 项">'
          f'<i class="rs-high" style="width:{nh/n*100:.1f}%"></i><i class="rs-mid" style="width:{nm/n*100:.1f}%"></i><i class="rs-low" style="width:{nl/n*100:.1f}%"></i></div></div>')
    for lvl in ("高", "中", "低"):
        items = groups[lvl]
        h += f'<div class="risk-group"><h3 class="risk-h lv-{ {"高":"high","中":"mid","低":"low"}[lvl] }" data-reveal><i></i>{lvl}影响<small>{len(items)} 项</small></h3><div class="risk-list">'
        for no, risk, detail, fix in items:
            h += (f'<article class="risk-card card lv-{ {"高":"high","中":"mid","低":"low"}[lvl] }" data-reveal>'
                  f'<span class="risk-no">{no:02d}</span><div class="risk-main"><h4>{e(risk)}</h4>'
                  f'<p class="risk-impact"><span class="pill pill-quiet">HMI 影响</span>{e(detail)}</p>'
                  f'<p class="risk-fix"><span class="pill pill-green">处理</span>{e(fix)}</p></div></article>')
        h += '</div></div>'
    h += '</div></section>'
    return h

# ---------------------------------------------------------------- 08 models
def render_models():
    h = '<section class="sec soft" id="models"><div class="wrap">'
    h += sec_head("08 · 思维模型", '20 个模型，<br>每个只写<span class="grad-blue">怎么用</span>。', e(S["models_lead"]) if "models_lead" in S else "每个模型只写它在这个方向里具体怎么用，不写定义。", "split")
    h += '<div class="model-grid">'
    for i, (name, use) in enumerate(MODELS):
        h += (f'<article class="model-card card" data-reveal style="--delay:{min(i*25,200)}ms">'
              f'<span class="m-no">{i+1:02d}</span><h3>{e(name)}</h3><p>{e(use)}</p></article>')
    for i, (name, use) in enumerate(EXTRA):
        h += (f'<article class="model-card card extra" data-reveal style="--delay:200ms">'
              f'<span class="m-no">+{i+1}</span><span class="pill pill-blue">补充</span><h3>{e(name)}</h3><p>{e(use)}</p></article>')
    h += '</div></div></section>'
    return h

# ---------------------------------------------------------------- 09 rounds
def render_rounds():
    h = '<section class="sec" id="rounds"><div class="wrap">'
    h += sec_head("09 · 去 AI 味", '五轮修改，<br>每轮<span class="grad-blue">先找问题再改</span>。', e(S["rounds_lead"]) if "rounds_lead" in S else "每轮先找出真实问题，再改，再检查。完整记录在 iterations/ROUND_LOG.md。", "split")
    h += '<div class="rounds">'
    for r in ROUNDS:
        h += (f'<article class="round-card" data-reveal><div class="round-node">R{r["round"]}</div><div class="round-body card">'
              f'<h3>{e(r["title"])}</h3><dl>'
              f'<div><dt>发现</dt><dd>{e(r["found"])}</dd></div>'
              f'<div><dt>改动</dt><dd>{e(r["fix"])}</dd></div></dl>'
              f'<p class="round-result"><span>结果</span>{e(r["result"])}</p></div></article>')
    h += '</div></div></section>'
    return h

# ---------------------------------------------------------------- 10 verify
def ver_data():
    s1, s2, s4 = (t.get("summary", {}) for t in (T1, T2, T4))
    s7 = T7.get("summary", {}) if T7 else {}
    s7l = T7L.get("summary", {}) if T7L else {}
    ax = s7.get("axe", {}); ov = s7.get("overflow", {})
    hs = HC.get("summary", {})
    ax_l = s7l.get("axe", {})
    return s1, s2, s4, s7, s7l, ax, ov, hs, ax_l

def render_verify():
    s1, s2, s4, s7, s7l, ax, ov, hs, ax_l = ver_data()
    t7txt = f'{s7.get("passed")}/{s7.get("checks")}' if s7 else "待跑"
    t7ltxt = f'{s7l.get("passed")}/{s7l.get("checks")}' if s7l else "待跑"
    ax_txt = f'{ax.get("critical", 0) + ax.get("serious", 0)}' if ax else "—"
    head_txt = f'{hs.get("ok200", "—")}/{hs.get("files", "—")}'
    rows = [
        ["t1 核心逻辑（Node）", f'{s1.get("passed")}/{s1.get("checks")}，其中负样本 {s1.get("negative")} 个', "trials/t1_out.json"],
        ["t2 Python 脚本和网页逐项对比", f'{s2.get("passed")}/{s2.get("checks")}（{s2.get("python")}）', "trials/t2_out.json"],
        ["t3 Top 3", f'{T3.get("summary", {}).get("passed")} 个实测通过，{T3.get("summary", {}).get("limited")} 个实测受限', "trials/t3_out.json"],
        ["t4 mustache.js + ajv", f'{s4.get("passed")}/{s4.get("checks")}', "trials/t4_out.json"],
        ["t5 放大测试", "见 06 节，只测不改", "trials/t5_out.json"],
        ["t7 改版页面工具（Playwright Chromium）", t7txt, "trials/t7_out.json"],
        ["axe 无障碍检查", (f'critical {ax.get("critical", "?")}、serious {ax.get("serious", "?")}、moderate {ax.get("moderate", "?")}（axe-core {s7.get("axeVersion", "?")}）' if ax else "待跑"), "trials/t7_out.json"],
        ["手机宽度 375 px 不溢出", (f'页面宽 {ov.get("scrollWidth", "?")} px / 视口 {ov.get("innerWidth", "?")} px' if ov else "待跑"), "trials/t7_out.json"],
        ["线上 curl HEAD", f'{hs.get("ok200", "?")}/{hs.get("files", "?")} 个已发布文件返回 200', "trials/head_check.json"],
        ["线上页面复测（同一套 t7）", (f'{t7ltxt}；axe critical / serious 合计 {ax_l.get("critical", 0) + ax_l.get("serious", 0)}' if s7l else "待跑"), "trials/t7_live_out.json"],
        ["用你自己的模型跑 10 条用例", "受限，等你来跑", "—"],
        ["真实销售数据", "没有。价格都是建议值", "—"],
    ]
    h = '<section class="sec dark verify" id="verify"><div class="wrap">'
    h += sec_head("10 · 验证", '数据说话，<br><span class="grad">限制也写清楚</span>。', "所有测试脚本和结果 JSON 都在仓库 trials/ 里，可以重跑。下面只放当前改版后这一轮的结果。", "split")
    tiles = [
        (f'{s1.get("passed", 0)}/{s1.get("checks", 0)}', "t1 核心逻辑"),
        (f'{s2.get("passed", 0)}/{s2.get("checks", 0)}', "t2 脚本一致性"),
        (f'{s4.get("passed", 0)}/{s4.get("checks", 0)}', "t4 模板与校验库"),
        (t7txt, "t7 页面工具"),
        (ax_txt, "axe critical + serious"),
        (head_txt, "线上文件 200"),
    ]
    h += '<div class="verify-grid">' + "".join(
        f'<div class="v-tile" data-reveal style="--delay:{i*40}ms"><b>{e(v)}</b><span>{e(k)}</span></div>'
        for i, (v, k) in enumerate(tiles)) + '</div>'
    h += table_card(["检查", "结果", "原始记录"], rows, "验证结果表", "dark-table")
    h += ('<div class="caveat-grid">'
          '<div class="caveat"><b>示例输出不是模型结果</b><p>页面里的示例输出全部人工编写，只用来演示断言怎么判；评估器没有对真实模型输出做过检查。</p></div>'
          '<div class="caveat"><b>断言只查格式和明显问题</b><p>查不出事实错误。AI 结果需要人工判断，页面和说明里都写明了。</p></div>'
          '<div class="caveat"><b>数字会过期</b><p>星数和 commit 是查询当时的数字；模型升级、仓库更新后要重新跑断言。</p></div>'
          '<div class="caveat"><b>Top 3 的受限项</b><p>Fabric 只跑到 --dry-run；promptfoo 和 simonw/llm 用的是不调用模型的 echo 提供方。</p></div>'
          '</div></div></section>')
    return h, rows

# ---------------------------------------------------------------- report.md helpers
def md_table(h, rows):
    return "| " + " | ".join(h) + " |\n|" + "---|" * len(h) + "\n" + "".join(
        "| " + " | ".join(str(c).replace("|", "／").replace("\n", " ") for c in r) + " |\n" for r in rows)

def md_block(b):
    k = b[0]
    if k == "p": return b[1] + "\n\n"
    if k == "h3": return "### " + b[1] + "\n\n"
    if k == "ul": return "".join("- " + x + "\n" for x in b[1]) + "\n"
    if k == "ol": return "".join(f"{i}. " + x + "\n" for i, x in enumerate(b[1], 1)) + "\n"
    if k == "table": return md_table(b[1], b[2]) + "\n"
    return ""

def md_sec(sid):
    x = S[sid]
    return f"## {x['no']} {x['title']}\n\n{x['lead']}\n\n" + "".join(md_block(b) for b in x["blocks"])

# ---------------------------------------------------------------- build html
TOOL_DL = [
    ("scripts/render_prompts.py", "CSV → prompts.jsonl", "PY"),
    ("scripts/check_outputs.py", "outputs.jsonl → 断言报告", "PY"),
    ("scripts/batch_run.sh", "批量调用模型（受限：要你自己的 key）", "SH"),
    ("scripts/promptfooconfig.yaml", "promptfoo 配置，默认 echo", "YAML"),
    ("scripts/llm_compete_template.yaml", "simonw/llm 模板", "YAML"),
    ("scripts/compete_cases.csv", "竞品整理卡测试用例", "CSV"),
    ("scripts/compete_assertions.json", "断言清单", "JSON"),
    ("scripts/compete_outputs.sample.jsonl", "人工编写的示例输出", "JSONL"),
    ("scripts/README.md", "使用说明", "MD"),
]

def render_tool():
    tool_lead = ("同一个提示词，填进多条测试资料，再对每条输出跑同一组断言。全部在你的浏览器里运行，不调用模型，本页不上传内容。"
                 "提示词要你自己贴进模型，那一步的数据去向由你用的模型服务决定。")
    h = '<section class="sec tool-sec" id="tool"><div class="wrap">'
    h += sec_head("05 · 现场工具", '翻牌评估台', e(tool_lead), "split")
    h += ('<div class="privacy-row" data-reveal><span class="pill pill-green">' + load_icon("ico-sm") + ' 浏览器内运行</span>'
          '<span class="pill pill-quiet">不调用模型</span><span class="pill pill-quiet">不读凭据</span>'
          '<span class="pill pill-quiet">不上传资料</span><span class="pill pill-amber">调用模型：受限，需要你自己的 key</span></div>')
    h += '''<div class="tool">
<div class="step card" data-reveal>
  <div class="step-top"><span class="step-no">1</span><div><p class="eyebrow">选模板</p><h3>选模板，改模板</h3></div></div>
  <label for="pick">模板</label><select id="pick"></select>
  <label for="tpl">模板正文（<code>{{变量}}</code> 必填，<code>{{变量:默认值}}</code> 可省）</label><textarea id="tpl" rows="11" spellcheck="false"></textarea>
  <div class="field-row"><span class="field-k">识别到的变量</span><div id="vars" class="vars"></div></div>
  <span class="field-k">模板自查</span><ul id="lint" class="lint"></ul>
</div>
<div class="step card" data-reveal style="--delay:60ms">
  <div class="step-top"><span class="step-no">2</span><div><p class="eyebrow">填用例</p><h3>测试资料（CSV，一行一条）</h3></div></div>
  <label for="csv">CSV，第一行是列名，要和变量名一致</label><textarea id="csv" rows="7" spellcheck="false"></textarea>
  <div class="btns"><button type="button" id="btnRender" class="btn primary">渲染提示词</button><button type="button" id="btnJsonl" class="btn ghost">导出 prompts.jsonl</button>
  <button type="button" class="btn ghost" disabled aria-describedby="limitNote">调用模型（受限）</button></div>
  <p id="limitNote" class="small muted">调用模型：受限。需要你自己的模型账号和 key，本页不读取、不保存任何凭据。请复制提示词到你自己的模型里运行，再把输出贴到第 3 步。</p>
  <p id="promptSummary" class="small strong"></p><div id="prompts" class="prompt-list"></div>
</div>
<div class="step card" data-reveal>
  <div class="step-top"><span class="step-no">3</span><div><p class="eyebrow">贴回输出</p><h3>贴回模型输出</h3></div></div>
  <p class="small muted">预填的是人工编写的示例输出，用来演示断言怎么判，不是模型结果。</p><div id="outs"></div>
</div>
<div class="step card" data-reveal style="--delay:60ms">
  <div class="step-top"><span class="step-no">4</span><div><p class="eyebrow">写断言</p><h3>断言</h3></div></div>
  <ul id="asserts" class="asserts"></ul>
  <div class="btns"><button type="button" id="btnAdd" class="btn ghost">＋ 加一条断言</button><button type="button" id="btnAsserts" class="btn ghost">导出 assertions.json</button><button type="button" id="btnRun" class="btn primary">检查 <span aria-hidden="true">→</span></button></div>
</div>
<div class="step wide-step result-step" data-reveal>
  <div class="result-head"><div class="step-top"><span class="step-no amber">5</span><div><p class="eyebrow light">看结果</p><h3>结果</h3></div></div>
  <div id="exports" class="btns" hidden><button type="button" id="btnCsv" class="btn ghost-dark">导出 CSV</button><button type="button" id="btnMd" class="btn ghost-dark">导出 Markdown</button><button type="button" id="btnJson" class="btn ghost-dark">导出 JSON</button></div></div>
  <div id="result" aria-live="off"></div>
</div>
<p id="live" class="sr" aria-live="polite"></p>
</div>'''
    h += '<h3 class="sub-h" data-reveal>自动化小脚本 · 9 个文件可下载</h3><div class="dl" >'
    for path, desc, tag in TOOL_DL:
        h += (f'<a class="dl-item" href="{path}" download><span class="dl-tag">{tag}</span>'
              f'<span class="dl-name">{e(path.split("/")[-1])}</span><span class="dl-desc">{e(desc)}</span></a>')
    h += '</div>'
    h += '</div></section>'
    return h

def hero_ring():
    return ring_svg(33, 132, 11, "ring ring-hero", "示例结果：3 条用例中 1 条全部通过，占 33%")

def build_html(ver_rows):
    NAV = [("overview", "概览"), ("tool", "评估台"), ("brief", "需求"), ("github", "GitHub"), ("global", "全球"), ("verify", "验证")]
    nav = "".join(f'<a href="#{a}">{e(b)}</a>' for a, b in NAV)
    favicon = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
               "%3Crect width='64' height='64' rx='15' fill='%231d1d1f'/%3E"
               "%3Crect x='13' y='13' width='38' height='17' rx='4' fill='%23f5f5f7'/%3E"
               "%3Crect x='13' y='34' width='38' height='17' rx='4' fill='%23f5f5f7'/%3E"
               "%3Crect x='13' y='31' width='38' height='2' fill='%231d1d1f'/%3E"
               "%3Ccircle cx='44' cy='21.5' r='3' fill='%2334c759'/%3E%3C/svg%3E")
    hero = '''<section class="hero dark" id="top">
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="eyebrow pill-eyebrow" data-reveal><span class="live-dot"></span> 副业方向 22 · 提示词评估工具箱</p>
      <h1 data-reveal style="--delay:60ms">提示词，<br><span class="grad">值得被评估。</span></h1>
      <p class="hero-lead" data-reveal style="--delay:120ms">把零散提示词变成「模板 + 测试用例 + 断言」。首发是竞品整理卡：粘资料、跑你自己的模型、贴回输出，一屏看清哪条不合格、为什么。</p>
      <div class="hero-cta" data-reveal style="--delay:180ms">
        <a class="btn light big" href="#tool">打开评估台 <span aria-hidden="true">→</span></a>
        <a class="btn ghost-dark big" href="#github">看 GitHub 20 项</a>
      </div>
      <ul class="hero-facts" data-reveal style="--delay:240ms">
        <li><b>0</b><span>后端</span></li><li><b>0</b><span>凭据读取</span></li>
        <li><b>5</b><span>步流程</span></li><li><b>100%</b><span>浏览器内</span></li>
      </ul>
    </div>
    <div class="hero-visual" id="heroVisual" aria-hidden="true" data-reveal style="--delay:140ms">
      <div class="hero-glow"></div>
      <div class="bench">
        <div class="bench-bar"><span class="win-dots"><i></i><i></i><i></i></span><span class="bench-title">竞品整理卡.eval</span><span class="bench-chip">本地运行</span></div>
        <div class="bench-body">
          <div class="bench-top">
            <div class="bench-ring">''' + hero_ring() + '''<div class="bench-ring-txt"><b>33%</b><small>全部通过</small></div></div>
            <div class="bench-sum"><span class="mono">allPass</span><b>1<span>/3</span></b><small>5 条断言 · 3 条用例</small></div>
          </div>
          <div class="bench-rows">
            <div class="brow ok"><span class="bid">A</span><span class="bname">车型甲 语音助手</span><span class="bdots"><i class="y"></i><i class="y"></i><i class="y"></i><i class="y"></i><i class="y"></i></span><span class="bpill y">通过</span></div>
            <div class="brow no"><span class="bid">B</span><span class="bname">车型乙 语音助手</span><span class="bdots"><i class="n"></i><i class="y"></i><i class="n"></i><i class="y"></i><i class="y"></i></span><span class="bpill n">未通过</span></div>
            <div class="brow no"><span class="bid">C</span><span class="bname">车型丙 语音助手</span><span class="bdots"><i class="y"></i><i class="n"></i><i class="y"></i><i class="y"></i><i class="y"></i></span><span class="bpill n">未通过</span></div>
          </div>
          <div class="bench-checks">
            <span class="bchk ok">小节齐全 <i>5/5</i></span><span class="bchk ok">标出处 <i>2/3</i></span>
            <span class="bchk no">无「据统计」 <i>2/3</i></span><span class="bchk ok">≤900 字 <i>3/3</i></span><span class="bchk ok">无残留变量 <i>3/3</i></span>
          </div>
        </div>
        <div class="bench-foot"><span class="mono">评测口径：全部断言通过 = 该用例通过</span><span class="bench-pulse"><i></i>示例输出为人工编写</span></div>
      </div>
      <div class="float-card fc1"><b>12/15</b><span>断言通过</span></div>
      <div class="float-card fc2"><b>（资料第 N 句）</b><span>每条结论标出处</span></div>
    </div>
  </div>
  <div class="wrap">
    <div class="hero-bento">
      <a class="hb hb-main" href="#tool" data-reveal><span class="hb-k">05 · 现场工具</span><b>翻牌评估台</b><p>模板 × 用例 × 断言，五步跑出一张成绩单。</p><span class="hb-link">直接试用 →</span></a>
      <a class="hb" href="#github" data-reveal style="--delay:60ms"><span class="hb-k">03 · GitHub</span><b>20 个仓库</b><p>业务适配、协同、追踪、许可四个维度打分。</p><span class="hb-link">看排行 →</span></a>
      <a class="hb" href="#global" data-reveal style="--delay:120ms"><span class="hb-k">GLOBAL · 全球</span><b>18 个坐标</b><p>六层评估生态与四条标准，GitHub 数据实时抓取。</p><span class="hb-link">看全景 →</span></a>
      <a class="hb" href="#verify" data-reveal style="--delay:180ms"><span class="hb-k">10 · 验证</span><b>全部可重跑</b><p>核心逻辑、脚本一致性、页面工具，脚本都在仓库里。</p><span class="hb-link">看结果 →</span></a>
    </div>
  </div>
</section>'''

    overview = '''<section class="sec soft" id="overview"><div class="wrap">
  <header class="sec-head split" data-reveal>
    <p class="eyebrow">为什么是评估台</p>
    <h2>把「凭感觉」，<br>换成<span class="grad-blue">「看通过率」</span>。</h2>
    <p class="lead">聊天框里跑一次，看不出稳不稳。把提示词当规格，把资料当用例，把要求写成断言：同一批输入跑一遍，结果就能对比、能导出、能复查。</p>
  </header>
  <div class="bento">
    <article class="bento-card card b-wide b-dark" data-reveal>
      <span class="b-no">01</span><h3>提示词变成规格</h3>
      <p>变量写进双花括号，缺哪一项直接标出来。模板可以改，改完立刻自查格式、未知处理、长度。</p>
      <div class="mini-prompt" aria-hidden="true"><span class="mp-line"><i>产品名</i> 车型甲 语音助手</span><span class="mp-line"><i>资料</i> 1. 唤醒词「你好小甲」…</span><span class="mp-out">输出格式：一句话定位 / 核心功能 / 交互流程 / 异常处理 / 资料出处</span><span class="mp-caret"></span></div>
    </article>
    <article class="bento-card card" data-reveal style="--delay:60ms">
      <span class="b-no">02</span><h3>一次对话变成一批用例</h3>
      <p>一行一条测试资料，用 CSV 维护。同一套模板批量渲染成 prompts.jsonl，交给任何模型。</p>
      <div class="mini-cases" aria-hidden="true">
        <div><b>A</b><span>车型甲 语音助手</span><i class="ok">5/5</i></div>
        <div><b>B</b><span>车型乙 语音助手</span><i class="no">3/5</i></div>
        <div><b>C</b><span>车型丙 语音助手</span><i class="no">4/5</i></div>
      </div>
    </article>
    <article class="bento-card card" data-reveal>
      <span class="b-no">03</span><h3>「看着还行」变成断言</h3>
      <p>五条断言就能拦下最常见的问题：缺小节、没出处、出现「据统计」、超长、残留变量。</p>
      <div class="mini-chips" aria-hidden="true">
        <span class="chk ok">小节按顺序出现</span><span class="chk ok">结论标出处</span>
        <span class="chk bad">不含「据统计」</span><span class="chk ok">≤ 900 字</span><span class="chk ok">无残留变量</span>
      </div>
    </article>
    <article class="bento-card card b-wide" data-reveal style="--delay:60ms">
      <span class="b-no">04</span><h3>一个数字，决定要不要改</h3>
      <p>「全部通过 1/3（33%）」只是示例。换成你自己的 10 条资料跑一遍，低于 80% 就先改模板，再谈上架。</p>
      <div class="mini-result" aria-hidden="true">
        <div class="mr-ring">''' + ring_svg(33, 88, 8, "ring", "示例通过率 33%") + '''<b>33%</b></div>
        <div class="mr-rows">
          <div><span class="bid">A</span><i class="ok">通过</i></div>
          <div><span class="bid">B</span><i class="no">未通过 · 缺「异常处理」、出现「据统计」</i></div>
          <div><span class="bid">C</span><i class="no">未通过 · 没有标出处</i></div>
        </div>
      </div>
    </article>
  </div>
</div></section>'''

    verify_html, _ = render_verify()
    footer = f'''<footer class="footer dark">
  <div class="wrap footer-in">
    <div class="footer-top">
      <div class="footer-brand"><span class="brand-tile" aria-hidden="true"><i></i></span><div><b>提示词评估台</b><p>副业方向 22 · 模板 + 测试用例 + 断言</p></div></div>
      <div class="footer-links"><a href="{REPO}">GitHub 仓库</a><a href="report.md">完整报告</a><a href="scripts/README.md">脚本说明</a><a href="#top">回到顶部 ↑</a></div>
    </div>
    <p class="footer-note">代码 MIT · GitHub 数据查询于 {e(QF)} / 全球数据查询于 {e(sh(GJ.get("queriedAt", "")))}（上海时间）· 示例输出均为人工编写，不是模型结果 · 断言只查格式和明显问题，事实需要人工判断 · 不含购买入口</p>
    <p class="footer-note">设计参考：Apple Keynote 与 appleslides.com 的单页叙事 / bento 网格 · Apple Human Interface Guidelines · shadcn/ui · Radix Primitives · Base UI · Motion · Geist · 全部图形为 HTML / CSS / SVG 手写，不含 AI 生成图片</p>
  </div>
</footer>'''

    index = f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>提示词评估台 — 把提示词变成模板、测试用例与断言</title>
<meta name="description" content="副业方向 22：把零散提示词变成「模板 + 测试用例 + 断言」。竞品整理卡翻牌评估台在浏览器本地运行，附 Python 脚本、20 个 GitHub 仓库评分与 18 个全球项目坐标。">
<meta name="theme-color" content="#000000">
<meta property="og:title" content="提示词评估台 — 值得被评估">
<meta property="og:description" content="模板 + 测试用例 + 断言：浏览器里就能跑的提示词评估台。">
<meta property="og:type" content="website">
<meta property="og:url" content="{LIVE}">
<link rel="icon" href="{favicon}">
<script>document.documentElement.classList.add('js');</script>
<link rel="stylesheet" href="styles.css">
</head>
<body>
<a class="skip" href="#main">跳到正文</a>
<div class="progress" aria-hidden="true"><i id="progressBar"></i></div>
<header class="nav" id="nav">
  <div class="nav-in">
    <a class="brand" href="#top" aria-label="提示词评估台 · 回到顶部"><span class="brand-tile" aria-hidden="true"><i></i></span><span class="brand-name">提示词评估台</span></a>
    <nav class="nav-links" aria-label="页面章节">{nav}</nav>
    <a class="nav-cta" href="{REPO}" target="_blank" rel="noopener noreferrer">GitHub <span aria-hidden="true">↗</span></a>
  </div>
</header>
<main id="main">
{hero}
{overview}
{render_tool()}
{render_brief()}
{render_salary()}
{render_github()}
{render_global()}
{render_principles()}
{render_scale()}
{render_risks()}
{render_models()}
{render_rounds()}
{verify_html}
</main>
{footer}
<script>window.TOOLBOX = {json.dumps(TB, ensure_ascii=False).replace("</", "<" + chr(92) + "/")};</script>
<script src="lib/promptkit-core.js" defer></script>
<script src="app.js" defer></script>
<script src="site.js" defer></script>
</body>
</html>'''
    return index

index = build_html(None)
(ROOT / "index.html").write_text(index, encoding="utf-8")

# ---------------------------------------------------------------- report.md
s1, s2, s4, s7, s7l, ax, ov, hs, ax_l = ver_data()
_, ver_rows = render_verify()
md = f"# 方向 22｜AI 提示词 + 自动化小脚本工具箱：提示词评估台 — 完整报告\n\n在线页面：{LIVE}\n仓库：{REPO}\n\n> 时间均为上海时间。价格、阈值标「建议值」，判断标「推断」。示例输出全部人工编写，不是模型结果。没有任何销售数据。\n\n"
md += md_sec("brief") + md_sec("salary")
md += f"## 03 GitHub：20 个仓库\n\n查询时间 {QF} – {QT[11:]}（上海时间），来源：{RAWJ['via']}。\n\n" + md_table(
    ["#", "仓库", "星数", "许可证", "最新 commit", "适配/协同/追踪/维护", "总分", "标签", "机制", "借鉴", "证据", "命令"],
    [[f'{r["rank"]:02d}', r["name"], f'{r["stars"]:,}', r["lic"], f'{r["sha"]} {r["date"]}',
      f'{r["fit"]}/{r["collab"]}/{r["track"]}/{r["maint"]}', r["score"], r["status"], r["mech"], r["borrow"], r["ev"], "`" + r["cmd"] + "`"] for r in repos])
md += "\n### Top 3 实测\n\n" + "".join(
    f'- **{i["repo"]}**（{i["version"]}）· {i["status"]}：{i["what"]}。结果：{json.dumps(i["result"], ensure_ascii=False)}。限制：{i["limit"]}\n' for i in T3.get("items", []))
md += "\n### 三分支\n\n正常 → 全部通过 → 导出报告 → 人工抽查；超时 → 调用超时 / 失败 → 重试 1 次，仍失败算未通过；人工退回 → 抽查发现问题 → 改模板或加断言 → 整批重跑。\n\n"
md += "### 最值得移植的机制\n\npromptfoo 的「提示词 × 用例 × 断言」矩阵；Fabric 的「一个任务一个文件夹」；simonw/llm 的本地日志。\n\n"
md += "### 首轮失败与修复\n\n" + "".join(f'- {f["test"]}：期望 {f["expected"]}，实际 {f["got"]}。原因：{f["cause"]} 修复：{f["fix"]}\n' for f in FR)
md += "\n### 没有纳入\n\n" + "".join(f"- {a}：{b}\n" for a, b in EXCLUDED) + "\n"
md += md_sec("principles")
md += "## 05 网站和工具\n\n- 页面：" + LIVE + "\n- 翻牌评估台：选模板 → 填 CSV 用例 → 渲染提示词 → 贴回输出 → 断言检查 → 导出 CSV / Markdown / JSON。\n- 调用模型：受限（需要你自己的 key，页面不读取凭据）。\n- 脚本：scripts/ 下 9 个文件，见 scripts/README.md。\n- 视觉：Apple Keynote / appleslides.com 式单页叙事与 bento 网格；数据可视化全部由 HTML / CSS / SVG 手写，无 AI 生成图片，无外链图片。\n- 发布：main 和 gh-pages 两个分支，Pages 从 gh-pages 分支发布，不用 Actions。\n\n"
md += "## 全球坐标：18 个开源项目与 4 条标准\n\n查询时间 " + sh(GJ.get("queriedAt", "")) + "（上海时间），来源：GitHub REST API，原始记录 `samples/global-info.json`。\n\n"
gl_rows = [[p["layer"], p["full"], f'{p["stars"]:,}', p["region"], p["license"], (p["latestCommit"] or "")[:10], p["rel"]] for p in sorted(GPROJS, key=lambda x: (x["layer"], -x["stars"]))]
md += md_table(["层次", "项目", "星数", "所在地", "许可证", "最近提交", "对 22 的用法"], gl_rows) + "\n"
md += "标准坐标：OWASP Top 10 for LLM Applications、NIST AI RMF、ISO/IEC 42001、EU AI Act。仅作坐标参考，不构成合规意见。\n\n"
md += md_sec("scale")
md += "## 07 20 项风险\n\n" + md_table(["#", "风险", "对 HMI 主线的影响", "处理"], [[i + 1, a, b, c] for i, (a, b, c) in enumerate(RISKS)]) + "\n"
md += "## 08 20 个思维模型\n\n" + md_table(["#", "模型", "怎么用"], [[i + 1, a, b] for i, (a, b) in enumerate(MODELS)]) + "\n补充：\n\n" + md_table(["模型", "怎么用"], [[a, b] for a, b in EXTRA]) + "\n"
md += "## 09 去 AI 味\n\n" + "".join(f'- R{x["round"]} {x["title"]}：{x["found"]} → {x["fix"]}（{x["result"]}）\n' for x in ROUNDS) + "\n"
md += "## 10 验证\n\n" + md_table(["检查", "结果", "原始记录"], ver_rows)
(ROOT / "report.md").write_text(md, encoding="utf-8")

(ROOT / "README.md").write_text(f'''# {SLUG}

方向 22：AI 提示词 + 自动化小脚本工具箱（提示词评估台）。

- 页面：{LIVE}
- 完整报告：report.md
- 脚本：scripts/
- 测试：trials/

网页工具纯前端，不调用模型，不读取任何凭据。示例输出为人工编写。代码 MIT。

## 设计与实现

- 视觉：Apple Keynote 与 appleslides.com 式单页叙事、bento 网格、深浅场交替；系统字体栈（SF Pro / PingFang SC），克制的银灰渐变与蓝色强调。
- 组件与规范参考：Apple Human Interface Guidelines、shadcn/ui、Radix Primitives、Base UI、Geist、Motion 的动效与可访问性做法。
- 动效：只改 transform / opacity；统一 easeOutQuint 曲线 `cubic-bezier(.22,1,.36,1)`；IntersectionObserver 单次触发；滚动进度条、导航高亮、图表生长、数字滚动；`prefers-reduced-motion` 下全部关闭并直接显示。
- 可视化：GitHub 四维堆叠条 + 状态筛选、六层全球坐标栈、地域分段条、规模基准横条与正则回溯柱状图、风险构成条、链路分支图。全部为 HTML / CSS / 内联 SVG，无外链图片。
- 复现：`python3 _gen_site.py` 生成 index.html / report.md / README.md；`python3 trials/fetch_global.py` 更新全球数据；`node trials/t7_page.mjs` 跑页面测试。
''', encoding="utf-8")
print("ok", len(index), "repos", len(repos), "global", len(GPROJS), "top3", [r["name"] for r in repos[:3]])
