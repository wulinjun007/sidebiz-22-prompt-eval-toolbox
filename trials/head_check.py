#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""线上 HEAD 核验：列出 gh-pages 分支里的全部文件，逐个请求 GitHub Pages 的 URL，记录状态码。
用法：python3 trials/head_check.py [--ref origin/gh-pages]
结果写入 trials/head_check.json。每秒最多 4 个请求。"""
import argparse, datetime, json, subprocess, time
from pathlib import Path
from urllib import request, error

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://wulinjun007.github.io/sidebiz-22-prompt-eval-toolbox/"
SH = datetime.timezone(datetime.timedelta(hours=8))

def head(url):
    req = request.Request(url, method="HEAD", headers={"User-Agent": "sidebiz22-head-check/1.0"})
    try:
        with request.urlopen(req, timeout=20) as r:
            return str(r.status)
    except error.HTTPError as e:
        return str(e.code)
    except Exception:
        return "ERR"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="origin/gh-pages")
    args = ap.parse_args()
    out = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", args.ref], cwd=ROOT, text=True)
    files = [f for f in out.splitlines() if f]
    rows = []
    for i, f in enumerate(files):
        code = head(BASE + request.quote(f))
        rows.append({"code": code, "path": f})
        time.sleep(0.25)
    ok200 = sum(1 for r in rows if r["code"] == "200")
    data = {
        "at": datetime.datetime.now(SH).isoformat(timespec="seconds"),
        "base": BASE,
        "method": "python urllib HEAD，每秒最多 4 个请求",
        "ref": args.ref,
        "summary": {"files": len(files), "ok200": ok200},
        "rows": rows,
    }
    (ROOT / "trials/head_check.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("head", ok200, "/", len(files))
    bad = [r for r in rows if r["code"] != "200"]
    for r in bad[:10]:
        print("BAD", r["code"], r["path"])

if __name__ == "__main__":
    main()
