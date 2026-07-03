#!/usr/bin/env python3
"""
阶段转换验证与执行工具

验证当前阶段的所有前置条件是否满足，自动推进到下一阶段。
支持 Phase_1_Init → Phase_2_Review → Phase_3_Consensus → Completed 全链路转换。
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

# 修复 Windows 控制台 UTF-8 输出编码问题
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")


# 阶段转换映射
PHASE_TRANSITIONS = {
    "Phase_1_Init": "Phase_2_Review",
    "Phase_2_Review": "Phase_3_Consensus",
    "Phase_3_Consensus": "Completed",
}


def parse_args():
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="多智能体会议系统 - 阶段转换验证工具"
    )
    parser.add_argument(
        "--workspace",
        required=True,
        help="工作区目录路径",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="强制转换（忽略前置条件检查）",
    )
    return parser.parse_args()


def load_state(workspace_path: str) -> dict:
    """
    读取会议状态文件。

    Args:
        workspace_path: 工作区路径

    Returns:
        会议状态字典

    Raises:
        FileNotFoundError: 状态文件不存在
        json.JSONDecodeError: 状态文件格式错误
    """
    state_path = os.path.join(workspace_path, "CONFERENCE_STATE.json")
    if not os.path.isfile(state_path):
        raise FileNotFoundError(f"状态文件未找到: {state_path}")

    with open(state_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(workspace_path: str, state: dict) -> None:
    """将会议状态写回 JSON 文件。"""
    state_path = os.path.join(workspace_path, "CONFERENCE_STATE.json")
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def validate_phase_1_to_2(state: dict) -> list:
    """
    验证 Phase 1 → Phase 2 转换条件。
    要求：所有模型的状态必须包含 'Completed'。

    Returns:
        未满足条件的列表（空列表表示全部满足）
    """
    failures = []
    for model_name, model_info in state.get("models", {}).items():
        status = model_info.get("status", "")
        if "Completed" not in status:
            failures.append(
                f"模型 '{model_name}' 状态为 '{status}'，尚未完成 Phase 1 提案"
            )
    return failures


def validate_phase_2_to_3(state: dict) -> list:
    """
    验证 Phase 2 → Phase 3 转换条件。
    要求：所有仲裁议题已解决，且当前轮次 >= 2。

    Returns:
        未满足条件的列表
    """
    failures = []

    # 检查仲裁议题
    active_issues = state.get("arbitration", {}).get("active_issues", [])
    if active_issues:
        failures.append(
            f"仍有 {len(active_issues)} 个未解决的仲裁议题: "
            + ", ".join(str(i) for i in active_issues)
        )

    # 检查轮次要求
    current_round = state.get("current_round", 0)
    if current_round < 2:
        failures.append(
            f"当前轮次为 {current_round}，至少需要完成 2 轮迭代"
        )

    # 检查所有模型是否完成了足够的迭代
    for model_name, model_info in state.get("models", {}).items():
        rounds = model_info.get("rounds_completed", 0)
        if rounds < 2:
            failures.append(
                f"模型 '{model_name}' 仅完成 {rounds} 轮迭代（需 >= 2）"
            )

    return failures


def validate_phase_3_to_completed(state: dict) -> list:
    """
    验证 Phase 3 → Completed 转换条件。
    要求：所有模型状态为 'Consensus_Approved'。

    Returns:
        未满足条件的列表
    """
    failures = []
    for model_name, model_info in state.get("models", {}).items():
        status = model_info.get("status", "")
        if status != "Consensus_Approved":
            failures.append(
                f"模型 '{model_name}' 状态为 '{status}'，尚未批准共识"
            )
    return failures


def select_lead_model(state: dict) -> str:
    """
    选择主导模型（Phase 3 使用）。
    策略：选择完成迭代轮次最多的模型。

    Returns:
        主导模型名称
    """
    models = state.get("models", {})
    if not models:
        return ""

    lead = max(
        models.items(),
        key=lambda item: item[1].get("rounds_completed", 0),
    )
    return lead[0]


def append_to_blackboard(workspace_path: str, notice: str) -> None:
    """在黑板文件末尾追加阶段转换通知。"""
    bb_path = os.path.join(workspace_path, "AGENT_BLACKBOARD.md")
    if not os.path.isfile(bb_path):
        print(f"警告: 黑板文件未找到 ({bb_path})，跳过追加。", file=sys.stderr)
        return

    with open(bb_path, "a", encoding="utf-8") as f:
        f.write(notice)


def execute_transition(state: dict, force: bool, workspace_path: str) -> tuple:
    """
    执行阶段转换。

    Args:
        state: 当前会议状态
        force: 是否强制转换
        workspace_path: 工作区路径

    Returns:
        (成功标志, 消息)
    """
    current_phase = state.get("phase", "")
    next_phase = PHASE_TRANSITIONS.get(current_phase)

    if not next_phase:
        return False, f"当前阶段 '{current_phase}' 无法继续转换（可能已完成或状态异常）"

    # 验证前置条件
    validators = {
        "Phase_1_Init": validate_phase_1_to_2,
        "Phase_2_Review": validate_phase_2_to_3,
        "Phase_3_Consensus": validate_phase_3_to_completed,
    }

    validator = validators.get(current_phase)
    failures = validator(state) if validator else []

    if failures and not force:
        msg_lines = [f"阶段转换失败: {current_phase} → {next_phase}"]
        msg_lines.append("以下前置条件未满足:")
        for i, f_msg in enumerate(failures, 1):
            msg_lines.append(f"  {i}. {f_msg}")
        msg_lines.append("\n提示: 使用 --force 可强制转换（不推荐）")
        return False, "\n".join(msg_lines)

    # 执行转换
    timestamp = datetime.now(timezone.utc).isoformat()

    state["phase"] = next_phase

    # Phase 3 特殊处理：设置 lead_model
    if next_phase == "Phase_3_Consensus" and not state.get("lead_model"):
        state["lead_model"] = select_lead_model(state)

    # 添加历史记录
    history_entry = {
        "timestamp": timestamp,
        "event": f"Phase transition: {current_phase} → {next_phase}",
        "phase": next_phase,
        "round": state.get("current_round", 1),
    }
    if force and failures:
        history_entry["forced"] = True
        history_entry["skipped_conditions"] = len(failures)

    state.setdefault("history", []).append(history_entry)

    # 保存状态
    save_state(workspace_path, state)

    # 追加黑板通知
    notice_parts = [
        "\n\n---\n\n",
        f"### ⚙️ 阶段转换通知\n\n",
        f"**时间**: {timestamp}\n",
        f"**转换**: {current_phase} → {next_phase}\n",
    ]
    if force and failures:
        notice_parts.append(f"**注意**: 此转换为强制执行（跳过 {len(failures)} 项前置条件）\n")
    if next_phase == "Phase_3_Consensus" and state.get("lead_model"):
        notice_parts.append(f"**主导模型**: {state['lead_model']}\n")

    append_to_blackboard(workspace_path, "".join(notice_parts))

    # 构建成功消息
    msg_lines = [
        f"✅ 阶段转换成功: {current_phase} → {next_phase}",
    ]
    if force and failures:
        msg_lines.append(f"⚠️  强制转换，跳过了 {len(failures)} 项前置条件")
    if next_phase == "Phase_3_Consensus":
        msg_lines.append(f"🎯 主导模型: {state.get('lead_model', 'N/A')}")
    if next_phase == "Completed":
        msg_lines.append("🎉 会议已正式结束！")

    return True, "\n".join(msg_lines)


def main():
    """主入口函数。"""
    args = parse_args()

    try:
        state = load_state(args.workspace)
    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"状态文件格式错误: {e}", file=sys.stderr)
        sys.exit(1)

    success, message = execute_transition(state, args.force, args.workspace)
    print(message)

    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
