"""Testes automatizados do motor ASD-STE100 adaptado para a Skill ui-ux-orchestrator."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_ROOT = REPO_ROOT / "skills" / "ui-ux-orchestrator"
SCRIPTS_DIR = SKILL_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ste_linter  # noqa: E402
from ste_core.rules import STELinter  # noqa: E402


class TestSTELinterUIUX(unittest.TestCase):
    def setUp(self) -> None:
        self.linter_pt = STELinter(mode="procedural", lang="pt-BR")
        self.linter_en = STELinter(mode="procedural", lang="eng-US")

    def test_bilingual_ui_ux_dictionary_loaded(self) -> None:
        for term in ("viewport", "skeleton", "popover", "combobox", "idempotency", "virtualization"):
            self.assertIn(term, self.linter_pt.bundle.approved_terms)
        self.assertIn("pop-up", self.linter_pt.bundle.banned_synonyms_pt)
        self.assertIn("clique aqui", self.linter_pt.bundle.banned_synonyms_pt)
        self.assertIn("popup", self.linter_en.bundle.banned_synonyms)

    def test_pt_conjunction_e_not_flagged_as_passive_voice(self) -> None:
        res = self.linter_pt.lint_text("Declare propriedades enxutas e tipadas sem any.", strict=True)
        self.assertEqual(res["status"], "PASSED", res["violations"])

    def test_pt_real_passive_voice_detected(self) -> None:
        res = self.linter_pt.lint_text("O alerta é exibido quando ocorre falha.", strict=True)
        rules = {v["rule"] for v in res["violations"]}
        self.assertIn("PASSIVE_VOICE_SUSPECT", rules)

    def test_pt_banned_ui_ux_synonym_detected(self) -> None:
        res = self.linter_pt.lint_text("Abra um pop-up para confirmar a exclusão.", strict=True)
        rules = {v["rule"] for v in res["violations"]}
        self.assertIn("BANNED_DICTIONARY_SYNONYM", rules)

    def test_phase_routing_and_code_skip(self) -> None:
        skip_res = self.linter_pt.lint_text(
            "export const x = 1;",
            strict=True,
            phase="auto",
            file_path="src/Button.tsx",
        )
        self.assertEqual(skip_res["status"], "SKIPPED_OUT_OF_SCOPE")
        self.assertEqual(skip_res["exit_code"], 0)

        ui_spec = (SKILL_ROOT / "resources" / "UI_SPEC.template.md").read_text(encoding="utf-8")
        spec_res = self.linter_pt.lint_text(
            ui_spec,
            strict=True,
            phase="auto",
            file_path="docs/ui-ux/UI_SPEC.md",
        )
        self.assertEqual(spec_res["phase"], "ux-ui")
        self.assertEqual(spec_res["status"], "PASSED")

    def test_cli_stdout_token_economy_max_10_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = ste_linter.main([
                    "--file",
                    str(SKILL_ROOT / "resources" / "UX_PLAN.template.md"),
                    "--phase",
                    "auto",
                    "--lang",
                    "auto",
                    "--strict",
                    "--report-path",
                    str(report),
                    "--allow-outside-cwd",
                ])
            self.assertEqual(code, 0)
            lines = buf.getvalue().strip().splitlines()
            self.assertLessEqual(len(lines), 10)
            self.assertTrue(report.is_file())

    def test_all_skill_markdown_files_pass_strict_ste(self) -> None:
        targets = [
            SKILL_ROOT / "SKILL.md",
            *sorted((SKILL_ROOT / "references").glob("*.md")),
            *sorted((SKILL_ROOT / "resources").glob("*.md")),
            *sorted((SKILL_ROOT / "examples").rglob("*.md")),
        ]
        self.assertGreaterEqual(len(targets), 16)
        for md_path in targets:
            phase = "auto" if md_path.parent.name != "references" and md_path.name != "SKILL.md" else "none"
            res = self.linter_pt.lint_text(
                md_path.read_text(encoding="utf-8"),
                strict=True,
                phase=phase,
                file_path=str(md_path),
            )
            self.assertEqual(
                res["status"],
                "PASSED",
                f"{md_path.relative_to(REPO_ROOT)} failed STE: {res['violations']}",
            )


if __name__ == "__main__":
    unittest.main()
