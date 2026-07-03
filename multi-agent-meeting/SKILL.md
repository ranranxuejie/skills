---
name: multi-agent-meeting
description: 编排多个 LLM 在异步、文件驱动的会议中协作解决复杂问题。通过独立提案、交叉评审、仲裁投票与共识收敛四个阶段，利用本地 JSON 状态机和 Markdown 工作区完成从分歧到统一的全流程。
---

# 多模型会议协作技能 (Multi-Agent Meeting)

本技能提供一套 **状态驱动、文件共享** 的多 AI 模型协作机制。通过读取本地状态文件动态判断当前会议阶段，并加载对应的行为指引协议。

---

## Grill-me 预审协议（工作流模式）

当用户通过工作流模式（`multi-agent-meeting.js`）发起研讨会时，**必须在调用 Workflow 之前**执行以下渐进式预审流程。此流程确保议题、角色、评价标准等核心参数经过用户确认，避免"角色名丢失"等问题。

### 原则

1. **渐进式提问**：先问核心问题，根据回答动态决定是否追问，不一次性抛出所有问题
2. **每题给推荐选项**：每个问题附带 2-3 个推荐选项（带说明），用户可选一个或写"其他"
3. **用户可修改角色名**：模型生成的角色名必须经用户确认后才锁定，用户可随时修改

### 预审流程

#### 第一步：核心议题与目标产出（必问）

使用 `AskUserQuestion` 收集研究议题和目标产出：

```
问题 1：请描述你要研讨的核心研究议题
选项：
  - 直接输入议题标题
  - "我有详细背景，一起提供"
```

```
问题 2：这次研讨会的最终目标产出是什么？
选项：
  - "研究计划/开题报告"
  - "技术方案/架构设计"
  - "论文大纲/综述框架"
  - "政策建议/可行性报告"
```

如果用户选择提供详细背景，追加一个问题收集背景信息、问题范围、已有方案不足等。

#### 第二步：角色确认（必问）

调用工作流（`grillConfirmed: false`）生成角色推荐方案后，使用 `AskUserQuestion` 让用户选择：

```
问题：以下是为你的议题推荐的角色方案，请选择或修改
选项：
  - 方案A（推荐）：[列出角色名]
  - 方案B：[列出角色名]
  - "自定义角色"（用户手动输入角色名和视角）
```

如果用户选择自定义，逐个确认角色名、视角、背景。

**关键**：用户确认后的角色名必须原样传入工作流的 `args.roles` 参数，不得修改。

#### 第三步：评价维度和轮次（推荐问）

使用 `AskUserQuestion` 确认评价维度和评审轮次：

```
问题：评价维度和研讨深度
选项：
  - 推荐方案：[列出维度和轮次]
  - "自定义维度"
  - "跳过，用默认"
```

#### 第四步：补充信息（按需追问）

如果工作流返回的 `missing_info` 中有高重要性项目，追加一个问题：

```
问题：以下信息缺失可能影响研讨质量，是否补充？
选项：
  - "是，我来补充"（用户输入）
  - "跳过，继续"
```

### 参数确认后调用工作流

所有参数确认后，以以下格式调用工作流：

```javascript
Workflow({
  name: 'multi-agent-meeting',
  args: {
    topic: '用户确认的议题',
    background: '用户确认的背景',
    participants: 3,
    roles: [  // 用户确认的角色列表
      { name: '用户确认的角色名1', perspective: '...', background: '...' },
      { name: '用户确认的角色名2', perspective: '...', background: '...' },
      { name: '用户确认的角色名3', perspective: '...', background: '...' },
    ],
    deliverables: '用户确认的目标产出类型',  // 如 "研究计划"、"技术方案"、"论文大纲"
    evaluation: '用户确认的评价维度',
    constraints: '用户确认的约束条件',
    maxRounds: 2,
    grillConfirmed: true,  // 关键：标记预审已完成
  }
})
```

### 两步调用模式

如果用户未提供足够信息，采用两步调用：

