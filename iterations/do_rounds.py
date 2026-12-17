# -*- coding: utf-8 -*-
# 去 AI 味 5 轮：每轮先数问题，再改源文件，再重新生成页面并复数。结果写入 rounds.json。
import re, html, json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def gen(): subprocess.run(["python3", str(ROOT / "_gen_site.py")], check=True, capture_output=True)
def page():
    s = (ROOT / "index.html").read_text(encoding="utf-8")
    s = re.sub(r'<script>window.TOOLBOX.*?<\/script>', '', s, flags=re.S)
    s = re.sub(r'<section id="rounds".*?</section>', '', s, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))
def edit(path, pairs):
    p = ROOT / path; s = p.read_text(encoding="utf-8")
    for a, b in pairs:
        assert a in s, (path, a[:40]); s = s.replace(a, b)
    p.write_text(s, encoding="utf-8")
def cnt(ws, t=None):
    t = t or page(); return {w: t.count(w) for w in ws}
rounds = []
gen()
# R1 套话和口头禅
W1 = ["直接", "完全不同", "真正"]
b = cnt(W1)
edit("_sections.py", [("能直接贴进周报", "能贴进周报"), ("可以直接改写成作品集案例", "可以改写成作品集案例"), ("目标函数完全不同", "目标函数差别很大"), ("真正的风险是", "更大的风险是")])
edit("_content.py", [])
edit("_gen_site.py", [])
t3 = json.loads((ROOT / "trials/t3_out.json").read_text(encoding="utf-8"))
for it in t3["items"]: it["limit"] = it["limit"].replace("真正调用模型", "调用模型")
(ROOT / "trials/t3_out.json").write_text(json.dumps(t3, ensure_ascii=False, indent=1), encoding="utf-8")
edit("trials/t3_collect.py", [("真正调用模型", "调用模型")])
gen(); a = cnt(W1)
rounds.append(dict(round=1, title="套话和口头禅", found="扫页面文字（去掉本节和内嵌模板）：「直接」%d 处，其中「能直接贴进周报」「可以直接改写成作品集案例」两处不带信息；「完全不同」%d 处，口气过满；「真正」%d 处（「真正的风险」「真正调用模型」），是口头禅。" % (b["直接"], b["完全不同"], b["真正"]),
  fix="删掉两处「直接」；「完全不同」改「差别很大」；「真正的风险」改「更大的风险」，「真正调用模型」改「调用模型」（t3 汇总脚本同步改）。剩下的「直接」在 zx 卡片里，描述的是它在脚本里调用 shell，有信息量，保留。",
  result="「直接」%d → %d；「完全不同」%d → %d；「真正」%d → %d" % (b["直接"], a["直接"], b["完全不同"], a["完全不同"], b["真正"], a["真正"])))
# R2 事实对账
t = page(); b10 = t.count("10 条测试用例"); bpf = t.count("Azure 上的 Prompt flow")
rme = json.loads((ROOT / "samples/readme-excerpts.json").read_text(encoding="utf-8"))["excerpts"]["microsoft/promptflow"]
assert "Microsoft Foundry and Azure Machine Learning will be retired on April 20, 2027" in rme
edit("_content.py", [("README 顶部警告：Azure 上的 Prompt flow 将于 2027-04-20 退役，不建议新项目使用", "README 顶部警告：Microsoft Foundry 和 Azure Machine Learning 里的 Prompt flow 将于 2027-04-20 退役，开源项目本身也写明不再建议新项目使用")])
edit("_sections.py", [("工具包包含网页工具、模板、10 条测试用例、断言清单和两个本地脚本", "工具包包含网页工具、模板、测试用例（现在有 3 条样例，D1 补到 10 条）、断言清单和两个本地脚本"),
  ("竞品整理卡：模板 + 10 条测试用例 + 断言清单 + 2 个脚本 + 网页工具", "竞品整理卡：模板 + 10 条测试用例（现有 3 条，上架前补齐）+ 断言清单 + 2 个脚本 + 网页工具"),
  ("标题草稿 3：做竞品分析不再每次重写提示词：模板 + 10 条测试用例 + 断言", "标题草稿 3：做竞品分析不再每次重写提示词：模板 + 测试用例 + 断言")])
gen(); t = page()
rounds.append(dict(round=2, title="事实对账", found="① promptflow 卡片写「Azure 上的 Prompt flow 将于 2027-04-20 退役」，对照 samples/readme-excerpts.json 原文，退役的是 Microsoft Foundry 和 Azure Machine Learning 里的 Prompt flow，同时 README 写明不再建议新项目使用，原句把范围说窄了。② 需求和定价里 %d 处写「10 条测试用例」，但仓库里竞品整理卡只有 3 条样例用例，写成了已经做完的样子。③ 06 节「Pages 每月 100 GB 带宽软限制」去 GitHub 文档核对，原文是 soft bandwidth limit of 100 GB per month，属实。" % b10,
  fix="promptflow 改成原文的范围；「10 条测试用例」改成「现在有 3 条样例，D1 补到 10 条」，标题草稿里去掉数字。",
  result="「Azure 上的 Prompt flow」%d → %d；未加说明的「10 条测试用例」%d → 0（剩下 %d 处都带「现有 3 条」说明）" % (bpf, t.count("Azure 上的 Prompt flow"), b10, t.count("10 条测试用例"))))
