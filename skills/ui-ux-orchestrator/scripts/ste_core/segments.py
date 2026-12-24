"""Extração e normalização de segmentos Markdown para auditoria ASD-STE100."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ste_core.constants import (
    ALLOWED_SLASH_PROTOCOLS_RE,
    FRACTION_OR_DATE_RE,
    FS_PATH_RE,
    INVALID_TYPE_CELL_VALUES,
    LIST_PREFIX_RE,
    MD_LINK_RE,
    MIME_RE,
    NUMBERED_STEP_RE,
    TABLE_SEPARATOR_RE,
    TYPE_HEADER_NAMES,
    URL_RE,
)


@dataclass(frozen=True)
class LintSegment:
    """Unidade textual extraída com linha original e contexto estrutural."""

    line: int
    context: str
    text: str
    is_table_header: bool = False


def _preserve_newlines(match: re.Match[str]) -> str:
    """Substitui blocos removidos por quebras de linha equivalentes para manter line_no exato."""
    return "\n" * match.group(0).count("\n")


def strip_frontmatter_and_code_blocks(text: str) -> str:
    """Remove frontmatter YAML e blocos de código cercados preservando a contagem exata de linhas."""
    cleaned = re.sub(r"\A---\r?\n[\s\S]*?\r?\n---(?:\r?\n|$)", _preserve_newlines, text)
    cleaned = re.sub(r"```[\s\S]*?```", _preserve_newlines, cleaned)
    return cleaned


def strip_inline_code(text: str) -> str:
    """Remove trechos de código inline para evitar falsos positivos em variáveis, chaves e comandos."""
    return re.sub(r"`[^`]+`", " ", text)


def _strip_markdown_links(text: str) -> str:
    """Substitui links [label](url) pelo rótulo para contagem lexical precisa."""
    return MD_LINK_RE.sub(r"\1", text)


def mask_allowed_slash_tokens(text: str) -> str:
    """Mascara URLs, caminhos, MIME types, protocolos homologados e datas antes de checar '/'."""
    masked = URL_RE.sub(" ", text)
    masked = MIME_RE.sub(" ", masked)
    masked = ALLOWED_SLASH_PROTOCOLS_RE.sub(" ", masked)
    masked = FS_PATH_RE.sub(" ", masked)
    masked = FRACTION_OR_DATE_RE.sub(" ", masked)
    return masked


def _split_table_cells(line_str: str) -> list[str]:
    stripped = line_str.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _flush_buffer(
    buffer: list[str],
    start_line: int,
    context: str,
    out: list[LintSegment],
) -> None:
    if not buffer:
        return
    full_text = " ".join(buffer).strip()
    if full_text:
        out.append(LintSegment(line=start_line, context=context, text=full_text))
    buffer.clear()


def _extract_type_col_indices(cells: list[str]) -> list[int]:
    return [
        col_idx
        for col_idx, cell in enumerate(cells)
        if re.sub(r"[*_`]", "", cell).strip().lower() in TYPE_HEADER_NAMES
    ]


def _record_table_row(
    line_no: int,
    cells: list[str],
    type_col_indices: list[int],
    table_rows: list[tuple[int, str]],
    table_type_issues: list[tuple[int, str]],
) -> None:
    row_joined = " ".join(c for c in cells if c)
    if row_joined:
        table_rows.append((line_no, row_joined))
    for col_idx in type_col_indices:
        raw_cell = cells[col_idx].strip() if col_idx < len(cells) else ""
        normalized_cell = re.sub(r"[`*_]", "", raw_cell).strip().lower()
        if normalized_cell in INVALID_TYPE_CELL_VALUES:
            table_type_issues.append((line_no, raw_cell or "empty"))


def _append_table_segments(
    line_no: int,
    cells: list[str],
    is_header: bool,
    segments: list[LintSegment],
) -> None:
    for cell in cells:
        if not cell:
            continue
        if is_header:
            segments.append(LintSegment(line=line_no, context="table", text=cell, is_table_header=True))
            continue
        for part in re.split(r"(?<=[.!?])\s+", cell):
            part_s = part.strip()
            if part_s:
                segments.append(LintSegment(line=line_no, context="table", text=part_s, is_table_header=False))


def _process_table_line(
    idx: int,
    line_no: int,
    line_str: str,
    lines: list[str],
    type_col_indices: list[int],
    segments: list[LintSegment],
    table_rows: list[tuple[int, str]],
    table_type_issues: list[tuple[int, str]],
) -> list[int]:
    if TABLE_SEPARATOR_RE.match(line_str):
        return type_col_indices

    is_header = idx + 1 < len(lines) and bool(TABLE_SEPARATOR_RE.match(lines[idx + 1].strip()))
    cells = _split_table_cells(line_str)
    if is_header:
        updated_indices = _extract_type_col_indices(cells)
    else:
        updated_indices = type_col_indices
        _record_table_row(line_no, cells, updated_indices, table_rows, table_type_issues)

    _append_table_segments(line_no, cells, is_header, segments)
    return updated_indices


def _append_prose_part(
    i: int,
    part_s: str,
    total_parts: int,
    line_no: int,
    line_context: str,
    buffer: list[str],
    buffer_start_line: int,
    buffer_context: str,
    segments: list[LintSegment],
) -> tuple[int, str]:
    if i == 0 and buffer:
        buffer.append(part_s)
        # Só encerrar a sentença acumulada quando houver pontuação terminal ou múltiplas sentenças na linha
        if total_parts > 1 or part_s.endswith((".", "!", "?")):
            _flush_buffer(buffer, buffer_start_line, buffer_context, segments)
        return buffer_start_line, buffer_context

    if i < total_parts - 1 or part_s.endswith((".", "!", "?")):
        segments.append(LintSegment(line=line_no, context=line_context, text=part_s))
        return buffer_start_line, buffer_context

    buffer.append(part_s)
    return line_no, line_context


def _process_prose_line(
    line_no: int,
    line_str: str,
    buffer: list[str],
    buffer_start_line: int,
    buffer_context: str,
    segments: list[LintSegment],
) -> tuple[int, str]:
    is_step = bool(NUMBERED_STEP_RE.match(line_str))
    # Sempre descarregar o buffer ao iniciar item de lista (-, * ou numerado) para não fundir itens
    if LIST_PREFIX_RE.match(line_str):
        _flush_buffer(buffer, buffer_start_line, buffer_context, segments)
    line_context = "step" if is_step else "prose"

    stripped_line = LIST_PREFIX_RE.sub("", line_str)
    parts = re.split(r"(?<=[.!?])\s+", stripped_line)

    for i, part in enumerate(parts):
        part_s = part.strip()
        if part_s:
            buffer_start_line, buffer_context = _append_prose_part(
                i, part_s, len(parts), line_no, line_context,
                buffer, buffer_start_line, buffer_context, segments,
            )

    return buffer_start_line, buffer_context


def extract_segments(text: str) -> tuple[list[LintSegment], list[tuple[int, str]], list[tuple[int, str]]]:
    """
    Extrai segmentos de prosa, passos numerados e células de tabelas Markdown.

    Retorna:
        (segments, table_rows, table_type_issues) onde table_rows guarda (line_no, row_text)
        para validação de fallback e table_type_issues guarda (line_no, token) de tipos ausentes/inválidos.
    """
    lines = strip_frontmatter_and_code_blocks(text).splitlines()
    segments: list[LintSegment] = []
    table_rows: list[tuple[int, str]] = []
    table_type_issues: list[tuple[int, str]] = []

    buffer: list[str] = []
    buffer_start_line = 1
    buffer_context = "prose"
    type_col_indices: list[int] = []

    for idx, raw_line in enumerate(lines):
        line_no = idx + 1
        line_str = raw_line.strip()

        if not line_str or line_str.startswith("#"):
            _flush_buffer(buffer, buffer_start_line, buffer_context, segments)
            type_col_indices = []
        elif line_str.startswith("|"):
            _flush_buffer(buffer, buffer_start_line, buffer_context, segments)
            type_col_indices = _process_table_line(
                idx, line_no, line_str, lines, type_col_indices, segments, table_rows, table_type_issues
            )
        else:
            type_col_indices = []
            buffer_start_line, buffer_context = _process_prose_line(
                line_no, line_str, buffer, buffer_start_line, buffer_context, segments
            )

    _flush_buffer(buffer, buffer_start_line, buffer_context, segments)
    return segments, table_rows, table_type_issues
