#!/usr/bin/env python3
"""
工作区初始化脚本

用于多智能体会议系统的工作区初始化。
创建工作区目录结构、生成会议状态文件，并渲染黑板模板。
"""

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone

# 修复 Windows 控制台 UTF-8 输出编码问题
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")


def parse_args():
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="多智能体会议系统 - 工作区初始化工具"
    )
    # 核心参数
    parser.add_argument(
        "--topic",
        required=True,
        help="会议主题",
    )
    parser.add_argument(
        "--models",
        required=True,
        help="逗号分隔的模型名称列表（例如 GPT-4o,Claude-3,Gemini-Pro）",
    )
    parser.add_argument(
        "--workspace",
        default="./workspace",
        help="工作区路径（默认: ./workspace）",
    )
    parser.add_argument(
        "--max-rounds",
        type=int,
        default=5,
        help="最大迭代轮数（默认: 5）",
    )
    # 会议背景信息参数
    parser.add_argument(
        "--background",
        default="",
        help="问题背景描述（为什么要讨论、现状、已有方案的不足）",
    )
    parser.add_argument(
        "--scope",
        default="",
        help="讨论范围与边界",
    )
    parser.add_argument(
        "--deliverables",
        default="",
        help="期望产出物描述（如：架构设计文档、技术选型报告、代码框架）",
    )
    parser.add_argument(
        "--deliverable-format",
        default="",
        help="产出格式要求（如：需要包含流程图、需要可执行代码）",
    )
    parser.add_argument(
        "--evaluation",
        default="",
        help="评估维度与优先级（如：性能>成本>可维护性）",
    )
    parser.add_argument(
        "--constraints",
        default="",
        help="技术与资源约束（如：必须使用 Java、预算 10 万、3 个月内上线）",
    )
    parser.add_argument(
        "--references",
        default="",
        help="参考资料（文档路径、论文链接、竞品分析等，用分号分隔）",
    )
    parser.add_argument(
        "--domain-knowledge",
        default="",
        help="领域知识补充（需要模型了解的行业背景或业务逻辑）",
    )
    parser.add_argument(
        "--depth",
        default="标准深度",
        choices=["快速发散", "标准深度", "深度打磨"],
        help="讨论深度（默认: 标准深度）",
    )
    return parser.parse_args()


def create_directories(workspace_path: str) -> None:
    """
    创建工作区目录及 proposals 子目录。

    Args:
        workspace_path: 工作区根路径
    """
    proposals_dir = os.path.join(workspace_path, "proposals")
    os.makedirs(proposals_dir, exist_ok=True)


def build_conference_state(
    topic: str,
    model_list: list,
    max_rounds: int,
    conference_id: str,
    timestamp: str,
    meeting_brief: dict = None,
) -> dict:
    """
    以编程方式构建会议状态字典。

    Args:
        topic: 会议主题
        model_list: 模型名称列表
        max_rounds: 最大迭代轮数
        conference_id: 会议 UUID
        timestamp: ISO 8601 时间戳
        meeting_brief: 会议背景信息字典（可选）

    Returns:
        完整的会议状态字典
    """
    # 构建每个模型的初始状态
    models = {}
    for model_name in model_list:
        models[model_name] = {
            "status": "Pending",
            "rounds_completed": 0,
            "proposal_version": "0.0",
        }

    # 构建完整的会议状态
    state = {
        "conference_id": conference_id,
        "topic": topic,
        "created_at": timestamp,
        "phase": "Phase_1_Init",
        "current_round": 1,
        "max_rounds": max_rounds,
        "active_model": model_list[0],
        "lead_model": None,
        "meeting_brief": meeting_brief or {},
        "models": models,
        "arbitration": {
            "active_issues": [],
            "resolved_issues": [],
        },
        "consensus": {
            "approved_by": [],
            "rejected_by": [],
        },
        "history": [
            {
                "timestamp": timestamp,
                "event": "Conference initialized",
                "phase": "Phase_1_Init",
                "round": 1,
            }
        ],
    }
    return state


def write_conference_state(workspace_path: str, state: dict) -> str:
    """
    将会议状态写入 JSON 文件。

    Args:
        workspace_path: 工作区路径
        state: 会议状态字典

    Returns:
        写入的文件路径
    """
    file_path = os.path.join(workspace_path, "CONFERENCE_STATE.json")
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
    return file_path


