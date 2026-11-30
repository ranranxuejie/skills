---
name: academic-paper-figures
description: >
  Design and generate publication-grade academic paper figures for top journals and
  conferences (Nature, IEEE, IET, NeurIPS, CVPR, ICML). Integrates two open-source
  workflows: (1) yjz211/vivid-illustration-skill for data-driven statistical charts
  (raincloud, Cleveland dot-range, lollipop, diverging heatmap, radar, t-SNE contour),
  and (2) qwdwqfwq/topconf-paper-figure-gallery for Top-Conf Figure 1 architecture
  diagrams with editable SVG and native DrawingML PPTX export. Use whenever the user
  asks to draw, redraw, polish, beautify, or consolidate paper figures, flowcharts,
  architecture diagrams, or scientific plots.
user-invocable: true
---

# Academic Paper Figures — 顶刊统计图与顶会架构图双引擎指南

## 0. 动笔前先做图表规划
1. **数量预算**：单篇期刊正文严格控制在 **6–9 张**图；删除纯文字流程图及与正文表格重复的图表；将强相关的消融/多维度结果合并为 Nature/IEEE 风格多面板组合图（`(a)(b)(c)`）。
2. **双引擎路线分流**：
   - **实验数据统计图 / 消融对比 / 空间与流形分布** → **路线 A（Vivid Illustration）**
   - **Figure 1 总框架 / 方法机制图 / 系统闭环架构图** → **路线 B（Top-Conf Figure Gallery 4 步法）**

## 1. 路线 A：数据驱动顶刊统计图（`vivid-illustration-skill`）
- **开源仓库**：`https://github.com/yjz211/vivid-illustration-skill`（143 套图表方案 + 3 套组合模板 + 7 套学术色板；个人非商业免费）。
- **图型选型原则**（跳出平庸柱状图/折线图）：
  - 分组分布 + 非参数检验 → **雨云图**（半小提琴 + 箱线 + 抖动散点 + Kruskal-Wallis/显著性标注）
  - 多场景绝对变化对比 → **连接点范围图（Cleveland Dot-Range）** / **棒棒糖图**
  - 多维指标综合评价 → **双向期望效应热图** / **雷达图**
  - 聚类/高维分布验证 → **t-SNE + 2D KDE 等高线** + 定量评估子图
- **默认主题与本地脚本**：统一采用 **Editorial Slate–Cobalt–Coral–Teal–Amber** 色板，直接复用 `scripts/editorial_theme.py` 与零依赖纯 NumPy `scripts/kde_helpers.py`。
- 仓库速查与 Windows 代理抓取命令见 `references/repos-and-workflows.md`。

## 2. 路线 B：顶会架构图 4 步法（`topconf-paper-figure-gallery`）
- **开源仓库**：`https://github.com/qwdwqfwq/topconf-paper-figure-gallery`
- **在线画廊**：`https://qwdwqfwq.github.io/topconf-paper-figure-gallery/`（3,449 张 2023–2026 NeurIPS/ICML/ICLR/CVPR/AAAI/ACL 顶会主图）。
- **标准 4 步工作流**：
  1. **找参考图**：查询仓库 `data/figures.json`，按 `pattern`（`framework` / `pipeline` / `architecture`）与领域关键词筛选 **2–3 张高分同构顶会主图**，下载并用 `read_file` 视觉分析输入位置、分支合流箭头与配色分区。
  2. **准备材料**：从论文提炼核心输入/输出、关键模块名称、分支关系及 1–2 个决定性定量指标。
  3. **顶会视觉语法成图**：浅色点阵总框 + 语义虚线阶段分区 + 贴角编号徽章 + **微缩矢量机制图**（严禁段落文字框）+ 底部统一图例条。
  4. **可编辑多格式交付**：同步输出 LaTeX 矢量 `pdf`/`eps`、300 DPI `png`、保留独立 `<text>` 节点的可编辑 `svg`（`svg.fonttype = "none"`），以及用 `scripts/pptx_ooxml_helper.py` 生成的原生 DrawingML `.pptx`。
- 检索脚本与视觉语法详规见 `references/repos-and-workflows.md`。

## 3. 六大硬性审美与印刷红线（详规见 `references/aesthetic-checklist.md`）
1. **零文字段落**：架构图节点内只留 2–4 词主标题 + 极简公式/指标胶囊 + 微缩矢量图元，严禁成段说明文字。
2. **175 mm 双栏印刷字号阶梯**：宽画布（10.5–12.5 in）缩印约 0.6× 后仍须清晰——基字号 `10.0 pt`、标题 `11.4 pt Bold`、子图标签 `13.4 pt Bold` 且必须用像素偏移 `offset points` 防窄子图碰撞、刻度/图例 `9.0–9.8 pt`、热图格内 `≥ 8.0 pt`。
3. **3 秒视觉重心**：主方法/关键结论通过浅色高亮底带、加粗外框或放大主标记、直接变化率与显著性标注（如 `+23% ***`）突出；对照组降饱和度退居背景。
4. **精细矢量图元与无剪切旋转**：工程/物理示意图采用平滑贝塞尔曲线与分层明暗；非 1:1 坐标轴上旋转实体必须用显示空间变换（见 `scripts/editorial_theme.py` 中 `display_transform_at`），避免坐标纵横比剪切变形。
5. **零无效留白**：紧凑设置 `figsize`、`ylim` 与 `hspace`/`wspace`，杜绝大块空白带。
6. **强制像素级视觉验收**：每张图生成后**必须**用 `read_file` 逐张检查 PNG，确认无文字重叠、无截断、无缺字（如 Arial 缺 `★` 时改用矢量 `marker="*"`）后再交付。
