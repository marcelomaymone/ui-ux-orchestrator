"""Camadas L1/L2/L3 mínimas: schema por fase (gate), grafo entre artefatos (gate)
e lint semântico verificável (deep). Determinístico, somente stdlib.

- fast: comportamento lexical atual (regras STE + omissão por seção).
- gate: fast + schema estrutural da fase + grafo (--graph) quando informado.
- deep: gate + lint semântico (modal fraco, AC incompleto, métrica sem unidade,
  open_question estruturada permitida no lugar de TBD/pendente).
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

from ste_core.phases import (
    PHASE_REQUIREMENTS,
    extract_frontmatter_metadata,
    extract_section_headings,
    normalize_phase_name,
)
from ste_core.segments import strip_frontmatter_and_code_blocks

CHECK_LEVELS = ("fast", "gate", "deep")

_ID_RE = re.compile(r"\b(FR|RF|NFR|RNF|AC|EPIC|STORY|US)-(\d+)\b", re.IGNORECASE)
_DEF_LINE_RE = re.compile(
    r"^\s{0,3}(?:#{1,6}\s+|[-*]\s+)?(?:\*\*)?(FR|RF|NFR|RNF|AC|EPIC|STORY|US)-(\d+)\b",
    re.IGNORECASE,
)
_MODAL_STRONG_RE = re.compile(r"\b(must|shall|devera|deverá|deverao|deverão)\b", re.IGNORECASE)
_MODAL_WEAK_RE = re.compile(r"\b(deve|devem|pode|podem|should|may|might)\b", re.IGNORECASE)
_REQ_LINE_RE = re.compile(r"\b(?:FR|RF|NFR|RNF)-\d+\b|requisito|requirement", re.IGNORECASE)
_METRIC_WORD_RE = re.compile(
    r"\b(latency|latencia|latência|response time|tempo de resposta|throughput|"
    r"availability|disponibilidade|error rate|taxa de erro|duration|duracao|duração)\b",
    re.IGNORECASE,
)
_NUMBER_RE = re.compile(r"\b\d+(?:[.,]\d+)?\b")
_UNIT_RE = re.compile(
    r"\b(ms|s|sec|seconds?|segundos?|min|minutos?|h|hours?|horas?|%|mb|gb|kb|tb|"
    r"req/s|rps|tps|users?|usuarios?|usuários?|dias?|days?|px)\b",
    re.IGNORECASE,
)
_AC_MARKER_RE = re.compile(r"\b(?:AC-\d+|acceptance criteria|criterios? de aceite|critérios? de aceite)\b", re.IGNORECASE)
_GIVEN_RE = re.compile(r"\b(given|dado(?:\s+que)?)\b", re.IGNORECASE)
_WHEN_RE = re.compile(r"\b(when|quando)\b", re.IGNORECASE)
_THEN_RE = re.compile(r"\b(then|entao|então)\b", re.IGNORECASE)
_OPEN_QUESTION_RE = re.compile(r"open_question\s*[:{]", re.IGNORECASE)

_FRONTMATTER_STATUS = frozenset({"draft", "review", "approved", "rascunho", "revisao", "revisão", "aprovado"})


def _v(line: int, rule: str, severity: str, token: str, message: str, suggestion: str) -> dict[str, Any]:
    return {
        "line": line, "context": "level", "rule": rule, "severity": severity,
        "token": token, "message": message, "suggestion": suggestion,
    }


def _deaccent(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()


def is_structured_open_question(segment_text: str) -> bool:
    """open_question estruturada exige owner, due e blocking no mesmo segmento/bloco."""
    if not _OPEN_QUESTION_RE.search(segment_text):
        return False
    low = _deaccent(segment_text)
    return all(key in low for key in ("owner", "due", "blocking"))


# ---------------------------------------------------------------- L1 schema

def check_phase_schema(phase: str | None, text: str, lang: str) -> list[dict[str, Any]]:
    """Schema estrutural: seções obrigatórias com corpo não vazio, frontmatter tipado
    quando presente e, no PRD, requisito listado com modal forte."""
    violations: list[dict[str, Any]] = []
    clean = strip_frontmatter_and_code_blocks(text)

    meta = extract_frontmatter_metadata(text)
    if meta:
        if "phase" in meta and normalize_phase_name(meta["phase"]) is None:
            violations.append(_v(1, "SCHEMA_FRONTMATTER", "ERROR", "phase",
                                 f"Frontmatter phase '{meta['phase']}' is not a BMAD phase.",
                                 "Use one of the 9 canonical BMAD phases."))
        if "status" in meta and _deaccent(meta["status"]) not in {_deaccent(s) for s in _FRONTMATTER_STATUS}:
            violations.append(_v(1, "SCHEMA_FRONTMATTER", "WARNING", "status",
                                 f"Frontmatter status '{meta['status']}' is not a known status.",
                                 "Use draft, review, or approved."))
        if "version" in meta and not re.fullmatch(r"\d+(?:\.\d+){0,2}", meta["version"].strip()):
            violations.append(_v(1, "SCHEMA_FRONTMATTER", "WARNING", "version",
                                 f"Frontmatter version '{meta['version']}' is not numeric semver-like.",
                                 "Use a numeric version such as 1.0.0."))

    if phase is None:
        return violations

    # Seções: heading correspondente precisa ter corpo até o próximo heading
    lines = clean.splitlines()
    headings = extract_section_headings(clean)
    for req in PHASE_REQUIREMENTS.get(phase, ()):
        matched = [h for h in headings if req.pattern.search(h) or req.pattern.search(re.sub(r"\b(\w{3,})s\b", r"\1", h))]
        if not matched:
            continue  # ausência já é PHASE_OMISSION
        # corpo da primeira seção correspondente
        body_nonempty = False
        in_section = False
        for line in lines:
            stripped = line.strip()
            if re.match(r"^#{1,6}\s+", stripped):
                heading_norm = _deaccent(re.sub(r"^#{1,6}\s+", "", stripped))
                in_section = bool(req.pattern.search(heading_norm)) or bool(
                    req.pattern.search(re.sub(r"\b(\w{3,})s\b", r"\1", heading_norm)))
                continue
            if in_section and stripped:
                body_nonempty = True
                break
        if matched and not body_nonempty:
            violations.append(_v(1, "SCHEMA_EMPTY_SECTION", "ERROR", f"{phase}:{req.key}",
                                 f"Section for '{req.key}' in phase '{phase}' has a heading but no body.",
                                 "Add concrete content under the section heading."))

    if phase == "prd":
        for line_no, line in enumerate(clean.splitlines(), start=1):
            if re.search(r"\b(?:FR|RF)-\d+\b", line) and _DEF_LINE_RE.match(line):
                if not _MODAL_STRONG_RE.search(_deaccent(line)) and not _MODAL_WEAK_RE.search(line):
                    violations.append(_v(line_no, "SCHEMA_REQUIREMENT_MODAL", "ERROR",
                                         line.strip()[:40],
                                         "Listed requirement has no modal verb (must/shall/deverá).",
                                         "State the requirement with a strong modal and an actor."))
    return violations


# ---------------------------------------------------------------- L3 grafo

def check_artifact_graph(graph_dir: str) -> list[dict[str, Any]]:
    """Grafo entre artefatos .md: definições duplicadas, referências quebradas e órfãos.

    Definição = ID no início de heading/item de lista. Referência = qualquer outra
    ocorrência do ID. Órfão = AC/FR definido e nunca referenciado fora da definição,
    ou STORY definida sem referenciar EPIC/FR no mesmo arquivo.
    """
    root = Path(graph_dir)
    if not root.is_dir():
        raise ValueError(f"Graph directory not found: {graph_dir}")

    definitions: dict[str, list[tuple[str, int]]] = {}
    references: dict[str, list[tuple[str, int]]] = {}
    story_files: dict[str, set[str]] = {}

    for path in sorted(root.rglob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        rel = str(path.relative_to(root))
        file_refs: set[str] = set()
        for line_no, line in enumerate(text.splitlines(), start=1):
            def_match = _DEF_LINE_RE.match(line)
            defined_here = None
            if def_match:
                defined_here = f"{def_match.group(1).upper()}-{def_match.group(2)}"
                definitions.setdefault(defined_here, []).append((rel, line_no))
            for m in _ID_RE.finditer(line):
                ident = f"{m.group(1).upper()}-{m.group(2)}"
                file_refs.add(ident)
                if ident != defined_here:
                    references.setdefault(ident, []).append((rel, line_no))
        for ident in file_refs:
            if ident.startswith(("STORY-", "US-")):
                story_files.setdefault(ident, set()).update(file_refs)

    violations: list[dict[str, Any]] = []
    for ident, places in sorted(definitions.items()):
        if len(places) > 1:
            violations.append(_v(places[1][1], "GRAPH_DUPLICATE_ID", "ERROR", ident,
                                 f"ID {ident} defined {len(places)} times: "
                                 + ", ".join(f"{f}:{ln}" for f, ln in places),
                                 "Keep one definition per ID; reference it elsewhere."))
    for ident, places in sorted(references.items()):
        if ident not in definitions:
            violations.append(_v(places[0][1], "GRAPH_BROKEN_REFERENCE", "ERROR", ident,
                                 f"Reference to undefined ID {ident} in {places[0][0]}:{places[0][1]}.",
                                 "Define the ID in its artifact or fix the reference."))
    for ident, places in sorted(definitions.items()):
        kind = ident.split("-")[0]
        if kind in ("AC", "FR", "RF") and ident not in references:
            violations.append(_v(places[0][1], "GRAPH_ORPHAN_ID", "WARNING", ident,
                                 f"{ident} defined in {places[0][0]} is never referenced.",
                                 "Link it from a story/epic or remove it."))
        if kind in ("STORY", "US"):
            refs = story_files.get(ident, set())
            if not any(r.startswith(("EPIC-", "FR-", "RF-")) for r in refs):
                violations.append(_v(places[0][1], "GRAPH_ORPHAN_ID", "WARNING", ident,
                                     f"{ident} references no EPIC or FR.",
                                     "Link the story to its epic and functional requirement."))
    return violations


# ---------------------------------------------------------------- L2 semântico

def check_semantic(text: str, lang: str) -> list[dict[str, Any]]:
    """Lint semântico verificável (deep): modal fraco em requisito, AC sem
    dado/quando/então, métrica com número sem unidade."""
    violations: list[dict[str, Any]] = []
    clean = strip_frontmatter_and_code_blocks(text)
    lines = clean.splitlines()

    for line_no, line in enumerate(lines, start=1):
        if _REQ_LINE_RE.search(line) and _MODAL_WEAK_RE.search(line):
            tok = _MODAL_WEAK_RE.search(line).group(0)  # type: ignore[union-attr]
            violations.append(_v(line_no, "WEAK_MODAL", "WARNING", tok,
                                 f"Weak modal '{tok}' in requirement statement.",
                                 "Use must/shall/deverá for a binding requirement."))
        if _METRIC_WORD_RE.search(line) and _NUMBER_RE.search(line) and not _UNIT_RE.search(line):
            violations.append(_v(line_no, "METRIC_NO_UNIT", "WARNING", line.strip()[:40],
                                 "Metric value has a number but no unit.",
                                 "Add unit, percentile, window, and measurement point."))

    # AC: bloco iniciado por marcador de critério de aceite até o próximo heading
    in_ac = False
    ac_start = 0
    ac_lines: list[str] = []

    def flush_ac() -> None:
        if not ac_lines:
            return
        block = "\n".join(ac_lines)
        missing = []
        if not _GIVEN_RE.search(block):
            missing.append("given/dado")
        if not _WHEN_RE.search(block):
            missing.append("when/quando")
        if not _THEN_RE.search(block):
            missing.append("then/então")
        if missing:
            violations.append(_v(ac_start, "AC_INCOMPLETE", "WARNING", "acceptance",
                                 "Acceptance criteria missing: " + ", ".join(missing) + ".",
                                 "Write each criterion as given/when/then (dado/quando/então)."))

    for line_no, line in enumerate(lines, start=1):
        if re.match(r"^\s{0,3}#{1,6}\s+", line):
            if in_ac:
                flush_ac()
                ac_lines = []
            in_ac = bool(_AC_MARKER_RE.search(line))
            ac_start = line_no
            if in_ac:
                ac_lines.append(line)
            continue
        if in_ac:
            ac_lines.append(line)
    if in_ac:
        flush_ac()
    return violations
