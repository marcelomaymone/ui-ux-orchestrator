"""Testes automatizados do catálogo W3C DTCG e cálculo matemático de contraste WCAG 2.2."""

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

import design_catalog  # noqa: E402


class TestDesignCatalog(unittest.TestCase):
    def test_wcag_contrast_formula(self) -> None:
        self.assertAlmostEqual(design_catalog.contrast_ratio("#000000", "#FFFFFF"), 21.0, places=2)
        self.assertAlmostEqual(design_catalog.contrast_ratio("#FFFFFF", "#FFFFFF"), 1.0, places=2)

    def test_all_12_verticals_pass_wcag_22_aa(self) -> None:
        catalog = design_catalog.load_catalog()
        verticals = catalog["verticals"]
        self.assertEqual(len(verticals), 12)
        for vertical in verticals:
            failures = design_catalog.verify_vertical_contrasts(vertical)
            self.assertEqual(failures, [], f"WCAG failures in {vertical['id']}: {failures}")

    def test_domain_ranking_accuracy(self) -> None:
        verticals = design_catalog.load_catalog()["verticals"]
        fin_top = design_catalog.score_verticals(verticals, query="fintech tesouraria pix", archetype="DataGrid")[0][1]
        self.assertEqual(fin_top["id"], "fintech")

        ecom_top = design_catalog.score_verticals(verticals, query="cafe loja editorial pdp", archetype="Ecommerce")[0][1]
        self.assertEqual(ecom_top["id"], "ecommerce-luxury")

        lms_top = design_catalog.score_verticals(verticals, query="curso aula aluno quiz", archetype="LMS")[0][1]
        self.assertEqual(lms_top["id"], "edtech-lms")

    def test_dtcg_and_css_export_and_stdout_budget(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dtcg_file = Path(tmp) / "tokens.dtcg.json"
            css_file = Path(tmp) / "tokens.css"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = design_catalog.main([
                    "--id",
                    "saas-b2b",
                    "--export-dtcg",
                    str(dtcg_file),
                    "--export-css",
                    str(css_file),
                    "--allow-outside-cwd",
                ])
            self.assertEqual(code, 0)
            lines = buf.getvalue().strip().splitlines()
            self.assertLessEqual(len(lines), 10)

            dtcg_data = json.loads(dtcg_file.read_text(encoding="utf-8"))
            self.assertEqual(dtcg_data["color"]["light"]["action-primary"]["$type"], "color")
            css_text = css_file.read_text(encoding="utf-8")
            self.assertIn("prefers-reduced-motion: reduce", css_text)
            self.assertIn("color-scheme: light dark;", css_text)

    def test_export_design_md_dual_spec(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            md_file = Path(tmp) / "DESIGN_SYSTEM.md"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = design_catalog.main([
                    "--id",
                    "devtools-ai",
                    "--export-design-md",
                    str(md_file),
                    "--allow-outside-cwd",
                ])
            self.assertEqual(code, 0)
            self.assertLessEqual(len(buf.getvalue().strip().splitlines()), 10)
            text = md_file.read_text(encoding="utf-8")
            for key in ("colors:", "typography:", "rounded:", "spacing:", "components:", "{colors.action-primary}"):
                self.assertIn(key, text)


if __name__ == "__main__":
    unittest.main()