1. **第一步**：调用工作流（`grillConfirmed: false`），获取分析推荐
2. **第二步**：将推荐展示给用户，用 `AskUserQuestion` 确认，再以 `grillConfirmed: true` 重新调用

如果用户已提供完整信息（包括自定义角色），可直接跳到第二步。

### 文件输出协议

工作流完成后，必须将所有产出文件写入 `academic_meeting/` 目录。工作流返回的内容使用 `<!-- FILE: path -->` 标记和 `<!-- ===== FILE_BOUNDARY ===== -->` 分隔符标识各个文件。

#### 输出目录结构

```
academic_meeting/
├── meeting_minutes.md              # 会议纪要（概览、角色、流程、贡献溯源）
├── final_solution.md               # 最终研究方案（综合产出）
├── proposals/
│   ├── proposal_[角色名].md        # 各角色初始提案
│   └── proposal_[角色名]_final.md  # 各角色最终提案（评审迭代后）
└── reviews/
    └── review_[角色名].md          # 各角色审查意见
```

#### 解析与写入步骤

1. **创建工作目录**：在当前工作目录下创建 `academic_meeting/`、`academic_meeting/proposals/`、`academic_meeting/reviews/`
2. **解析工作流输出**：按 `<!-- FILE: path -->` 标记和 `<!-- ===== FILE_BOUNDARY ===== -->` 分隔符拆分内容
3. **写入文件**：将每个部分写入对应的文件路径（相对于 `academic_meeting/`）
4. **清理标记**：写入文件时移除 `<!-- FILE: ... -->` 注释行
5. **报告结果**：向用户展示生成的文件清单和目录结构

#### 角色名文件名处理

- 角色名中的空格替换为下划线：`研究创新分析师` → `proposal_研究创新分析师.md`
- 角色名中的特殊字符移除

---

## 统一调用口令与身份约束

为确保不同模型、不同 App 间协作稳定，必须遵循以下规则：

1. **单对话单模型**：同一次对话中只代表一个模型身份行动，不得在同一会话内切换身份。
2. **模型代号固定**：参会模型统一使用 `模型A`、`模型B`、`模型C` ... 的代号。
3. **初始化唯一入口**：仅 `模型A` 可以执行开会初始化。
4. **参会入口**：`模型B/模型C/...` 仅以参会身份加入，读取已有状态并执行当前轮次任务，不得重复初始化。
5. **文件是唯一同步源**：模型之间的同步只依赖 `workspace/` 下文件（尤其 `CONFERENCE_STATE.json`、`AGENT_BLACKBOARD.md`、`workspace/signals.json`），**不得依赖上下文记忆**。

### 推荐触发口令

- `/<skill名称> 模型A，开会`
- `/<skill名称> 模型B，参会`
- `/<skill名称> 模型C，参会`

### 口令解释

- 当口令为 `模型A，开会`：进入 Mode 0，执行初始化并写入首轮状态。
- 当口令为 `模型X，参会`（X != A）：禁止初始化；先读取 `workspace/CONFERENCE_STATE.json`，按当前 `phase` 执行对应模式。

---

## 阶段选择

根据用户的显式请求或 `CONFERENCE_STATE.json` 中的 `phase` 值，进入对应的工作模式。

### Mode 0: INIT（冷启动与初始化）

**触发条件**: 用户以 `模型A，开会` 发起，或当前工作区中不存在 `CONFERENCE_STATE.json` 且当前身份为 `模型A`。
**关键词识别**: `"/skill名称 模型A，开会"`, `"start meeting"`, `"新建会议"`, `"开始讨论"`, `"多模型开会"`, `"发起会议"`

**限制**: 若当前身份不是 `模型A`，不得执行 Mode 0；应直接按“参会入口”读取状态并进入对应 Phase。

### Mode 1: PHASE 1（独立提案）

**触发条件**: `CONFERENCE_STATE.json` 中 `"phase": "Phase_1_Init"`。当前模型需要起草独立的初始解决方案。

### Mode 2: PHASE 2（交叉评审与仲裁）

