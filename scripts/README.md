# 自动化小脚本（样例）

| 文件 | 作用 | 要不要 key |
|---|---|---|
| render_prompts.py | CSV 每行填进模板 → prompts.jsonl | 不要 |
| check_outputs.py | 对 outputs.jsonl 跑断言 → report.csv / report.md | 不要 |
| batch_run.sh | 用 simonw/llm 批量调用模型 | 受限：真实模型要你自己配 key；echo 不要 |
| promptfooconfig.yaml | promptfoo 配置，默认 echo | 受限：真实模型要你自己配 key；echo 不要 |
| llm_compete_template.yaml | simonw/llm 模板 | 同上 |
| compete_* | 竞品整理卡的模板、用例、断言、人工编写的示例输出 | — |

最短流程（不用 key）：

```bash
python3 render_prompts.py compete_prompt.txt compete_cases.csv prompts.jsonl
python3 check_outputs.py compete_outputs.sample.jsonl compete_assertions.json report
```

compete_outputs.sample.jsonl 是人工编写的示例输出，不是模型结果。AI 结果都要人工判断后再用。
