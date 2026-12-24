#!/usr/bin/env python3
"""
Linter Determinístico ASD-STE100 Issue 9 para Artefatos Pré-Código da UI/UX Orchestrator
(Clonado e adaptado de marcelomaymone/bmad-ste-enforcer v2.0).

Executa validação Tier 1 com parser de tabelas Markdown, allowlist técnica de '/',
regras de voz ativa/monoverbal/nominalização/fallback, governança de idioma,
detecção de omissões de fase (Planejamento, Design System, UI-Spec e Arquitetura)
e redirecionamento econômico de relatório JSON com sumário <= 10 linhas no stdout.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path
from typing import Any

# Garantir que o diretório scripts/ esteja no sys.path quando executado diretamente como script
_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from ste_core.constants import (  # noqa: E402, F401
    ALLOWED_SLASH_PROTOCOLS_RE,
    COMMON_EN_STOPWORDS,
    DEFAULT_APPROVED_ADJECTIVES,
    DEFAULT_REPORT_PATH,
    EN_EXCLUSIVE_STOPWORDS,
    ENG_OMISSION_PATTERNS,
    FALLBACK_RE,
    FRACTION_OR_DATE_RE,
    FS_PATH_RE,
    INVALID_TYPE_CELL_VALUES,
    LIST_PREFIX_RE,
    MAX_INPUT_BYTES,
    MD_LINK_RE,
    MIME_RE,
    MULTI_ACTION_RE,
    NOMINALIZATION_RE,
    NUMBERED_STEP_RE,
    OPTIONAL_RE,
    PASSIVE_VOICE_RE,
    PT_LANGUAGE_STOPWORDS,
    PT_OMISSION_PATTERNS,
    TABLE_SEPARATOR_RE,
    TYPE_HEADER_NAMES,
    URL_RE,
    WORD_LIMITS,
)
from ste_core.dictionary import (  # noqa: E402, F401
    DictionaryBundle,
    DictionaryLoadError,
    load_dictionary_bundle,
    resolve_dictionary_path,
)
from ste_core.phases import ALLOWED_PHASES, PHASE_ALIASES  # noqa: E402, F401
from ste_core.rules import STELinter  # noqa: E402, F401
from ste_core.segments import (  # noqa: E402, F401
    LintSegment,
    extract_segments,
    mask_allowed_slash_tokens,
    strip_frontmatter_and_code_blocks,
    strip_inline_code,
)


def _check_relative_ancestors(report_path: Path) -> None:
    if report_path.is_absolute():
        return
    for ancestor in report_path.parents:
        if ancestor == Path("."):
            break
        if ancestor.exists() and ancestor.is_symlink():
            raise ValueError(f"Symlink ancestor is not allowed in report path: {ancestor}")


def _check_resolved_ancestors(resolved: Path, cwd_resolved: Path) -> None:
    if not resolved.is_relative_to(cwd_resolved):
        return
    cur = cwd_resolved
    for part in resolved.relative_to(cwd_resolved).parts[:-1]:
        cur = cur / part
        if cur.exists() and cur.is_symlink():
            raise ValueError(f"Symlink ancestor is not allowed in report path: {cur}")


def validate_report_path(report_path: Path, allow_outside_cwd: bool = False) -> Path:
    """Valida extensão .json, ausência de symlinks e confinamento do relatório ao workspace."""
    if report_path.suffix.lower() != ".json":
        raise ValueError(f"Report path must have a .json extension: {report_path}")
    if report_path.is_symlink():
        raise ValueError(f"Report path cannot be a symlink: {report_path}")

    _check_relative_ancestors(report_path)
    cwd_resolved = Path.cwd().resolve()
    resolved = report_path.resolve()
    if not allow_outside_cwd and not resolved.is_relative_to(cwd_resolved):
        raise ValueError(
            f"Report path '{report_path}' resolves outside current working directory. "
            "Use --allow-outside-cwd to override."
        )
    _check_resolved_ancestors(resolved, cwd_resolved)
    return resolved


def write_report(report_path: Path, payload: dict[str, Any]) -> None:
    """Grava o relatório JSON completo criando diretórios pais quando necessário."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def format_compact_summary(payload: dict[str, Any], report_path: Path) -> str:
    """Formata sumário compacto de até 10 linhas para stdout evitando despejo de JSON no chat."""
    s = payload["summary"]
    phase_label = payload.get("phase") or "legacy"
    rem = payload.get("remediation_summary", {})
    lines = [
        f"STE100 [{payload['status']}] phase={phase_label} mode={payload['mode']} lang={payload['lang']} exit={payload['exit_code']}",
    ]
    if payload["status"] == "SKIPPED_OUT_OF_SCOPE":
        lines.append(f"Scope: {payload.get('scope_reason', 'Out of BMAD pre-code scope.')}")
        lines.append(f"Report: {report_path.as_posix()}")
        return "\n".join(lines[:10])

    lines.append(
        f"Summary: errors={s['errors']} warnings={s['warnings']} unknown_terms={s['unknown_terms']} "
        f"auto_fix={rem.get('auto_fix_count', 0)} ask_user={rem.get('ask_user_count', 0)}"
    )
    lines.append(f"Report: {report_path.as_posix()}")
    for v in payload["violations"][:5]:
        action = v.get("remediation_action", "INFO")
        lines.append(f"- L{v['line']} [{v['severity']}/{action}] {v['rule']}: {v['message']}")
    if len(payload["violations"]) > 5:
        lines.append(f"... +{len(payload['violations']) - 5} more violations in report.")
    return "\n".join(lines[:10])


