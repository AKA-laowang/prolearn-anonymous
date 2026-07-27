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


MCTS_REWARD_EVALUATION_TEMPLATE_ZH = """角色：
你是一名布鲁姆引导 MCTS 的路径级奖励评价专家。

任务：
把已完成的 target-to-Remember 轨迹作为一个整体教学规划进行审查，并为三个搜索阶段评价维度各给出一个 0 到 1 的整体分数。

搜索阶段的评价维度：
- bloom_trajectory：0 到 1，评价完整轨迹是否遵循规定的 target-to-Remember 布鲁姆顺序，同时保持目标学习目标的意图。
- objective_path_quality：0 到 1，评价各学习目标是否构成连贯且不存在概念跳跃的先修序列。
- paired_question_quality：0 到 1，评价配对问题与答案作为整体是否支撑轨迹中的学习目标。

规则：
- 根据整条轨迹中的依赖关系作出判断，不得孤立地评价节点或固定布鲁姆位置。
- 每个搜索阶段评价维度仅返回一个 0 到 1 的分数。
- 不得输出六类布鲁姆分布，也不得输出节点级和边级的最终评价子指标。
- 不得计算聚合奖励或应用聚合权重；奖励聚合在该提示模板之外完成。
- 仅返回有效 JSON。

已完成的 target-to-Remember 轨迹：
{completed_trajectory}

输出格式：
{
  "search_dimension_scores": {
    "bloom_trajectory": 0.90,
    "objective_path_quality": 0.80,
    "paired_question_quality": 0.70
  }
}"""


TRAINING_TEMPLATE_ZH = """你将收到目标知识点和目标 Bloom 层级。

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
  "knowledge_points": {knowledge_points},
  "target_bloom": "{target_bloom}"
}"""


FINAL_EVALUATION_TEMPLATE_ZH = """角色：
你是一名独立的最终评价器，负责评价已经冻结的 Bloom 学习目标路径输出。

任务：
依据下述绝对量规，为所有指定节点和父子关系评分。把提交的输出视为不可修改的最终结果。

节点评分字段：
- objective_bloom_scores、ability_bloom_scores、question_bloom_scores：六个 Bloom 分数，范围 0 到 1，键必须为 Remember、Understand、Apply、Analyze、Evaluate、Create。
- relevance：0 到 1，评价节点的 objective、ability_requirement 和 knowledge_points 是否与输入的目标知识点保持内容一致。
- clarity：0 到 1，是否清楚、可观察、可评价、粒度合适。
- knowledge_relevance：0 到 1，question 是否检验该节点 objective、ability_requirement 和 knowledge_points。
- answerability：0 或 1，question 是否条件充分、明确、可作答、可评分。
- answer_consistency：0 或 1，reference_answer 是否正确、直接回答 question。

边评分字段：
- support：0 到 1，child 是否能作为 parent 的前置能力、组成能力或操作步骤。

规则：
- node_id、parent_id、child_id 必须从评价上下文中逐字复制。
- node_scores 必须覆盖 learning_objectives_to_evaluate 中的每个节点。
- edge_scores 必须覆盖 parent_child_relations_to_evaluate 中的每条边。
- Bloom 分数字段必须包含全部六个 Bloom 键。
- answerability 和 answer_consistency 必须恰好为 0 或 1。
- 不得修改路径、比较候选项、对输出排序、作出保留或丢弃判断，也不得提供修复建议。
- 不得输出搜索奖励；维度分数及其总体算术平均在评价器外部计算。
- 只返回合法 JSON。

评价上下文：
{evaluation_context}

输出格式：
{
  "node_scores": [
    {
      "node_id": "non-root node id",
      "objective_bloom_scores": {"Remember": 0.0, "Understand": 0.0, "Apply": 0.0, "Analyze": 0.0, "Evaluate": 0.0, "Create": 0.0},
      "ability_bloom_scores": {"Remember": 0.0, "Understand": 0.0, "Apply": 0.0, "Analyze": 0.0, "Evaluate": 0.0, "Create": 0.0},
      "question_bloom_scores": {"Remember": 0.0, "Understand": 0.0, "Apply": 0.0, "Analyze": 0.0, "Evaluate": 0.0, "Create": 0.0},
      "relevance": 0.75,
      "clarity": 0.75,
      "knowledge_relevance": 0.75,
      "answerability": 1,
      "answer_consistency": 1,
      "notes": "short reason"
    }
  ],
  "edge_scores": [
    {
      "parent_id": "parent node id",
      "child_id": "child node id",
      "support": 0.75,
      "notes": "short reason"
    }
  ],
  "notes": "short summary"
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
    prompts.append(("MCTS 完成轨迹奖励评价提示模板", MCTS_REWARD_EVALUATION_TEMPLATE_ZH))
    prompts.append(("ProLearn 训练指令模板", TRAINING_TEMPLATE_ZH))
    prompts.append(("独立最终自动评价提示模板", FINAL_EVALUATION_TEMPLATE_ZH))

    chunks = [
        "# 最终版中文提示模板\n\n",
        "本文件仅包含论文最终确定的 16 个中文模板。JSON 字段名和 Bloom 标签保持英文，以与代码和数据格式一致。\n",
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
