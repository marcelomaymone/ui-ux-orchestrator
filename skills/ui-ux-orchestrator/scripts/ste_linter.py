#!/usr/bin/env python3
"""
Linter Determinístico ASD-STE100 Issue 9 (BMAD v7 Compliance).

Executa validação Tier 1 com parser de tabelas Markdown, allowlist técnica de '/',
regras de voz ativa/monoverbal/nominalização/fallback, governança de idioma,
gatilho de termos desconhecidos para Tier 2 e redirecionamento econômico de relatório.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
import unicodedata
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
from _version import VERSION  # noqa: E402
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


def _check_any_symlink_ancestor(report_path: Path) -> None:
    """Bloqueia ancestral symlink também fora do cwd (--allow-outside-cwd não libera symlink)."""
    for ancestor in report_path.parents:
        if str(ancestor) in (".", ""):
            break
        if ancestor.exists() and ancestor.is_symlink():
            raise ValueError(f"Symlink ancestor is not allowed in report path: {ancestor}")


def _is_ste_report(path: Path) -> bool:
    """Relatório STE atual tem marcador report_type; legado tem status+violations+summary."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    if data.get("report_type") == "ste-lint-report":
        return True
    return (
        isinstance(data.get("status"), str)
        and isinstance(data.get("violations"), list)
        and isinstance(data.get("summary"), dict)
        and "exit_code" in data
    )


def validate_report_path(report_path: Path, allow_outside_cwd: bool = False) -> Path:
    """Valida extensão .json, ausência de symlinks e confinamento do relatório ao workspace."""
    if report_path.suffix.lower() != ".json":
        raise ValueError(f"Report path must have a .json extension: {report_path}")
    if report_path.is_symlink():
        raise ValueError(f"Report path cannot be a symlink: {report_path}")

    _check_relative_ancestors(report_path)
    _check_any_symlink_ancestor(report_path)
    if report_path.exists():
        if report_path.is_dir():
            raise ValueError(f"Report path is a directory: {report_path}")
        if not _is_ste_report(report_path):
            raise ValueError(
                f"Refusing to overwrite existing JSON that is not an STE lint report: {report_path}"
            )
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
    """Escrita atômica: tmp no mesmo diretório + os.replace (sem arquivo parcial)."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(report_path.parent), prefix=".ste-report-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, report_path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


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


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # erro de uso = exit 3, não 2 (WARNING)
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    """Constrói o parser CLI para o linter ASD-STE100."""
    parser = _Parser(
        description=f"STE-inspired artifact linter ui-ux-orchestrator v{VERSION} (pt-BR perfil STE-inspired; eng-US lexical)",
        epilog=(
            "Exit codes: 0=LEXICAL_PASS (legacy PASSED) | 1=FAILED (errors, or warnings/unknown in --strict) | "
            "2=WARNING or LEXICAL_PASS_WITH_UNKNOWN_TERMS | 3=usage/input/dictionary/report error (incl. invalid phase, empty input) | "
            "4=SKIPPED_OUT_OF_SCOPE (only --phase auto without match or code file)"
        ),
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--file", "-f", help="Path to markdown/text file to lint")
    source.add_argument("--text", "-t", help="Raw text string to lint")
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
        default="auto",
        help="Target language governance: 'auto', 'eng-US', or 'pt-BR' (default: auto)",
    )
    parser.add_argument(
        "--phase",
        default="auto",
        help=(
            "BMAD pre-code phase gate: 'auto' (default), 'none' (legacy, sem gate de fase), or one of "
            + ", ".join(ALLOWED_PHASES)
            + " (pt-BR aliases supported)"
        ),
    )
    parser.add_argument("--dict", "-d", help="Path to ste-ui-ux-dictionary.json (default: dictionaries/ da Skill)")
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
    parser.add_argument(
        "--check-level",
        choices=["fast", "gate", "deep"],
        default="fast",
        help="fast=lexical (default); gate=+phase schema and --graph; deep=+semantic lint",
    )
    parser.add_argument("--graph", help="Directory of .md artifacts for cross-artifact ID graph (gate/deep)")
    return parser


def _read_input_content(
    args: argparse.Namespace,
    parser: argparse.ArgumentParser,
    max_bytes: int,
) -> str | None:
    content: str | None = None
    if args.file:
        file_path = Path(args.file)
        if file_path.is_dir():
            sys.stderr.write(f"Error: Input path is a directory: {args.file}\n")
            return None
        if not file_path.is_file():
            sys.stderr.write(f"Error: File not found: {args.file}\n")
            return None
        if file_path.stat().st_size > max_bytes:
            sys.stderr.write(f"Error: Input file exceeds maximum size of {max_bytes} bytes.\n")
            return None
        content = file_path.read_text(encoding="utf-8")
    elif args.text is not None:
        if len(args.text.encode("utf-8")) > max_bytes:
            sys.stderr.write(f"Error: Input text exceeds maximum size of {max_bytes} bytes.\n")
            return None
        content = str(args.text)
    elif not sys.stdin.isatty():
        chunks: list[str] = []
        total = 0
        while True:
            chunk = sys.stdin.read(65536)
            if not chunk:
                break
            total += len(chunk.encode("utf-8"))
            if total > max_bytes:
                sys.stderr.write(f"Error: Stdin input exceeds maximum size of {max_bytes} bytes.\n")
                return None
            chunks.append(chunk)
        content = "".join(chunks)
    else:
        parser.print_help(sys.stderr)
        return None

    content = unicodedata.normalize("NFC", content)
    if not content.strip():
        sys.stderr.write("Error: Empty input: nothing to lint.\n")
        return None
    return content

def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada CLI. Erros de uso/entrada/dicionário/relatório: exit 3 limpo, sem traceback."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        content = _read_input_content(args, parser, MAX_INPUT_BYTES)
        if content is None:
            return 3
        report_path = validate_report_path(
            Path(args.report_path),
            allow_outside_cwd=args.allow_outside_cwd,
        )
        if args.file and Path(args.file).resolve() == report_path:
            sys.stderr.write("Error: Report path must differ from input file.\n")
            return 3
        if args.graph and not Path(args.graph).is_dir():
            sys.stderr.write(f"Error: Graph directory not found: {args.graph}\n")
            return 3
        linter = STELinter(
            dictionary_path=args.dict, mode=args.mode, lang=args.lang,
            check_level=args.check_level, graph_dir=args.graph,
        )
        payload = linter.lint_text(content, strict=args.strict, phase=args.phase, file_path=args.file)
        write_report(report_path, payload)
    except (ValueError, OSError, UnicodeDecodeError, DictionaryLoadError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 3

    output = json.dumps(payload, indent=2, ensure_ascii=False) if args.json_output else format_compact_summary(payload, report_path)
    _safe_print(output)
    return int(payload["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
