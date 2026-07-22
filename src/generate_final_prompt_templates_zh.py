#!/usr/bin/env python3
"""Generate the final Chinese prompt-template release from local source modules."""

from __future__ import annotations

import argparse
import importlib
import re
import sys
from pathlib import Path
from typing import Any


class KeepPlaceholder(dict[str, Any]):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def render(template: str, **values: Any) -> str:
    return template.format_map(KeepPlaceholder(values))


def clean_final_schema(text: str) -> str:
    replacements = {
        "、reference_answer、rationale": "、reference_answer",
        ", reference_answer, and rationale": ", and reference_answer",
        "生成的知识点/易错点字段，": "",
        "评价文本质量、生成的知识点/易错点字段，以及": "评价文本质量以及",
        "同时评价 Bloom 匹配、文本质量、生成的知识点/易错点字段、": "同时评价 Bloom 匹配、文本质量、",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    forbidden = (
        "rationale",
        "knowledge_points_correctness",
        "common_errors_correctness",
    )
    lines = [line for line in text.splitlines() if not any(term in line for term in forbidden)]
    text = "\n".join(lines).strip()
    text = re.sub(
        r'("reference_answer"\s*:\s*"[^"\n]*"),(\n\s*[}\]])',
        r"\1\2",
        text,
    )
    return text


TRAINING_TEMPLATE_ZH = """你将收到一个知识单元和目标 Bloom 层级。

生成一条 Bloom 认知递进的学习目标路径。路径必须从 Remember 层级开始，逐步递进到 target_bloom。

路径中的每个节点必须包含：
- bloom_level
- objective
- ability_requirement
- knowledge_points
- common_errors
- question
- reference_answer

question 必须检验节点 objective 对应的能力，reference_answer 必须直接回答 question。

只返回合法 JSON。JSON 只能包含 target_bloom 和 learning_objective_path。不要输出分数、候选编号或额外解释。

输入：
{
  "knowledge_unit": "{knowledge_unit}",
  "target_bloom": "{target_bloom}"
}"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    sys.path.insert(0, str(args.source_root.resolve()))
    direct = importlib.import_module("direct_prompt")
    cot = importlib.import_module("cot_prompt")
    react = importlib.import_module("react_prompt")
    dear = importlib.import_module("dear_prompt")
    eqpr = importlib.import_module("eqpr_prompt")
    mcts = importlib.import_module("objective_mcts_prompts")

    common = KeepPlaceholder(
        payload="{input_payload}",
        current_path="{current_path}",
        bloom_path="{bloom_path}",
        path_steps="{path_steps}",
        candidate_count="{candidate_count}",
        trace="{reasoning_trace}",
        draft="{draft_path}",
        plan="{candidate_plan}",
        analyses="{analysis_results}",
        thought="{current_thought}",
        direction="{optimization_direction}",
        feedback="{critic_feedback}",
        trajectory="{reflection_trajectory}",
    )

    prompts: list[tuple[str, str]] = []
    prompts.append(("Direct 生成提示模板", render(direct.get_direct_prompt_templates("zh")["rollout"], **common)))
    prompts.append(("Chain-of-Thought 生成提示模板", render(cot.get_cot_prompt_templates("zh")["rollout"], **common)))
    prompts.append(("ReAct 单步提示模板", render(react.get_react_prompt_templates("zh")["step"], **common, **react._schema_context("zh"))))
    prompts.append(("ReAct 最终生成提示模板", render(react.get_react_prompt_templates("zh")["final"], **common, **react._schema_context("zh"))))
    prompts.append(("DEAR 分解阶段提示模板", render(dear.get_dear_prompt_templates("zh")["decompose"], **common, **dear._schema_context("zh"))))
    prompts.append(("DEAR 分析阶段提示模板", render(dear.get_dear_prompt_templates("zh")["analyze"], **common, **dear._schema_context("zh"))))
    prompts.append(("DEAR 重思阶段提示模板", render(dear.get_dear_prompt_templates("zh")["rethink"], **common, **dear._schema_context("zh"))))
    prompts.append(("EQPR 初始规划提示模板", render(eqpr.get_eqpr_prompt_templates("zh")["initial"], **common, **eqpr._schema_context("zh"))))
    prompts.append(("EQPR 批评提示模板", render(eqpr.get_eqpr_prompt_templates("zh")["critic"], **common, **eqpr._schema_context("zh"))))
    prompts.append(("EQPR 反思提示模板", render(eqpr.get_eqpr_prompt_templates("zh")["reflection"], **common, **eqpr._schema_context("zh"))))
    prompts.append(("EQPR 最终生成提示模板", render(eqpr.get_eqpr_prompt_templates("zh")["final"], **common, **eqpr._schema_context("zh"))))

    mcts_prompts = mcts.get_prompt_templates("zh")
    prompts.append(("MCTS 分解提示模板", render(mcts_prompts["decompose"])))
    prompts.append(("MCTS Rollout 提示模板", render(mcts_prompts["rollout"])))
    prompts.append(("ProLearn 训练指令模板", TRAINING_TEMPLATE_ZH))
    prompts.append(("自动综合评价提示模板", render(mcts_prompts["combined_judge"])))

    chunks = [
        "# 最终版中文提示模板\n\n",
        "本文件仅包含论文最终确定的 15 个中文模板。JSON 字段名和 Bloom 标签保持英文，以与代码和数据格式一致。\n",
    ]
    for title, prompt in prompts:
        prompt = clean_final_schema(prompt)
        chunks.extend((f"\n## {title}\n\n", "```text\n", prompt, "\n```\n"))
    output = "".join(chunks)
    if any(term in output for term in ("rationale", "knowledge_points_correctness", "common_errors_correctness")):
        raise ValueError("obsolete field remains in generated prompts")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8")
    print(f"generated {len(prompts)} final Chinese prompt templates")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