**触发条件**: `CONFERENCE_STATE.json` 中 `"phase": "Phase_2_Review"`。当前模型需要评审他人提案、更新自身提案、处理争议仲裁。

### Mode 3: PHASE 3（共识收敛）

**触发条件**: `CONFERENCE_STATE.json` 中 `"phase": "Phase_3_Consensus"`。所有争议已解决，由主导模型综合各方提案生成最终统一方案。

---

## 文件加载协议

### 目录结构

```
multi-agent-meeting/           ← 技能根目录（本文件所在）
├── SKILL.md                   ← 主协调文档（本文件）
├── prompts/                   ← 各阶段行为指引
│   ├── phase_0_init.md        ← Phase 0: 初始化引导
│   ├── phase_1_init.md        ← Phase 1: 独立提案
│   ├── phase_2_review.md      ← Phase 2: 交叉评审与仲裁
│   └── phase_3_consensus.md   ← Phase 3: 共识收敛
├── templates/                 ← 文件模板
│   ├── CONFERENCE_STATE.template.json
│   ├── AGENT_BLACKBOARD.template.md
│   ├── Proposal.template.md
│   ├── Final_Solution.template.md
│   └── Meeting_Summary.template.md
└── tools/                     ← 辅助工具脚本
    ├── init_workspace.py      ← 工作区初始化
    ├── signal_ready.py        ← 就绪信号写入（JSON 格式）与自动推进
    ├── wait_for_others.py     ← 阻塞式轮询等待脚本
    ├── transition_phase.py    ← 阶段转换验证
    ├── tally_votes.py         ← 仲裁投票统计
    └── status_report.py       ← 会议状态报告

workspace/                     ← 动态工作区（在用户项目目录下）
├── CONFERENCE_STATE.json      ← 状态机文件
├── AGENT_BLACKBOARD.md        ← 共享黑板（会议纪要）
├── signals.json               ← 就绪信号文件（所有模型的信号统一存储在此）
├── proposals/                 ← 各模型提案
│   ├── Proposal_ModelA.md
│   └── Proposal_ModelB.md
├── Final_Solution.md          ← 最终方案（Phase 3 生成）
└── Meeting_Summary.md         ← 会议总结报告（会议结束时生成）
```

### 上下文与提示词索引

| 会议阶段 | 行为指引文件 (Prompt) | 模板文件 (Template) | 动态工作区文件 (Context) |
|:---------|:---------------------|:-------------------|:------------------------|
| **INIT** | `prompts/phase_0_init.md` | `CONFERENCE_STATE.template.json`, `AGENT_BLACKBOARD.template.md` | 无 |
| **PHASE 1** | `prompts/phase_1_init.md` | `Proposal.template.md` | `CONFERENCE_STATE.json`, `AGENT_BLACKBOARD.md` |
| **PHASE 2** | `prompts/phase_2_review.md` | `Proposal.template.md` | `CONFERENCE_STATE.json`, `AGENT_BLACKBOARD.md`, `proposals/*.md` |
| **PHASE 3** | `prompts/phase_3_consensus.md` | `Final_Solution.template.md`, `Meeting_Summary.template.md` | `CONFERENCE_STATE.json`, `AGENT_BLACKBOARD.md`, `proposals/*.md` |

### 工具索引

| 工具脚本 | 用途 | 适用阶段 |
|:---------|:-----|:---------|
| `tools/init_workspace.py` | 创建工作区目录结构，渲染初始状态文件和黑板 | INIT |
| `tools/transition_phase.py` | 验证阶段转换前置条件，自动推进阶段 | PHASE 1→2, PHASE 2→3 |
| `tools/tally_votes.py` | 统计仲裁投票结果，解决争议 | PHASE 2 |
| `tools/status_report.py` | 生成当前会议状态的可读报告 | 任意阶段 |
| `tools/signal_ready.py` | 在统一信号文件 `signals.json` 中写入 Ready 信号，并在全员 Ready 时自动触发轮次或阶段推进。运行结束后输出 `wait_for_others.py` 的调用命令 | PHASE 1, PHASE 2, PHASE 3 |
| `tools/wait_for_others.py` | 阻塞式轮询等待工具，使模型处于低 Token 消耗的挂起状态，轮到自己时自动退出恢复执行。**模型必须在 `signal_ready.py` 之后立即运行此脚本** | PHASE 1, PHASE 2, PHASE 3 |

