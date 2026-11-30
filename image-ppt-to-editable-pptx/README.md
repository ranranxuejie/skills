# Image PPT → Editable PPTX — Self-contained Skill

这个版本已经改成**自包含执行型 Skill**。

## 最重要的变化

它不再依赖任何其他 PPT / PPTX / Slides / Presentation Skill。

Skill 本身明确规定：

- 直接创建 `.pptx`
- 直接处理、裁切图片
- 直接调用生图工具生成小徽章/小图标（可选）
- 直接渲染 PPTX
- 直接做视觉对照
- 直接迭代
- 直接做最终 QA

默认技术栈：

- **PptxGenJS**：主 PPTX 创作引擎
- **python-pptx**：检查、验证或备用
- **Pillow / ImageMagick**：图片处理
- **LibreOffice headless**：PPTX → PDF
- **pdftoppm**：PDF → PNG
- **多模态/生图模型**：仅作为局部素材生成器，不承担 PPT 构建

## 目录

```text
image-ppt-to-editable-pptx/
├─ SKILL.md
├─ README.md
├─ examples/
│  └─ example-request.md
├─ references/
│  ├─ execution-stack.md
│  └─ quality-checklist.md
├─ scripts/
│  ├─ render_pptx.py
│  ├─ make_contact_sheet.py
│  ├─ visual_diff.py
│  └─ check_pptx.py
└─ templates/
   └─ base_deck.mjs
```

## 设计原则与核心规则

核心不是像素级复制，而是：

**整体视觉高保真 + 主要内容可编辑 + 复杂视觉局部图片化 + 背景合理简化 + AI 生图错误合理修正**

### 核心新增规则：
1. **全局重复零件沉淀至母版（Slide Master）**：
   - 对于每一页整体重复出现的元素（如固定标题坐标、统一标题栏/栏目条、页眉页脚、页码 `slideNumber`、统一底部分割线、品牌角标等），**禁止在每一页重复手动添加**，必须统一沉淀至幻灯片母版（`defineSlideMaster` 或版式模板）中，单页直接继承母版。
2. **复杂示意图与实物插图的原图截取原则**：
   - **原图截取（Picture Assets）**：对于复杂的线条组成（拓扑网状图、多分支管网/电路图）、用文字和复杂形状形成的架构图/系统流程全景图、或者采用实物风格/拟物化/3D写实渲染绘制的示意图，**必须直接通过原图裁切（Crop）的形式**放回可编辑 PPT 当中，禁止强行用几十上百个矢量碎片去拼凑。
   - **原生可编辑形状（Native Shapes）**：只有简单形状中间含文字的部分（如信息卡片、标签、按钮、标准指示框等），才提取文字并转化为原生 PPT 形状。
   - **表格（Native Tables）**：正常提取表格文本与结构，生成原生 PowerPoint 表格，保持单元格与文字可编辑。
3. **形状内直接添加文本规范（杜绝透明文本框叠加）**：
   - 在添加圆角矩形、卡片等形状时，**必须直接在形状自带的文本属性中添加文字**（PptxGenJS 的 `shape.text` 或 python-pptx 的 `shape.text_frame`）。
   - **严禁**“先画一个空形状，再在形状上方盖一个透明文本框”的错误做法，确保对齐、内边距与拖拽编辑体验。

## 使用时

把整个目录作为一个 Skill 使用即可。

不需要同时加载另一个 PPTX Skill。
