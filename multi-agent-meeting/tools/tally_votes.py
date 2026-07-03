#!/usr/bin/env python3
"""
仲裁投票统计工具

解析黑板文件中的投票记录，统计各选项得票数，确定获胜方案，
并将结果写回状态文件和黑板。
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone

# 修复 Windows 控制台 UTF-8 输出编码问题
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")


def parse_args():
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="多智能体会议系统 - 仲裁投票统计工具"
    )
    parser.add_argument(
        "--workspace",
        required=True,
        help="工作区目录路径",
    )
    parser.add_argument(
        "--issue-id",
        type=int,
        default=None,
        help="要统计的议题编号（不指定则统计所有活跃议题）",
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
    """将状态写回文件。"""
    state_path = os.path.join(workspace_path, "CONFERENCE_STATE.json")
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def load_blackboard(workspace_path: str) -> str:
    """读取黑板文件内容。"""
    bb_path = os.path.join(workspace_path, "AGENT_BLACKBOARD.md")
    if not os.path.isfile(bb_path):
        raise FileNotFoundError(f"黑板文件未找到: {bb_path}")
    with open(bb_path, "r", encoding="utf-8") as f:
        return f.read()


def parse_votes(blackboard_content: str, target_issue_id: int = None) -> dict:
    """
    从黑板内容中解析投票记录。

    支持的投票格式:
    - [仲裁投票] 议题 #N: 我支持 [选项X]，理由：...
    - [Arbitration Vote] Issue #N: I vote for [OptionX] because...

    Args:
        blackboard_content: 黑板文件全文
        target_issue_id: 指定议题编号（None 表示解析所有）

    Returns:
        {issue_id: {option: [voter_names]}} 嵌套字典
    """
    votes = defaultdict(lambda: defaultdict(list))

    # 匹配投票记录行
    # 模式1: [仲裁投票] 议题 #N:... 支持 [选项/选项X/某方案]
    # 模式2: [Arbitration Vote] ... Issue #N:... support/vote [Option]
    patterns = [
        # 中文格式：在 Phase 2 迭代记录中，Speaker 后面跟着投票
        r"(?:Speaker|发言人|说话者)[：:]\s*(\S+).*?\n.*?\[仲裁投票\]\s*议题\s*#(\d+)[：:]\s*.*?支持\s*[\[【]?([^\]】\n,，]+)",
        # 中文格式：行内直接标注模型名
        r"\[仲裁投票\]\s*议题\s*#(\d+)[：:]\s*.*?支持\s*[\[【]?([^\]】\n,，]+)",
        # 英文格式
        r"\[Arbitration Vote\]\s*(?:Issue\s*)?#(\d+)[：:]\s*.*?(?:support|vote for)\s*[\[【]?([^\]】\n,，]+)",
    ]

    # 先尝试提取带 Speaker 上下文的投票
    # 解析每个迭代记录块
    section_pattern = r"### Phase 2 迭代记录.*?(?=\n### |\Z)"
    sections = re.findall(section_pattern, blackboard_content, re.DOTALL)

    for section in sections:
        # 提取发言模型名
        speaker_match = re.search(
            r"(?:Phase 2 迭代记录)\s*[—–-]\s*(\S+)", section
        )
        if not speaker_match:
            continue
        speaker = speaker_match.group(1)

        # 在该模型的发言中查找投票
        vote_matches = re.findall(
            r"\[仲裁投票\]\s*议题\s*#(\d+)[：:]\s*.*?支持\s*[\[【]?([^\]】\n,，。.]+)",
            section,
        )
        for issue_id_str, option in vote_matches:
            issue_id = int(issue_id_str)
            if target_issue_id is not None and issue_id != target_issue_id:
                continue
            option = option.strip().rstrip("，。,.")
            if speaker not in votes[issue_id][option]:
                votes[issue_id][option].append(speaker)

    # 如果上述方法没有找到投票，尝试更宽松的匹配
    if not votes:
        loose_pattern = r"\[(?:仲裁投票|Arbitration Vote)\]\s*(?:议题\s*|Issue\s*)?#(\d+)[：:]\s*(?:我)?支持\s*[\[【]?([^\]】\n,，。.]+)"
        for match in re.finditer(loose_pattern, blackboard_content):
            issue_id = int(match.group(1))
            option = match.group(2).strip().rstrip("，。,.")
            if target_issue_id is not None and issue_id != target_issue_id:
                continue
            # 在宽松模式下，无法确定投票者，标记为 "Unknown"
            votes[issue_id][option].append("Unknown")

    return dict(votes)


def tally_results(votes: dict) -> dict:
    """
    统计投票结果。

    Args:
        votes: {issue_id: {option: [voters]}} 字典

    Returns:
        {issue_id: {"options": {option: count}, "winner": option|"TIE", "voters": {option: [names]}}}
    """
    results = {}

    for issue_id, options in votes.items():
        option_counts = {opt: len(voters) for opt, voters in options.items()}
        max_count = max(option_counts.values()) if option_counts else 0

        # 检查是否平局
        top_options = [opt for opt, cnt in option_counts.items() if cnt == max_count]

        if len(top_options) == 1:
            winner = top_options[0]
        else:
            winner = "TIE"

        results[issue_id] = {
            "options": option_counts,
            "winner": winner,
            "voters": {opt: list(voters) for opt, voters in options.items()},
            "total_votes": sum(option_counts.values()),
        }

    return results


def update_state_with_results(state: dict, results: dict) -> list:
    """
    将投票结果写入状态文件。
    将已解决的议题从 active_issues 移至 resolved_issues。

    Returns:
        成功解决的议题 ID 列表
    """
    arbitration = state.setdefault("arbitration", {})
    active_issues = arbitration.setdefault("active_issues", [])
    resolved_issues = arbitration.setdefault("resolved_issues", [])

    resolved_ids = []

    for issue_id, result in results.items():
        if result["winner"] != "TIE":
            # 从活跃列表移除
            active_issues[:] = [i for i in active_issues if i != issue_id]

            # 添加到已解决列表
            resolved_issues.append({
                "issue_id": issue_id,
                "winner": result["winner"],
                "vote_counts": result["options"],
                "resolved_at": datetime.now(timezone.utc).isoformat(),
            })
            resolved_ids.append(issue_id)

    return resolved_ids


def append_results_to_blackboard(workspace_path: str, results: dict) -> None:
    """将投票结果追加到黑板。"""
    bb_path = os.path.join(workspace_path, "AGENT_BLACKBOARD.md")

    lines = ["\n\n---\n\n### 📊 仲裁投票结果\n"]
    timestamp = datetime.now(timezone.utc).isoformat()
    lines.append(f"**统计时间**: {timestamp}\n\n")

    for issue_id in sorted(results.keys()):
        result = results[issue_id]
        lines.append(f"#### 议题 #{issue_id}\n\n")
        lines.append("| 选项 | 得票数 | 投票者 |\n")
        lines.append("|------|--------|--------|\n")

        for option, count in sorted(
            result["options"].items(), key=lambda x: x[1], reverse=True
        ):
            voters = ", ".join(result["voters"].get(option, []))
            lines.append(f"| {option} | {count} | {voters} |\n")

        if result["winner"] == "TIE":
            lines.append(f"\n**结果**: ⚖️ 平局，需要进一步讨论或由主导模型裁决\n\n")
        else:
            lines.append(f"\n**结果**: ✅ 胜出方案 — **{result['winner']}**（{result['options'][result['winner']]} 票）\n\n")

    with open(bb_path, "a", encoding="utf-8") as f:
        f.write("".join(lines))


def print_results(results: dict) -> None:
    """以可读格式打印投票结果。"""
    separator = "=" * 60
    print(separator)
    print("  多智能体会议系统 - 仲裁投票统计结果")
    print(separator)

    if not results:
        print("\n  未找到任何投票记录。")
        print(separator)
        return

    for issue_id in sorted(results.keys()):
        result = results[issue_id]
        print(f"\n  📋 议题 #{issue_id}")
        print(f"  {'─' * 40}")
        print(f"  总票数: {result['total_votes']}")
        print()

        for option, count in sorted(
            result["options"].items(), key=lambda x: x[1], reverse=True
        ):
            voters = ", ".join(result["voters"].get(option, []))
            bar = "█" * count
            print(f"    {option}: {bar} ({count} 票)")
            print(f"      投票者: {voters}")

        print()
        if result["winner"] == "TIE":
            print("  ⚖️  结果: 平局")
        else:
            print(f"  ✅ 结果: {result['winner']} 胜出")

    print()
    print(separator)


def main():
    """主入口函数。"""
    args = parse_args()

    try:
        state = load_state(args.workspace)
        blackboard = load_blackboard(args.workspace)
    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"状态文件格式错误: {e}", file=sys.stderr)
        sys.exit(1)

    # 解析投票
    votes = parse_votes(blackboard, args.issue_id)

    if not votes:
        print("未在黑板中找到任何投票记录。")
        print("提示: 投票格式应为 '[仲裁投票] 议题 #N: 我支持 [选项X]，理由：...'")
        sys.exit(0)

    # 统计结果
    results = tally_results(votes)

    # 更新状态文件
    resolved_ids = update_state_with_results(state, results)
    if resolved_ids:
        save_state(args.workspace, state)

    # 追加结果到黑板
    append_results_to_blackboard(args.workspace, results)

    # 打印结果
    print_results(results)

    if resolved_ids:
        print(f"已解决 {len(resolved_ids)} 个议题: {resolved_ids}")


if __name__ == "__main__":
    main()
