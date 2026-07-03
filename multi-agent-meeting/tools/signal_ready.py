#!/usr/bin/env python3
"""
模型就绪信号写入与自动推进工具

用于模型完成其轮次行动后，在统一信号文件中写入 Ready 信号。
如果检测到当前轮次/阶段所有模型已全部就绪，则自动执行阶段转换或轮次递增逻辑。

信号文件: workspace/signals.json
结构: { "{phase}_{round}": { "ModelA": {...}, "ModelB": {...} } }
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

# 修复 Windows 控制台 UTF-8 输出编码问题
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")


# ============================================================================
# 信号文件常量与公共接口
# ============================================================================

SIGNAL_FILE = "signals.json"
"""
统一信号文件路径: workspace/signals.json
"""


def make_signal_group_key(phase: str, round_num: int) -> str:
    """
    生成信号分组的 key。命名规则: {Phase}_round_{N}

    所有检测脚本必须使用此函数生成 key，以确保一致性。

    示例:
        make_signal_group_key("Phase_1_Init", 1)      → "Phase_1_Init_round_1"
        make_signal_group_key("Phase_2_Review", 3)     → "Phase_2_Review_round_3"
        make_signal_group_key("Phase_3_Consensus", 1)  → "Phase_3_Consensus_round_1"
    """
    return f"{phase}_round_{round_num}"


def parse_args():
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="多智能体会议系统 - 模型就绪信号写入与自动推进工具"
    )
    parser.add_argument(
        "--workspace",
        required=True,
        help="工作区目录路径",
    )
    parser.add_argument(
        "--model",
        required=True,
        help="当前就绪的模型名称",
    )
    parser.add_argument(
        "--action-summary",
        default="",
        help="本轮行动摘要（可选，记录到信号文件中便于调试）",
    )
    return parser.parse_args()


def load_state(workspace_path: str) -> dict:
    """读取会议状态文件。"""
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


def load_signals(workspace_path: str) -> dict:
    """读取信号文件。不存在则返回空字典。"""
    sig_path = os.path.join(workspace_path, SIGNAL_FILE)
    if not os.path.isfile(sig_path):
        return {}
    with open(sig_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_signals(workspace_path: str, signals: dict) -> None:
    """写入信号文件，带重试防并发冲突。"""
    sig_path = os.path.join(workspace_path, SIGNAL_FILE)
    for attempt in range(5):
        try:
            with open(sig_path, "w", encoding="utf-8") as f:
                json.dump(signals, f, indent=2, ensure_ascii=False)
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.3)


def check_all_signaled(signals: dict, models: list, group_key: str) -> bool:
    """
    检查指定分组中所有模型是否均已写入信号。

    Args:
        signals: 完整的信号字典
        models: 需要检查的模型列表
        group_key: 由 make_signal_group_key() 生成的 key
    """
    group = signals.get(group_key, {})
    return all(m in group for m in models)


def get_signaled_models(signals: dict, models: list, group_key: str) -> tuple:
    """
    获取指定分组中已就绪和待就绪的模型列表。

    Returns:
        (signaled_list, pending_list)
    """
    group = signals.get(group_key, {})
    signaled = [m for m in models if m in group]
    pending = [m for m in models if m not in group]
    return signaled, pending


def execute_phase_transition(workspace_path: str, script_dir: str) -> bool:
    """运行 transition_phase.py 脚本来进行阶段转换。"""
    transition_script = os.path.join(script_dir, "transition_phase.py")
    if not os.path.isfile(transition_script):
        print(f"错误: 找不到 transition_phase.py 脚本: {transition_script}", file=sys.stderr)
        return False

    try:
        cmd = [sys.executable, transition_script, "--workspace", workspace_path]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if res.returncode == 0:
            print(res.stdout)
            return True
        else:
            print(f"阶段转换校验未通过:\n{res.stdout}\n{res.stderr}", file=sys.stderr)
            return False
    except Exception as e:
        print(f"运行阶段转换脚本失败: {e}", file=sys.stderr)
        return False


def main():
    args = parse_args()
    workspace_path = args.workspace
    model_name = args.model
    action_summary = args.action_summary

    try:
        state = load_state(workspace_path)
    except Exception as e:
        print(f"错误: 无法加载状态文件: {e}", file=sys.stderr)
        sys.exit(1)

    # 验证模型合法性
    if model_name not in state.get("models", {}):
        print(f"错误: 模型 '{model_name}' 不在参与模型列表中。", file=sys.stderr)
        sys.exit(1)

    phase = state.get("phase", "")
    global_round = state.get("current_round", 1)
    models_list = list(state["models"].keys())

    # 确定当前模型代表的 round 编号
    if phase == "Phase_2_Review":
        model_round = state["models"][model_name].get("rounds_completed", 1)
    else:
        model_round = 1

    # 写入信号（读取 → 追加 → 写回）
    timestamp = datetime.now(timezone.utc).isoformat()
    group_key = make_signal_group_key(phase, model_round)

    signals = load_signals(workspace_path)
    signals.setdefault(group_key, {})[model_name] = {
        "timestamp": timestamp,
        "action_summary": action_summary or f"{model_name} completed Phase {phase} Round {model_round}",
    }

    try:
        save_signals(workspace_path, signals)
        print(f"已记录模型 '{model_name}' 的就绪信号 (group: {group_key})")
    except OSError as e:
        print(f"错误: 无法写入信号文件: {e}", file=sys.stderr)
        sys.exit(1)

    # 关键: 重新读盘获取最新信号（别的模型可能刚刚也写入了）
    signals = load_signals(workspace_path)

    # 检查是否全员已完成
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if check_all_signaled(signals, models_list, group_key):
        print(f"检测到所有模型已完成 Phase: {phase}, Round: {global_round}。开始自动推进会议...")

        if phase == "Phase_1_Init":
            execute_phase_transition(workspace_path, script_dir)

        elif phase == "Phase_2_Review":
            success = execute_phase_transition(workspace_path, script_dir)
            if not success:
                state = load_state(workspace_path)
                next_round = global_round + 1
                first_model = models_list[0]

                state["current_round"] = next_round
                state["active_model"] = first_model
                for m in models_list:
                    if "Completed" in state["models"][m].get("status", ""):
                        state["models"][m]["status"] = "Pending"

                state.setdefault("history", []).append({
                    "timestamp": timestamp,
                    "event": f"Round transition: Round {global_round} completed, starting Round {next_round}",
                    "phase": "Phase_2_Review",
                    "round": next_round
                })

                save_state(workspace_path, state)

                bb_path = os.path.join(workspace_path, "AGENT_BLACKBOARD.md")
                if os.path.isfile(bb_path):
                    notice = (
                        f"\n\n---\n\n"
                        f"### ⚙️ 轮次转换通知\n\n"
                        f"**时间**: {timestamp}\n"
                        f"**转换**: Phase 2 Round {global_round} → Round {next_round}\n"
                        f"**活跃模型**: {first_model}\n"
                    )
                    try:
                        with open(bb_path, "a", encoding="utf-8") as f:
                            f.write(notice)
                    except OSError as e:
                        print(f"警告: 无法追加黑板内容: {e}", file=sys.stderr)

                print(f"✅ 成功推进至 Phase 2 Round {next_round}，活跃模型切换为 '{first_model}'。")

        elif phase == "Phase_3_Consensus":
            success = execute_phase_transition(workspace_path, script_dir)
            if not success:
                state = load_state(workspace_path)
                lead_model = state.get("lead_model")
                if lead_model:
                    state["active_model"] = lead_model
                    state["consensus"]["approved_by"] = []
                    state["consensus"]["rejected_by"] = []

                    for m in state["models"]:
                        state["models"][m]["status"] = "Pending"

                    state.setdefault("history", []).append({
                        "timestamp": timestamp,
                        "event": f"Revision requested. Returned to lead model {lead_model}",
                        "phase": "Phase_3_Consensus",
                        "round": global_round
                    })
                    save_state(workspace_path, state)

                    bb_path = os.path.join(workspace_path, "AGENT_BLACKBOARD.md")
                    if os.path.isfile(bb_path):
                        notice = (
                            f"\n\n---\n\n"
                            f"### ⚙️ 会议修改请求通知\n\n"
                            f"**时间**: {timestamp}\n"
                            f"**原因**: 有审查模型请求修正，会议已发回主导模型 **{lead_model}** 重新进行修改。\n"
                        )
                        try:
                            with open(bb_path, "a", encoding="utf-8") as f:
                                f.write(notice)
                        except OSError as e:
                            print(f"警告: 无法追加黑板内容: {e}", file=sys.stderr)

                    print(f"⚠️ 会议存在修正请求，已发回主导模型 '{lead_model}' 进行方案修改。")
                else:
                    print("错误: 缺失 lead_model，无法重设活跃模型。", file=sys.stderr)
    else:
        signaled, pending = get_signaled_models(signals, models_list, group_key)
        print(f"模型 '{model_name}' 已完成当前行动。已就绪: {signaled}，待就绪: {pending}")

    # 无论是否全员就绪，都输出强制等待指令
    print("\n" + "=" * 60)
    print("⚠️  强制下一步操作: 你必须立即运行以下命令进入挂起等待！")
    print("   不要回复用户、不要总结、不要输出任何其他内容！")
    print(f"   python tools/wait_for_others.py --workspace {workspace_path} --model {model_name}")
    print("=" * 60)


if __name__ == "__main__":
    main()