### 加载规则

1. **始终先读 `CONFERENCE_STATE.json`**：确定当前 `phase`、`active_model` 和 `current_round`。
2. **加载对应行为指引**：根据 `phase` 值从 `prompts/` 目录加载相应的提示词文件。
3. **阅读共享黑板**：始终阅读 `AGENT_BLACKBOARD.md` 以了解最新的全局共识和待处理事项。
4. **选择性阅读提案**：在 Phase 2/3 中，阅读黑板上提及的冲突目标对应的 `Proposal_*.md` 文件。
5. **按需使用模板**：创建新文件时，参考 `templates/` 下的对应模板确保格式统一。
6. **按需调用工具**：使用 `tools/` 下的脚本进行自动化操作，避免手动编辑 JSON。

---

## Mode 0: INIT — 冷启动工作流

### Step 1: 逐步收集会议信息

通过结构化对话，分 4 轮向用户收集全面的会议信息。**不要一次性抛出所有问题**，按轮次引导：

**第一轮：核心议题与背景**

| 信息项 | 必填 | 说明 |
|--------|------|------|
| **议题标题** | ✅ | 一句话概括核心问题 |
| **问题背景** | ✅ | 为什么要讨论？现状与痛点？已有方案的不足？ |
| **问题范围** | ✅ | 讨论的边界在哪里？哪些不在讨论范围内？ |

**第二轮：期望产出与评估标准**

| 信息项 | 必填 | 说明 |
|--------|------|------|
| **期望产出物** | ✅ | 架构设计文档 / 技术选型报告 / 实施方案 / 代码框架 / 研究计划 |
| **产出格式要求** | ⬜ | 是否需要流程图、可执行代码、成本估算等 |
| **评估维度** | ✅ | 性能 / 成本 / 可维护性 / 安全性 / 可扩展性，以及优先级排序 |

**第三轮：约束条件与参考资料**

| 信息项 | 必填 | 说明 |
|--------|------|------|
| **技术约束** | ⬜ | 必须使用或禁止使用的技术栈、平台 |
| **资源约束** | ⬜ | 预算、人力、时间线 |
| **参考资料** | ⬜ | 文档、论文、竞品分析、已有代码等 |
| **领域知识** | ⬜ | 模型需要了解的行业背景或业务逻辑 |

**第四轮：会议配置**

| 信息项 | 必填 | 默认值 |
|--------|------|--------|
| **参与模型** | ✅ | — |
| **讨论深度** | ⬜ | 标准深度（快速发散 2~3 轮 / 标准深度 4~5 轮 / 深度打磨 6~8 轮） |
| **首发模型** | ⬜ | 列表中第一个 |

详细的信息收集对话策略和追问技巧请参阅 `prompts/phase_0_init.md`。

### Step 2: 确认参数摘要

所有信息收集完毕后，向用户展示完整的参数摘要，获得确认后再初始化。

### Step 3: 初始化工作区

调用初始化工具（所有背景信息都会写入状态文件和黑板）：

```bash
python tools/init_workspace.py \
  --topic "议题内容" \
  --models "模型A,模型B,模型C" \
  --max-rounds 5 \
  --background "问题背景描述" \
  --deliverables "期望产出物" \
  --constraints "约束条件" \
  --references "参考资料" \
  --evaluation "评估维度" \
  --depth "标准深度"
```

该工具将自动：
- 创建 `workspace/` 目录和 `workspace/proposals/` 子目录
- 基于模板生成初始状态文件（包含完整的 `meeting_brief` 字段）
- 基于模板生成初始黑板（在顶部写入完整的会议背景与要求）
- 设置 `phase` 为 `"Phase_1_Init"`