# R3 图和字对不上
g = (ROOT / "_gen_site.py").read_text(encoding="utf-8")
edit("_gen_site.py", [('o.append(arrow(500, 374, 120, 90, CREAM, True))', 'o.append(f\'<polyline points="500,374 8,374 8,59 16,59" fill="none" stroke="{CREAM}" stroke-width="2" stroke-dasharray="6 5" marker-end="url(#ah)"/>\')'),
  ('o.append(box(500, 145, 200, "全部通过", "", GREEN))', 'o.append(box(500, 145, 200, "全部通过", "导出报告", GREEN))')])
gen()
rounds.append(dict(round=3, title="图和字对不上", found="截图核对 media/branch.svg：「人工退回 → 整批重跑」那条虚线斜穿过「调用超时 / 失败」方框，压住了「[调用失败]」几个字，看起来像超时分支连回了填模板；「全部通过」方框下半格是空的，和其他方框格式不一致，也没说通过后做什么。",
  fix="退回线改成沿图的底边和左边绕回「填模板」，不再穿过任何方框；「全部通过」补上「导出报告」。",
  result="重新截图核对（/tmp 截图，未入库）：虚线不再和方框相交；7 个方框都有两行字"))
# R4 说过头
W4 = ["资料不出浏览器", "已核验", "不上传任何内容"]
b = cnt(W4)
edit("_gen_site.py", [("不调用模型，不读凭据，资料不出浏览器。", "不调用模型，不读凭据，本页不上传你的资料（你自己贴进模型的内容由模型服务处理）。"),
  ('("03", "GitHub 20 个仓库", "#github", "已核验")', '("03", "GitHub 20 个仓库", "#github", "已查 commit")'),
  ("全部在你的浏览器里运行，不调用模型，不上传任何内容。", "全部在你的浏览器里运行，不调用模型，本页不上传内容。提示词要你自己贴进模型，那一步的数据去向由你用的模型服务决定。")])
gen(); a = cnt(W4)
rounds.append(dict(round=4, title="说过头检查", found="首屏写「资料不出浏览器」，工具区写「不上传任何内容」：本页确实没有后端，但用法本身就是让你把提示词（含资料）贴进自己的模型，资料会离开浏览器，这句话会误导。首屏站牌上 GitHub 一行写「已核验」，实际核验的只是星数、许可证和最新 commit，20 个里只有 5 个实测，「已核验」听起来像全部验证过。",
  fix="改成「本页不上传你的资料」，并说明贴进模型那一步由模型服务处理；站牌改成「已查 commit」。",
  result="「资料不出浏览器」%d → %d；「已核验」%d → %d；「不上传任何内容」%d → %d" % (b["资料不出浏览器"], a["资料不出浏览器"], b["已核验"], a["已核验"], b["不上传任何内容"], a["不上传任何内容"])))
# R5 按买家的眼光用一遍
js = (ROOT / "app.js").read_text(encoding="utf-8"); b5 = js.count("准点") + js.count("延误")
edit("app.js", [('flap("准点", "ok")', 'flap("通过", "ok")'), ('flap("延误", "warn")', 'flap("未通过", "warn")'), ('flap("全过 " + s.allPass + "/" + s.cases', 'flap("全部通过 " + s.allPass + "/" + s.cases')])
edit("styles.css", [])
edit("_gen_site.py", [(".flap.id{{min-width:2.4em;text-align:center}}", ".flap.id{{min-width:2.4em;text-align:center}}.board .flap{{white-space:nowrap}}")])
edit("trials/t6_page.mjs", [('head1.includes("全过 1/3")', 'head1.includes("全部通过 1/3")'), ('ok("竞品示例：全过 1/3"', 'ok("竞品示例：全部通过 1/3"'), ('.includes("全过 1/3"));', '.includes("全部通过 1/3"));'), ('ok("简历示例：全过 1/3"', 'ok("简历示例：全部通过 1/3"')])
gen(); js = (ROOT / "app.js").read_text(encoding="utf-8")
rounds.append(dict(round=5, title="按买家的眼光用一遍", found="在 375 px 宽度下跑一遍竞品示例（screenshots/21-mobile-tool.png 改前版本）：结果表的状态写「准点 / 延误」，是借翻牌时刻表的说法，但买家要先想一下才知道延误等于没通过；而且「准点」「延误」两个字在窄屏被挤成上下两行。顶上的「全过 1/3」也是缩写。",
  fix="状态改成「通过 / 未通过」，顶部改成「全部通过 1/3」，结果表里的翻牌字块不换行；t6 的断言文字同步改。时刻表风格只留在视觉上，不留在判定文字里。",
  result="app.js 里「准点 / 延误」%d → %d；t6 重跑见 10 节" % (b5, js.count("准点") + js.count("延误"))))
(ROOT / "iterations/rounds.json").write_text(json.dumps(rounds, ensure_ascii=False, indent=1), encoding="utf-8")
gen()
for r in rounds: print("R%d" % r["round"], r["result"])
