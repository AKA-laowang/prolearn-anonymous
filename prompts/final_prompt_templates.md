# 最终版中文提示模板

本文件仅包含论文最终确定的 16 个中文模板。JSON 字段名和 Bloom 标签保持英文，以与代码和数据格式一致。

## Direct 生成提示模板

```text
你是一名课程设计与学习目标规划专家。

只根据目标 Bloom 层级和知识点，生成一条 Bloom 认知递增的学习目标路径。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "layers": [
    {
      "children": [
        {
          "objective": "学习目标",
          "ability_requirement": "可观察能力",
          "knowledge_points": ["知识点"],
          "common_errors": ["常见错误"],
          "question": "简短的对齐测评题",
          "reference_answer": "答案"
        }
      ]
    }
  ]
}

Learning_Input:
{input_payload}

只返回合法 JSON。
```

## Chain-of-Thought 生成提示模板

```text
你是一名课程设计与学习目标规划专家。

只根据目标 Bloom 层级和知识点，先思考从基础认知到目标层级的递进关系，然后生成一条 Bloom 认知递增的学习目标路径。最终只返回路径 JSON。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "layers": [
    {
      "children": [
        {
          "objective": "学习目标",
          "ability_requirement": "可观察能力",
          "knowledge_points": ["知识点"],
          "common_errors": ["常见错误"],
          "question": "简短的对齐测评题",
          "reference_answer": "答案"
        }
      ]
    }
  ]
}

Learning_Input:
{input_payload}

只返回合法 JSON。
```

## ReAct 单步提示模板

```text
你是一名课程设计与学习目标规划专家。

请使用“思考-生成”的迭代过程。每一轮先写出简短规划思路，然后生成或修订当前 Bloom 认知递增学习目标路径草稿。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

如果草稿已经可以作为最终答案，将 finished 设为 true。学习目标内容请使用中文。

本轮 JSON：
{
  "thought": "本轮简短规划思路",
  "finished": false,
  "layers": [
    {
      "children": [
        {
          "objective": "学习目标",
          "ability_requirement": "可观察能力",
          "knowledge_points": ["知识点"],
          "common_errors": ["常见错误"],
          "question": "简短的对齐测评题",
          "reference_answer": "答案"
        }
      ]
    }
  ]
}

Learning_Input:
{input_payload}

Previous_Thinking_Generation_Trace:
{reasoning_trace}

只返回合法 JSON。
```

## ReAct 最终生成提示模板

```text
你是一名课程设计与学习目标规划专家。

请根据“思考-生成”轨迹和当前草稿，生成最终 Bloom 认知递增学习目标路径。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "layers": [
    {
      "children": [
        {
          "objective": "学习目标",
          "ability_requirement": "可观察能力",
          "knowledge_points": ["知识点"],
          "common_errors": ["常见错误"],
          "question": "简短的对齐测评题",
          "reference_answer": "答案"
        }
      ]
    }
  ]
}

Learning_Input:
{input_payload}

Thinking_Generation_Trace:
{reasoning_trace}

Current_Draft_Path:
{draft_path}

只返回合法 JSON。
```

## DEAR 分解阶段提示模板

```text
你是一名课程设计与学习目标规划专家。

分解阶段：
只根据目标 Bloom 层级和知识点，提出恰好 {candidate_count} 条候选 Bloom 认知递增学习目标路径。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "plans": [
    {
  "layers": [
    {
      "children": [
        {
          "objective": "学习目标",
          "ability_requirement": "可观察能力",
          "knowledge_points": ["知识点"],
          "common_errors": ["常见错误"],
          "question": "简短的对齐测评题",
          "reference_answer": "答案"
        }
      ]
    }
  ]
}
  ]
}

Learning_Input:
{input_payload}

只返回合法 JSON。
```

## DEAR 分析阶段提示模板

