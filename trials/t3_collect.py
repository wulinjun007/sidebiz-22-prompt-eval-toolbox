# 汇总 Top 3 实测产物 → t3_out.json（重跑命令见 report.md）
import json, re, os, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/t3")
pf = json.load(open("pf_out.json"))["results"]["stats"]
neg = json.load(open("pf_neg_out.json"))["results"]["stats"]
llm = json.load(open("llm_fixed.txt"))
cjk = open("llm_cjk.txt").read()
U = open("fabric_U.txt").read(); dry = open("fabric_dry.txt").read(); cus = open("fabric_custom.txt").read(); real = open("fabric_real.txt").read()
n = re.search(r"Downloaded (\d+) patterns", U)
out = {"at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "items": [
 {"repo": "promptfoo/promptfoo", "version": "0.128.0", "status": "实测通过",
  "what": "echo 提供方（不调用模型）跑竞品整理卡 2 条用例；另跑 1 条故意失败的负样本",
  "result": {"passed": pf["successes"], "failed": pf["failures"], "errors": pf["errors"], "negativeFailedAsExpected": neg["failures"] == 1},
  "limit": "真实模型评估需要你自己的 key：受限"},
 {"repo": "simonw/llm", "version": "0.38 + llm-echo 0.5", "status": "实测通过",
  "what": "llm 模板 + echo 模型渲染竞品整理卡；检查 SQLite 日志",
  "result": {"cjkVarError": "Invalid placeholder" in cjk, "asciiVarRendered": "车型甲" in llm["prompt"], "leftoverDollar": "$" in llm["prompt"], "logsDb": os.path.exists(".llm/logs.db")},
  "limit": "真实模型调用需要你自己的 key：受限"},
 {"repo": "danielmiessler/Fabric", "version": "v1.4.610（go install）", "status": "实测受限",
  "what": "fabric -U 下载模式库；--dry-run 查看 summarize 和自建 hmi_compete_card 模式会发出的请求",
  "result": {"patternsDownloaded": int(n.group(1)) if n else None, "dryRunSummarize": "Dry run" in dry, "customPatternDryRun": "资料出处" in cus and "车型甲" in cus, "realCallNeedsSetup": "fabric --setup" in real},
  "limit": "调用模型要先 fabric --setup 选模型和填 key：受限"}]}
out["summary"] = {"tested": 3, "passed": sum(1 for i in out["items"] if i["status"] == "实测通过"), "limited": sum(1 for i in out["items"] if i["status"] == "实测受限")}
json.dump(out, open("../t3_out.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out["summary"]), [i["result"] for i in out["items"]])
