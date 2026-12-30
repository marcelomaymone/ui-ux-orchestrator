"""Testes automatizados do orchestrator_manifest.py (BMAD/Standalone, ondas, closeout e hooks)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "ui-ux-orchestrator" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import orchestrator_manifest  # noqa: E402
import ste_linter  # noqa: E402


class TestOrchestratorManifest(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = orchestrator_manifest.main(argv)
        out = buf.getvalue().strip()
        self.assertLessEqual(len(out.splitlines()), 10, f"stdout exceeded 10 lines:\n{out}")
        return code, out

    def test_detect_env_standalone_and_bmad(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            code, out = self._run_cli(["detect-env", "--workspace", str(ws)])
            self.assertEqual(code, 0)
            self.assertIn("CASE=STANDALONE", out)
            self.assertIn("/bmad setup", out)

            (ws / "_bmad").mkdir(parents=True)
            (ws / "_bmad" / "config.toml").write_text("[core]\n", encoding="utf-8")
            code2, out2 = self._run_cli(["detect-env", "--workspace", str(ws)])
            self.assertEqual(code2, 0)
            self.assertIn("CASE=BMAD", out2)

    def test_parallel_collision_blocked_and_summary_ste_strict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            code, _ = self._run_cli([
                "init",
                "--workspace", str(ws),
                "--feature", "showcase",
                "--phase", "coding",
                "--tier", "3",
                "--case", "standalone",
            ])
            self.assertEqual(code, 0)

            code_col, out_col = self._run_cli([
                "plan-wave",
                "--workspace", str(ws),
                "--wave-id", "w1",
                "--mode", "parallel",
                "--task", "t1:worker-a:src/Hero.tsx,src/styles.css",
                "--task", "t2:worker-b:src/Hero.tsx",
            ])
            self.assertEqual(code_col, 1)
            self.assertIn("PARALLEL_FILE_COLLISION", out_col)

            code_ok, _ = self._run_cli([
                "plan-wave",
                "--workspace", str(ws),
                "--wave-id", "w1",
                "--mode", "parallel",
                "--task", "t1:worker-a:src/Hero.tsx",
                "--task", "t2:worker-b:src/model.ts",
            ])
            self.assertEqual(code_ok, 0)

            long_summary = "\n".join(f"line {i}" for i in range(1, 25))
            code_rec, out_rec = self._run_cli([
                "record-task",
                "--workspace", str(ws),
                "--wave-id", "w1",
                "--task-id", "t1",
                "--status", "DONE",
                "--summary", long_summary,
            ])
            self.assertEqual(code_rec, 0)
            self.assertIn("lines=15", out_rec)

            # Closeout must fail before gates are PASSED
            code_fail, _ = self._run_cli(["verify-closeout", "--workspace", str(ws)])
            self.assertEqual(code_fail, 1)

            # v4: PASSED exige --report existente (evidência com SHA-256)
            # e closeout de codificação exige artefato registrado.
            (ws / "docs" / "ui-ux").mkdir(parents=True, exist_ok=True)
            (ws / "docs" / "ui-ux" / "UI_SPEC.md").write_text("# UI Spec\n", encoding="utf-8")
            for gate in ("ui_code_gate", "project_tests"):
                report = ws / f"{gate}-report.json"
                report.write_text('{"status": "PASSED"}\n', encoding="utf-8")
                g_code, _ = self._run_cli([
                    "set-gate", "--workspace", str(ws), "--gate", gate,
                    "--status", "PASSED", "--report", report.name,
                ])
                self.assertEqual(g_code, 0)

            code_pass, _ = self._run_cli(["verify-closeout", "--workspace", str(ws)])
            self.assertEqual(code_pass, 0)

            code_sum, _ = self._run_cli([
                "render-summary", "--workspace", str(ws), "--out", "docs/ui-ux/EXECUTIVE_SUMMARY.md",
            ])
            self.assertEqual(code_sum, 0)

            summary_path = ws / "docs" / "ui-ux" / "EXECUTIVE_SUMMARY.md"
            linter_report = ws / "ste.json"
            lint_code = ste_linter.main([
                "--file", str(summary_path),
                "--phase", "auto",
                "--lang", "auto",
                "--strict",
                "--report-path", str(linter_report),
                "--allow-outside-cwd",
            ])
            self.assertEqual(lint_code, 0, linter_report.read_text(encoding="utf-8"))

    def test_install_bmad_hooks_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "_bmad").mkdir(parents=True)
            (ws / "_bmad" / "config.toml").write_text("[core]\n", encoding="utf-8")

            c1, out1 = self._run_cli(["install-bmad-hooks", "--workspace", str(ws)])
            self.assertEqual(c1, 0)
            self.assertIn("rules=created", out1)
            self.assertIn("config=created", out1)

            c2, out2 = self._run_cli(["install-bmad-hooks", "--workspace", str(ws)])
            self.assertEqual(c2, 0)
            self.assertIn("rules=unchanged", out2)
            self.assertIn("config=unchanged", out2)


if __name__ == "__main__":
    unittest.main()