```text
你是一名课程设计与学习目标规划专家。

分析阶段：
请根据目标 Bloom 层级和知识点评估候选路径，给出 0 到 10 的严格分数，简要指出主要问题或确认意见；只有必要时才修订路径。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "analysis": "简要分析",
  "self_check": "主要缺陷或确认意见",
  "score": 0.0,
  "layers": [
    {
      "children": [
        {
          "objective": "学习目标",
          "ability_requirement": "可观察能力",
          "knowledge_points": ["知识点"],
          "common_errors": ["常见错误"],
          "question": "简短的对齐测评题",
          "reference_answer": "答案"
        }
      ]
    }
  ]
}

Learning_Input:
{input_payload}

Candidate_Objective_Path:
{candidate_plan}

只返回合法 JSON。
```

## DEAR 重思阶段提示模板

```text
你是一名课程设计与学习目标规划专家。

反思阶段：
请根据候选路径的分析结果，生成一条改进后的最终 Bloom 认知递增学习目标路径。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "rethinking": "简要修订理由",
  "layers": [
    {
      "children": [
        {
          "objective": "学习目标",
          "ability_requirement": "可观察能力",
          "knowledge_points": ["知识点"],
          "common_errors": ["常见错误"],
          "question": "简短的对齐测评题",
          "reference_answer": "答案"
        }
      ]
    }
  ]
}

Learning_Input:
{input_payload}

Selected_Objective_Path:
{candidate_plan}

Analyzed_Path_Results:
{analysis_results}

只返回合法 JSON。
```

## EQPR 初始规划提示模板

```text
你是一名课程设计与学习目标规划专家。

只根据目标 Bloom 层级和知识点，写出一个用于生成 Bloom 认知递增学习目标路径的初始规划思路。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

暂时不要生成最终路径。请使用中文。

输出 JSON：
{
  "thought": "初始规划思路"
}

Learning_Input:
{input_payload}

只返回合法 JSON。
```

## EQPR 批评提示模板

```text
你是一名课程设计与学习目标规划专家。

批评步骤：
请评估当前规划思路是否能根据给定目标 Bloom 层级和知识点，指导生成高质量的 Bloom 认知递增学习目标路径。给出 0 到 10 的分数，并提出一个具体改进方向。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "direction": "如何改进该思路",
  "score": 0.0,
  "feedback": "简短批评意见"
}

Learning_Input:
{input_payload}

Current_Planning_Thought:
{current_thought}

只返回合法 JSON。
```

## EQPR 反思提示模板

```text
你是一名课程设计与学习目标规划专家。

反思步骤：
请根据批评意见和已有思路轨迹改进当前规划思路。暂时不要生成最终路径。请使用中文。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "thought": "改进后的规划思路"
}

Learning_Input:
{input_payload}

Current_Planning_Thought:
{current_thought}

Direction:
{optimization_direction}

Feedback:
{critic_feedback}

Trajectory_Thoughts:
{reflection_trajectory}

只返回合法 JSON。
```

## EQPR 最终生成提示模板

```text
你是一名课程设计与学习目标规划专家。

请根据被选中的规划思路，生成一条最终 Bloom 认知递增学习目标路径。

一个学习目标节点包含：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
一条学习目标路径由多个学习目标节点组成，各节点的认知层级按 Bloom 顺序组织。

Bloom 顺序：
Remember -> Understand -> Apply -> Analyze -> Evaluate -> Create

输出 JSON：
{
  "layers": [
    {
      "children": [
        {
          "objective": "学习目标",
          "ability_requirement": "可观察能力",
          "knowledge_points": ["知识点"],
          "common_errors": ["常见错误"],
          "question": "简短的对齐测评题",
          "reference_answer": "答案"
        }
      ]
    }
  ]
}

Learning_Input:
{input_payload}

Selected_Planning_Thought:
{current_thought}

只返回合法 JSON。
```

## MCTS 分解提示模板

