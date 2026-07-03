---
name: openalex-paper-search
description: "Academic paper search via OpenAlex (240M+ scholarly works). Use for: find papers on X, academic research, literature review, citations, scholarly articles, papers by author, highly cited papers. NOT for general web search."
---

# OpenAlex Paper Search

Free REST API, no SDK. Use `curl` with URL construction. All responses are JSON.

**Docs:** https://docs.openalex.org

**Base URL:** `https://api.openalex.org`

**Rate limits:** Use `&mailto=agent@kortix.ai` for polite pool (10 req/s), or `&api_key=$OPENALEX_API_KEY` for premium pool (100 req/s). Always prefer API key when available — read `$env:OPENALEX_API_KEY` (Windows) or `$OPENALEX_API_KEY` (Unix) from the environment and append `&api_key=$OPENALEX_API_KEY` to every request. Without either: 1 req/s.

## Quick Reference

```bash
# Basic search (with API key from env)
curl -s "https://api.openalex.org/works?search=transformer+architecture&per_page=5&api_key=$OPENALEX_API_KEY"
```

## Endpoints

| Entity | Endpoint | Use for |
|--------|----------|---------|
| Works | `/works` | Papers, articles, books, datasets |
| Authors | `/authors` | People who create works |
| Sources | `/sources` | Journals, conferences |
| Institutions | `/institutions` | Universities, orgs |
| Topics | `/topics` | Research topics |

## Key Work Fields

`id`, `doi`, `display_name` (title), `publication_year`, `cited_by_count`, `fwci` (field-weighted impact), `type` (article/preprint/review/book), `open_access.is_oa`, `open_access.oa_url`, `authorships` (authors + institutions), `abstract_inverted_index`, `referenced_works`, `cited_by_api_url`, `topics`, `keywords`, `primary_location`, `best_oa_location`

**必含字段（每次查询 select 中必须包含）：** `id, display_name, publication_year, cited_by_count, doi, authorships, abstract_inverted_index, keywords, topics, primary_location, best_oa_location, type`

## Search

```bash
# Keyword
curl -s "https://api.openalex.org/works?search=large+language+models&per_page=10&mailto=agent@kortix.ai"

# Boolean (AND, OR, NOT, parens, "quoted phrases")
curl -s "https://api.openalex.org/works?search=(reinforcement+learning+AND+%22robot+control%22)+NOT+simulation&mailto=agent@kortix.ai"

# Field-specific
curl -s "https://api.openalex.org/works?filter=title.search:transformer&mailto=agent@kortix.ai"
curl -s "https://api.openalex.org/works?filter=abstract.search:protein+folding&mailto=agent@kortix.ai"
curl -s "https://api.openalex.org/works?filter=title_and_abstract.search:neural+scaling+laws&mailto=agent@kortix.ai"
curl -s "https://api.openalex.org/works?filter=fulltext.search:climate+tipping+points&mailto=agent@kortix.ai"
```

## Filters

Combine with `,` (AND) or `|` (OR). Prefix `!` for NOT.

```bash
# Publication year
?filter=publication_year:2024
?filter=publication_year:2020-2024
?filter=publication_year:>2022

# Citations
?filter=cited_by_count:>100
?filter=cited_by_count:>1000

# Open access
?filter=is_oa:true
?filter=oa_status:gold

# Type
?filter=type:article|preprint|review

# Other
?filter=language:en
?filter=is_retracted:false
?filter=has_abstract:true
?filter=has_content.pdf:true
?filter=author.id:A5023888391
?filter=institutions.id:I27837315
?filter=doi:https://doi.org/10.1038/s41586-021-03819-2
?filter=indexed_in:arxiv|pubmed|crossref
```

**Combining:** `?filter=publication_year:>2022,cited_by_count:>50,is_oa:true,type:!preprint`

## Sorting

`?sort=cited_by_count:desc` | `?sort=publication_date:desc` | `?sort=relevance_score:desc`

Multiple: `?sort=publication_year:desc,cited_by_count:desc`

## Pagination

```bash
# Basic (max 10k results)
?page=1&per_page=25

# Cursor (unlimited)
?per_page=100&cursor=*           # first page
?per_page=100&cursor=<next>      # cursor from response.meta.next_cursor
```

## Select Fields

Reduce response size: `?select=id,display_name,cited_by_count,doi,publication_year`

## Reconstruct Abstracts

OpenAlex stores abstracts as inverted indexes. To get plaintext:

```python
inv_idx = work["abstract_inverted_index"]
if inv_idx:
    words = [""] * (max(max(positions) for positions in inv_idx.values()) + 1)
    for word, positions in inv_idx.items():
        for pos in positions: words[pos] = word
    abstract = " ".join(words)
```

## Citation Graph

```bash
# What a paper cites (outgoing)
curl -s "https://api.openalex.org/works?filter=cited_by:W2741809807&per_page=25&mailto=agent@kortix.ai"

# What cites this paper (incoming)
curl -s "https://api.openalex.org/works?filter=cites:W2741809807&sort=cited_by_count:desc&per_page=25&mailto=agent@kortix.ai"

# Related works
curl -s "https://api.openalex.org/works?filter=related_to:W2741809807&per_page=25&mailto=agent@kortix.ai"
```

