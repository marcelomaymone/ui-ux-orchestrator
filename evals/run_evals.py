#!/usr/bin/env python3
"""Adversarial evals: known fail-open inputs must fail; good inputs pass.
Prints false-PASS / false-alarm counts. Exit 1 if any false-PASS."""
import subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "skills/ui-ux-orchestrator/scripts"

def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60).returncode

CASES = []  # (name, expect_pass, fn(tmp)->rc)
def case(name, expect_pass):
    def deco(fn): CASES.append((name, expect_pass, fn)); return fn
    return deco

@case("ste-empty-file", False)
def _(t):
    (t/"a.md").write_text(""); return run([sys.executable,str(S/"ste_linter.py"),"--file","a.md","--phase","auto","--lang","auto","--strict"],t)
@case("ste-phase-typo", False)
def _(t):
    (t/"a.md").write_text("# Titulo\n\nTexto simples e direto para o usuario final.\n")
    return run([sys.executable,str(S/"ste_linter.py"),"--file","a.md","--phase","planejamentoo","--strict"],t)
@case("ste-missing-dict", False)
def _(t):
    (t/"a.md").write_text("---\nphase: planning\n---\n# Plano\n\n## Dependencias\n\nNenhuma dependencia externa.\n\n## Riscos\n\nRisco baixo.\n\n## Criterios\n\nCriterio claro.\n")
    return run([sys.executable,str(S/"ste_linter.py"),"--file","a.md","--phase","auto","--lang","auto","--strict","--dict","naoexiste.json"],t)
@case("code-gate-empty-dir", False)
def _(t):
    (t/"empty").mkdir(); return run([sys.executable,str(S/"ui_code_gate.py"),"--path","empty","--strict"],t)
@case("catalog-no-match", False)
def _(t):
    return run([sys.executable,str(S/"design_catalog.py"),"--query","xyzzy inexistente qqq"],t)
@case("catalog-match", True)
def _(t):
    return run([sys.executable,str(S/"design_catalog.py"),"--query","fintech tesouraria"],t)
@case("bmad-absent-is-warning", False)
def _(t):
    return run([sys.executable,str(S/"bmad_detect.py"),"--workspace","."],t)

def main():
    false_pass = false_alarm = 0
    for name, expect_pass, fn in CASES:
        with tempfile.TemporaryDirectory() as d:
            try: rc = fn(Path(d))
            except Exception as e: rc = f"ERR {e}"
        passed = rc == 0
        ok = passed == expect_pass
        if not ok and passed: false_pass += 1
        if not ok and not passed: false_alarm += 1
        print(f"eval {name}: rc={rc} expect_pass={expect_pass} {'OK' if ok else 'MISMATCH'}")
    print(f"EVALS total={len(CASES)} false_pass={false_pass} false_alarm={false_alarm}")
    return 1 if false_pass else 0

if __name__ == "__main__":
    raise SystemExit(main())
