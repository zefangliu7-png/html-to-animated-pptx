# html-to-animated-pptx

[![CI](https://github.com/zefangliu7-png/html-to-animated-pptx/actions/workflows/ci.yml/badge.svg)](https://github.com/zefangliu7-png/html-to-animated-pptx/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

专注 **HTML → 4K 透明分层抓图 → 原生 OOXML Apple 减速动效 `.pptx`** 转换流水线的独立 Agent Skill。内置可复制的 Playwright+Pillow 分层抓图/合成验收骨架与零依赖标准库组装脚本 [`examples/pptx_ooxml_assembler.py`](./examples/pptx_ooxml_assembler.py)。

## 快速使用

```bash
# 从 layers_manifest.json 组装 16:9 4K 分层动效 PPTX
python3 -B examples/pptx_ooxml_assembler.py <layers_dir> <output.pptx> --title "Deck Title"

# 运行仓库自检测试
python3 -B -m unittest discover -s tests -v
```

完整流程与动效参数见 [`SKILL.md`](./SKILL.md)。
