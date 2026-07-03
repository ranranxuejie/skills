"""
OpenAlex JSON → BibTeX 转换脚本

用法:
    # 从 curl 结果文件转换
    python openalex2bib.py response.json -q llm_rag -o ../../openalex

    # 从 stdin 转换
    curl -s "https://api.openalex.org/works?search=..." | python openalex2bib.py - -q my_query

    # 作为模块导入
    from openalex2bib import save_bib
    save_bib(works_list, "query_label", output_dir="../../openalex")
"""

import json
import os
import re
import sys
import argparse
from datetime import date


def reconstruct_abstract(inv_idx):
    """从 OpenAlex 倒排索引重建摘要文本"""
    if not inv_idx:
        return ""
    max_pos = max(max(p) for p in inv_idx.values())
    words = [""] * (max_pos + 1)
    for word, positions in inv_idx.items():
        for pos in positions:
            words[pos] = word
    return " ".join(words)


def get_authors(authorships):
    """提取作者列表，BibTeX 格式用 ' and ' 分隔"""
    if not authorships:
        return "Unknown"
    return " and ".join(
        a.get("author", {}).get("display_name", "Unknown")
        for a in authorships
    )


def get_journal(work):
    """提取期刊/会议名称"""
    loc = work.get("primary_location") or {}
    src = loc.get("source") or {}
    return src.get("display_name", "")


def get_url(work):
    """获取最佳可访问 URL，优先 OA 链接，其次 DOI"""
    best = work.get("best_oa_location") or {}
    url = best.get("landing_page_url", "")
    if not url:
        doi = work.get("doi", "")
        url = doi if doi else ""
    return url


def escape_bibtex(s):
    """清理 BibTeX 特殊字符"""
    return s.replace("&", r"\&").replace("_", r"\_").replace("%", r"\%")


def to_bibtex(work):
    """将单篇 OpenAlex 论文转为 BibTeX 条目字符串"""
    openalex_id = (work.get("id") or "").split("/")[-1]
    work_type = work.get("type", "")
    entry_type = "inproceedings" if ("proceedings" in work_type or "conference" in work_type) else "article"

    title = work.get("display_name", "Untitled")
    authors = get_authors(work.get("authorships"))
    year = work.get("publication_year", "")
    doi = (work.get("doi") or "").replace("https://doi.org/", "")
    journal = get_journal(work)
    abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
    keywords = ", ".join(k.get("display_name", "") for k in (work.get("keywords") or []))
    cited = work.get("cited_by_count", 0)
    url = get_url(work)

    key = f"openalex:{openalex_id}"
    fields = [
        f"  title     = {{{escape_bibtex(title)}}}",
        f"  author    = {{{escape_bibtex(authors)}}}",
        f"  year      = {{{year}}}",
    ]
    if doi:
        fields.append(f"  doi       = {{{doi}}}")
    if journal:
        field_name = "booktitle" if entry_type == "inproceedings" else "journal"
        fields.append(f"  {field_name} = {{{escape_bibtex(journal)}}}")
    if abstract:
        fields.append(f"  abstract  = {{{escape_bibtex(abstract)}}}")
    if keywords:
        fields.append(f"  keywords  = {{{escape_bibtex(keywords)}}}")
    fields.append(f"  cited     = {{{cited}}}")
    if url:
        fields.append(f"  url       = {{{url}}}")

    field_str = ",\n".join(fields)
    return f"@{entry_type}{{{key},\n{field_str}\n}}"


def save_bib(works, query_label, output_dir="openalex"):
    """
    将论文列表保存为 .bib 文件。

    Args:
        works: OpenAlex works 列表 (list of dict)
        query_label: 查询关键词简写，用于文件命名
        output_dir: 输出目录，默认为 'openalex'

    Returns:
        保存的文件路径
    """
    os.makedirs(output_dir, exist_ok=True)
    today = date.today().strftime("%Y%m%d")
    safe_label = re.sub(r"[^a-zA-Z0-9_]", "_", query_label)[:50]
    filename = f"{safe_label}_{today}.bib"
    filepath = os.path.join(output_dir, filename)

    entries = [to_bibtex(w) for w in works]
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n\n".join(entries) + "\n")

    print(f"已保存 {len(entries)} 条记录到 {filepath}")
    return filepath


def main():
    parser = argparse.ArgumentParser(description="OpenAlex JSON → BibTeX 转换")
    parser.add_argument("input", help='输入 JSON 文件路径，用 "-" 表示 stdin')
    parser.add_argument("-q", "--query", required=True, help="查询关键词简写，用于文件命名")
    parser.add_argument("-o", "--output", default="openalex", help="输出目录，默认为 ./openalex")
    args = parser.parse_args()

    if args.input == "-":
        data = json.load(sys.stdin)
    else:
        with open(args.input, "r", encoding="utf-8") as f:
            data = json.load(f)

    # 兼容两种格式：直接是列表，或 {"results": [...]}
    works = data if isinstance(data, list) else data.get("results", data)

    if not works:
        print("未找到论文数据，请检查输入", file=sys.stderr)
        sys.exit(1)

    save_bib(works, args.query, args.output)


if __name__ == "__main__":
    main()