def render_blackboard(
    workspace_path: str,
    templates_dir: str,
    topic: str,
    participants: str,
    timestamp: str,
    conference_id: str,
    meeting_brief: dict = None,
) -> str:
    """
    读取黑板模板并进行变量替换，将结果写入工作区。

    Args:
        workspace_path: 工作区路径
        templates_dir: 模板目录路径
        topic: 会议主题
        participants: 逗号加空格分隔的参与者字符串
        timestamp: ISO 8601 时间戳
        conference_id: 会议 UUID
        meeting_brief: 会议背景信息字典

    Returns:
        写入的文件路径

    Raises:
        FileNotFoundError: 模板文件不存在时抛出
    """
    template_path = os.path.join(templates_dir, "AGENT_BLACKBOARD.template.md")

    if not os.path.isfile(template_path):
        raise FileNotFoundError(f"模板文件未找到: {template_path}")

    with open(template_path, "r", encoding="utf-8") as f:
        content = f.read()

    brief = meeting_brief or {}

    # 替换模板变量
    content = content.replace("{{TOPIC}}", topic)
    content = content.replace("{{PARTICIPANTS}}", participants)
    content = content.replace("{{TIMESTAMP}}", timestamp)
    content = content.replace("{{UUID}}", conference_id)
    content = content.replace("{{MAX_ROUNDS}}", str(brief.get("max_rounds", 5)))
    content = content.replace("{{DEPTH}}", brief.get("depth", "标准深度"))
    content = content.replace("{{BACKGROUND}}", brief.get("background", "_（未提供）_"))
    content = content.replace("{{SCOPE}}", brief.get("scope", "_（未提供）_"))
    content = content.replace("{{DELIVERABLES}}", brief.get("deliverables", "_（未提供）_"))
    content = content.replace("{{DELIVERABLE_FORMAT}}", brief.get("deliverable_format", ""))
    content = content.replace("{{EVALUATION_CRITERIA}}", brief.get("evaluation_criteria", "_（未提供）_"))
    content = content.replace("{{CONSTRAINTS}}", brief.get("constraints", "_（未提供）_"))
    content = content.replace("{{REFERENCES}}", brief.get("references", "_（未提供）_"))
    content = content.replace("{{DOMAIN_KNOWLEDGE}}", brief.get("domain_knowledge", "_（未提供）_"))

    output_path = os.path.join(workspace_path, "AGENT_BLACKBOARD.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    return output_path


def print_summary(
    workspace_path: str,
    topic: str,
    model_list: list,
    max_rounds: int,
    conference_id: str,
    created_files: list,
) -> None:
    """
    打印工作区初始化摘要信息。

    Args:
        workspace_path: 工作区路径
        topic: 会议主题
        model_list: 模型名称列表
        max_rounds: 最大迭代轮数
        conference_id: 会议 UUID
        created_files: 已创建的文件路径列表
    """
    separator = "=" * 60
    print(separator)
    print("  多智能体会议系统 - 工作区初始化完成")
    print(separator)
    print(f"  会议主题:   {topic}")
    print(f"  会议 ID:    {conference_id}")
    print(f"  参与模型:   {', '.join(model_list)}")
    print(f"  最大轮数:   {max_rounds}")
    print(f"  工作区路径: {os.path.abspath(workspace_path)}")
    print()
    print("  已创建的文件与目录:")
    for path in created_files:
        print(f"    ✔ {path}")
    print(separator)


def main():
    """主入口函数：解析参数、创建工作区、生成状态文件和黑板文件。"""
    args = parse_args()

    # 解析模型列表
    model_list = [m.strip() for m in args.models.split(",") if m.strip()]
    if not model_list:
        print("错误: --models 参数不能为空，请提供至少一个模型名称。", file=sys.stderr)
        sys.exit(1)

    # 生成公共标识
    conference_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()

    # 确定模板目录（相对于脚本所在位置的 ../templates/）
    script_dir = os.path.dirname(os.path.abspath(__file__))
    templates_dir = os.path.join(script_dir, "..", "templates")
    templates_dir = os.path.normpath(templates_dir)

    workspace_path = args.workspace
    created_files = []

    # 构建会议背景信息字典
    meeting_brief = {
        "background": args.background or "",
        "scope": args.scope or "",
        "deliverables": args.deliverables or "",
        "deliverable_format": args.deliverable_format or "",
        "evaluation_criteria": args.evaluation or "",
        "constraints": args.constraints or "",
        "references": args.references or "",
        "domain_knowledge": args.domain_knowledge or "",
        "depth": args.depth,
        "max_rounds": args.max_rounds,
    }

    try:
        # 1. 创建目录结构
        create_directories(workspace_path)
        created_files.append(os.path.join(workspace_path, "proposals/"))

        # 2. 生成 CONFERENCE_STATE.json
        state = build_conference_state(
            topic=args.topic,
            model_list=model_list,
            max_rounds=args.max_rounds,
            conference_id=conference_id,
            timestamp=timestamp,
            meeting_brief=meeting_brief,
        )
        state_path = write_conference_state(workspace_path, state)
        created_files.append(state_path)

        # 3. 渲染 AGENT_BLACKBOARD.md
        participants = ", ".join(model_list)
        blackboard_path = render_blackboard(
            workspace_path=workspace_path,
            templates_dir=templates_dir,
            topic=args.topic,
            participants=participants,
            timestamp=timestamp,
            conference_id=conference_id,
            meeting_brief=meeting_brief,
        )
        created_files.append(blackboard_path)

    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
    except OSError as e:
        print(f"文件系统错误: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"初始化失败: {e}", file=sys.stderr)
        sys.exit(1)

    # 4. 打印摘要
    print_summary(
        workspace_path=workspace_path,
        topic=args.topic,
        model_list=model_list,
        max_rounds=args.max_rounds,
        conference_id=conference_id,
        created_files=created_files,
    )


if __name__ == "__main__":
    main()