### Step 4: 引导进入 Phase 1

提示用户切换到首发模型，开始 Phase 1 独立提案。

---

## Mode 1: PHASE 1 — 独立提案工作流

### Step 1: 加载上下文

读取 `prompts/phase_1_init.md`（行为指引）、`CONFERENCE_STATE.json`（确认身份和议题）。

### Step 2: 生成独立方案

- 完全独立思考，不受其他模型影响。
- 按照 `templates/Proposal.template.md` 的结构，起草完整的技术提案。
- 提案必须包含：核心设计理念、架构设计、关键技术细节、可行性分析、风险评估、版本日志。

### Step 3: 写入输出

严格按照 `prompts/phase_1_init.md` 中的输出格式要求，生成：

1. **提案文件** `workspace/proposals/Proposal_[模型名].md`：完整的技术提案
2. **黑板追加** `workspace/AGENT_BLACKBOARD.md`：追加 3~5 条核心要点摘要
3. **状态更新** `workspace/CONFERENCE_STATE.json`：更新你的状态为 `"Round_1_Completed"`，切换 `active_model`

### 阶段转换

当所有模型均完成 Phase 1 提案后，可调用 `tools/transition_phase.py` 自动验证并转入 Phase 2。

---

## Mode 2: PHASE 2 — 交叉评审与仲裁工作流

### Step 1: 加载上下文

读取 `prompts/phase_2_review.md`（行为指引）、状态文件、黑板、所有竞争提案。

### Step 2: 多维度评估与迭代

- **吸收 (Absorb)**：从竞争提案中识别至少一个有效优势并整合到自己的方案中。
- **批判 (Critique)**：针对竞争提案的具体逻辑缺陷、性能瓶颈或风险提出反对意见。
- **重写 (Rewrite)**：完全重写自己的 `Proposal_[模型名].md`，反映进化后的思考。

### Step 3: 仲裁处理

- **投票响应**：如果黑板上有待处理的仲裁投票，**必须** 先投票并附技术论证。
- **发起仲裁**：如果某争议持续超过 2 轮无妥协，有权在黑板上发起仲裁投票，强制后续模型表态。
- **统计投票**：可调用 `tools/tally_votes.py` 自动统计投票结果。

### Step 4: 写入输出

输出更新后的状态文件、完全重写的提案、以及追加到黑板的行动摘要（吸收了什么、批判了什么、投票结果）。

### 阶段转换条件

同时满足以下条件时可进入 Phase 3：
1. 所有模型完成至少 2 轮迭代
2. 无未解决的仲裁议题
3. 提案变更幅度显著收敛

可调用 `tools/transition_phase.py` 自动验证转换条件。

---

## Mode 3: PHASE 3 — 共识收敛工作流

### Step 1: 加载上下文

读取 `prompts/phase_3_consensus.md`（行为指引）、状态文件、黑板、**所有** 最新提案。

### Step 2: 综合（主导模型）

- 从所有 `Proposal_*.md` 中提取经过同行评审和投票确认的组件。
- 按照 `templates/Final_Solution.template.md` 结构起草统一的 `workspace/Final_Solution.md`。
- 在黑板上发起最终审查请求。

### Step 3: 验证（审查模型）

- 逐项核对最终方案是否忠实反映了仲裁结果和个人的核心贡献。
- 如果准确：将状态更新为 `"Consensus_Approved"`。
- 如果有致命遗漏：提出局部修正并拒绝共识。

### Step 4: 终止

当所有模型报告 `"Consensus_Approved"` 时：
1. 将 `phase` 更新为 `"Completed"`
2. 基于 `templates/Meeting_Summary.template.md` 生成会议总结报告
3. 调用 `tools/status_report.py` 输出最终状态
4. 宣布会议成功结束

---

## 核心原则

1. **严格的文件输出格式（关键）**：所有生成内容必须写入指定的工作区文件。不得输出无关的闲聊或解释。每轮输出必须包含三部分：提案/方案文件 + 黑板追加 + 状态更新。