def _safe_print(text: str) -> None:
    with contextlib.suppress(AttributeError, io.UnsupportedOperation, OSError):
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        print(text)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", "utf-8") or "utf-8"
        print(text.encode(enc, errors="replace").decode(enc))


def build_parser() -> argparse.ArgumentParser:
    """Constrói o parser CLI para o linter ASD-STE100."""
    parser = argparse.ArgumentParser(description="ASD-STE100 Issue 9 Compliance Linter (BMAD v7)")
    parser.add_argument("--file", "-f", help="Path to markdown/text file to lint")
    parser.add_argument("--text", "-t", help="Raw text string to lint")
    parser.add_argument(
        "--mode",
        "-m",
        choices=["procedural", "descriptive"],
        default="procedural",
        help="Text mode: 'procedural' or 'descriptive'",
    )
    parser.add_argument(
        "--lang",
        choices=["auto", "eng-US", "pt-BR"],
        default="eng-US",
        help="Target language governance: 'auto', 'eng-US', or 'pt-BR' (default: eng-US)",
    )
    parser.add_argument(
        "--phase",
        default="none",
        help=(
            "BMAD pre-code phase gate: 'none' (legacy), 'auto', or one of "
            + ", ".join(ALLOWED_PHASES)
            + " (pt-BR aliases supported)"
        ),
    )
    parser.add_argument("--dict", "-d", help="Path to ste-project-dictionary.json")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as exit code 1 (FAILED)")
    parser.add_argument(
        "--report-path",
        default=DEFAULT_REPORT_PATH,
        help=f"Output path for full JSON report (default: {DEFAULT_REPORT_PATH})",
    )
    parser.add_argument(
        "--allow-outside-cwd",
        action="store_true",
        help="Allow writing the JSON report outside the current working directory",
    )
    parser.add_argument("--json-output", action="store_true", help="Print full JSON payload to stdout")
    return parser


def _read_input_content(
    args: argparse.Namespace,
    parser: argparse.ArgumentParser,
    max_bytes: int,
) -> str | None:
    if args.file:
        file_path = Path(args.file)
        if not file_path.is_file():
            sys.stderr.write(f"Error: File not found: {args.file}\n")
            return None
        if file_path.stat().st_size > max_bytes:
            sys.stderr.write(f"Error: Input file exceeds maximum size of {max_bytes} bytes.\n")
            return None
        return file_path.read_text(encoding="utf-8")

    if args.text is not None:
        if len(args.text.encode("utf-8")) > max_bytes:
            sys.stderr.write(f"Error: Input text exceeds maximum size of {max_bytes} bytes.\n")
            return None
        return str(args.text)

    if not sys.stdin.isatty():
        content = sys.stdin.read()
        if not content.strip():
            sys.stderr.write("Error: Empty input received from stdin.\n")
            return None
        if len(content.encode("utf-8")) > max_bytes:
            sys.stderr.write(f"Error: Stdin input exceeds maximum size of {max_bytes} bytes.\n")
            return None
        return content

    parser.print_help(sys.stderr)
    return None


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada CLI do linter ASD-STE100."""
    parser = build_parser()
    args = parser.parse_args(argv)

    content = _read_input_content(args, parser, MAX_INPUT_BYTES)
    if content is None:
        return 3

    try:
        report_path = validate_report_path(
            Path(args.report_path),
            allow_outside_cwd=args.allow_outside_cwd,
        )
        linter = STELinter(dictionary_path=args.dict, mode=args.mode, lang=args.lang)
    except (ValueError, OSError, DictionaryLoadError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 3

    payload = linter.lint_text(content, strict=args.strict, phase=args.phase, file_path=args.file)
    write_report(report_path, payload)

    output = json.dumps(payload, indent=2, ensure_ascii=False) if args.json_output else format_compact_summary(payload, report_path)
    _safe_print(output)
    return int(payload["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
