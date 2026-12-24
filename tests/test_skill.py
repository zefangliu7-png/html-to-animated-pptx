#!/usr/bin/env python3
"""Self-contained CI test suite for this standalone Agent Skill repository."""

from __future__ import annotations

import ast
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
ABS_PATH_RE = re.compile(r"(?:/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|C:\\Users\\[A-Za-z0-9._-]+\\)")


class TestSkillStructure(unittest.TestCase):
    def test_frontmatter_and_line_budget(self) -> None:
        raw = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        lines = raw.splitlines()
        self.assertTrue(raw.startswith("---\n"))
        self.assertLessEqual(len(lines), 220)
        end = lines.index("---", 1)
        fm = "\n".join(lines[1:end])
        m = re.search(r"^name:\s*([a-z0-9-]+)\s*$", fm, re.MULTILINE)
        self.assertIsNotNone(m, "Missing kebab-case name in frontmatter")
        self.assertEqual(m.group(1), ROOT.name)
        self.assertIn("description:", fm)

    def test_relative_links_and_references_coverage(self) -> None:
        linked: set[Path] = set()
        for md in sorted(ROOT.rglob("*.md")):
            text = re.sub(r"```[\s\S]*?```", "", md.read_text(encoding="utf-8"))
            self.assertIsNone(ABS_PATH_RE.search(text), f"Personal path in {md}")
            for target in LINK_RE.findall(text):
                t = target.strip().split("#", 1)[0].split("?", 1)[0]
                if not t or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", t):
                    continue
                resolved = (md.parent / t).resolve()
                resolved.relative_to(ROOT.resolve())
                self.assertTrue(resolved.exists(), f"Broken link {target} in {md}")
                if md.resolve() == (ROOT / "SKILL.md").resolve():
                    linked.add(resolved)
        refs = ROOT / "references"
        if refs.is_dir():
            for ref in sorted(refs.rglob("*.md")):
                self.assertIn(ref.resolve(), linked, f"Unlinked reference: {ref}")

    def test_python_files_parse_cleanly(self) -> None:
        for py in sorted(ROOT.rglob("*.py")):
            src = py.read_text(encoding="utf-8")
            self.assertIsNone(ABS_PATH_RE.search(src), f"Personal path in {py}")
            ast.parse(src, filename=str(py))


class TestOoxmlAssembler(unittest.TestCase):
    def test_assemble_valid_pptx_and_reject_traversal(self) -> None:
        import base64, json, tempfile, zipfile
        sys.path.insert(0, str(ROOT / "examples"))
        import pptx_ooxml_assembler as mod
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+X2dIAAAAASUVORK5CYII=")
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            layers = t / "layers"
            (layers / "s01").mkdir(parents=True)
            (layers / "s01/base.png").write_bytes(png)
            (layers / "s01/card.jpeg").write_bytes(png)
            manifest = [{"slide": 1, "title": '打破"黑盒"瓶颈', "notes": "讲稿正文", "base": "s01/base.png", "layers": [{"id": "c1", "file": "s01/card.jpeg", "box": [100, 100, 1200, 600], "anim": {"group": "entry", "kind": "slide_right", "delay": 0, "dur": 400}}]}]
            (layers / "layers_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            out = mod.assemble_layered_pptx(layers, t / "out.pptx")
            with zipfile.ZipFile(out) as z:
                self.assertIn("#ppt_x-0.018", z.read("ppt/slides/slide1.xml").decode("utf-8"))
            (layers / "layers_manifest.json").write_text(json.dumps([{"slide": 1, "title": "bad", "base": "../../../etc/hosts", "layers": []}]), encoding="utf-8")
            with self.assertRaises(ValueError):
                mod.assemble_layered_pptx(layers, t / "bad.pptx")


if __name__ == "__main__":
    unittest.main()
