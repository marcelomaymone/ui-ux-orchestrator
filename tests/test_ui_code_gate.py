"""Testes automatizados do Quality Gate Estático Pós-Código (STRIDE, WCAG 2.2, CWV, DTCG e SOLID)."""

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
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "gate.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = ui_code_gate.main([
                    "--path",
                    str(SKILL_ROOT / "examples"),
                    "--strict",
                    "--report-path",
                    str(report),
                    "--allow-outside-cwd",
                ])
            self.assertEqual(code, 0, report.read_text(encoding="utf-8"))
            lines = buf.getvalue().strip().splitlines()
            self.assertLessEqual(len(lines), 10)


if __name__ == "__main__":
    unittest.main()
