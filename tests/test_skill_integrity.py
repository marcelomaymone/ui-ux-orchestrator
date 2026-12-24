"""Testes de integridade estrutural, orçamento < 2.000 tokens e links Markdown do repositório."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_ROOT = REPO_ROOT / "skills" / "ui-ux-orchestrator"
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


class TestSkillIntegrity(unittest.TestCase):
    def test_skill_frontmatter_and_token_budget(self) -> None:
        skill_md = SKILL_ROOT / "SKILL.md"
        text = skill_md.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: ui-ux-orchestrator\n"))
        self.assertIn("description:", text)

        size_bytes = skill_md.stat().st_size
        est_tokens = size_bytes / 3.8
        self.assertLess(
            est_tokens,
            2000,
            f"SKILL.md exceeded < 2,000 token budget ({size_bytes} bytes, ~{int(est_tokens)} tokens)",
        )

    def test_antigravity_skills_manifest_and_single_canonical_skill(self) -> None:
        manifest_path = REPO_ROOT / ".agents" / "skills.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(data["entries"], [{"path": "skills"}])

        canonical_matches: list[Path] = []
        for md in REPO_ROOT.rglob("*.md"):
            head = md.read_text(encoding="utf-8")[:200]
            if re.search(r"^name:\s*ui-ux-orchestrator\s*$", head, re.MULTILINE):
                canonical_matches.append(md)
        self.assertEqual(canonical_matches, [SKILL_ROOT / "SKILL.md"])

    def test_all_relative_markdown_links_resolve(self) -> None:
        broken: list[str] = []
        for md in sorted(REPO_ROOT.rglob("*.md")):
            content = md.read_text(encoding="utf-8")
            for _label, raw_target in MD_LINK_RE.findall(content):
                target = raw_target.split("#", 1)[0].strip()
                if not target or target.startswith(("http://", "https://", "mailto:", "file://", "conversation://")):
                    continue
                resolved = (md.parent / target).resolve()
                if not resolved.exists():
                    broken.append(f"{md.relative_to(REPO_ROOT)} -> {raw_target}")
        self.assertEqual(broken, [], f"Broken relative Markdown links: {broken}")

    def test_bmad_module_files_exist(self) -> None:
        bmod = (SKILL_ROOT / "bmod.toml").read_text(encoding="utf-8")
        customize = (SKILL_ROOT / "customize.toml").read_text(encoding="utf-8")
        routing = (SKILL_ROOT / "help" / "routing.toml").read_text(encoding="utf-8")
        self.assertIn('code = "uiux"', bmod)
        self.assertIn('version = "3.0.0"', bmod)
        self.assertIn("[module]", routing)
        self.assertIn("[[slots]]", routing)
        self.assertIn('target = "method"', routing)


if __name__ == "__main__":
    unittest.main()
