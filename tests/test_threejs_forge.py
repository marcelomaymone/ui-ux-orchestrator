"""Testes automatizados do threejs_forge.py (probe, init-spec, validate e codegen)."""

from __future__ import annotations

import io
import json
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "ui-ux-orchestrator" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import threejs_forge  # noqa: E402
import ui_code_gate  # noqa: E402


class TestThreejsForge(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = threejs_forge.main(argv)
        out = buf.getvalue().strip()
        self.assertLessEqual(len(out.splitlines()), 10, f"stdout exceeded 10 lines:\n{out}")
        return code, out

    def test_probe_png_and_svg_stdlib(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            png_path = Path(tmp) / "ref.png"
            ihdr = b"IHDR" + struct.pack(">II", 1280, 720) + b"\x08\x06\x00\x00\x00"
            png_path.write_bytes(b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + ihdr + b"\x00\x00\x00\x00")
            c1, out1 = self._run_cli(["probe", "--image", str(png_path)])
            self.assertEqual(c1, 0)
            self.assertIn("size=1280x720", out1)

            svg_path = Path(tmp) / "ref.svg"
            svg_path.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 400"></svg>', encoding="utf-8")
            c2, out2 = self._run_cli(["probe", "--image", str(svg_path)])
            self.assertEqual(c2, 0)
            self.assertIn("size=600x400", out2)

    def test_init_validate_reject_bad_budget_and_codegen_passes_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "artifact.sculpt.json"
            ts_path = Path(tmp) / "createArtifactModel.ts"

            # v4: --out confinado ao cwd; tmp exige --allow-outside-cwd explícito
            c_init, _ = self._run_cli(["init-spec", "--name", "DemoArtifact", "--out", str(spec_path), "--allow-outside-cwd"])
            self.assertEqual(c_init, 0)

            c_val, _ = self._run_cli(["validate", "--spec", str(spec_path), "--strict"])
            self.assertEqual(c_val, 0)

            c_gen, _ = self._run_cli(["codegen", "--spec", str(spec_path), "--out", str(ts_path), "--allow-outside-cwd"])
            self.assertEqual(c_gen, 0)
            code_text = ts_path.read_text(encoding="utf-8")
            self.assertIn("dispose", code_text)
            self.assertIn("prefersReducedMotion", code_text)

            gate_report = Path(tmp) / "gate.json"
            g_code = ui_code_gate.main([
                "--path", str(ts_path),
                "--strict",
                "--report-path", str(gate_report),
                "--allow-outside-cwd",
            ])
            self.assertEqual(g_code, 0, gate_report.read_text(encoding="utf-8"))

            bad_spec = json.loads(spec_path.read_text(encoding="utf-8"))
            bad_spec["aria_label"] = ""
            bad_spec["parts"][0]["args"] = [1, 1, 1, 128]
            bad_path = Path(tmp) / "bad.sculpt.json"
            bad_path.write_text(json.dumps(bad_spec), encoding="utf-8")
            c_bad, out_bad = self._run_cli(["validate", "--spec", str(bad_path), "--strict"])
            self.assertEqual(c_bad, 1)
            self.assertIn("MISSING_ARIA_LABEL", out_bad)
            self.assertIn("SEGMENT_BUDGET_EXCEEDED", out_bad)


if __name__ == "__main__":
    unittest.main()
