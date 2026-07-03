#!/usr/bin/env python3
"""
会议状态报告工具

读取工作区中的状态文件、提案目录和黑板，生成当前会议状态的可读报告。
支持文本和 JSON 两种输出格式。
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


def parse_args():
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="多智能体会议系统 - 会议状态报告工具"
    )
    parser.add_argument(
        "--workspace",
        required=True,
        help="工作区目录路径",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="输出格式（默认: text）",
    )
    return parser.parse_args()


def load_state(workspace_path: str) -> dict:
    """读取会议状态文件。"""
    state_path = os.path.join(workspace_path, "CONFERENCE_STATE.json")
    if not os.path.isfile(state_path):
        raise FileNotFoundError(f"状态文件未找到: {state_path}")
    with open(state_path, "r", encoding="utf-8") as f:
        return json.load(f)


def scan_proposals(workspace_path: str) -> dict:
    """
    扫描 proposals/ 目录，返回已存在的提案文件信息。

    Returns:
        {model_name: {"exists": True, "size_bytes": N, "path": str}}
    """
    proposals_dir = os.path.join(workspace_path, "proposals")
    result = {}

    if not os.path.isdir(proposals_dir):
        return result

    for filename in os.listdir(proposals_dir):
        if filename.startswith("Proposal_") and filename.endswith(".md"):
            # 从文件名提取模型名: Proposal_ModelName.md → ModelName
            model_name = filename[len("Proposal_"):-len(".md")]
            filepath = os.path.join(proposals_dir, filename)
            result[model_name] = {
                "exists": True,
                "size_bytes": os.path.getsize(filepath),
                "path": filepath,
            }

    return result


def count_blackboard_entries(workspace_path: str) -> dict:
    """
    统计黑板中各阶段的记录条数。

    Returns:
        {"phase_1": N, "phase_2": N, "arbitration": N, "phase_3": N, "total_lines": N}
    """
    bb_path = os.path.join(workspace_path, "AGENT_BLACKBOARD.md")
    counts = {
        "phase_1": 0,
        "phase_2": 0,
        "arbitration": 0,
        "phase_3": 0,
        "total_lines": 0,
    }

    if not os.path.isfile(bb_path):
        return counts

    with open(bb_path, "r", encoding="utf-8") as f:
        content = f.read()

    counts["total_lines"] = content.count("\n") + 1

    # 统计各阶段的记录块（通过 ### 标题计数）
    import re

    counts["phase_1"] = len(re.findall(r"### Phase 1 提案记录", content))
    counts["phase_2"] = len(re.findall(r"### Phase 2 迭代记录", content))
    counts["arbitration"] = len(
        re.findall(r"###\s*🗳️?\s*仲裁投票", content)
    )
    counts["phase_3"] = len(re.findall(r"### Phase 3", content))

    return counts


def check_final_solution(workspace_path: str) -> dict:
    """检查最终方案文件是否存在。"""
    path = os.path.join(workspace_path, "Final_Solution.md")
    if os.path.isfile(path):
        return {"exists": True, "size_bytes": os.path.getsize(path)}
    return {"exists": False, "size_bytes": 0}


def build_report(workspace_path: str) -> dict:
    """
    构建完整的状态报告数据结构。

    Returns:
        报告字典
    """
    state = load_state(workspace_path)
    proposals = scan_proposals(workspace_path)
    bb_counts = count_blackboard_entries(workspace_path)
    final_solution = check_final_solution(workspace_path)

    # 阶段友好名映射
    phase_names = {
        "Phase_1_Init": "Phase 1 - 独立提案",
        "Phase_2_Review": "Phase 2 - 交叉评审与仲裁",
        "Phase_3_Consensus": "Phase 3 - 共识收敛",
        "Completed": "已完成",
    }

    # 构建模型状态表
    models_report = []
    for model_name, model_info in state.get("models", {}).items():
        proposal_info = proposals.get(model_name, {"exists": False, "size_bytes": 0})
        models_report.append({
            "name": model_name,
            "status": model_info.get("status", "Unknown"),
            "rounds_completed": model_info.get("rounds_completed", 0),
            "proposal_exists": proposal_info["exists"],
            "proposal_version": model_info.get("proposal_version", "0.0"),
            "proposal_size": proposal_info.get("size_bytes", 0),
        })

    # 共识进度
    total_models = len(state.get("models", {}))
    approved = len(state.get("consensus", {}).get("approved_by", []))

    report = {
        "conference_id": state.get("conference_id", "N/A"),
        "topic": state.get("topic", "N/A"),
        "phase": state.get("phase", "Unknown"),
        "phase_display": phase_names.get(state.get("phase", ""), state.get("phase", "Unknown")),
        "current_round": state.get("current_round", 0),
        "max_rounds": state.get("max_rounds", 0),
        "active_model": state.get("active_model", "N/A"),
        "lead_model": state.get("lead_model"),
        "models": models_report,
        "arbitration": {
            "active_issues": len(state.get("arbitration", {}).get("active_issues", [])),
            "resolved_issues": len(state.get("arbitration", {}).get("resolved_issues", [])),
        },
        "consensus": {
            "approved": approved,
            "total": total_models,
            "progress": f"{approved}/{total_models}",
        },
        "blackboard": bb_counts,
        "final_solution": final_solution,
        "workspace_path": os.path.abspath(workspace_path),
        "report_generated_at": datetime.now(timezone.utc).isoformat(),
    }

    return report


def print_text_report(report: dict) -> None:
    """以美观的文本格式打印报告。"""
    sep = "=" * 65
    thin_sep = "─" * 65

    print(sep)
    print("  📋 多智能体会议系统 - 状态报告")
    print(sep)

    # 基本信息
    print(f"\n  会议 ID:    {report['conference_id']}")
    print(f"  议题:      {report['topic']}")
    print(f"  当前阶段:  {report['phase_display']}")
    print(f"  当前轮次:  {report['current_round']} / {report['max_rounds']}")
    print(f"  活跃模型:  {report['active_model']}")
    if report.get("lead_model"):
        print(f"  主导模型:  {report['lead_model']}")

    # 模型状态表
    print(f"\n  {thin_sep}")
    print("  模型状态:")
    print(f"  {thin_sep}")
    header = f"  {'模型名称':<15} {'状态':<22} {'轮次':>4}  {'提案':>4}  {'版本':>6}"
    print(header)
    print(f"  {'─' * 15} {'─' * 22} {'─' * 4}  {'─' * 4}  {'─' * 6}")

    for model in report["models"]:
        proposal_mark = "✔" if model["proposal_exists"] else "✘"
        print(
            f"  {model['name']:<15} {model['status']:<22} {model['rounds_completed']:>4}  "
            f"{proposal_mark:>4}  {model['proposal_version']:>6}"
        )

    # 仲裁状态
    print(f"\n  {thin_sep}")
    print("  仲裁状态:")
    print(f"  {thin_sep}")
    arb = report["arbitration"]
    print(f"  活跃议题: {arb['active_issues']}  |  已解决: {arb['resolved_issues']}")

    # 共识进度
    consensus = report["consensus"]
    print(f"\n  共识进度: {consensus['progress']} 模型已批准")
    if consensus["approved"] == consensus["total"] and consensus["total"] > 0:
        print("  🎉 全部通过！")

    # 最终方案
    fs = report["final_solution"]
    if fs["exists"]:
        print(f"\n  最终方案: ✔ 已生成 ({fs['size_bytes']} bytes)")
    else:
        print(f"\n  最终方案: ✘ 未生成")

    # 黑板统计
    bb = report["blackboard"]
    print(f"\n  {thin_sep}")
    print("  黑板统计:")
    print(f"  {thin_sep}")
    print(f"  总行数: {bb['total_lines']}")
    print(
        f"  Phase 1 记录: {bb['phase_1']}  |  "
        f"Phase 2 记录: {bb['phase_2']}  |  "
        f"仲裁记录: {bb['arbitration']}  |  "
        f"Phase 3 记录: {bb['phase_3']}"
    )

    print(f"\n  报告生成时间: {report['report_generated_at']}")
    print(sep)


def main():
    """主入口函数。"""
    args = parse_args()

    try:
        report = build_report(args.workspace)
    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"状态文件格式错误: {e}", file=sys.stderr)
        sys.exit(1)

    if args.format == "json":
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_text_report(report)


if __name__ == "__main__":
    main()