## Author Lookup

```bash
curl -s "https://api.openalex.org/authors?search=Yann+LeCun&mailto=agent@kortix.ai"
curl -s "https://api.openalex.org/works?filter=author.id:A5064850633&sort=cited_by_count:desc&per_page=10&mailto=agent@kortix.ai"
curl -s "https://api.openalex.org/authors/orcid:0000-0001-6187-6610?mailto=agent@kortix.ai"
```

## Lookup by External ID

```bash
curl -s "https://api.openalex.org/works/doi:10.1038/s41586-021-03819-2?mailto=agent@kortix.ai"
curl -s "https://api.openalex.org/works/pmid:14907713?mailto=agent@kortix.ai"
# Batch (up to 50): filter=doi:DOI1|DOI2|DOI3
```

## Open Access PDF

```bash
curl -s "https://api.openalex.org/works?search=quantum+computing&filter=is_oa:true,has_content.pdf:true&select=id,display_name,open_access,best_oa_location&per_page=5&mailto=agent@kortix.ai"
```

## Workflow Examples

```bash
# Literature survey（含摘要和关键词，结果保存为 bib）
curl -s "https://api.openalex.org/works?search=retrieval+augmented+generation&sort=cited_by_count:desc&filter=publication_year:>2020,type:article,has_abstract:true&per_page=20&select=id,display_name,publication_year,cited_by_count,doi,authorships,abstract_inverted_index,keywords,topics,primary_location,best_oa_location,type&mailto=agent@kortix.ai"

# Landmark papers（含摘要和关键词）
curl -s "https://api.openalex.org/works?search=attention+mechanism&filter=cited_by_count:>500,type:article&sort=cited_by_count:desc&per_page=10&select=id,display_name,publication_year,cited_by_count,doi,authorships,abstract_inverted_index,keywords,topics,primary_location,best_oa_location,type&mailto=agent@kortix.ai"

# Recent preprints（含摘要和关键词）
curl -s "https://api.openalex.org/works?search=multimodal+LLM&filter=type:preprint,publication_year:2025&sort=publication_date:desc&per_page=15&select=id,display_name,publication_year,cited_by_count,doi,authorships,abstract_inverted_index,keywords,topics,primary_location,best_oa_location,type&mailto=agent@kortix.ai"

# Review articles（含摘要和关键词）
curl -s "https://api.openalex.org/works?search=federated+learning&filter=type:review,cited_by_count:>20&sort=cited_by_count:desc&per_page=10&select=id,display_name,publication_year,cited_by_count,doi,authorships,abstract_inverted_index,keywords,topics,primary_location,best_oa_location,type&mailto=agent@kortix.ai"
```

## Tips

- Use `select` to reduce response size
- Use `per_page=100` to minimize requests
- Use cursor paging for >10k results
- Batch DOI lookups: `filter=doi:D1|D2|D3` (up to 50)
- Reconstruct abstracts from `abstract_inverted_index`
- Follow citation chains: get seminal paper -> find its references -> find who cites it
- Filter `has_abstract:true` when abstracts are needed
- Filter `indexed_in:arxiv` or `indexed_in:pubmed` for specific repos
- Sort `cited_by_count:desc` for most influential papers

## 结果内容要求

每次检索文献时，**必须包含以下信息**：

1. **摘要（Abstract）**：通过 `abstract_inverted_index` 重建完整摘要文本，用于判断文献是否与研究主题真正相关
2. **关键词（Keywords / Concepts）**：返回 `keywords` 和 `topics` 字段，便于快速把握论文研究主题和方向
3. API 请求的 `select` 字段中应始终包含：`id,display_name,publication_year,cited_by_count,doi,authorships,abstract_inverted_index,keywords,topics`

如摘要缺失（`abstract_inverted_index` 为 null），需明确标注"摘要不可用"并建议通过 DOI 在出版商网站查看。

## 保存结果

执行检索后，**必须将结果保存到项目文件夹的 `/openalex` 目录下**，格式为 `.bib`（BibTeX）。

使用配套脚本转换（[scripts/openalex2bib.py](openalex-paper-search/scripts/openalex2bib.py)）：

```bash
# 从 curl 结果保存
curl -s "https://api.openalex.org/works?search=..." > /tmp/oa.json
python <skill_dir>/scripts/openalex2bib.py /tmp/oa.json -q llm_rag -o ./openalex

# 管道用法
curl -s "https://api.openalex.org/works?search=..." | python <skill_dir>/scripts/openalex2bib.py - -q my_query
```

规则：
- 目录不存在时脚本自动创建
- 文件命名：`<关键词简写>_<日期>.bib`，如 `llm_rag_20260609.bib`
- 每条 entry 含 `title`、`author`、`year`、`doi`、`journal`/`booktitle`、`abstract`、`keywords`、`cited`、`url`
