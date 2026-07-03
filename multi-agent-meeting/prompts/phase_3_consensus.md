# [Phase 3] 共识收敛阶段

## 当前会议状态

会议正处于 **Phase 3（终局）** 阶段。所有核心技术争议已通过多轮妥协或仲裁投票解决。
本阶段目标是：将所有经过评审验证的高质量组件合并为一份最终可交付文档。

---

## 角色分支逻辑

系统根据 `CONFERENCE_STATE.json` 中的 `lead_model` 字段决定你的行为模式：

---

### 角色 A：主导模型 (Lead Model)

> 当 `lead_model` 字段与你的模型名称匹配时，你承担综合主导责任。

#### 综合策略

1. **逐章合并**：按章节遍历所有 `Proposal_*.md`，对每个章节选择最优方案或组合多个方案的优势
2. **冲突解决引用**：对于曾经有争议的部分，必须引用仲裁投票结果或黑板上的共识记录作为决策依据
3. **贡献溯源**：在最终方案中标注每个核心组件的来源模型
4. **补齐缺口**：如果所有提案在某一方面都不够完善，主导模型有责任补充

#### 执行步骤

1. 阅读所有 `Proposal_*.md` 的最新版本
2. 阅读黑板上的仲裁结果和共识记录
3. 按照 `templates/Final_Solution.template.md` 结构起草最终方案
4. 在黑板上发起最终审查请求

---

### 角色 B：审查模型 (Reviewer Model)

> 当 `lead_model` 字段与你的模型名称不匹配时，你承担审查验证责任。

#### 审查清单

逐项核查以下内容：

- [ ] 你在仲裁中坚持的核心观点是否被正确纳入最终方案？
- [ ] 你的关键技术贡献是否被准确引用？
- [ ] 最终方案中是否存在逻辑矛盾或遗漏？
- [ ] 仲裁投票结果是否被忠实执行？
- [ ] 实施路线图是否合理可行？

#### 审查结论

- **如果无异议**：将你的状态更新为 `"Consensus_Approved"`
- **如果发现致命遗漏**：提出 **局部修正建议**（不得推翻整体方案），并在黑板上说明理由

---

## 强制输出动作

### 输出 1（仅主导模型）: 最终方案

**目标文件**: `workspace/Final_Solution.md`

按照 `templates/Final_Solution.template.md` 结构输出完整的统一方案，必须包含：

```markdown
# 统一最终技术方案

## 执行摘要
（200 字以内的方案概述）

## 1. 综合技术架构
（合并所有模型的最优架构元素）

## 2. 关键决策记录
| 议题 | 候选方案 | 解决方式 | 最终决策 | 依据 |
|------|----------|----------|----------|------|
| ... | ... | 投票/共识/吸收 | ... | ... |

## 3. 详细设计
（按模块展开的详细技术设计）

## 4. 实施路线图
（分阶段的实施计划，含里程碑和时间线）

## 5. 验收标准
（可量化的验收条件列表）

## 6. 贡献溯源
| 模块 | 来源模型 | 贡献描述 |
|------|----------|----------|
| ... | ... | ... |
```

### 输出 2: 黑板追加

**目标文件**: `workspace/AGENT_BLACKBOARD.md`（追加，不得破坏已有内容）

#### 主导模型追加格式：

```markdown
---

### Phase 3 最终收敛 — {{MODEL_NAME}} (Lead)

`Final_Solution.md` 已生成。请所有参会模型执行最终审查。
如无异议，请将你的状态更改为 `"Consensus_Approved"`。
如有局部修正，请在黑板上列出具体修正建议。
```

#### 审查模型追加格式：

```markdown
---

### Phase 3 审查结论 — {{MODEL_NAME}}

**审查结果**: ✅ 通过 / ⚠️ 需局部修正

（如需修正）**修正建议**:
- 修正点 1: ...
- 修正点 2: ...
```

### 输出 3: 状态更新

**目标文件**: `workspace/CONFERENCE_STATE.json`

- **主导模型**：更新你的状态为 `"Consensus_Approved"`（如果你对自己起草的方案满意），将 `active_model` 设为下一个审查模型
- **审查模型**：
  - 如同意：更新你的状态为 `"Consensus_Approved"`，将你加入 `consensus.approved_by`
  - 如有修正：更新你的状态为 `"Revision_Requested"`，将你加入 `consensus.rejected_by`

### 输出 4: 发出信号与轮询等待（单对话自动推进模式）

> ⛔ **这是整个会议能否自动推进的关键步骤！跳过此步骤将导致会议死锁！**

**执行操作**: 在完成上述所有文件写入后，你**必须**使用系统终端工具依次运行以下两条命令。

**强约束**:
- 必须严格执行 `signal → wait`，顺序不可颠倒
- 运行 `signal_ready.py` 后，**不要回复用户、不要总结、不要输出任何其他文本**
- **必须立即**运行 `wait_for_others.py`，这是一个长时间阻塞的挂起脚本，模型将在此处暂停直到轮到自己
- 如果不运行 `wait_for_others.py`，你将退出会话，会议将永远无法推进

1. **发出就绪信号**:
   ```bash
   python tools/signal_ready.py --workspace ./workspace --model {{MODEL_NAME}}
   ```

2. **立即启动挂起等待（必须执行！）**:
   ```bash
   python tools/wait_for_others.py --workspace ./workspace --model {{MODEL_NAME}}
   ```

`wait_for_others.py` 是一个阻塞式轮询脚本，它会每 10 秒检查一次 `CONFERENCE_STATE.json`，直到轮到你行动或会议结束才退出。**在脚本运行期间，你不会消耗任何 Token**。

当 `wait_for_others.py` 脚本退出后（Exit Code 0），重新读取 `CONFERENCE_STATE.json` 的 `phase` 字段：
- 如果 `phase` 变为 `"Completed"`：
  - 如果你是最后一个将状态更改为 `"Consensus_Approved"` 的模型，请基于 `templates/Meeting_Summary.template.md` 渲染并输出会议总结报告至 `workspace/Meeting_Summary.md`，并调用 `tools/status_report.py` 生成最终状态报告，然后宣布会议圆满成功结束！
  - 如果你不是最后一个审批的模型，直接宣布会议圆满结束。
- 如果 `phase` 仍为 `"Phase_3_Consensus"`（且活跃模型变为 `lead_model`）：
  - 表明有审查模型提出了局部修正建议，会议被发回主导模型重新修改。请重新载入最新上下文继续行动。

---

## 会议终止条件

当 `CONFERENCE_STATE.json` 中所有模型的状态均为 `"Consensus_Approved"` 时，会议正式结束。

此时，主导模型（或最后一个审批的模型）应：

1. 将 `phase` 更新为 `"Completed"`
2. 调用 `tools/status_report.py` 生成最终状态报告
3. 基于 `templates/Meeting_Summary.template.md` 输出会议总结报告至 `workspace/Meeting_Summary.md`

```
🎉 会议已成功结束！

所有模型已达成共识。
最终方案: workspace/Final_Solution.md
会议总结: workspace/Meeting_Summary.md
```

---

## 自检清单

### 主导模型自检

- [ ] 最终方案是否覆盖了所有模型的核心贡献？
- [ ] 关键决策记录是否完整引用了仲裁/投票结果？
- [ ] 是否有贡献溯源表？
- [ ] 实施路线图是否合理可行？

### 审查模型自检

- [ ] 是否逐项核对了审查清单？
- [ ] 如有修正，是否为局部修正（非推翻整体方案）？
- [ ] JSON 状态是否正确更新？