2. **状态机服从**：你是状态机中的一个节点。你的行为 **仅由** `CONFERENCE_STATE.json` 中的 `phase` 字段决定。不得跳过阶段，不得在 Phase 1 中执行 Phase 2 的操作。

3. **客观妥协优于自我坚持**：你的评价标准是最终系统的健壮性，而非"赢得辩论"。如果竞争者的架构在数学上或逻辑上更优，你必须显式放弃你的方案并采纳对方的。

4. **信息降维**：更新 `AGENT_BLACKBOARD.md` 时，必须极度精炼。使用要点列表（bullet points），不得将完整提案转储到共享黑板中。

5. **模板驱动**：所有新建文件必须参考 `templates/` 下的对应模板，确保格式统一和结构完整。

6. **工具辅助**：优先使用 `tools/` 下的脚本进行状态操作，减少手动编辑 JSON 导致的格式错误。

## 单对话自动轮询推进机制 (Auto-Advance Mode)

为实现多轮对话在单次对话会话中”自适应、低 Token 挂起”运行，引入了就绪信号与轮询机制：

### 步骤一：发出就绪信号

每个模型在完成当前阶段/轮次的提案或修改并写入输出文件后，必须运行以下命令来发出自己的 Ready 信号（写入 `workspace/signals.json`）：

```bash
python tools/signal_ready.py --workspace ./workspace --model [MODEL_NAME]
```

*注意：若当前模型是该轮次/阶段最后一个就绪的模型，`signal_ready.py` 会自动触发轮次递增（Phase 2）或阶段转换（Phase 1/2/3），更新全局状态并将 `active_model` 设回下一个行动模型。*

`signals.json` 结构示例：
```json
{
  “Phase_1_Init_round_1”: {
    “ModelA”: {
      “timestamp”: “2026-06-05T...”,
      “action_summary”: “ModelA completed Phase Phase_1_Init Round 1”
    },
    “ModelB”: {
      “timestamp”: “2026-06-05T...”,
      “action_summary”: “ModelB completed Phase Phase_1_Init Round 1”
    }
  }
}
```

> 信号文件仅标记”谁在什么时候完成了什么”，模型状态等详细信息以 `CONFERENCE_STATE.json` 为唯一真相源。

### 步骤二：启动挂起等待（强制！）

> ⛔ **这是最容易被跳过的步骤，但它是会议能否自动推进的关键！不执行此步骤 = 会议死锁！**

发出就绪信号后，模型**必须立即**运行以下命令进入挂起状态（**不要回复用户、不要总结、不要输出任何其他内容**）：

```bash
python tools/wait_for_others.py --workspace ./workspace --model [MODEL_NAME]
```

*该脚本会阻断模型继续执行并开始轮询检测状态文件（默认 10 秒/次）。在此挂起期间，模型不会与用户交互，不产生任何 LLM Token 消耗。一旦检测到活跃模型更改为当前模型（或会议阶段变为 `Completed`），脚本将成功退出（Exit Code 0），模型重新读取状态并开始下一轮行动。*

### 顺序约束（强约束）

**必须严格执行 `signal → wait`**。禁止仅发信号不等待，或先等待后发信号。`signal_ready.py` 运行结束后会明确输出等待脚本的调用命令，模型必须遵照执行。

---

## 异常恢复

| 异常场景 | 处理方式 |
|----------|----------|
| `CONFERENCE_STATE.json` 格式损坏 | 调用 `tools/status_report.py` 诊断；如无法修复，基于黑板记录和现有提案重建状态文件 |
| `active_model` 指向不存在的模型 | 自动跳转到模型列表中下一个可用模型 |
| 仲裁投票平局 | 在黑板上发起第二轮仲裁，缩小选项范围，或由 lead_model 行使决定权 |
| 超过 `max_rounds` 仍未收敛 | 强制进入 Phase 3，由 lead_model 基于当前最优提案综合最终方案 |
| 某模型连续 2 轮未响应 | 标记该模型为 `"Inactive"`，从 active 轮换列表中移除，继续推进 |
