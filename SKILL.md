---
name: html-to-animated-pptx
description: >-
  Convert a 16:9 HTML slide deck into a crisp 4K layered animated OOXML .pptx
  presentation with zero missing-font drift, preserved SVG markers, Apple-style
  deceleration animations (rise, slide_right, slide_left, wipe, fade), click
  reveals, and synchronized speaker notes. Use when the user wants to export an
  HTML presentation to PowerPoint/WPS with native motion and pixel-exact visual
  fidelity. Not for building editable text-box slides from scratch.
---

# HTML to 4K Layered Animated OOXML PPTX

把高审美 16:9 HTML 演示文稿转换为**跨 Windows/Mac 零缺字、4K 清晰度、带原生 PowerPoint 丝滑动效与完整演讲者备注**的 `.pptx` 文件。

## 4 步转换流水线

```text
1920×1080 单一真相源 HTML（非嵌套动效元素标 data-layer="id"）
  └─ 1. 无头浏览器 2× 渲染（3840×2160）+ DOM 溢出检查 + 断图拦截
        └─ 2. 抓不透明 Base 底图 + 逐层透明抓图（透空 #stage/#deck，保留 svg defs！）
              └─ 3. Pillow Alpha 紧致裁切（+8px）+ 合成 QA 预览图核验 100% 还原
                    └─ 4. 零依赖 OOXML 组装（examples/pptx_ooxml_assembler.py）
```

### Step 1：按规范标注互不嵌套的 `data-layer`
- 每个独立动效块使用唯一的 `data-layer="<id>"`，严禁把“点击揭示”子层嵌套在另一个 `data-layer` 父容器内。
- 答辩时间紧张时，常规页设为 `group: "entry"`（自动错峰 `<= 650 ms`），只在全篇 2–3 个高光转折页设 `group: "click1"` / `"click2"`。

### Step 2：4K 透明分层抓图与合成验收
完整 Playwright + Pillow 抓图骨架与 5 大防坑隔离 CSS 见 [capture-and-ooxml-motion.md](./references/capture-and-ooxml-motion.md)：
- 必须透空 `html, body, #stage, #deck, .slide` 并隐藏 `.hud` / `.modal` / `.notes-drawer`。
- 必须保持 `svg defs` 及其子元素 `visibility: visible`，否则 SVG 流程图箭头 `<marker>` 与渐变会丢失。
- 校验每层 `alpha.getbbox()` 既不为空也不等于整屏 `(0, 0, 3840, 2160)`，并将全部裁切层 Alpha 贴回 Base 导出 QA 预览图人工核验零错位。

### Step 3：用零依赖 OOXML 组装器封装 `.pptx`
直接复用 [pptx_ooxml_assembler.py](./examples/pptx_ooxml_assembler.py)（纯 Python 3 标准库，自动防路径穿越、属性双引号转义、跨目录媒体去重、NFC 文件名规范化与 ZIP/XML 自检）：

```bash
python3 -B <skill-dir>/examples/pptx_ooxml_assembler.py <layers_dir> <output.pptx> \
  --title "<Deck Title>" --author "<Author>"
```

支持 7 种克制原生动效：`rise`、`slide_right`、`slide_left`、`wipe_right`、`wipe_left`、`wipe_up`、`wipe_down`、`fade`（统一 `decel="85000"` 减速曲线），并写入 `notesSlideN.xml` 演讲者备注与快速淡入切页。

### Step 4：端到端验收
确认生成的 `.pptx` 通过 ZIP/XML 自检、无重复媒体项、全部 `notesSlide` 备注完整，并在 PowerPoint / WPS / Keynote 实机抽查关键点击揭示页与动画方向。

## 验收门控

- [ ] 抓图前已通过 `document.fonts.ready`、`img.naturalWidth > 0` 与 DOM 无溢出校验。
- [ ] Alpha 合成 QA 预览图与原始 HTML 像素级一致，无丢失箭头、无误烤 HUD、无嵌套重影。
- [ ] `pptx_ooxml_assembler.py` 输出无报错，产物经 ZIP/XML 完整性与备注覆盖验证。
