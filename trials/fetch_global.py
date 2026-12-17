# -*- coding: utf-8 -*-
# 抓取「全球坐标」相关 GitHub 项目的实时信息（星数、许可证、最新 commit、简介）。
import json, subprocess, datetime, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
REPOS = [
  # repo, layer, region, 一句话与 22 的关系
  ("promptfoo/promptfoo", "评估断言", "美国 · 旧金山", "YAML 写提示词 × 用例 × 断言，命令行与 CI 批量跑；本页评估器借它的矩阵结构"),
  ("confident-ai/deepeval", "评估断言", "美国 · 旧金山", "像 pytest 一样给模型输出写单元测试，断言失败带原因"),
  ("explodinggradients/ragas", "评估断言", "印度 · 班加罗尔", "RAG 专用指标：忠实度、上下文召回与精确率，可作为第二阶段指标参考"),
  ("openai/evals", "评估断言", "美国 · 旧金山", "开源评估框架 + 公开评估注册表；「评估集也是资产」"),
  ("braintrustdata/autoevals", "评估断言", "美国 · 旧金山", "规则、统计、模型当裁判三类打分器，先跑便宜规则再升级"),
  ("UKGovernmentBEIS/inspect_ai", "评估断言", "英国 · 伦敦", "英国 AI 安全研究所的评估框架，可复现转录与沙箱执行"),
  ("stanford-crfm/helm", "基准评测", "美国 · 斯坦福", "多维度语言模型整体评测，关注可复现与透明口径"),
  ("EleutherAI/lm-evaluation-harness", "基准评测", "美国 · 非营利", "模型基准测试的事实标准工具之一，偏底层能力而非业务输出"),
  ("open-compass/opencompass", "基准评测", "中国 · 上海", "开源大模型评测平台，覆盖中英文多数据集"),
  ("langfuse/langfuse", "观测平台", "德国 · 柏林", "调用追踪、评估、提示词版本管理，可自托管"),
  ("Arize-ai/phoenix", "观测平台", "美国 · 旧金山", "OpenTelemetry 原生追踪 + 评估，适合线上监控"),
  ("comet-ml/opik", "观测平台", "美国 · 以色列", "开源 LLM 评估与观测平台，带实验对比与追踪"),
  ("NVIDIA/garak", "安全红队", "美国 · 圣克拉拉", "扫描模型漏洞与越狱的对抗工具，对应红队用例"),
  ("danielmiessler/Fabric", "提示词模板", "美国 · 内华达", "一个任务一个 pattern 文件夹，命令行管道喂资料"),
  ("stanfordnlp/dspy", "提示词模板", "美国 · 斯坦福", "把提示词写成程序并自动优化，思路参考、非技术买家用不上"),
  ("f/prompts.chat", "提示词模板", "土耳其 · 伊斯坦布尔", "大型公开提示词库，代码 MIT、提示词内容 CC0"),
  ("dottxt-ai/outlines", "结构化输出", "法国 · 巴黎", "约束解码让开源模型只输出合法结构，本方向不跑本地模型暂不借"),
  ("guidance-ai/guidance", "结构化输出", "美国 · 西雅图", "带约束的生成与模板语言，适合需要严格格式的流程"),
]
def gh(*args):
    out = subprocess.check_output(["gh", "api", *args], text=True)
    return json.loads(out)
rows = []
for repo, layer, region, rel in REPOS:
    full = repo
    info = gh(f"repos/{full}")
    commits = gh(f"repos/{full}/commits?per_page=1")
    c = commits[0]["commit"]["committer"] if commits else {}
    lic = (info.get("license") or {}).get("spdx_id") or "NOASSERTION"
    rows.append({
      "full": full, "url": info.get("html_url"), "stars": info.get("stargazers_count"),
      "forks": info.get("forks_count"), "license": lic,
      "licenseName": (info.get("license") or {}).get("name") or "",
      "lang": info.get("language"), "desc": info.get("description") or "",
      "pushedAt": info.get("pushed_at"), "latestCommit": c.get("date"), "latestMsg": (c.get("message") or "").split("\n")[0][:120],
      "archived": info.get("archived"), "layer": layer, "region": region, "rel": rel, "rank": None,
    })
    print("ok", full, rows[-1]["stars"])
    time.sleep(0.15)
rows.sort(key=lambda r: -r["stars"])
for i, r in enumerate(rows, 1): r["rank"] = i
out = {"queriedAt": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds"), "via": "GitHub REST API (gh api), repos + latest commit", "projects": rows}
(ROOT / "samples/global-info.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("saved", len(rows))