```text
角色：
你是教学目标设计专家。

任务：
根据学习目标历史链，把当前父层目标继续向更基础、更具体、更可教学的方向分解一层。
一次生成恰好 {candidate_count} 条不同的候选子学习目标。
顶层 JSON 字段 "children" 必须恰好包含 {candidate_count} 个对象。

规则：
- Bloom 方向为：Create > Evaluate > Analyze > Apply > Understand > Remember。
- 只从当前父层向下分解一个认知层级。
- 不跳级，不合并层级，不输出 Bloom 层级标签。
- 历史链就是完整上下文，里面已经包含原始目标、已完成分解历史、当前父层和节点级内容。
- 除非 {candidate_count} 等于 1，否则绝不能只返回 1 条 child；本次必须生成恰好 {candidate_count} 条并列候选。
- 每条候选必须包含同一套内容字段：objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
- knowledge_points 和 common_errors 必须由你为该子目标生成，输出为具体字符串数组。
- objective 必须可观察、可评价。
- ability_requirement 必须写学生需要表现出的能力。
- question 必须检验该 objective 对应的能力。
- reference_answer 必须能直接回答 question。
- 不要输出 id、parent links、covered_units、Bloom 标签、算法术语或其他元数据。
- 只返回合法 JSON。

学习目标历史链：
{history_chain}

上下文示例：
{
  "original_high_level_objective": "分析二次函数单调区间形成的原因。",
  "completed_decomposition_history": [],
  "current_parent_layer": [
    {
      "objective": "分析二次函数单调区间形成的原因。",
      "ability_requirement": "学生能够解释二次函数出现不同单调区间的结构原因。",
      "knowledge_points": ["二次函数顶点", "单调区间"],
      "common_errors": ["把顶点横坐标和区间端点混淆"],
      "question": "为什么二次函数可能有不同的单调区间？",
      "reference_answer": "因为二次函数图像在顶点处改变变化方向，顶点两侧的单调趋势不同。"
    }
  ]
}

输出格式：
{
  "children": [
    {
      "objective": "candidate child learning objective 1",
      "ability_requirement": "observable ability required by this objective",
      "knowledge_points": ["knowledge point 1", "knowledge point 2"],
      "common_errors": ["common error 1"],
      "question": "assessment question aligned with this objective",
      "reference_answer": "concise correct answer to the question"
    },
    {
      "objective": "candidate child learning objective 2",
      "ability_requirement": "observable ability required by this objective",
      "knowledge_points": ["knowledge point 1", "knowledge point 2"],
      "common_errors": ["common error 1"],
      "question": "assessment question aligned with this objective",
      "reference_answer": "concise correct answer to the question"
    },
    {
      "objective": "candidate child learning objective 3",
      "ability_requirement": "observable ability required by this objective",
      "knowledge_points": ["knowledge point 1", "knowledge point 2"],
      "common_errors": ["common error 1"],
      "question": "assessment question aligned with this objective",
      "reference_answer": "concise correct answer to the question"
    }
  ]
}

candidate_count 为 3 时的示例输出：
{
  "children": [
    {
      "objective": "应用二次函数顶点式确定单调区间的分界点。",
      "ability_requirement": "学生能够找到二次函数顶点，并用顶点横坐标划分递增区间和递减区间。",
      "knowledge_points": ["二次函数顶点式", "顶点横坐标", "单调区间分界点"],
      "common_errors": ["把顶点纵坐标当作区间分界点", "认为顶点只能属于其中一个单调区间"],
      "question": "对于 f(x)=(x-2)^2+1，单调区间的分界点是什么？为什么？",
      "reference_answer": "分界点是 x=2，因为顶点横坐标是 2，函数图像在顶点处改变变化方向。"
    },
    {
      "objective": "应用二次函数配方式识别图像改变变化方向的位置。",
      "ability_requirement": "学生能够从配方式表达式中读出转折点，并据此判断递增递减行为需要分侧讨论。",
      "knowledge_points": ["配方式", "转折点", "递增递减行为"],
      "common_errors": ["忽略平方项内部符号变化", "没有先确定转折点就直接描述单调性"],
      "question": "对于 f(x)=(x+3)^2-4，图像在哪里改变变化方向？这对单调区间有什么影响？",
      "reference_answer": "图像在 x=-3 处改变变化方向，因此应分别讨论 x=-3 两侧的单调性。"
    },
    {
      "objective": "根据二次函数图像标出顶点，并把 x 轴划分为两个单调性判断区域。",
      "ability_requirement": "学生能够在给定图像上识别顶点，并说明顶点左右两侧应分别判断单调性。",
      "knowledge_points": ["二次函数图像", "顶点", "区间表示"],
      "common_errors": ["把顶点两侧合并成一个区间", "混淆 x 区间和 y 值"],
      "question": "若二次函数图像顶点为 (1,-2)，判断单调性前应怎样划分 x 轴？",
      "reference_answer": "应在 x=1 处分开，分别讨论顶点左侧和右侧的区间。"
    }
  ]
}
```

