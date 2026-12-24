#!/usr/bin/env python3
"""
Manifesto de orquestração ui-ux-orchestrator (BMAD ou standalone).

Gate PASSED exige evidência: --report <caminho> existente dentro do workspace,
com SHA-256 gravado no manifesto. Closeout recusa zero tarefas/artefatos.
100% Python 3.10+ stdlib. Saída de stdout <= 10 linhas.

Exit codes (unificados): 0=ok | 1=FAILED (colisão/closeout) | 2=WARNING (n/a)
3=uso/IO | 4=SKIPPED (n/a; reservado ao STE).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _version import BMAD_REQUIRED, VERSION  # noqa: E402

DEFAULT_STATE_REL = "docs/ui-ux/reviews/orchestration-state.json"
DEFAULT_SUMMARY_REL = "docs/ui-ux/EXECUTIVE_SUMMARY.md"
VALID_TASK_STATUSES: frozenset[str] = frozenset({
    "DONE", "DONE_WITH_CONCERNS", "NEEDS_CONTEXT", "BLOCKED", "PENDING",
})
VALID_GATE_VALUES: frozenset[str] = frozenset({
    "PASSED", "FAILED", "PENDING", "NOT_APPLICABLE_STATIC",
})

BMAD_RULES_BLOCK_START = f"# BEGIN ui-ux-orchestrator v{VERSION} hooks"
BMAD_RULES_BLOCK_END = f"# END ui-ux-orchestrator v{VERSION} hooks"
BMAD_CONFIG_BLOCK_START = f"# BEGIN ui-ux-orchestrator v{VERSION} config"
BMAD_CONFIG_BLOCK_END = f"# END ui-ux-orchestrator v{VERSION} config"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_resolve_under(workspace: Path, rel_or_abs: str) -> Path:
    ws = workspace.resolve()
    candidate = Path(rel_or_abs)
    resolved = candidate.resolve() if candidate.is_absolute() else (ws / candidate).resolve()
    if resolved.is_symlink() or (candidate.exists() and candidate.is_symlink()):
        raise ValueError(f"Symlink path not allowed: {rel_or_abs}")
    if not resolved.is_relative_to(ws):
        raise ValueError(f"Path resolves outside workspace: {rel_or_abs}")
    return resolved


def _load_state(state_path: Path) -> dict[str, Any]:
    if not state_path.exists():
        raise ValueError(f"Manifest not found: {state_path}")
    data = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "waves" not in data:
        raise ValueError(f"Invalid manifest schema: {state_path}")
    return data


def _save_state(state_path: Path, data: dict[str, Any]) -> None:
    data["updated_at"] = _utc_now()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _detect_bmad_environment(workspace: Path) -> dict[str, Any]:
    ws = workspace.resolve()
    bmad_config = ws / "_bmad" / "config.toml"
    has_bmad_dir = bmad_config.exists()

    skills_found: list[str] = []
    home_bmad_skills = Path.home() / ".gemini" / "config" / "plugins" / "bmad" / "skills"
    for name in ("bmad-agent-ux-designer", "bmad-agent-architect", "bmad-agent-pm", "bmad-brainstorming"):
        if (home_bmad_skills / name / "SKILL.md").exists():
            skills_found.append(name)

    mode = "bmad" if has_bmad_dir else "standalone"

    prd_candidates = list(ws.glob("*prd*.md")) + list(ws.glob("docs/*prd*.md")) + list(ws.glob("_bmad-output/**/prd*.md"))
    ideas_candidates = list(ws.glob("*ideas*.md")) + list(ws.glob("docs/*ideas*.md")) + list(ws.glob("_bmad-output/**/ideas*.md"))
    design_sys = (ws / "docs" / "DESIGN_SYSTEM.md").exists() or (ws / "DESIGN_SYSTEM.md").exists()
    ui_spec = (ws / "docs" / "ui-ux" / "UI_SPEC.md").exists()

    suggested_phase = "coding" if (design_sys and ui_spec) else "planning"
    recommendation = (
        "BMAD detected: use planning handoffs to Sally and Winston after pre-code gates."
        if mode == "bmad"
        else "Tip: install BMAD (/bmad setup) to unlock Sally, Winston, and brainstorming handoffs; continuing standalone."
    )

    return {
        "case": mode,
        "has_bmad_config": has_bmad_dir,
        "bmad_skills_detected": skills_found,
        "has_prd": len(prd_candidates) > 0,
        "has_brainstorming_ideas": len(ideas_candidates) > 0,
        "has_design_system": design_sys,
        "has_ui_spec": ui_spec,
        "suggested_phase": suggested_phase,
        "recommendation": recommendation,
    }


def _normalize_target_files(raw: list[str]) -> list[str]:
    items: list[str] = []
    for entry in raw:
        for part in entry.split(","):
            cleaned = part.strip().replace("\\", "/")
            if cleaned:
                cleaned = os.path.normpath(cleaned).replace(os.sep, "/")
            if cleaned and cleaned != "." and cleaned not in items:
                items.append(cleaned)
    return items


def _collision_key(path: str) -> str:
    """Chave de colisão: normpath + casefold (./src/A.tsx == src/sub/../a.tsx)."""
    return os.path.normpath(path.replace("\\", "/")).casefold()


def _check_parallel_collisions(tasks: list[dict[str, Any]]) -> list[str]:
    seen: dict[str, str] = {}
    collisions: list[str] = []
    for task in tasks:
        tid = task["id"]
        for path in task.get("target_files", []):
            key = _collision_key(path)
            if key in seen and seen[key] != tid:
                collisions.append(f"{path} ({seen[key]} vs {tid})")
            else:
                seen[key] = tid
    return collisions


def _truncate_summary_lines(text: str, max_lines: int = 15) -> list[str]:
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    return lines[:max_lines]


def _render_ste_summary(state: dict[str, Any]) -> str:
    env_case = state.get("case", "standalone")
    phase = state.get("phase", "planning")
    status = state.get("status", "in_progress")
    gates = state.get("gates", {})
    handoffs = state.get("handoff_targets", [])
    waves = state.get("waves", [])

    lines = [
        "---",
        "artifact_type: executive-summary",
        "phase: planning",
        "lang: pt-BR",
        "ste_mode: descriptive",
        f"orchestration_case: {env_case}",
        f"orchestration_status: {status}",
        f"version: {VERSION}",
        "---",
        "",
        f"# Resumo Executivo de Orquestração (`{state.get('feature', 'interface')}`)",
        "",
        f"> Síntese consolidada pela `ui-ux-orchestrator` no modo `{env_case}` para a fase `{phase}`.",
        "",
        "## 1. Estado dos Gates Obrigatórios",
        "",
        "| Gate | Status | Critério |",
        "| :--- | :---: | :--- |",
        f"| **STE Linter** | `{gates.get('ste_linter', 'PENDING')}` | Artefatos Markdown sem erros nem avisos. |",
        f"| **STRIDE** | `{gates.get('stride', 'PENDING')}` | Fronteiras seguras e sanitização declarada. |",
        f"| **SOLID** | `{gates.get('solid', 'PENDING')}` | Contratos tipados sem `any` nem acoplamento. |",
        f"| **WCAG 2.2 AA** | `{gates.get('wcag', 'PENDING')}` | Contraste >= 4.5:1 e foco por teclado. |",
        f"| **UI Code Gate** | `{gates.get('ui_code_gate', 'PENDING')}` | Auditoria estática de código, GSAP e WebGL. |",
        f"| **Testes do Projeto** | `{gates.get('project_tests', 'PENDING')}` | Suíte unitária ou E2E validada antes do fechamento. |",
        "",
        "Evidência dos gates PASSED (relatório e SHA-256 registrados no manifesto):",
        *(
            [
                f"- `{name}`: `{ev.get('report', 'sem evidência')}` sha256 `{str(ev.get('sha256', ''))[:16]}...`"
                for name, ev in sorted(state.get("gate_evidence", {}).items())
            ]
            or ["- nenhum gate PASSED com evidência registrada."]
        ),
        "",
        "## 2. Destino e Handoff",
        "",
    ]

    if env_case == "bmad" and handoffs:
        targets = ", ".join(f"`{h}`" for h in handoffs)
        lines.append(f"- **Caso 1 (BMAD):** Handoff validado para {targets}.")
    elif env_case == "bmad":
        lines.append("- **Caso 1 (BMAD):** Artefatos prontos para consumo pelos agentes BMAD.")
    else:
        lines.append("- **Caso 2 (Standalone):** Artefatos entregues diretamente ao usuário.")
        lines.append("- **Recomendação:** Instale o BMAD (`/bmad setup`) para integrar Sally e Winston.")

    lines.extend([
        "",
        "## 3. Objetivos, Marcos e Ondas Executadas",
        "",
        "| Onda | Modo | Tarefa | Status |",
        "| :--- | :---: | :--- | :---: |",
    ])
    if waves:
        for w in waves[:8]:
            for t in w.get("tasks", [])[:6]:
                lines.append(f"| `{w['id']}` | `{w['mode']}` | `{t['id']}` | `{t['status']}` |")
    else:
        lines.append("| `none` | `sequential` | `inline` | `PENDING` |")

    lines.extend([
        "",
        "## 4. Dependências, Riscos e Critério de Saída",
        "",
        "- **Dependências:** `DESIGN_SYSTEM.md`, `UI_SPEC.md` e scripts Python stdlib validados.",
        "- **Riscos e Mitigações:** mitigar regressões de layout, contraste ou WebGL com `ui_code_gate.py --strict` e testes.",
        f"- **Status Final:** `{status}`.",
        "- Todos os registros de tarefas respeitam o limite de 15 linhas por subagente.",
    ])

    return "\n".join(lines[:60]) + "\n"


_LEGACY_MARKERS = (
    ("# BEGIN ui-ux-orchestrator v3.1.0 hooks", "# END ui-ux-orchestrator v3.1.0 hooks"),
    ("# BEGIN ui-ux-orchestrator v3.1.0 config", "# END ui-ux-orchestrator v3.1.0 config"),
)


def _upsert_managed_block(path: Path, start_marker: str, end_marker: str, block_body: str) -> str:
    wrapped = f"{start_marker}\n{block_body.rstrip()}\n{end_marker}\n"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(wrapped, encoding="utf-8")
        return "created"
    existing = path.read_text(encoding="utf-8")
    for legacy_start, legacy_end in _LEGACY_MARKERS:
        if legacy_start in existing and legacy_end in existing and legacy_start != start_marker:
            before, rest = existing.split(legacy_start, 1)
            _, after = rest.split(legacy_end, 1)
            existing = before.rstrip() + ("\n\n" if before.strip() else "") + after.lstrip("\n")
    if start_marker in existing and end_marker in existing:
        before, rest = existing.split(start_marker, 1)
        _, after = rest.split(end_marker, 1)
        updated = before.rstrip() + ("\n\n" if before.strip() else "") + wrapped + after.lstrip("\n")
        if updated == existing:
            return "unchanged"
        path.write_text(updated, encoding="utf-8")
        return "updated"
    updated = existing.rstrip() + ("\n\n" if existing.strip() else "") + wrapped
    path.write_text(updated, encoding="utf-8")
    return "appended"


def _install_bmad_hooks(workspace: Path) -> dict[str, str]:
    ws = workspace.resolve()
    bmad_custom = ws / "_bmad" / "custom"
    if not (ws / "_bmad" / "config.toml").exists():
        raise ValueError("BMAD is not initialized in this workspace (_bmad/config.toml missing).")

    rules_body = """[[rules]]
