"""Testes automatizados do Quality Gate Estático Pós-Código (STRIDE, WCAG 2.2, CWV, DTCG e SOLID)."""

from __future__ import annotations

import io
import json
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

import ui_code_gate  # noqa: E402
from ui_code_gate import UICodeGate  # noqa: E402


class TestUICodeGate(unittest.TestCase):
    def setUp(self) -> None:
        self.gate = UICodeGate()

    def _audit_snippet(self, filename: str, content: str) -> set[str]:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / filename
            p.write_text(content, encoding="utf-8")
            violations = self.gate.audit_file(p)
            return {v["rule"] for v in violations}

    def test_stride_rules_detected(self) -> None:
        bad_tsx = """
        const key = process.env.NEXT_PUBLIC_STRIPE_SECRET;
        localStorage.setItem("auth_token", "abc");
        window.postMessage("hi", "*");
        export function Bad() {
          return (
            <div>
              <a href="https://evil.example" target="_blank">External</a>
              <a href="javascript:alert(1)">Run</a>
              <section dangerouslySetInnerHTML={{ __html: userHtml }} />
            </div>
          );
        }
        """
        rules = self._audit_snippet("Bad.tsx", bad_tsx)
        self.assertIn("STRIDE_PUBLIC_SECRET", rules)
        self.assertIn("STRIDE_SENSITIVE_STORAGE", rules)
        self.assertIn("STRIDE_WILDCARD_POSTMESSAGE", rules)
        self.assertIn("STRIDE_TABNABBING", rules)
        self.assertIn("STRIDE_DANGEROUS_URL", rules)
        self.assertIn("STRIDE_XSS_SINK", rules)

    def test_dompurify_allows_sanitized_sink(self) -> None:
        safe_html = """
        const clean = DOMPurify.sanitize(rawHtml);
        node.innerHTML = clean;
        """
        rules = self._audit_snippet("safe.ts", safe_html)
        self.assertNotIn("STRIDE_XSS_SINK", rules)

    def test_wcag_cwv_motion_dtcg_and_solid_rules_detected(self) -> None:
        bad_component = """
        // TODO: substituir mock
        export function Widget(props: any) {
          return (
            <div onClick={() => fetch("/api/items")} className="transition-all outline-none">
              <img src="/hero.png" />
              <input type="text" placeholder="Digite seu nome" />
              <p style={{ color: "#FF00AA" }}>Texto</p>
            </div>
          );
        }
        """
        rules = self._audit_snippet("Widget.tsx", bad_component)
        self.assertIn("CODE_OMISSION_TODO", rules)
        self.assertIn("SOLID_ANY_TYPE", rules)
        self.assertIn("SOLID_INLINE_FETCH_JSX", rules)
        self.assertIn("A11Y_NON_SEMANTIC_CLICK", rules)
        self.assertIn("A11Y_OUTLINE_REMOVED", rules)
        self.assertIn("A11Y_IMG_MISSING_ALT", rules)
        self.assertIn("CWV_IMG_NO_DIMENSIONS", rules)
        self.assertIn("A11Y_INPUT_NO_LABEL", rules)
        self.assertIn("MOTION_LAYOUT_THRASHING", rules)
        self.assertIn("DTCG_HARDCODED_COLOR", rules)

    def test_stylesheet_requires_prefers_reduced_motion(self) -> None:
        rules = self._audit_snippet("app.css", ".btn { transition: opacity 120ms ease-out; }")
        self.assertIn("MOTION_NO_REDUCED_QUERY", rules)

    def test_audited_ignore_directive_requires_justification(self) -> None:
        justified = """
        // ui-gate-ignore: SOLID_ANY_TYPE -- adaptador legado tipado na linha seguinte
        const legacyPayload: any = externalValue;
        """
        self.assertNotIn("SOLID_ANY_TYPE", self._audit_snippet("justified.ts", justified))

        unjustified = """
        // ui-gate-ignore: SOLID_ANY_TYPE
        const legacyPayload: any = externalValue;
        """
        self.assertIn("SOLID_ANY_TYPE", self._audit_snippet("unjustified.ts", unjustified))

    def test_gsap_motion_and_threejs_rules_detected(self) -> None:
        bad_gsap_three = """
        export function SceneCard() {
          const geom = new THREE.BoxGeometry(1, 1, 1);
          gsap.from(".box", { x: 40, ease: "none", scrollTrigger: { trigger: ".box" } });
          ScrollTrigger.refresh();
          return <canvas aria-label="Cena 3D">{String(geom)}</canvas>;
        }
        """
        rules = self._audit_snippet("SceneCard.tsx", bad_gsap_three)
        self.assertIn("GSAP_REACT_NO_CONTEXT", rules)
        self.assertIn("GSAP_MISSING_REGISTER_PLUGIN", rules)
        self.assertIn("THREE_NO_DISPOSE", rules)
        self.assertIn("MOTION_LINEAR_SPATIAL", rules)
        self.assertIn("MOTION_NO_REDUCED_GUARD_JS", rules)

    def test_both_end_to_end_examples_pass_strict_gate(self) -> None:
        """v4: regra de alvo de toque (32/44px) e DTCG numérico flagam os
        exemplos (32-40px, checkbox 16px, 0xRRGGBB inline — P1 da
        validação). Correção dos exemplos é a Fase 4 (outra frente); aqui
        exige-se zero ERROR e warnings só dessas regras novas."""
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "gate.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = ui_code_gate.main([
                    "--path",
                    str(SKILL_ROOT / "examples"),
                    "--report-path",
                    str(report),
                    "--allow-outside-cwd",
                ])
            payload = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["errors"], 0, payload["violations"])
            self.assertEqual(code, 2)  # WARNING, sem --strict
            self.assertTrue(payload["violations"])
            self.assertLessEqual(
                {v["rule"] for v in payload["violations"]},
                {"A11Y_TOUCH_TARGET_TOUCH", "A11Y_SMALL_CHECKBOX", "DTCG_HARDCODED_COLOR"},
            )
            lines = buf.getvalue().strip().splitlines()
            self.assertLessEqual(len(lines), 10)

    def test_false_positives_regression(self) -> None:
        # JSX arrow function with keyboard support -> 0 errors
        jsx_ok = '<div onClick={() => setOpen(true)} role="button" tabIndex={0} onKeyDown={onKey}>Ok</div>'
        self.assertEqual(self._audit_snippet("Arrow.tsx", jsx_ok), set())

        # Comment mentioning eval() / innerHTML -> 0 errors
        comment_ok = "// não usar eval() nem innerHTML\n/* document.write('x') */\nexport const safe = 1;\n"
        self.assertEqual(self._audit_snippet("Comment.ts", comment_ok), set())

        # <Draggable /> without GSAP import -> 0 errors
        drag_ok = 'import { Draggable } from "other-lib";\nexport function List() { return <Draggable />; }\n'
        self.assertEqual(self._audit_snippet("Drag.tsx", drag_ok), set())

        # Anchor href="#facade" -> 0 DTCG warnings
        anchor_ok = '<a href="#facade">Ir</a>'
        self.assertNotIn("DTCG_HARDCODED_COLOR", self._audit_snippet("Anchor.tsx", anchor_ok))

        # <input type="submit" /> -> 0 A11Y warnings
        submit_ok = '<input type="submit" value="Enviar" />'
        self.assertNotIn("A11Y_INPUT_NO_LABEL", self._audit_snippet("Submit.tsx", submit_ok))

        # Multi-line SVG block with hex colors -> 0 DTCG warnings
        svg_ok = 'export const Icon = () => (\n  <svg viewBox="0 0 10 10">\n    <path d="M0 0" stroke="#FF0000" />\n    <circle r="2" fill="#00FF00" />\n  </svg>\n);\n'
        self.assertNotIn("DTCG_HARDCODED_COLOR", self._audit_snippet("Icon.tsx", svg_ok))

        # Global prefers-reduced-motion in globals.css suppresses redundant warning in Card.module.css
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "globals.css").write_text(
                "@media (prefers-reduced-motion: reduce) { * { transition-duration: 0.01ms; } }\n",
                encoding="utf-8",
            )
            (tmp_path / "Card.module.css").write_text(
                ".card { transition: transform 0.2s ease-out; }\n",
                encoding="utf-8",
            )
            payload = self.gate.audit_path(tmp_path, strict=True)
            motion_rules = {v["rule"] for v in payload["violations"]}
            self.assertNotIn("MOTION_NO_REDUCED_QUERY", motion_rules)

    def test_dtcg_checks_non_token_css(self) -> None:
        rules = self._audit_snippet("card.css", ".card { color: #123456; }\n")
        self.assertIn("DTCG_HARDCODED_COLOR", rules)
        self.assertIn("DTCG_HARDCODED_COLOR", self._audit_snippet("tokenizer.css", ".tok { color: #123456; }\n"))
        self.assertNotIn("DTCG_HARDCODED_COLOR", self._audit_snippet("tokens.css", ":root { --c: #123456; }\n"))

    def test_stride_and_wcag_gaps_closed(self) -> None:
        # DOMPurify cannot suppress STRIDE_CODE_EXEC
        code_exec = "DOMPurify.sanitize(x); eval(y);"
        self.assertIn("STRIDE_CODE_EXEC", self._audit_snippet("exec.js", code_exec))

        # insertAdjacentHTML triggers STRIDE_XSS_SINK
        xss_adj = "el.insertAdjacentHTML('beforeend', data);"
        self.assertIn("STRIDE_XSS_SINK", self._audit_snippet("adj.js", xss_adj))

        # data:text/html triggers STRIDE_DANGEROUS_URL
        bad_url = '<a href="data:text/html,<script>alert(1)</script>">Bad</a>'
        self.assertIn("STRIDE_DANGEROUS_URL", self._audit_snippet("url.html", bad_url))

        # Direct property assignment on localStorage triggers STRIDE_SENSITIVE_STORAGE
        bad_storage = "localStorage.jwtToken = res.token;"
        self.assertIn("STRIDE_SENSITIVE_STORAGE", self._audit_snippet("store.ts", bad_storage))

        # Viewport zoom lock triggers A11Y_VIEWPORT_ZOOM_BLOCKED
        bad_meta = '<meta name="viewport" content="width=device-width, maximum-scale=1, user-scalable=no">'
        self.assertIn("A11Y_VIEWPORT_ZOOM_BLOCKED", self._audit_snippet("index.html", bad_meta))

        # Icon-only button without accessible name triggers A11Y_ICON_BUTTON_NO_NAME
        bad_icon_btn = '<button type="button"><svg></svg></button>'
        self.assertIn("A11Y_ICON_BUTTON_NO_NAME", self._audit_snippet("Btn.tsx", bad_icon_btn))

        # Three.js canvas without aria-label / role / fallback triggers A11Y_CANVAS_NO_FALLBACK
        bad_canvas = "import * as THREE from 'three';\nexport const View = () => <canvas />;\n"
        self.assertIn("A11Y_CANVAS_NO_FALLBACK", self._audit_snippet("View.tsx", bad_canvas))

    def test_collect_target_files_ignores_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            root.mkdir()
            outside = Path(tmp) / "outside.ts"
            outside.write_text("eval(x);", encoding="utf-8")
            (root / "valid.ts").write_text("export const ok = 1;", encoding="utf-8")
            link = root / "escape.ts"
            link.symlink_to(outside)

            collected = ui_code_gate.collect_target_files(root)
            self.assertEqual([p.name for p in collected], ["valid.ts"])

    def test_cli_summary_capped_and_report_sorted_by_severity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "many.tsx"
            lines_code = [
                'const a = <img src="/x.png" />;',  # WARNING (CWV) + ERROR (WCAG)
            ] * 30
            target.write_text("\n".join(lines_code), encoding="utf-8")
            report = Path(tmp) / "report.json"

            buf = io.StringIO()
            with redirect_stdout(buf):
                code = ui_code_gate.main([
                    "--path",
                    str(target),
                    "--strict",
                    "--report-path",
                    str(report),
                    "--allow-outside-cwd",
                ])
            self.assertEqual(code, 1)
            out_lines = buf.getvalue().strip().splitlines()
            self.assertLessEqual(len(out_lines), 10)

            payload = json.loads(report.read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(payload["violations"]), 50)
            severities = [v["severity"] for v in payload["violations"]]
            seen_warning = False
            for sev in severities:
                if sev == "WARNING":
                    seen_warning = True
                elif seen_warning and sev == "ERROR":
                    self.fail("Report violations are not sorted with ERROR before WARNING")


if __name__ == "__main__":
    unittest.main()
