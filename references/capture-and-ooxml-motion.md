# 4K Transparent Layer Capture & OOXML Motion Reference

## 1. 透明抓图隔离 CSS（5 大防坑核心）

1. 同步透空 `html, body, #stage, #deck, .slide` 并隐藏悬浮 HUD/备注/弹窗。
2. 放行 `svg defs` 及其后代，防止箭头 `<marker>` 与渐变消失。
3. 屏蔽目标层内部的子级 `[data-layer]`，避免意外嵌套导致重复烘焙。

```css
html, body, #stage, #deck, .slide { background: transparent !important; }
.hud, .notes-drawer, .timer-pill, .modal { display: none !important; }
#slide-N * { visibility: hidden !important; }
#slide-N svg, #slide-N svg defs, #slide-N svg defs * { visibility: visible !important; }
#slide-N svg * { visibility: hidden !important; }
#slide-N svg defs, #slide-N svg defs * { visibility: visible !important; }
#slide-N [data-layer="target"], #slide-N [data-layer="target"] * { visibility: visible !important; }
#slide-N [data-layer="target"] [data-layer], #slide-N [data-layer="target"] [data-layer] * { visibility: hidden !important; }
```

## 2. 可复制 Playwright + Pillow 4K 分层抓图与合成 QA 骨架

```python
import io, json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

W_CSS, H_CSS, SCALE = 1920, 1080, 2
W_PX, H_PX = W_CSS * SCALE, H_CSS * SCALE

def capture_deck_layers(html_url: str, slide_specs: list[dict], out_dir: Path, qa_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)
    manifest = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W_CSS, "height": H_CSS}, device_scale_factor=SCALE)
        page.goto(html_url, wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        broken = page.evaluate("() => Array.from(document.images).filter(i => !i.naturalWidth).map(i => i.src)")
        if broken:
            raise RuntimeError(f"Broken images: {broken}")

        for spec in slide_specs:
            n = spec["slide"]
            sid = f"#slide-{n}"
            page.evaluate(f"window.showSlide({n - 1})")
            page.evaluate("() => { document.getElementById('__cap')?.remove(); }")
            if page.evaluate(f"() => {{ const s = document.querySelector('{sid}'); return s.scrollHeight > 1081 || s.scrollWidth > 1921; }}"):
                raise RuntimeError(f"Slide {n} overflows 1920x1080 canvas")

            hide_sels = ", ".join(f'{sid} [data-layer="{l["id"]}"], {sid} [data-layer="{l["id"]}"] *' for l in spec["layers"])
            base_css = f".hud, .notes-drawer, .timer-pill, .modal {{ display: none !important; }} {hide_sels} {{ visibility: hidden !important; }}"
            page.evaluate("(css) => { let s = document.getElementById('__cap'); if (!s) { s = document.createElement('style'); s.id = '__cap'; document.head.appendChild(s); } s.textContent = css; }", base_css)
            base_bytes = page.screenshot(type="png", omit_background=False)
            base_name = f"s{n:02d}_base.png"
            (out_dir / base_name).write_bytes(base_bytes)
            comp = Image.open(io.BytesIO(base_bytes)).convert("RGBA")

            layers_meta = []
            for lyr in spec["layers"]:
                lid = lyr["id"]
                iso_css = "\n".join([
                    "html, body, #stage, #deck, .slide { background: transparent !important; }",
                    ".hud, .notes-drawer, .timer-pill, .modal { display: none !important; }",
                    f"{sid} * {{ visibility: hidden !important; }}",
                    f"{sid} svg, {sid} svg defs, {sid} svg defs * {{ visibility: visible !important; }}",
                    f"{sid} svg * {{ visibility: hidden !important; }}",
                    f"{sid} svg defs, {sid} svg defs * {{ visibility: visible !important; }}",
                    f'{sid} [data-layer="{lid}"], {sid} [data-layer="{lid}"] * {{ visibility: visible !important; }}',
                    f'{sid} [data-layer="{lid}"] [data-layer], {sid} [data-layer="{lid}"] [data-layer] * {{ visibility: hidden !important; }}',
                ])
                page.evaluate("(css) => { document.getElementById('__cap').textContent = css; }", iso_css)
                raw = page.screenshot(type="png", omit_background=True)
                im = Image.open(io.BytesIO(raw)).convert("RGBA")
                bbox = im.getchannel("A").getbbox()
                if bbox is None or bbox == (0, 0, W_PX, H_PX):
                    raise RuntimeError(f"Invalid alpha bbox on slide {n} layer {lid}: {bbox}")
                x0, y0 = max(0, bbox[0] - 8), max(0, bbox[1] - 8)
                x1, y1 = min(W_PX, bbox[2] + 8), min(H_PX, bbox[3] + 8)
                crop = im.crop((x0, y0, x1, y1))
                fname = f"s{n:02d}_{lid}.png"
                crop.save(out_dir / fname, format="PNG", optimize=True)
                comp.alpha_composite(crop, (x0, y0))
                layers_meta.append({"id": lid, "file": fname, "box": [x0, y0, x1, y1], "anim": lyr["anim"]})

            qa = comp.convert("RGB")
            qa.thumbnail((1280, 720), Image.LANCZOS)
            qa.save(qa_dir / f"slide_{n:02d}.jpg", quality=88)
            manifest.append({"slide": n, "title": spec["title"], "notes": spec["notes"], "base": base_name, "layers": layers_meta})

        browser.close()
    (out_dir / "layers_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
```

## 3. 原生 OOXML Apple 减速动效对照表

| `kind` | 方向与效果 | OOXML 核心参数 | 推荐场景 |
| :--- | :--- | :--- | :--- |
| `rise` | 微上浮 + 淡入 | `presetID="42"`, `#ppt_y+0.018 -> #ppt_y`, `decel="85000"` | 标题、卡片、数据块 |
| `slide_right` | 自左向右轻滑入 + 淡入 | `presetID="42"`, `#ppt_x-0.020 -> #ppt_x`, `decel="85000"` | 左侧导航、递进结论 |
| `slide_left` | 自右向左轻滑入 + 淡入 | `presetID="42"`, `#ppt_x+0.020 -> #ppt_x`, `decel="85000"` | 右侧解读栏 |
| `wipe_right` / `wipe_down` | 方向擦除 | `presetID="22"`, `wipe(right)` / `wipe(down)` | 彩条、甘特条、流程箭头 |
| `wipe_left` / `wipe_up` | 反向擦除 | `presetID="22"`, `wipe(left)` / `wipe(up)` | 逆流/回流路径 |
| `fade` | 纯粹淡入 | `presetID="10"`, `filter="fade"` | 注释、闭环反馈线 |