id = "uiux-post-prd-handoff"
match = "bmad-agent-pm"

[rules.agent]
persistent_facts = [
  "After completing a PRD or epic brief with a web UI surface, recommend running ui-ux-orchestrator to produce validated STE, STRIDE, SOLID, and Dual-Spec DESIGN_SYSTEM.md artifacts before UX and Architecture."
]

[[rules]]
id = "uiux-sally-dual-spec"
match = "bmad-agent-ux-designer"

[rules.agent]
persistent_facts = [
  "When docs/DESIGN_SYSTEM.md or docs/ui-ux/UX_PLAN.md exist, read them first as the Dual-Spec visual SSOT validated by ui-ux-orchestrator before authoring extra design tokens."
]

[[rules]]
id = "uiux-winston-ui-spec"
match = "bmad-agent-architect"

[rules.agent]
persistent_facts = [
  "When docs/ui-ux/UI_SPEC.md or docs/ui-ux/EXECUTIVE_SUMMARY.md exist, consume their STRIDE boundaries, SOLID contracts, and WebGL/GSAP budgets before defining arch-spine or arch-epic."
]
"""

    config_body = """[modules.core-tools]
design_system = "{project-root}/docs/DESIGN_SYSTEM.md"
"""

    rules_status = _upsert_managed_block(
        bmad_custom / "rules.toml",
        BMAD_RULES_BLOCK_START,
        BMAD_RULES_BLOCK_END,
        rules_body,
    )
    config_status = _upsert_managed_block(
        bmad_custom / "config.toml",
        BMAD_CONFIG_BLOCK_START,
        BMAD_CONFIG_BLOCK_END,
        config_body,
    )
    return {
        "rules_toml": rules_status,
        "config_toml": config_status,
    }


def _cmd_detect_env(args: argparse.Namespace) -> int:
    info = _detect_bmad_environment(Path(args.workspace))
    if args.json_output:
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return 0
    lines = [
        f"ORCHESTRATOR_ENV [CASE={info['case'].upper()}] suggested_phase={info['suggested_phase']}",
        f"BMAD: config={info['has_bmad_config']} skills={','.join(info['bmad_skills_detected']) or 'none'}",
        f"Artifacts: prd={info['has_prd']} ideas={info['has_brainstorming_ideas']} design_system={info['has_design_system']} ui_spec={info['has_ui_spec']}",
        f"Note: {info['recommendation']}",
    ]
    print("\n".join(lines[:10]))
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    ws = Path(args.workspace).resolve()
    state_path = _safe_resolve_under(ws, args.state_path)
    env = _detect_bmad_environment(ws)
    chosen_case = args.case if args.case != "auto" else env["case"]
    handoffs = [h.strip() for h in args.handoff.split(",") if h.strip()] if args.handoff else []
    if chosen_case == "bmad" and not handoffs and args.phase == "planning":
        handoffs = ["bmad-agent-ux-designer", "bmad-agent-architect"]

    state: dict[str, Any] = {
        "schema_version": VERSION,
        "skill_version": VERSION,
        "bmad_required": BMAD_REQUIRED,
        "feature": args.feature,
        "case": chosen_case,
        "phase": args.phase,
        "tier": args.tier,
        "subagent_policy": args.subagent_policy,
        "status": "in_progress",
        "created_at": _utc_now(),
        "updated_at": _utc_now(),
        "handoff_targets": handoffs,
        "gates": {
            "ste_linter": "PENDING",
            "stride": "PENDING",
            "solid": "PENDING",
            "wcag": "PENDING",
            "ui_code_gate": "PENDING",
            "project_tests": "PENDING",
        },
        "gate_evidence": {},
        "artifacts": [],
        "waves": [],
    }
    _save_state(state_path, state)
    print(f"ORCHESTRATOR_INIT [PASSED] case={chosen_case} phase={args.phase} tier={args.tier}")
    print(f"State: {state_path.relative_to(ws).as_posix()}")
    print(f"Handoff: {','.join(handoffs) or 'direct-to-user'}")
    return 0


def _cmd_plan_wave(args: argparse.Namespace) -> int:
    ws = Path(args.workspace).resolve()
    state_path = _safe_resolve_under(ws, args.state_path)
    state = _load_state(state_path)

    parsed_tasks: list[dict[str, Any]] = []
    for raw_spec in args.task:
        # Formato: task_id:owner:file1,file2
        parts = raw_spec.split(":", 2)
        if len(parts) < 2:
            raise ValueError(f"Invalid --task format '{raw_spec}'. Expected id:owner[:file1,file2].")
        tid = parts[0].strip()
        owner = parts[1].strip()
        tfiles = _normalize_target_files([parts[2]]) if len(parts) == 3 else []
        parsed_tasks.append({
            "id": tid,
            "owner": owner,
            "target_files": tfiles,
            "status": "PENDING",
            "summary_lines": [],
        })

    if args.mode == "parallel":
        collisions = _check_parallel_collisions(parsed_tasks)
        if collisions:
            print(f"ORCHESTRATOR_WAVE [FAILED] reason=PARALLEL_FILE_COLLISION wave={args.wave_id}")
            for col in collisions[:5]:
                print(f"- {col}")
            return 1

    wave = {
        "id": args.wave_id,
        "mode": args.mode,
        "created_at": _utc_now(),
        "tasks": parsed_tasks,
    }
    state["waves"] = [w for w in state["waves"] if w["id"] != args.wave_id]
    state["waves"].append(wave)
    _save_state(state_path, state)
    print(f"ORCHESTRATOR_WAVE [PASSED] wave={args.wave_id} mode={args.mode} tasks={len(parsed_tasks)}")
    return 0


def _cmd_record_task(args: argparse.Namespace) -> int:
    ws = Path(args.workspace).resolve()
    state_path = _safe_resolve_under(ws, args.state_path)
    state = _load_state(state_path)

    status = args.status.upper()
    if status not in VALID_TASK_STATUSES:
        raise ValueError(f"Invalid task status '{status}'. Allowed: {sorted(VALID_TASK_STATUSES)}")

    summary_lines = _truncate_summary_lines(args.summary, max_lines=15)
    found = False
    for wave in state["waves"]:
        if args.wave_id and wave["id"] != args.wave_id:
            continue
        for task in wave.get("tasks", []):
            if task["id"] == args.task_id:
                task["status"] = status
                task["summary_lines"] = summary_lines
                task["recorded_at"] = _utc_now()
                found = True
                break
        if found:
            break

    if not found:
        raise ValueError(f"Task '{args.task_id}' not found in manifest.")

    _save_state(state_path, state)
    print(f"ORCHESTRATOR_TASK [RECORDED] task={args.task_id} status={status} lines={len(summary_lines)}")
    return 0


def _cmd_set_gate(args: argparse.Namespace) -> int:
    ws = Path(args.workspace).resolve()
    state_path = _safe_resolve_under(ws, args.state_path)
    state = _load_state(state_path)

    gate_name = args.gate.strip().lower()
    value = args.status.upper()
    if gate_name not in state["gates"]:
        raise ValueError(f"Unknown gate '{gate_name}'. Allowed: {sorted(state['gates'].keys())}")
    if value not in VALID_GATE_VALUES:
        raise ValueError(f"Invalid gate status '{value}'. Allowed: {sorted(VALID_GATE_VALUES)}")

    if value == "PASSED":
        # Evidência, não autodeclaração: relatório existente + SHA-256.
        if not args.report:
            raise ValueError(
                f"set-gate {gate_name} PASSED exige --report <caminho> com a saída do gate."
            )
        report_path = _safe_resolve_under(ws, args.report)
        if not report_path.is_file():
            raise ValueError(f"Gate report not found: {args.report}")
        digest = hashlib.sha256(report_path.read_bytes()).hexdigest()
        state.setdefault("gate_evidence", {})[gate_name] = {
            "report": report_path.relative_to(ws).as_posix(),
            "sha256": digest,
            "recorded_at": _utc_now(),
        }
        state["gates"][gate_name] = value
        _save_state(state_path, state)
        print(f"ORCHESTRATOR_GATE [UPDATED] gate={gate_name} status={value} sha256={digest[:16]}...")
        return 0

    state["gates"][gate_name] = value
    state.get("gate_evidence", {}).pop(gate_name, None)
    _save_state(state_path, state)
    print(f"ORCHESTRATOR_GATE [UPDATED] gate={gate_name} status={value}")
    return 0


def _cmd_record_artifact(args: argparse.Namespace) -> int:
    ws = Path(args.workspace).resolve()
    state_path = _safe_resolve_under(ws, args.state_path)
    state = _load_state(state_path)
    artifact_path = _safe_resolve_under(ws, args.path)
    if not artifact_path.is_file():
        raise ValueError(f"Artifact not found: {args.path}")
    rel = artifact_path.relative_to(ws).as_posix()
    artifacts = state.setdefault("artifacts", [])
    if rel not in artifacts:
        artifacts.append(rel)
    _save_state(state_path, state)
    print(f"ORCHESTRATOR_ARTIFACT [RECORDED] path={rel} total={len(artifacts)}")
    return 0


def _cmd_verify_closeout(args: argparse.Namespace) -> int:
    ws = Path(args.workspace).resolve()
    state_path = _safe_resolve_under(ws, args.state_path)
    state = _load_state(state_path)
    gates = state["gates"]
    phase = state.get("phase", "planning")

    missing: list[str] = []
    if phase == "planning":
        for req in ("ste_linter", "stride", "solid"):
            if gates.get(req) != "PASSED":
                missing.append(f"{req}={gates.get(req)}")
    else:
        if gates.get("ui_code_gate") != "PASSED":
            missing.append(f"ui_code_gate={gates.get('ui_code_gate')}")
        if gates.get("project_tests") not in ("PASSED", "NOT_APPLICABLE_STATIC"):
            missing.append(f"project_tests={gates.get('project_tests')}")

    # Fail-closed: closeout sem trabalho registrado não fecha.
    total_tasks = sum(len(w.get("tasks", [])) for w in state.get("waves", []))
    artifact_files = [
        p for p in (
            "docs/ui-ux/UI_SPEC.md", "docs/ui-ux/DESIGN_SYSTEM.md",
            "docs/ui-ux/UX_PLAN.md", "docs/ui-ux/EXECUTIVE_SUMMARY.md",
            "docs/DESIGN_SYSTEM.md", "DESIGN_SYSTEM.md",
        ) if (ws / p).is_file()
    ]
    declared_artifacts = state.get("artifacts", [])
    if total_tasks == 0:
        missing.append("tasks=0 (nenhuma tarefa registrada)")
    if phase == "coding" and not artifact_files and not declared_artifacts:
        missing.append("artifacts=0 (nenhum artefato de planejamento no workspace)")
    # Gate PASSED sem evidência (manifesto legado/adulterado) não fecha.
    for gate_name, gate_value in gates.items():
        if gate_value == "PASSED" and gate_name not in state.get("gate_evidence", {}):
            missing.append(f"{gate_name}=PASSED sem evidência (relatório+sha256)")

    blocked_tasks: list[str] = []
    for w in state.get("waves", []):
        for t in w.get("tasks", []):
            if t.get("status") in ("BLOCKED", "NEEDS_CONTEXT"):
                blocked_tasks.append(f"{t['id']}={t['status']}")

    if missing or blocked_tasks:
        print(f"ORCHESTRATOR_CLOSEOUT [FAILED] phase={phase} missing={len(missing)} blocked={len(blocked_tasks)}")
        if missing:
            print("Missing gates: " + ", ".join(missing))
        if blocked_tasks:
            print("Blocked tasks: " + ", ".join(blocked_tasks[:5]))
        return 1

    state["status"] = "completed"
    _save_state(state_path, state)
    print(f"ORCHESTRATOR_CLOSEOUT [PASSED] case={state['case']} phase={phase} status=completed")
    return 0


def _cmd_render_summary(args: argparse.Namespace) -> int:
    ws = Path(args.workspace).resolve()
    state_path = _safe_resolve_under(ws, args.state_path)
    out_path = _safe_resolve_under(ws, args.out)
    state = _load_state(state_path)
    md = _render_ste_summary(state)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    print(f"ORCHESTRATOR_SUMMARY [PASSED] out={out_path.relative_to(ws).as_posix()} lines={len(md.splitlines())}")
    return 0


def _cmd_install_bmad_hooks(args: argparse.Namespace) -> int:
    result = _install_bmad_hooks(Path(args.workspace))
    print(f"ORCHESTRATOR_HOOKS [PASSED] rules={result['rules_toml']} config={result['config_toml']}")
    return 0


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # erro de uso = exit 3
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        description=f"Orchestrator manifest ui-ux-orchestrator v{VERSION} (BMAD >= {BMAD_REQUIRED} ou standalone)",
        epilog="Exit codes: 0=ok | 1=FAILED (colisão/closeout) | 2=WARNING (n/a) | 3=uso/IO | 4=SKIPPED (n/a)",
    )
    sub = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)

    p_det = sub.add_parser("detect-env", help="Detect BMAD installation, artifacts, and suggested phase")
    p_det.add_argument("--workspace", default=".")
    p_det.add_argument("--json-output", action="store_true")
    p_det.set_defaults(func=_cmd_detect_env)

    p_init = sub.add_parser("init", help="Initialize orchestration-state.json")
    p_init.add_argument("--workspace", default=".")
    p_init.add_argument("--state-path", default=DEFAULT_STATE_REL)
    p_init.add_argument("--feature", required=True)
    p_init.add_argument("--phase", choices=["planning", "coding"], required=True)
    p_init.add_argument("--tier", choices=["1", "2", "3"], default="2")
    p_init.add_argument("--case", choices=["auto", "bmad", "standalone"], default="auto")
    p_init.add_argument("--subagent-policy", choices=["ask", "enabled", "disabled"], default="ask")
    p_init.add_argument("--handoff", default="")
    p_init.set_defaults(func=_cmd_init)

    p_wave = sub.add_parser("plan-wave", help="Register a parallel or sequential wave with collision checks")
    p_wave.add_argument("--workspace", default=".")
    p_wave.add_argument("--state-path", default=DEFAULT_STATE_REL)
    p_wave.add_argument("--wave-id", required=True)
    p_wave.add_argument("--mode", choices=["parallel", "sequential"], required=True)
    p_wave.add_argument("--task", action="append", required=True, help="Task spec id:owner[:file1,file2]")
    p_wave.set_defaults(func=_cmd_plan_wave)

    p_rec = sub.add_parser("record-task", help="Record bounded subagent outcome (<= 15 lines)")
    p_rec.add_argument("--workspace", default=".")
    p_rec.add_argument("--state-path", default=DEFAULT_STATE_REL)
    p_rec.add_argument("--wave-id", default="")
    p_rec.add_argument("--task-id", required=True)
    p_rec.add_argument("--status", required=True)
    p_rec.add_argument("--summary", required=True)
    p_rec.set_defaults(func=_cmd_record_task)

    p_gate = sub.add_parser("set-gate", help="Record gate status in manifest")
    p_gate.add_argument("--workspace", default=".")
    p_gate.add_argument("--state-path", default=DEFAULT_STATE_REL)
    p_gate.add_argument("--gate", required=True)
    p_gate.add_argument("--status", required=True)
    p_gate.add_argument("--report", default="", help="Relatório do gate (obrigatório para PASSED)")
    p_gate.set_defaults(func=_cmd_set_gate)

    p_art = sub.add_parser("record-artifact", help="Register a produced artifact path in the manifest")
    p_art.add_argument("--workspace", default=".")
    p_art.add_argument("--state-path", default=DEFAULT_STATE_REL)
    p_art.add_argument("--path", required=True)
    p_art.set_defaults(func=_cmd_record_artifact)

    p_close = sub.add_parser("verify-closeout", help="Verify mandatory closeout gates before completion")
    p_close.add_argument("--workspace", default=".")
    p_close.add_argument("--state-path", default=DEFAULT_STATE_REL)
    p_close.set_defaults(func=_cmd_verify_closeout)

    p_sum = sub.add_parser("render-summary", help="Render STE-strict EXECUTIVE_SUMMARY.md from manifest")
    p_sum.add_argument("--workspace", default=".")
    p_sum.add_argument("--state-path", default=DEFAULT_STATE_REL)
    p_sum.add_argument("--out", default=DEFAULT_SUMMARY_REL)
    p_sum.set_defaults(func=_cmd_render_summary)

    p_hooks = sub.add_parser("install-bmad-hooks", help="Idempotently install _bmad/custom/rules.toml and config.toml")
    p_hooks.add_argument("--workspace", default=".")
    p_hooks.set_defaults(func=_cmd_install_bmad_hooks)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 3


if __name__ == "__main__":
    sys.exit(main())
