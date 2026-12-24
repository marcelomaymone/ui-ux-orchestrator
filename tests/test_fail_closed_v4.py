"""Testes adversariais v4: cada fail-open da validação de 30/12/2026 deve falhar.

Cobre Fases 1-2 do plano: STE fail-closed, ui_code_gate, manifesto com
evidência, catálogo NO_MATCH/contraste, threejs_forge e exit codes unificados.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_ROOT = REPO_ROOT / "skills" / "ui-ux-orchestrator"
SCRIPTS_DIR = SKILL_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import design_catalog  # noqa: E402
import orchestrator_manifest  # noqa: E402
import ste_linter  # noqa: E402
import threejs_forge  # noqa: E402
import ui_code_gate  # noqa: E402
from ste_core.dictionary import DictionaryLoadError  # noqa: E402
from ste_core.rules import STELinter  # noqa: E402
from ui_code_gate import UICodeGate  # noqa: E402


def _run(func, argv):
    buf, err = io.StringIO(), io.StringIO()
    with redirect_stdout(buf), redirect_stderr(err):
        code = func(argv)
    return code, buf.getvalue(), err.getvalue()


class TestSTEFailClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pt = STELinter(mode="procedural", lang="pt-BR")

    def test_invalid_phase_typo_exit_3(self) -> None:
        for phase in ("banana", "ux-u1", "planing"):
            res = self.pt.lint_text("Texto curto.", strict=True, phase=phase)
            self.assertEqual(res["status"], "INVALID_PHASE", phase)
            self.assertEqual(res["exit_code"], 3, phase)

    def test_ui_aliases_and_spine_resolve(self) -> None:
        for phase, canonical in (
            ("ux-ui", "ux-ui"), ("design-system", "ux-ui"), ("ui-spec", "ux-ui"),
            ("planning", "planning"), ("ux-plan", "planning"),
            ("spine", "architecture"), ("stride", "architecture"),
        ):
            res = self.pt.lint_text("Texto curto.", strict=True, phase=phase)
            self.assertEqual(res["phase"], canonical, phase)
            self.assertNotEqual(res["exit_code"], 3, phase)

    def test_skipped_exit_4_never_0(self) -> None:
        res = self.pt.lint_text("Texto sem fase reconhecível.", strict=True, phase="auto")
        self.assertEqual((res["status"], res["exit_code"]), ("SKIPPED_OUT_OF_SCOPE", 4))
        res = self.pt.lint_text("export const x = 1;", strict=True, phase="auto",
                                file_path="src/Button.tsx")
        self.assertEqual(res["exit_code"], 4)

    def test_missing_dictionary_is_error(self) -> None:
        with self.assertRaises(DictionaryLoadError):
            STELinter(lang="pt-BR", dictionary_path="/nonexistent/dict.json")
        with tempfile.TemporaryDirectory() as tmp:
            code, _out, _err = _run(ste_linter.main, [
                "--text", "Texto.", "--dict", str(Path(tmp) / "nope.json"),
                "--report-path", str(Path(tmp) / "r.json"), "--allow-outside-cwd",
            ])
            self.assertEqual(code, 3)

    def test_removed_asd_dictionaries_not_loaded(self) -> None:
        dict_dir = SKILL_ROOT / "dictionaries"
        self.assertFalse((dict_dir / "ste-official-lexicon.json").exists())
        self.assertFalse((dict_dir / "ste-project-dictionary.json").exists())
        self.assertTrue((dict_dir / "ste-ui-ux-dictionary.json").exists())
        self.assertEqual(self.pt.bundle.status, "OK")
        self.assertIn("viewport", self.pt.bundle.approved_terms)

    def test_keyword_stuffing_and_negation_do_not_satisfy_omission(self) -> None:
        stuffed = (
            "# Plano\n\n```\nmarcos dependencias riscos criterios de aceite\n```\n\n"
            "Não há dependências. Não há riscos. Sem marcos definidos aqui.\n"
        )
        res = self.pt.lint_text(stuffed, strict=True, phase="planning",
                                file_path="docs/UX_PLAN.md")
        self.assertEqual(res["status"], "FAILED")
        self.assertTrue(any(v["rule"] == "PHASE_OMISSION" for v in res["violations"]))

    def test_redos_input_completes_fast(self) -> None:
        payload = "[a](" * 45000  # ~180 KB, caso da validação (>30s no clone v2.0)
        start = time.monotonic()
        res = self.pt.lint_text(payload, strict=True, phase="none")
        self.assertLess(time.monotonic() - start, 10.0)
        self.assertIn("exit_code", res)

    def test_defaults_are_auto_auto(self) -> None:
        parser = ste_linter.build_parser()
        args = parser.parse_args(["--text", "Texto."])
        self.assertEqual((args.phase, args.lang), ("auto", "auto"))

    def test_usage_error_exit_3(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            with redirect_stderr(io.StringIO()):
                ste_linter.build_parser().parse_args(["--lang", "fr-FR"])
        self.assertEqual(ctx.exception.code, 3)


class TestUICodeGateFailClosed(unittest.TestCase):
    def setUp(self) -> None:
        self.gate = UICodeGate()

    def _rules(self, filename: str, content: str) -> set[str]:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / filename
            p.write_text(content, encoding="utf-8")
            return {v["rule"] for v in self.gate.audit_file(p)}

    def test_zero_files_failed_exit_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = self.gate.audit_path(root, strict=True)
            self.assertEqual((payload["status"], payload["exit_code"],
                              payload["files_scanned"]), ("FAILED", 3, 0))
            (root / "notes.txt").write_text("eval(x)", encoding="utf-8")
            payload = self.gate.audit_path(root, strict=True)
            self.assertEqual(payload["exit_code"], 3)
            outside = root / "outside.tsx"
            outside.write_text("export const a = 1;", encoding="utf-8")
            link_dir = root / "only-link"
            link_dir.mkdir()
            (link_dir / "escape.tsx").symlink_to(outside)
            payload = self.gate.audit_path(link_dir, strict=True)
            self.assertEqual(payload["exit_code"], 3)

    def test_sanitizer_must_wrap_sink_expression(self) -> None:
        self.assertIn("STRIDE_XSS_SINK", self._rules(
            "a.ts", "const s = DOMPurify.sanitize(x);\nnode.innerHTML = s + y;\n"))
        self.assertIn("STRIDE_XSS_SINK", self._rules(
            "b.ts", "node.innerHTML = DOMPurify.sanitize(x) + y;\n"))
        self.assertIn("STRIDE_XSS_SINK", self._rules(
            "c.ts", "DOMPurify.sanitize(x);\nnode.innerHTML = y;\n"))
        self.assertNotIn("STRIDE_XSS_SINK", self._rules(
            "d.ts", "node.innerHTML = DOMPurify.sanitize(x);\n"))
        self.assertNotIn("STRIDE_XSS_SINK", self._rules(
            "e.ts", "const clean = DOMPurify.sanitize(x);\nnode.innerHTML = clean;\n"))
        self.assertIn("STRIDE_XSS_SINK", self._rules(
            "f.tsx", "export const A = () => <section dangerouslySetInnerHTML={{ __html: raw }} />;\n"))
        self.assertNotIn("STRIDE_XSS_SINK", self._rules(
            "g.tsx",
            "export const A = () => <section dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(raw) }} />;\n"))

    def test_inline_handler_entity_url_jsx_and_unquoted_attrs(self) -> None:
        self.assertIn("STRIDE_INLINE_HANDLER", self._rules(
            "a.html", '<img src="x.png" alt="x" onerror="alert(1)">'))
        self.assertIn("STRIDE_DANGEROUS_URL", self._rules(
            "b.html", '<a href="java&#115;cript:alert(1)">x</a>'))
        self.assertIn("STRIDE_DANGEROUS_URL", self._rules(
            "c.html", "<a href=javascript:alert(1)>x</a>"))
        self.assertIn("STRIDE_DANGEROUS_URL", self._rules(
            "d.tsx", 'export const A = () => <a href={"javascript:alert(1)"}>x</a>;'))
        self.assertIn("STRIDE_TABNABBING", self._rules(
            "e.tsx", 'export const A = () => <a href="https://x.example" target={"_blank"}>x</a>;'))
        self.assertNotIn("STRIDE_TABNABBING", self._rules(
            "f.tsx",
            'export const A = () => <a href="https://x.example" target={"_blank"} rel={"noopener noreferrer"}>x</a>;'))

    def test_token_in_storage_by_variable(self) -> None:
        self.assertIn("STRIDE_SENSITIVE_STORAGE", self._rules(
            "a.ts", "localStorage.setItem(k, token);"))
        self.assertIn("STRIDE_SENSITIVE_STORAGE", self._rules(
            "b.ts", "sessionStorage.setItem(key, authToken);"))
        self.assertIn("STRIDE_SENSITIVE_STORAGE", self._rules(
            "c.ts", "localStorage.setItem(apiKeyName, value);"))
        self.assertNotIn("STRIDE_SENSITIVE_STORAGE", self._rules(
            "d.ts", 'localStorage.setItem("theme", "dark");'))

    def test_string_literals_masked(self) -> None:
        rules = self._rules(
            "a.ts", 'const doc = "eval(1) <img src=x onerror=alert(1)> innerHTML";\nexport { doc };\n')
        self.assertNotIn("STRIDE_CODE_EXEC", rules)
        self.assertNotIn("STRIDE_INLINE_HANDLER", rules)
        self.assertNotIn("A11Y_IMG_MISSING_ALT", rules)

    def test_suppression_allowlist_justification_and_recording(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.ts"
            p.write_text(
                "// ui-gate-ignore: SOLID_ANY_TYPE -- adaptador legado tipado na fronteira\n"
                "const legacy: any = value;\n", encoding="utf-8")
            suppressions: list = []
            violations = self.gate.audit_file(p, suppressions_out=suppressions)
            self.assertNotIn("SOLID_ANY_TYPE", {v["rule"] for v in violations})
            self.assertEqual(len(suppressions), 1)
            self.assertEqual(suppressions[0]["rule"], "SOLID_ANY_TYPE")
        # justificativa de 1 caractere não suprime e é registrada como erro
        rules = self._rules("b.ts", "// ui-gate-ignore: SOLID_ANY_TYPE -- x\nconst v: any = y;\n")
        self.assertIn("SOLID_ANY_TYPE", rules)
        self.assertIn("UI_GATE_INVALID_SUPPRESSION", rules)
        # STRIDE não é suprimível
        rules = self._rules(
            "c.ts",
            "// ui-gate-ignore: STRIDE_CODE_EXEC -- justificativa longa o bastante\n"
            "eval(x);\n")
        self.assertIn("STRIDE_CODE_EXEC", rules)
        self.assertIn("UI_GATE_INVALID_SUPPRESSION", rules)

    def test_dtcg_by_content_not_filename(self) -> None:
        self.assertIn("DTCG_HARDCODED_COLOR", self._rules(
            "tokens.css", ".card { color: #123456; }\n"))
        self.assertNotIn("DTCG_HARDCODED_COLOR", self._rules(
            "card.css", ":root { --brand: #123456; }\n.card { color: var(--brand); }\n"))
        self.assertIn("DTCG_HARDCODED_COLOR", self._rules(
            "a.tsx", 'export const A = () => <div className="bg-[#123456]" />;\n'))
        self.assertIn("DTCG_HARDCODED_COLOR", self._rules(
            "b.ts", "const m = new THREE.MeshStandardMaterial({ color: 0x123456 });\n"))
        self.assertNotIn("DTCG_HARDCODED_COLOR", self._rules(
            "c.ts", "const COLOR_BRAND = 0x123456;\nconst m = { color: COLOR_BRAND };\n"))

    def test_touch_target_severities(self) -> None:
        self.assertIn("A11Y_TOUCH_TARGET", self._rules(
            "a.tsx", 'export const A = () => <button className="h-6 px-2">Ok</button>;'))
        self.assertIn("A11Y_TOUCH_TARGET", self._rules(
            "b.tsx", 'export const A = () => <button className="min-h-[24px]">Ok</button>;'))
        rules = self._rules(
            "c.tsx", 'export const A = () => <button className="h-8 px-3">Ok</button>;')
        self.assertIn("A11Y_TOUCH_TARGET_TOUCH", rules)
        self.assertNotIn("A11Y_TOUCH_TARGET", rules)
        self.assertNotIn("A11Y_TOUCH_TARGET_TOUCH", self._rules(
            "d.tsx", 'export const A = () => <button className="h-8 min-h-11 px-3">Ok</button>;'))
        self.assertIn("A11Y_TOUCH_TARGET_TOUCH", self._rules(
            "e.tsx", 'export const A = () => <button className="py-1 px-3">Ok</button>;'))
        self.assertIn("A11Y_SMALL_CHECKBOX", self._rules(
            "f.tsx",
            'export const A = () => <input type="checkbox" aria-label="x" className="h-4 w-4" />;'))


class TestManifestEvidence(unittest.TestCase):
    def _init(self, ws: Path, phase: str = "coding") -> None:
        code, _o, _e = _run(orchestrator_manifest.main, [
            "init", "--workspace", str(ws), "--feature", "feat",
            "--phase", phase, "--case", "standalone",
        ])
        self.assertEqual(code, 0)

    def test_set_gate_passed_requires_existing_report_and_records_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._init(ws)
            code, _o, err = _run(orchestrator_manifest.main, [
                "set-gate", "--workspace", str(ws), "--gate", "ui_code_gate",
                "--status", "PASSED",
            ])
            self.assertEqual(code, 3)
            self.assertIn("--report", err)
            code, _o, _e = _run(orchestrator_manifest.main, [
                "set-gate", "--workspace", str(ws), "--gate", "ui_code_gate",
                "--status", "PASSED", "--report", "missing.json",
            ])
            self.assertEqual(code, 3)
            report = ws / "gate.json"
            report.write_text('{"status": "PASSED"}\n', encoding="utf-8")
            code, _o, _e = _run(orchestrator_manifest.main, [
                "set-gate", "--workspace", str(ws), "--gate", "ui_code_gate",
                "--status", "PASSED", "--report", "gate.json",
            ])
            self.assertEqual(code, 0)
            state = json.loads(
                (ws / "docs/ui-ux/reviews/orchestration-state.json").read_text())
            evidence = state["gate_evidence"]["ui_code_gate"]
            self.assertEqual(evidence["report"], "gate.json")
            self.assertEqual(
                evidence["sha256"],
                hashlib.sha256(report.read_bytes()).hexdigest(),
            )
            self.assertEqual(state["skill_version"], "4.0.0")

    def test_closeout_refuses_zero_tasks_and_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._init(ws)
            for gate in ("ui_code_gate", "project_tests"):
                report = ws / f"{gate}.json"
                report.write_text("{}\n", encoding="utf-8")
                code, _o, _e = _run(orchestrator_manifest.main, [
                    "set-gate", "--workspace", str(ws), "--gate", gate,
                    "--status", "PASSED", "--report", report.name,
                ])
                self.assertEqual(code, 0)
            code, out, _e = _run(orchestrator_manifest.main, [
                "verify-closeout", "--workspace", str(ws)])
            self.assertEqual(code, 1)
            self.assertIn("tasks=0", out)
            self.assertIn("artifacts=0", out)

    def test_parallel_collision_normpath_casefold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._init(ws)
            code, out, _e = _run(orchestrator_manifest.main, [
                "plan-wave", "--workspace", str(ws), "--wave-id", "w1",
                "--mode", "parallel",
                "--task", "t1:a:./src/A.tsx",
                "--task", "t2:b:src/sub/../a.tsx",
            ])
            self.assertEqual(code, 1)
            self.assertIn("PARALLEL_FILE_COLLISION", out)


class TestCatalogFailClosed(unittest.TestCase):
    def test_no_match_exit_2_with_suggestions_and_no_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "DESIGN_SYSTEM.md"
            code, out, _e = _run(design_catalog.main, [
                "--query", "xyzzy inexistente",
                "--export-design-md", str(export), "--allow-outside-cwd",
            ])
            self.assertEqual(code, 2)
            self.assertIn("NO_MATCH", out)
            self.assertIn("sugestão abaixo do piso", out)
            self.assertFalse(export.exists())

    def test_contrast_pairs_counted_and_minimums_measured(self) -> None:
        code, out, _e = _run(design_catalog.main, ["--verify-contrast"])
        self.assertEqual(code, 0, out)
        verticals = design_catalog.load_catalog()["verticals"]
        stats = design_catalog.contrast_stats(verticals)
        # 12 verticais x 2 modos x (9 texto + 2 foco) contados, não estimados
        self.assertEqual(stats["pairs_checked"], 12 * 2 * 11)
        self.assertEqual(stats["border_pairs_checked"], 12 * 2 * 2)
        self.assertIn(f"pairs_checked={stats['pairs_checked']}", out)
        self.assertIn(f"min_text={stats['min_text']:.2f}:1", out)
        self.assertIn("border_subtle_min=", out)
        self.assertGreaterEqual(stats["min_text"], 4.5)
        self.assertGreaterEqual(stats["min_focus"], 3.0)
        self.assertLess(stats["min_border_subtle"], 3.0)  # medido, não escondido

    def test_source_date_per_vertical_and_no_hipaa(self) -> None:
        catalog = design_catalog.load_catalog()
        for vertical in catalog["verticals"]:
            self.assertTrue(vertical["source"])
            self.assertTrue(vertical["source_date"])
        raw = (SKILL_ROOT / "resources/ui-ux-catalog.json").read_text(encoding="utf-8")
        self.assertNotIn("HIPAA", raw)

    def test_flower_shop_not_luxury(self) -> None:
        verticals = design_catalog.load_catalog()["verticals"]
        top = design_catalog.score_verticals(
            verticals, query="loja de flores artesanais")[0][1]
        self.assertEqual(top["id"], "ecommerce-marketplace")


class TestForgeFailClosed(unittest.TestCase):
    def _spec(self) -> dict:
        return threejs_forge.build_default_spec("DemoArtifact")

    def test_nan_infinity_and_negatives_rejected(self) -> None:
        spec = self._spec()
        spec["parts"][0]["args"] = [float("nan"), -5, 0]
        errors, _w = threejs_forge.validate_spec(spec, strict=True)
        self.assertTrue(any("NON_FINITE" in e for e in errors), errors)
        self.assertTrue(any("NEGATIVE_MAGNITUDE" in e for e in errors), errors)

        spec = self._spec()
        spec["camera"]["distance"] = float("inf")
        spec["lights"][0]["intensity"] = -1
        errors, _w = threejs_forge.validate_spec(spec, strict=True)
        self.assertTrue(any("NON_FINITE" in e for e in errors), errors)
        self.assertTrue(any("NEGATIVE_MAGNITUDE" in e for e in errors), errors)

        # posição/spin negativos são coordenada/sentido: spec padrão passa
        errors, _w = threejs_forge.validate_spec(self._spec(), strict=True)
        self.assertEqual(errors, [])

    def test_codegen_refuses_nan_spec_via_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "bad.json"
            spec = self._spec()
            spec["parts"][0]["args"] = [float("nan"), 1, 1]
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            code, out, _e = _run(threejs_forge.main, [
                "validate", "--spec", str(spec_path), "--strict"])
            self.assertEqual(code, 1)
            self.assertIn("NON_FINITE", out)

    def test_out_confined_to_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "spec.json"
            cwd = os.getcwd()
            try:
                code, _o, err = _run(threejs_forge.main, [
                    "init-spec", "--name", "DemoArtifact", "--out", str(out_path)])
            finally:
                os.chdir(cwd)
            self.assertEqual(code, 3)
            self.assertIn("outside current working directory", err)
            self.assertFalse(out_path.exists())


class TestUnifiedExitCodesAndVersion(unittest.TestCase):
    def test_usage_errors_exit_3_in_all_scripts(self) -> None:
        for module in (ste_linter, ui_code_gate, orchestrator_manifest,
                       design_catalog, threejs_forge):
            with self.assertRaises(SystemExit) as ctx:
                with redirect_stderr(io.StringIO()):
                    module.build_parser().parse_args(["--definitely-invalid-flag"])
            self.assertEqual(ctx.exception.code, 3, module.__name__)

    def test_single_version_source(self) -> None:
        import _version
        self.assertEqual(_version.VERSION, "4.0.0")
        self.assertEqual(_version.BMAD_REQUIRED, "7.0.0")
        for module in (ste_linter, ui_code_gate, orchestrator_manifest,
                       design_catalog, threejs_forge):
            self.assertEqual(module.VERSION, "4.0.0", module.__name__)


if __name__ == "__main__":
    unittest.main()
