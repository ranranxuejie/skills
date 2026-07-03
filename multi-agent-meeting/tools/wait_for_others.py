#!/usr/bin/env python3
"""
模型轮询等待工具

让当前模型进入低 Token 的等待状态，定期检查 CONFERENCE_STATE.json。
直到活跃模型更改为当前模型，或者会议结束（Completed）时，退出脚本恢复模型执行。

退出码:
  0 - 成功: 轮到当前模型行动 或 会议已结束
  2 - 超时: 等待超时
  1 - 错误: 参数或文件错误
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

# 修复 Windows 控制台 UTF-8 输出编码问题
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")


def parse_args():
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="多智能体会议系统 - 模型轮询等待工具"
    )
    parser.add_argument(
        "--workspace",
        required=True,
        help="工作区目录路径",
    )
    parser.add_argument(
        "--model",
        required=True,
        help="当前模型的名称",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=10,
        help="轮询检测时间间隔（秒，默认 10 秒）",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=3600,
        help="等待超时时间（秒，默认 3600 秒）",
    )
    return parser.parse_args()


def load_state_safe(workspace_path: str) -> dict:
    """
    安全地读取会议状态文件。
    如果因文件冲突引发异常，会进行重试，防止读取到正在写入的半文件。
    """
    state_path = os.path.join(workspace_path, "CONFERENCE_STATE.json")
    if not os.path.isfile(state_path):
        raise FileNotFoundError(f"状态文件未找到: {state_path}")

    # 最多尝试 5 次
    for i in range(5):
        try:
            with open(state_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, PermissionError) as e:
            if i == 4:
                raise e
            time.sleep(0.5)

    # 理论上不会走到这
    return {}


def main():
    args = parse_args()
    workspace_path = args.workspace
    model_name = args.model
    interval = args.interval
    timeout = args.timeout

    print(f"⏳ 进入挂起等待模式。当前模型: {model_name}，检测间隔: {interval}秒，超时限制: {timeout}秒")
    print(f"   监控文件: {os.path.join(workspace_path, 'CONFERENCE_STATE.json')}")

    start_time = time.time()
    last_reported_active = None
    last_reported_phase = None

    while True:
        try:
            state = load_state_safe(workspace_path)
        except Exception as e:
            print(f"警告: 读取状态文件失败 (将进行下一次重试): {e}", file=sys.stderr)
            state = {}

        if state:
            phase = state.get("phase", "")
            active_model = state.get("active_model", "")
            current_round = state.get("current_round", 1)

            # 检查会议是否已经结束
            if phase == "Completed":
                print(f"\n🎉 会议已经正式结束 (Completed)！模型 '{model_name}' 恢复执行。")
                sys.exit(0)

            # 检查是否轮到当前模型发言
            if active_model == model_name:
                print(f"\n✅ 检测成功: 轮到模型 '{model_name}' 行动！")
                print(f"   当前阶段: {phase} | 轮次: {current_round}")
                print(f"   请重新读取 CONFERENCE_STATE.json 后开始工作。")
                sys.exit(0)

            # 打印当前进度（仅在活跃模型或阶段改变时打印，避免日志冗长）
            state_changed = (active_model != last_reported_active or phase != last_reported_phase)
            if state_changed:
                elapsed = int(time.time() - start_time)
                print(f"  [{datetime.now().strftime('%H:%M:%S')}] (+{elapsed}s) 等待中... 活跃模型: {active_model} | 阶段: {phase} | 轮次: {current_round}")
                last_reported_active = active_model
                last_reported_phase = phase

        # 检查是否超时
        elapsed = time.time() - start_time
        if elapsed > timeout:
            print(f"\n❌ 超时错误: 等待其他模型完成时间超过了 {timeout} 秒 ({int(elapsed)}s elapsed)。", file=sys.stderr)
            print(f"   当前活跃模型: {active_model if state else '未知'}", file=sys.stderr)
            print(f"   请检查其他模型是否仍在运行，或手动调整 CONFERENCE_STATE.json。", file=sys.stderr)
            sys.exit(2)

        # 睡眠等待
        time.sleep(interval)


if __name__ == "__main__":
    main()
