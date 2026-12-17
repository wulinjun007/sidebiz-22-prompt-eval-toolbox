#!/usr/bin/env bash
# 批量跑提示词：prompts.jsonl → outputs.jsonl。依赖 simonw/llm 和 jq。
# 用法：bash batch_run.sh prompts.jsonl outputs.jsonl <模型ID>
# 受限：调用真实模型需要你自己用 llm keys set 配好 key；本脚本不读取、不打印任何 key。
# 不想花钱时先用 llm-echo 插件：llm install llm-echo，然后模型 ID 写 echo。
set -euo pipefail
IN=${1:?prompts.jsonl}; OUT=${2:?outputs.jsonl}; MODEL=${3:-echo}
: > "$OUT"
while IFS= read -r line; do
  id=$(printf '%s' "$line" | jq -r .id)
  prompt=$(printf '%s' "$line" | jq -r .prompt)
  out=$(printf '%s' "$prompt" | llm -m "$MODEL" --no-stream 2>&1 || echo "[调用失败]")
  jq -cn --arg id "$id" --arg output "$out" '{id:$id, output:$output}' >> "$OUT"
  echo "完成 $id"
done < "$IN"
echo "已写入 $OUT。下一步：python3 check_outputs.py $OUT assertions.json report"