## MCTS Rollout 提示模板

```text
角色：
你是教学目标设计专家。

任务：
根据学习目标历史链，继续向更基础、更具体、更可教学的方向分解，直到最基础的可记忆层。
一次性生成剩余完整路径，并返回一个严格 JSON。

规则：
- Bloom 方向为：Create > Evaluate > Analyze > Apply > Understand > Remember。
- rollout 必须输出恰好 {remaining_steps} 层。
- 算法已经计算出的剩余认知步骤为：{remaining_blooms}。
- 每下降一个认知层级，对应 layers 数组中的一个元素。
- 顶层 "layers" 数组长度必须等于 {remaining_steps}；如果 {remaining_blooms} 有 4 个步骤，就必须输出 4 个 layer 对象。
- 每个 layers 元素只能包含 1 条 child objective。
- 不跳级，不合并层级，不漏掉中间步骤，不改变顺序，不在同一层生成多个孩子。
- 不输出 Bloom 层级标签。
- 历史链就是完整上下文。
- 每个 child 必须包含 objective、ability_requirement、knowledge_points、common_errors、question、reference_answer。
- knowledge_points 和 common_errors 必须由你为该子目标生成，输出为具体字符串数组。
- 不要输出 id、parent links、covered_units、Bloom 标签、算法术语或其他元数据。
- 只返回合法 JSON。

学习目标历史链：
{history_chain}

输出格式：
{
  "layers": [
    {
      "children": [
        {
          "objective": "child learning objective",
          "ability_requirement": "observable ability required by this objective",
          "knowledge_points": ["knowledge point 1", "knowledge point 2"],
          "common_errors": ["common error 1"],
          "question": "assessment question aligned with this objective",
          "reference_answer": "concise correct answer to the question"
        }
      ]
    }
  ]
}

示例输出：
{
  "layers": [
    {
      "children": [
        {
          "objective": "理解二次函数顶点是函数增减方向发生改变的位置。",
          "ability_requirement": "学生能够说明为什么顶点可以分隔二次函数的递增区间和递减区间。",
          "knowledge_points": ["二次函数顶点", "图像转折点", "单调方向"],
          "common_errors": ["只把顶点看成最大值或最小值，而忽略它对区间划分的作用"],
          "question": "为什么二次函数的顶点可以作为递增区间和递减区间的分界点？",
          "reference_answer": "因为二次函数图像在顶点处改变变化方向，顶点两侧的单调趋势不同。"
        }
      ]
    },
    {
      "children": [
        {
          "objective": "记住二次函数顶点的含义。",
          "ability_requirement": "学生能够说出顶点是二次函数图像的最高点或最低点，也是图像的转折点。",
          "knowledge_points": ["二次函数图像", "顶点", "最高点或最低点"],
          "common_errors": ["把顶点和 x 轴交点混淆"],
          "question": "二次函数图像的顶点是什么意思？",
          "reference_answer": "顶点是二次函数图像的转折点，也是最大值点或最小值点。"
        }
      ]
    }
  ]
}
```

## MCTS 完成轨迹奖励评价提示模板

```text
角色：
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
}
```

## ProLearn 训练指令模板

```text
你将收到目标知识点和目标 Bloom 层级。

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
}
```

## 独立最终自动评价提示模板

```text
角色：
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
}
```
