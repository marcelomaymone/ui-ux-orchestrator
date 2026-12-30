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
            if "references/vendor" in str(md): continue  # vendored upstream; links resolve upstream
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
        self.assertIn('version = "4.0.0"', bmod)
        self.assertIn("[module]", routing)
        self.assertIn("[[slots]]", routing)
        self.assertIn('target = "method"', routing)
        self.assertTrue(len(customize) > 0)

    def test_no_local_absolute_paths_in_docs_or_scripts(self) -> None:
        pii_pattern = re.compile(r"(/Users/|/home/|C:\\Users\\)")
        targets = [
            REPO_ROOT / "README.md",
            SKILL_ROOT / "SKILL.md",
            *sorted((SKILL_ROOT / "scripts").rglob("*.py")),
        ]
        leaks: list[str] = []
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for lineno, line in enumerate(text.splitlines(), start=1):
                if pii_pattern.search(line):
                    leaks.append(f"{path.relative_to(REPO_ROOT)}:{lineno}: {line.strip()}")
        self.assertEqual(leaks, [], f"Local absolute path leaks detected: {leaks}")

    def test_readme_referenced_files_exist(self) -> None:
        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        expected_paths = [
            ".agents/skills.json",
            "_bmad/custom/config.toml",
            "_bmad/custom/rules.toml",
            "AGENTS.md",
            "docs/pesquisa/coletanea_skills_ui_ux.md",
            "docs/pesquisa/roteiro_original_sop.md",
            "skills/ui-ux-orchestrator/SKILL.md",
            "skills/ui-ux-orchestrator/bmod.toml",
            "skills/ui-ux-orchestrator/customize.toml",
            "skills/ui-ux-orchestrator/help/routing.toml",
            "skills/ui-ux-orchestrator/scripts/orchestrator_manifest.py",
            "skills/ui-ux-orchestrator/scripts/design_catalog.py",
            "skills/ui-ux-orchestrator/scripts/ste_linter.py",
            "skills/ui-ux-orchestrator/scripts/threejs_forge.py",
            "skills/ui-ux-orchestrator/scripts/ui_code_gate.py",
            "skills/ui-ux-orchestrator/examples/01-expressive-editorial-ecommerce",
            "skills/ui-ux-orchestrator/examples/02-dense-saas-financial-workspace",
            "skills/ui-ux-orchestrator/examples/03-interactive-3d-gsap-showcase",
            "tests/test_design_catalog.py",
            "tests/test_orchestrator_manifest.py",
            "tests/test_skill_integrity.py",
            "tests/test_ste_linter_ui_ux.py",
            "tests/test_threejs_forge.py",
            "tests/test_ui_code_gate.py",
        ]
        missing = [rel for rel in expected_paths if not (REPO_ROOT / rel).exists()]
        self.assertEqual(missing, [], f"README references missing paths: {missing}")

        for match in re.findall(r"(skills/ui-ux-orchestrator/[A-Za-z0-9_./-]+)", readme_text):
            cleaned = match.rstrip(".,:;)")
            if "docs/" in cleaned or cleaned.endswith("/"):
                self.assertTrue((REPO_ROOT / cleaned).exists(), f"Missing path in README: {cleaned}")
            else:
                self.assertTrue((REPO_ROOT / cleaned).exists(), f"Missing path in README: {cleaned}")


if __name__ == "__main__":
    unittest.main()
