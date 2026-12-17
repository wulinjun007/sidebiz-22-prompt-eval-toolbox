#!/usr/bin/env python3
"""对一批模型输出做断言检查，生成 CSV 和 Markdown 报告。只用标准库，不调用模型。
用法：python3 check_outputs.py outputs.jsonl assertions.json report_prefix
outputs.jsonl 每行 {"id": "...", "output": "..."}；assertions.json 是 [{"type": "...", "value": "..."}]
断言类型和网页评估器一致：contains / not_contains / regex / not_regex / min_chars / max_chars /
sections / json_keys / score_range / no_placeholder
"""
import csv, json, re, sys

def split_list(v):
    return [x.strip() for x in re.split(r"[,，]", v) if x.strip()]

def check_one(o, a):
    t, v = a.get("type"), str(a.get("value") or "")
    if t == "contains":
        return v in o, "包含「%s」" % v
    if t == "not_contains":
        return v not in o, "不含「%s」" % v
    if t == "regex":
        try:
            return re.search(v, o, re.M) is not None, "匹配 /%s/" % v
        except re.error as e:
            return False, "正则写错了：%s" % e
    if t == "not_regex":
        try:
            return re.search(v, o, re.M) is None, "不匹配 /%s/" % v
        except re.error as e:
            return False, "正则写错了：%s" % e
    if t == "min_chars":
        return len(o) >= float(v), "%d 字 ≥ %s" % (len(o), v)
    if t == "max_chars":
        return len(o) <= float(v), "%d 字 ≤ %s" % (len(o), v)
    if t == "sections":
        pos, miss = -1, []
        for p in split_list(v):
            k = o.find(p, pos + 1)
            if k < 0:
                miss.append(p)
            else:
                pos = k
        return not miss, ("缺少或顺序不对：" + "、".join(miss)) if miss else "小节齐全且按顺序"
    if t == "json_keys":
        m = re.search(r"\{[\s\S]*\}", o)
        if not m:
            return False, "没找到 JSON"
        try:
            obj = json.loads(m.group(0))
        except ValueError:
            return False, "JSON 解析失败"
        lack = [k for k in split_list(v) if k not in obj]
        return not lack, ("缺字段：" + "、".join(lack)) if lack else "字段齐全"
    if t == "score_range":
        mm = re.match(r"^(.*?)[:：]\s*(-?\d+(?:\.\d+)?)\s*-\s*(-?\d+(?:\.\d+)?)$", v)
        if not mm:
            return False, "断言写法应为 标签:最小-最大"
        g = re.search(re.escape(mm.group(1)) + r"[^\d\n-]{0,6}(-?\d+(?:\.\d+)?)", o)
        if not g:
            return False, "没找到「%s」后的分数" % mm.group(1)
        n, lo, hi = float(g.group(1)), float(mm.group(2)), float(mm.group(3))
        return lo <= n <= hi, "%s = %g（要求 %g–%g）" % (mm.group(1), n, lo, hi)
    if t == "no_placeholder":
        return re.search(r"\{\{[^}]*\}\}", o) is None, "没有残留 {{变量}}"
    return False, "不认识的断言类型：%s" % t

def main():
    if len(sys.argv) != 4:
        print(__doc__); sys.exit(1)
    cases = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
    asserts = json.load(open(sys.argv[2], encoding="utf-8"))
    rows, all_pass = [], 0
    for c in cases:
        checks = []
        for a in asserts:
            ok, detail = check_one(str(c.get("output") or ""), a)
            checks.append((a["type"], a.get("value", ""), ok, detail))
        if all(x[2] for x in checks):
            all_pass += 1
        rows.append((c.get("id"), checks))
    with open(sys.argv[3] + ".csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "assertion", "value", "pass", "detail"])
        for cid, checks in rows:
            for t, v, ok, d in checks:
                w.writerow([cid, t, v, "PASS" if ok else "FAIL", d])
    rate = round(all_pass / len(rows) * 100) if rows else 0
    md = ["# 提示词评估结果", "", "全部断言通过：%d/%d（%d%%）" % (all_pass, len(rows), rate), "", "| 用例 | 通过 | 未通过的断言 |", "|---|---|---|"]
    for cid, checks in rows:
        bad = "；".join("%s：%s" % (t, d) for t, v, ok, d in checks if not ok) or "—"
        md.append("| %s | %d/%d | %s |" % (cid, sum(1 for x in checks if x[2]), len(checks), bad.replace("|", "／")))
    open(sys.argv[3] + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("全部通过 %d/%d → %s.csv / %s.md" % (all_pass, len(rows), sys.argv[3], sys.argv[3]))

if __name__ == "__main__":
    main()
