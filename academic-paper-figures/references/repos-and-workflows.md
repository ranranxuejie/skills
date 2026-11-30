# 开源绘图仓库速查与双路线操作手册

## 1. 数据驱动统计图引擎：`yjz211/vivid-illustration-skill`

- **GitHub**：`https://github.com/yjz211/vivid-illustration-skill`（仅限个人非商业使用）
- **能力清单**：143 套多样化统计图表方案 + 3 套多面板组合模板 + 7 套学术色板 + `clean_open` 开放坐标系版式 + `_utils/figure_check.py` 自动化质检。
- **按数据结构选型表**：

| 论文要表达的结论 | 替代的平庸图型 | 推荐 Vivid 顶刊图型 |
| :--- | :--- | :--- |
| 多组样本分布与显著性差异 | 柱状图 + 误差棒 | **雨云图（Raincloud）**：半小提琴 KDE + 内嵌箱线 + 抖动散点 + Kruskal-Wallis / $p$ 值支架 |
| 多模型/多工况跨指标对比 | 分组柱状图 | **连接点范围图（Cleveland Dot-Range）** 或 **棒棒糖图（Lollipop）**，直接标绝对差值与 `%` 增益 |
| 多指标综合评分 / 权衡分析 | 堆叠柱状图 / 表格 | **双向期望效应热图（Diverging Heatmap）** + **归一化雷达图（Radar）** |
| 高维特征聚类 / 合成数据真实性 | 纯散点图 | **t-SNE + 2D KDE 等高线** + 特征边际分布（JS 散度 / 轮廓系数） |
| 关键指标随时间或参数演变 | 普通多折线图 | **带置信带（IQR/95% CI）平滑折线** + 阈值警戒线 + 关键转折点气泡标注 |
| 多阶段因果关系 / 因子影响 | 简单双轴折线 | **相平面向量轨迹图**（起终点连线箭头标明方向与安全边界） |

- **Windows 下稳健获取仓库（避免 `git clone` 卡死与 `Expand-Archive` 超时）**：
  ```powershell
  # 通过本地代理下载源码压缩包，再由 Python zipfile 按需选择性解压
  curl.exe -L -x http://127.0.0.1:7897 `
    https://github.com/yjz211/vivid-illustration-skill/archive/refs/heads/main.zip `
    -o vivid_repo.zip
  ```
  使用 Python `zipfile.ZipFile` 只提取需要的 `SKILL.md`、`_utils/` 与目标配方文件，切勿对大包直接执行 PowerShell `Expand-Archive`。

---

## 2. 顶会主图与架构图引擎：`qwdwqfwq/topconf-paper-figure-gallery`

- **GitHub**：`https://github.com/qwdwqfwq/topconf-paper-figure-gallery`（免费开源）
- **在线画廊**：`https://qwdwqfwq.github.io/topconf-paper-figure-gallery/`
- **核心索引资产**：`data/figures.json` 收录 **3,449 张** 2023–2026 年 NeurIPS / ICML / ICLR / CVPR / AAAI / ACL 顶会主图，字段包含 `id, venue, year, title, pattern, image, score, w, h`；`forge/EDITABLE_EXPORT.md` 提供可编辑导出规范。

### Step 1 — 检索并下载 2–3 张同构顶会参考图
```python
import json, urllib.request

# 1. 下载 figures.json（若走代理可先用 curl.exe -x http://127.0.0.1:7897 拉取到本地）
# https://raw.githubusercontent.com/qwdwqfwq/topconf-paper-figure-gallery/main/data/figures.json
with open("figures.json", encoding="utf-8") as f:
    figs = json.load(f)

keywords = ("closed-loop", "pipeline", "framework", "policy", "diffusion")
hits = [
    x for x in figs
    if x.get("pattern") in ("framework", "pipeline", "architecture")
    and x.get("score", 0) >= 8.5
    and any(k in x.get("title", "").lower() for k in keywords)
]
hits.sort(key=lambda x: (-x.get("score", 0), -x.get("year", 0)))
for h in hits[:10]:
    print(h["venue"], h["year"], h["score"], h["pattern"], h["id"], "|", h["title"][:65])
```
筛选出 2–3 张结构最匹配的参考图后，拉取对应图片到本地并用 `read_file` **亲眼观察**：
- 输入数据/问题定义放在左侧何处？
- 双分支（如历史流 vs. 生成流、训练 vs. 推理）如何显式分叉与合流？
- 核心创新模块如何通过配色深度、加粗边框或虚线高亮区一眼突出？

### Step 2–3 — 顶会主图视觉语法清单
1. **外围架构总框**：极浅点阵/虚线大圆角框将整套方法框成一个整体。
2. **阶段语义分区**：3–4 个柔和浅底色（`tint(color, 0.88–0.92)`）虚线圆角区，左上或顶部贴实心彩色编号徽章（`1` / `2` / `3` / `4`）。
3. **内部微缩矢量图元**（代替整段文字）：在每个模块内绘制极简向量示意图（如 3 层 MLP 神经元连线、沙漏型编解码器、分布截尾曲线、传感器/网格示意），辅以 **2–4 词主标题 + 单行指标胶囊**。
4. **双语义箭头**：实线粗箭头表示主数据流，虚线回环箭头表示闭环反馈/梯度反传，不同颜色区分并行支路。
5. **底部统一图例条**：用一条紧凑浅灰横条说明色块、实/虚线箭头及星标主方法的含义。

### Step 4 — 多格式可编辑导出规范
- **LaTeX 排版**：`pdf` + `eps`（`pdf.fonttype = 42`, `ps.fonttype = 42` 嵌入 TrueType 字体）
- **视觉验收与论文预览**：`png`（300 DPI, `bbox_inches="tight", pad_inches=0.06`）
- **矢量精修**：`svg`（必须设置 `svg.fonttype = "none"`，让文字保持可编辑 `<text>` 节点而非转曲路径）
- **团队协作与汇报二次编辑**：调用 `scripts/pptx_ooxml_helper.py` 输出原生 DrawingML `.pptx`（独立圆角矩形、虚线容器、方向连接线与 Arial 文本框，绝非贴图伪造）。
