#!/usr/bin/env python3
"""把 CSV 的每一行填进提示词模板，输出 prompts.jsonl。只用标准库，不调用模型。
用法：python3 render_prompts.py template.txt cases.csv prompts.jsonl
模板语法：{{变量}} 必填；{{变量:默认值}} 缺值时用默认值。缺必填变量的行会在终端列出。
"""
import csv, json, re, sys

VAR_RE = re.compile(r"\{\{\s*([^{}:\s]+)\s*(?::([^{}]*))?\}\}")

def render(tpl, row):
    missing = []
    def rep(m):
        k, default = m.group(1), m.group(2)
        v = (row.get(k) or "").strip()
        if v:
            return v
        if default is not None:
            return default
        if k not in missing:
            missing.append(k)
        return "{{" + k + "}}"
    return VAR_RE.sub(rep, tpl), missing

def main():
    if len(sys.argv) != 4:
        print(__doc__); sys.exit(1)
    tpl = open(sys.argv[1], encoding="utf-8").read()
    with open(sys.argv[2], encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    bad = 0
    with open(sys.argv[3], "w", encoding="utf-8") as out:
        for i, row in enumerate(rows, 1):
            text, missing = render(tpl, {k.strip(): v for k, v in row.items()})
            cid = row.get("id") or "case-%d" % i
            if missing:
                bad += 1
                print("用例 %s 缺变量：%s" % (cid, "、".join(missing)))
            out.write(json.dumps({"id": cid, "prompt": text, "missing": missing}, ensure_ascii=False) + "\n")
    print("共 %d 条，缺变量 %d 条 → %s" % (len(rows), bad, sys.argv[3]))

if __name__ == "__main__":
    main()
