#!/usr/bin/env python3
"""
Quality Gate Estático Pós-Código para Engenharia de Interfaces (STRIDE, SOLID, WCAG 2.2, CWV & DTCG).

Inspeciona arquivos `.html`, `.tsx`, `.jsx`, `.ts`, `.js`, `.vue`, `.svelte`, `.css` e `.scss`
usando exclusivamente Python 3.10+ stdlib, gravando relatório JSON completo em disco e
imprimindo sumário compacto de até 10 linhas no stdout para economia estrita de tokens.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

DEFAULT_GATE_REPORT_PATH = "docs/ui-ux/reviews/ui-code-gate-report.json"

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({
    ".html", ".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".css", ".scss",
})
MARKUP_EXTENSIONS: frozenset[str] = frozenset({
    ".html", ".tsx", ".jsx", ".vue", ".svelte",
})
JS_EXTENSIONS: frozenset[str] = frozenset({".ts", ".tsx", ".js", ".jsx"})
REACT_EXTENSIONS: frozenset[str] = frozenset({".tsx", ".jsx"})
STYLE_EXTENSIONS: frozenset[str] = frozenset({".css", ".scss"})
IGNORED_DIRS: frozenset[str] = frozenset({
    ".git", "node_modules", "dist", "build", ".next", ".venv", "venv", "__pycache__", "coverage",
})
TOKEN_FILE_RE = re.compile(
    r"(?:^|[^a-z0-9])(?:tokens?|theme|palette|variables|tailwind\.config|dtcg)(?:$|[^a-z0-9])",
    re.IGNORECASE,
)
EXCLUDED_INPUT_TYPES: frozenset[str] = frozenset({
    "hidden", "submit", "button", "reset", "image",
})

# Diretiva auditável: ui-gate-ignore: RULE_ID -- justificativa obrigatória
IGNORE_DIRECTIVE_RE = re.compile(
    r"ui-gate-ignore:\s*([A-Z0-9_,\s]+?)\s*--\s*(.+)$"
)

# Padrões STRIDE (Sinks de execução separados de sinks HTML)
CODE_EXEC_SINK_RE = re.compile(
    r"(?:\beval\s*\(|\bnew\s+Function\s*\(|\bdocument\.write\s*\(|\b(?:setTimeout|setInterval)\s*\(\s*['\"`])"
)
HTML_SINK_RE = re.compile(
    r"(?:\bdangerouslySetInnerHTML\b|\.\s*(?:innerHTML|outerHTML)\s*=|\.\s*insertAdjacentHTML\s*\(|\.\s*createContextualFragment\s*\(|\bv-html\s*=|\{@html\b|\bsrcdoc\s*=)"
)
SANITIZER_RE = re.compile(r"\bDOMPurify\.sanitize\s*\(")
TARGET_BLANK_ATTR_RE = re.compile(r"\btarget\s*=\s*['\"]_blank['\"]", re.IGNORECASE)
REL_NOOPENER_RE = re.compile(r"\brel\s*=\s*['\"][^'\"]*\b(?:noopener|noreferrer)\b", re.IGNORECASE)
DANGEROUS_URL_RE = re.compile(
    r"\b(?:href|src|action|formaction)\s*=\s*['\"]?\s*(?:javascript\s*:|data\s*:\s*text/html|vbscript\s*:)",
    re.IGNORECASE,
)
WILDCARD_POSTMESSAGE_RE = re.compile(r"\.postMessage\s*\([^,]+,\s*['\"]\*['\"]\s*\)")
SENSITIVE_KEYWORDS_PATTERN = r"(?:token|secret|password|passwd|jwt|api[_-]?key|cpf|card|cvv)"
SENSITIVE_STORAGE_RE = re.compile(
    rf"(?:\b(?:localStorage|sessionStorage)\.setItem\s*\(\s*['\"][^'\"]*{SENSITIVE_KEYWORDS_PATTERN}[^'\"]*['\"]"
    rf"|\b(?:localStorage|sessionStorage)(?:\.[a-zA-Z0-9_$]*{SENSITIVE_KEYWORDS_PATTERN}[a-zA-Z0-9_$]*|\[\s*['\"][^'\"]*{SENSITIVE_KEYWORDS_PATTERN}[^'\"]*['\"]\s*\])\s*=)",
    re.IGNORECASE,
)
PUBLIC_SECRET_RE = re.compile(
    r"\b(?:NEXT_PUBLIC|VITE|REACT_APP|PUBLIC)_[A-Z0-9_]*(?:SECRET|PRIVATE_KEY|SERVICE_ROLE|DATABASE_URL|PASSWORD)\b"
)

# Padrões WCAG 2.2 AA
CLICK_ATTR_RE = re.compile(r"\b(?:onClick|onclick|@click)\s*=")
A11Y_INTERACTIVE_ATTRS_RE = re.compile(r"\brole\s*=|\btabIndex\b|\btabindex\b")
A11Y_KEY_HANDLER_RE = re.compile(r"\b(?:onKeyDown|onKeyUp|onkeydown|onkeyup|@keydown|@keyup)\b")
OUTLINE_NONE_RE = re.compile(r"(?:\boutline\s*:\s*(?:none|0)\b|\boutline-none\b)")
FOCUS_VISIBLE_RE = re.compile(r"(?::focus-visible\b|\bfocus-visible:)")
ALT_ATTR_RE = re.compile(r"\balt\s*=", re.IGNORECASE)
IMG_DIM_RE = re.compile(r"\b(?:width|height|aspect-ratio)\b|\baspect-", re.IGNORECASE)
INPUT_TYPE_ATTR_RE = re.compile(r"\btype\s*=\s*['\"]([a-zA-Z]+)['\"]", re.IGNORECASE)
ARIA_LABEL_ATTR_RE = re.compile(r"\b(?:aria-label|aria-labelledby)\s*=", re.IGNORECASE)
ACCESSIBLE_NAME_ATTR_RE = re.compile(r"\b(?:aria-label|aria-labelledby|title)\s*=", re.IGNORECASE)
ID_ATTR_RE = re.compile(r"\bid\s*=\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
META_VIEWPORT_NAME_RE = re.compile(r"\bname\s*=\s*['\"]viewport['\"]", re.IGNORECASE)
META_CONTENT_RE = re.compile(r"\bcontent\s*=\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
VIEWPORT_ZOOM_BLOCK_RE = re.compile(r"(?:user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?:\.0+)?\b)", re.IGNORECASE)
ROLE_IMG_RE = re.compile(r"\brole\s*=\s*['\"]img['\"]", re.IGNORECASE)
SVG_BLOCK_RE = re.compile(r"<svg\b[^>]*>.*?</svg>|<svg\b[^>]*/>", re.IGNORECASE | re.DOTALL)
THREE_USAGE_RE = re.compile(r"(?:\bTHREE\.|@react-three/fiber|\bfrom\s+['\"]three['\"])")

# Padrões Motion & DTCG
LAYOUT_THRASH_RE = re.compile(
    r"(?:\btransition\s*:\s*all\b|\btransition-all\b|\btransition-property\s*:[^;{}]*\b(?:width|height|top|left|margin|padding)\b)"
)
CSS_ANIMATION_TRIGGER_RE = re.compile(r"(?:@keyframes\b|\btransition\s*:|\banimation\s*:)")
REDUCED_MOTION_RE = re.compile(r"prefers-reduced-motion\s*:\s*reduce")
HEX_COLOR_RE = re.compile(r"(?<![A-Za-z0-9_&])#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})\b")
HEX_ANCHOR_CONTEXT_RE = re.compile(
    r"(?:\b(?:href|to|id)\s*=\s*['\"]?#|\burl\(\s*['\"]?#)",
    re.IGNORECASE,
)

# Padrões GSAP, Motion Choreography & Three.js
GSAP_IMPORT_OR_REF_RE = re.compile(r"(?:\bimport\b[^\n]*\bgsap\b|\bfrom\s+['\"]gsap|\bgsap\.)")
GSAP_CALL_RE = re.compile(r"\bgsap\.(?:to|from|fromTo|timeline|set)\s*\(")
GSAP_CONTEXT_GUARD_RE = re.compile(r"\b(?:useGSAP|gsap\.context|gsap\.matchMedia)\b")
GSAP_PLUGIN_USE_RE = re.compile(r"\b(?:ScrollTrigger|Flip|Draggable|ScrollSmoother|MotionPathPlugin)\b")
GSAP_REGISTER_PLUGIN_RE = re.compile(r"\bgsap\.registerPlugin\s*\(")
THREE_RESOURCE_RE = re.compile(r"\bnew\s+THREE\.(?:WebGLRenderer|[A-Za-z0-9_]*(?:Geometry|Material))\s*\(")
DISPOSE_CALL_RE = re.compile(r"\.dispose\s*\(")
LINEAR_EASE_RE = re.compile(r"(?:ease\s*:\s*['\"](?:none|linear)['\"]|transition-timing-function\s*:\s*linear)")
SPATIAL_PROP_RE = re.compile(r"\b(?:x|y|z|xPercent|yPercent|scale|translate[XYZ]?)\b")
SCRUB_OR_LOOP_RE = re.compile(r"(?:\bscrub\b|repeat\s*:\s*-1)")
JS_MOTION_TRIGGER_RE = re.compile(
    r"(?:\bgsap\.(?:to|from|fromTo|timeline)\s*\(|\brequestAnimationFrame\s*\(|\bsetAnimationLoop\s*\()"
)
JS_REDUCED_GUARD_RE = re.compile(r"(?:\bgsap\.matchMedia\b|prefers-reduced-motion)")

# Padrões SOLID & Anti-Omissão
TODO_OMISSION_RE = re.compile(
    r"(?://\s*(?:TODO|FIXME|WIP|HACK)\b|/\*\s*(?:TODO|FIXME|WIP|HACK)\b|\{\s*/\*\s*(?:TODO|FIXME)\b)"
)
TS_ANY_RE = re.compile(r"(?::\s*any\b|\bas\s+any\b|<\s*any\s*>)")
INLINE_FETCH_JSX_RE = re.compile(
    r"\b(?:onClick|onSubmit|onChange)\s*=\s*\{[^}]*\b(?:fetch\s*\(|axios\.)"
)


def strip_comments_preserve_lines(content: str) -> str:
    """Mascara comentários //, /* */ e <!-- --> com espaços preservando todas as quebras de linha."""
    n = len(content)
    out: list[str] = []
    i = 0
    in_quote: str | None = None
    while i < n:
        ch = content[i]
        nxt = content[i + 1] if i + 1 < n else ""

        if in_quote is not None:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(content[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue

        if ch in ("'", '"', "`"):
            in_quote = ch
            out.append(ch)
            i += 1
            continue

        if ch == "/" and nxt == "/":
            while i < n and content[i] != "\n":
                out.append(" ")
                i += 1
            continue

        if ch == "/" and nxt == "*":
            out.append(" ")
            out.append(" ")
            i += 2
            while i < n:
                if content[i] == "*" and i + 1 < n and content[i + 1] == "/":
                    out.append(" ")
                    out.append(" ")
                    i += 2
                    break
                out.append("\n" if content[i] == "\n" else " ")
                i += 1
            continue

        if content[i:i + 4] == "<!--":
            out.extend("    ")
            i += 4
            while i < n:
                if content[i:i + 3] == "-->":
                    out.extend("   ")
                    i += 3
                    break
                out.append("\n" if content[i] == "\n" else " ")
                i += 1
            continue

        out.append(ch)
        i += 1
    return "".join(out)


def _scan_opening_tag_end(content: str, start: int) -> int | None:
    """Encontra o '>' de fechamento de uma tag respeitando strings e chaves JSX {}."""
    n = len(content)
    i = start
    in_quote: str | None = None
    brace_depth = 0
    while i < n:
        ch = content[i]
        if in_quote is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            in_quote = ch
            i += 1
            continue
        if ch == "{":
            brace_depth += 1
            i += 1
            continue
        if ch == "}":
            if brace_depth > 0:
                brace_depth -= 1
            i += 1
            continue
        if ch == ">" and brace_depth == 0:
            return i
        i += 1
    return None


def iter_balanced_tags(content: str, tag_names: frozenset[str]) -> Iterator[tuple[int, str, str]]:
    """Percorre tags HTML/JSX de abertura respeitando strings e profundidade de chaves {}."""
    lowered = {t.lower() for t in tag_names}
    tag_start_re = re.compile(r"<([a-zA-Z][a-zA-Z0-9-]*)(?=[\s/>])")
    pos = 0
    while True:
        match = tag_start_re.search(content, pos)
        if match is None:
            break
        tag_name = match.group(1)
        tag_low = tag_name.lower()
        name_end = match.end(1)
        if tag_low not in lowered:
            pos = name_end
            continue
        close_idx = _scan_opening_tag_end(content, name_end)
        if close_idx is None:
            break
        raw_attrs = content[name_end:close_idx]
        if raw_attrs.endswith("/"):
            raw_attrs = raw_attrs[:-1]
        yield match.start(), tag_low, raw_attrs
        pos = close_idx + 1


def _find_inner_content(content: str, tag_start: int, tag_name: str) -> tuple[bool, str]:
    """Retorna (self_closing, inner_content) para a tag iniciada em tag_start."""
    close_open = _scan_opening_tag_end(content, tag_start + 1 + len(tag_name))
    if close_open is None:
        return True, ""
    opening_slice = content[tag_start:close_open + 1]
    if opening_slice.rstrip().endswith("/>"):
        return True, ""
    end_tag_re = re.compile(rf"</\s*{re.escape(tag_name)}\s*>", re.IGNORECASE)
    end_match = end_tag_re.search(content, close_open + 1)
    if end_match is None:
        return False, ""
    return False, content[close_open + 1:end_match.start()]


def _mask_svg_blocks_preserve_lines(content: str) -> str:
    """Mascara blocos <svg>...</svg> inteiros preservando quebras de linha."""
    def _repl(match: re.Match[str]) -> str:
        return "".join("\n" if c == "\n" else " " for c in match.group(0))

    return SVG_BLOCK_RE.sub(_repl, content)


def _has_non_anchor_hex(line: str) -> re.Match[str] | None:
    """Retorna o primeiro match #HEX que não seja âncora/id/url(#...)."""
    for m in HEX_COLOR_RE.finditer(line):
        prefix = line[max(0, m.start() - 20): m.start() + 1]
        if HEX_ANCHOR_CONTEXT_RE.search(prefix):
            continue
        return m
    return None


def validate_report_path(report_path: Path, allow_outside_cwd: bool = False) -> Path:
    """Valida extensão `.json`, ausência de symlinks e confinamento ao diretório atual."""
    if report_path.suffix.lower() != ".json":
        raise ValueError(f"Report path must have a .json extension: {report_path}")
    if report_path.is_symlink():
        raise ValueError(f"Report path cannot be a symlink: {report_path}")
    cwd_resolved = Path.cwd().resolve()
    resolved = report_path.resolve()
    if not allow_outside_cwd and not resolved.is_relative_to(cwd_resolved):
        raise ValueError(
            f"Report path '{report_path}' resolves outside current working directory. "
            "Use --allow-outside-cwd to override."
        )
    for parent in resolved.parents:
        if parent == cwd_resolved.parent:
            break
        if parent.exists() and parent.is_symlink():
            raise ValueError(f"Symlink ancestor is not allowed in report path: {parent}")
    return resolved


def collect_target_files(target: Path) -> list[Path]:
    """Coleta recursivamente arquivos de UI elegíveis ignorando pastas de build e symlinks."""
    if target.is_file():
        if target.is_symlink():
            return []
        return [target] if target.suffix.lower() in SUPPORTED_EXTENSIONS else []
    collected: list[Path] = []
    for path in sorted(target.rglob("*")):
        if path.is_symlink():
            continue
        if not path.is_file():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            collected.append(path)
    return collected


def _line_number_at(content: str, offset: int) -> int:
    return content.count("\n", 0, offset) + 1


def _extract_ignored_rules_for_line(lines: list[str], line_no: int) -> set[str]:
    """Retorna IDs de regras suprimidas com justificativa explícita na linha atual ou anterior."""
    ignored: set[str] = set()
    candidates = [lines[line_no - 1]]
    if line_no >= 2:
        candidates.append(lines[line_no - 2])
    for candidate in candidates:
        m = IGNORE_DIRECTIVE_RE.search(candidate)
        if m and m.group(2).strip():
            for token in m.group(1).split(","):
                clean = token.strip()
                if clean:
                    ignored.add(clean)
    return ignored


def _is_token_definition_file(file_path: Path) -> bool:
    return bool(TOKEN_FILE_RE.search(file_path.name))


class UICodeGate:
    """Motor estático determinístico de auditoria de código UI (STRIDE + WCAG 2.2 + CWV/DTCG + SOLID)."""

    def audit_file(
        self,
        file_path: Path,
        has_global_reduced_motion: bool = False,
    ) -> list[dict[str, Any]]:
        content = file_path.read_text(encoding="utf-8", errors="replace")
        raw_lines = content.splitlines()
        clean_content = strip_comments_preserve_lines(content)
        clean_lines = clean_content.splitlines()
        ext = file_path.suffix.lower()
        rel_str = file_path.as_posix()
        violations: list[dict[str, Any]] = []

        def add(line_no: int, domain: str, rule: str, severity: str, message: str, fix: str) -> None:
            if rule in _extract_ignored_rules_for_line(raw_lines, line_no):
                return
            violations.append({
                "file": rel_str,
                "line": line_no,
                "domain": domain,
                "rule": rule,
                "severity": severity,
                "message": message,
                "suggestion": fix,
            })

        # 0. TODO/FIXME check uses ORIGINAL content
        for idx, raw_line in enumerate(raw_lines, start=1):
            if TODO_OMISSION_RE.search(raw_line):
                add(
                    idx,
                    "SOLID",
                    "CODE_OMISSION_TODO",
                    "ERROR",
                    "Marcador de omissão (TODO/FIXME/WIP) deixado no código de interface.",
                    "Implementar o comportamento completo especificado em UI_SPEC.md antes da entrega.",
                )

        # 1. STRIDE, SOLID, Motion & Focus checks on comment-masked lines
        for idx, line in enumerate(clean_lines, start=1):
            if CODE_EXEC_SINK_RE.search(line):
                add(
                    idx,
                    "STRIDE",
                    "STRIDE_CODE_EXEC",
                    "ERROR",
                    "Execução dinâmica de código (eval/Function/document.write/timer string) bloqueada.",
                    "Remover execução dinâmica de strings e usar lógica declarativa tipada.",
                )
            elif HTML_SINK_RE.search(line):
                window = "\n".join(clean_lines[max(0, idx - 2): min(len(clean_lines), idx + 1)])
                if not SANITIZER_RE.search(window):
                    add(
                        idx,
                        "STRIDE",
                        "STRIDE_XSS_SINK",
                        "ERROR",
                        "Injeção dinâmica de HTML sem sanitização DOMPurify.",
                        "Renderizar texto puro escapado ou sanitizar previamente com DOMPurify.sanitize().",
                    )
            if DANGEROUS_URL_RE.search(line):
                add(
                    idx,
                    "STRIDE",
                    "STRIDE_DANGEROUS_URL",
                    "ERROR",
                    "Protocolo executável (javascript:/data:text/html/vbscript:) detectado em atributo de URL.",
                    "Usar <button type='button'> para ações ou validar URLs permitindo apenas https:/mailto:/tel:.",
                )
            if WILDCARD_POSTMESSAGE_RE.search(line):
                add(
                    idx,
                    "STRIDE",
                    "STRIDE_WILDCARD_POSTMESSAGE",
                    "ERROR",
                    "Chamada postMessage com targetOrigin curinga '*' expõe dados a origens arbitrárias.",
                    "Especificar targetOrigin exato e validar event.origin contra allowlist.",
                )
            if SENSITIVE_STORAGE_RE.search(line):
                add(
                    idx,
                    "STRIDE",
                    "STRIDE_SENSITIVE_STORAGE",
                    "ERROR",
                    "Persistência de credencial, token ou PII em localStorage ou sessionStorage.",
                    "Utilizar sessão via cookie HttpOnly; Secure ou manter token efêmero apenas em memória.",
                )
            if PUBLIC_SECRET_RE.search(line):
                add(
                    idx,
                    "STRIDE",
                    "STRIDE_PUBLIC_SECRET",
                    "ERROR",
                    "Variável pública de bundle cliente referencia segredo ou chave privada.",
                    "Mover segredo para o backend; nunca expor chaves privadas em NEXT_PUBLIC_*/VITE_*.",
                )
            if ext in {".ts", ".tsx"} and TS_ANY_RE.search(line):
                add(
                    idx,
                    "SOLID",
                    "SOLID_ANY_TYPE",
                    "ERROR",
                    "Uso de tipo inseguro 'any' viola contratos estritos ISP e fronteira de validação.",
                    "Declarar interface concreta, Discriminated Union ou validar 'unknown' na fronteira.",
                )
            if LAYOUT_THRASH_RE.search(line):
                add(
                    idx,
                    "MOTION",
                    "MOTION_LAYOUT_THRASHING",
                    "WARNING",
                    "Transição em 'all' ou propriedade geométrica de layout causa repintura cara.",
                    "Animar exclusivamente transform, opacity ou clip-path com curva cubic-bezier explícita.",
                )
            if OUTLINE_NONE_RE.search(line):
                window = "\n".join(clean_lines[max(0, idx - 2): min(len(clean_lines), idx + 3)])
                if not FOCUS_VISIBLE_RE.search(window):
                    add(
                        idx,
                        "WCAG",
                        "A11Y_OUTLINE_REMOVED",
                        "ERROR",
                        "Remoção de contorno de foco ('outline: none') sem substituto ':focus-visible' adjacente.",
                        "Preservar foco nativo ou definir anel ':focus-visible' >= 2px com contraste >= 3.0:1.",
                    )

        # 2. Multi-line Markup checks with balanced tag scanner
        if ext in MARKUP_EXTENSIONS:
            for start, _tag, attrs in iter_balanced_tags(clean_content, frozenset({"a"})):
                if TARGET_BLANK_ATTR_RE.search(attrs) and not REL_NOOPENER_RE.search(attrs):
                    add(
                        _line_number_at(clean_content, start),
                        "STRIDE",
                        "STRIDE_TABNABBING",
                        "ERROR",
                        "Link externo com target='_blank' sem rel='noopener noreferrer'.",
                        "Adicionar rel='noopener noreferrer' ao elemento <a>.",
                    )

            for start, _tag, attrs in iter_balanced_tags(clean_content, frozenset({"div", "span"})):
                if CLICK_ATTR_RE.search(attrs):
                    if not (A11Y_INTERACTIVE_ATTRS_RE.search(attrs) and A11Y_KEY_HANDLER_RE.search(attrs)):
                        add(
                            _line_number_at(clean_content, start),
                            "WCAG",
                            "A11Y_NON_SEMANTIC_CLICK",
                            "ERROR",
                            "Elemento não semântico (<div> ou <span>) com evento de clique sem suporte nativo a teclado.",
                            "Substituir por <button type='button'> ou <a href='...'>.",
                        )

            for start, _tag, attrs in iter_balanced_tags(clean_content, frozenset({"img"})):
                ln = _line_number_at(clean_content, start)
                if not ALT_ATTR_RE.search(attrs):
                    add(
                        ln,
                        "WCAG",
                        "A11Y_IMG_MISSING_ALT",
                        "ERROR",
                        "Elemento <img> sem atributo 'alt' explícito.",
                        "Declarar alt descritivo ou alt='' com aria-hidden='true' se puramente decorativo.",
                    )
                if not IMG_DIM_RE.search(attrs):
                    add(
                        ln,
                        "CWV",
                        "CWV_IMG_NO_DIMENSIONS",
                        "WARNING",
                        "Elemento <img> sem width/height ou aspect-ratio explícito (risco de CLS > 0.1).",
                        "Definir width e height ou classe/estilo aspect-ratio fixo.",
                    )

            has_wrapping_label = "<label" in clean_content.lower()
            bound_fors = set(
                re.findall(r"\b(?:for|htmlFor)\s*=\s*['\"]([^'\"]+)['\"]", clean_content)
            )
            for start, _tag, attrs in iter_balanced_tags(clean_content, frozenset({"input"})):
                type_match = INPUT_TYPE_ATTR_RE.search(attrs)
                if type_match and type_match.group(1).lower() in EXCLUDED_INPUT_TYPES:
                    continue
                if ARIA_LABEL_ATTR_RE.search(attrs):
                    continue
                id_match = ID_ATTR_RE.search(attrs)
                if id_match and id_match.group(1) in bound_fors:
                    continue
                ln = _line_number_at(clean_content, start)
                prev_chunk = "\n".join(clean_lines[max(0, ln - 4): ln]).lower()
                if has_wrapping_label and "<label" in prev_chunk and "</label>" not in prev_chunk:
                    continue
                add(
                    ln,
                    "WCAG",
                    "A11Y_INPUT_NO_LABEL",
                    "WARNING",
                    "Controle <input> sem <label for/htmlFor> associado ou aria-label explícito.",
                    "Associar um <label> visível permanente acima do campo.",
                )

            # Viewport zoom lock (WCAG 1.4.4)
            for start, _tag, attrs in iter_balanced_tags(clean_content, frozenset({"meta"})):
                if META_VIEWPORT_NAME_RE.search(attrs):
                    content_match = META_CONTENT_RE.search(attrs)
                    if content_match and VIEWPORT_ZOOM_BLOCK_RE.search(content_match.group(1)):
                        add(
                            _line_number_at(clean_content, start),
                            "WCAG",
                            "A11Y_VIEWPORT_ZOOM_BLOCKED",
                            "ERROR",
                            "Meta viewport bloqueia zoom do usuário (user-scalable=no ou maximum-scale=1).",
                            "Remover user-scalable=no e maximum-scale=1 para cumprir WCAG 2.2 AA (1.4.4).",
                        )

            # Icon-only <button> or <a> without accessible name
            for start, tag_name, attrs in iter_balanced_tags(clean_content, frozenset({"button", "a"})):
                if ACCESSIBLE_NAME_ATTR_RE.search(attrs):
                    continue
                self_closing, inner = _find_inner_content(clean_content, start, tag_name)
                if self_closing or not inner:
                    continue
                if not SVG_BLOCK_RE.search(inner):
                    continue
                stripped = SVG_BLOCK_RE.sub("", inner)
                stripped = re.sub(r"<[^>]+>", "", stripped).strip()
                if not stripped:
                    add(
                        _line_number_at(clean_content, start),
                        "WCAG",
                        "A11Y_ICON_BUTTON_NO_NAME",
                        "ERROR",
                        f"Elemento <{tag_name}> contém apenas ícone SVG sem aria-label, aria-labelledby ou title.",
                        "Adicionar aria-label descritivo ou texto visível/sr-only dentro do controle.",
                    )

            # <canvas> fallback when Three.js is used
            if THREE_USAGE_RE.search(clean_content):
                for start, tag_name, attrs in iter_balanced_tags(clean_content, frozenset({"canvas"})):
                    if ARIA_LABEL_ATTR_RE.search(attrs) or ROLE_IMG_RE.search(attrs):
                        continue
                    self_closing, inner = _find_inner_content(clean_content, start, tag_name)
                    text_fallback = "" if self_closing else re.sub(r"<[^>]+>", "", inner).strip()
                    if not text_fallback:
                        add(
                            _line_number_at(clean_content, start),
                            "WCAG",
                            "A11Y_CANVAS_NO_FALLBACK",
                            "WARNING",
                            "Elemento <canvas> com Three.js sem aria-label, role='img' ou fallback textual.",
                            "Adicionar aria-label/role='img' no <canvas> ou descrição fallback interna.",
                        )

            for m in INLINE_FETCH_JSX_RE.finditer(clean_content):
                add(
                    _line_number_at(clean_content, m.start()),
                    "SOLID",
                    "SOLID_INLINE_FETCH_JSX",
                    "WARNING",
                    "Chamada HTTP direta dentro de handler JSX acopla camada visual à infraestrutura (SRP/DIP).",
                    "Extrair transporte para Gateway/Service injetado ou Headless Hook com AbortController.",
                )

        # 3. DTCG hardcoded hex check in markup and non-token stylesheets
        if (ext in MARKUP_EXTENSIONS or ext in STYLE_EXTENSIONS) and not _is_token_definition_file(file_path):
            dtcg_content = _mask_svg_blocks_preserve_lines(clean_content) if ext in MARKUP_EXTENSIONS else clean_content
            for idx, line in enumerate(dtcg_content.splitlines(), start=1):
                if ext in MARKUP_EXTENSIONS and ("stroke=" in line or "fill=" in line or "stop-color" in line):
                    continue
                hex_match = _has_non_anchor_hex(line)
                if hex_match:
                    add(
                        idx,
                        "DTCG",
                        "DTCG_HARDCODED_COLOR",
                        "WARNING",
                        f"Cor literal '{hex_match.group(0)}' codificada diretamente fora da camada de tokens.",
                        "Consumir variável CSS semântica de DESIGN_SYSTEM.md (ex.: var(--bg-surface)).",
                    )

        # 4. Stylesheet reduced-motion check (respects global @media across audited stylesheets)
        if ext in STYLE_EXTENSIONS and CSS_ANIMATION_TRIGGER_RE.search(clean_content):
            if not REDUCED_MOTION_RE.search(clean_content) and not has_global_reduced_motion:
                add(
                    1,
                    "MOTION",
                    "MOTION_NO_REDUCED_QUERY",
                    "WARNING",
                    "Folha de estilos define transições ou animações sem @media (prefers-reduced-motion: reduce).",
                    "Adicionar bloco @media (prefers-reduced-motion: reduce) reduzindo durações para <= 0.01ms.",
                )

        # 5. GSAP, Motion Choreography & Three.js checks
        if ext in JS_EXTENSIONS:
            uses_gsap = bool(GSAP_IMPORT_OR_REF_RE.search(clean_content))
            if ext in REACT_EXTENSIONS and GSAP_CALL_RE.search(clean_content) and not GSAP_CONTEXT_GUARD_RE.search(clean_content):
                m_gsap = GSAP_CALL_RE.search(clean_content)
                add(
                    _line_number_at(clean_content, m_gsap.start()) if m_gsap else 1,
                    "MOTION",
                    "GSAP_REACT_NO_CONTEXT",
                    "ERROR",
                    "Uso de gsap.* em componente React sem useGSAP, gsap.context ou gsap.matchMedia.",
                    "Encapsular animações React em useGSAP(() => { ... }, { scope }) para limpeza segura.",
                )

            if uses_gsap and GSAP_PLUGIN_USE_RE.search(clean_content) and not GSAP_REGISTER_PLUGIN_RE.search(clean_content):
                m_plugin = GSAP_PLUGIN_USE_RE.search(clean_content)
                add(
                    _line_number_at(clean_content, m_plugin.start()) if m_plugin else 1,
                    "MOTION",
                    "GSAP_MISSING_REGISTER_PLUGIN",
                    "ERROR",
                    "Plugin GSAP referenciado sem gsap.registerPlugin(...) no módulo.",
                    "Registrar plugins explicitamente com gsap.registerPlugin(...) antes do uso.",
                )

            if THREE_RESOURCE_RE.search(clean_content) and not DISPOSE_CALL_RE.search(clean_content):
                m_three = THREE_RESOURCE_RE.search(clean_content)
                add(
                    _line_number_at(clean_content, m_three.start()) if m_three else 1,
                    "CWV",
                    "THREE_NO_DISPOSE",
                    "ERROR",
                    "Recursos Three.js instanciados sem rotina .dispose() no módulo (vazamento de VRAM).",
                    "Chamar .dispose() em geometrias, materiais, texturas e WebGLRenderer no cleanup.",
                )

            if JS_MOTION_TRIGGER_RE.search(clean_content) and not JS_REDUCED_GUARD_RE.search(clean_content):
                m_jm = JS_MOTION_TRIGGER_RE.search(clean_content)
                add(
                    _line_number_at(clean_content, m_jm.start()) if m_jm else 1,
                    "MOTION",
                    "MOTION_NO_REDUCED_GUARD_JS",
                    "WARNING",
                    "Animação imperativa JS e WebGL sem gsap.matchMedia ou prefers-reduced-motion.",
                    "Proteger loops e tweens com gsap.matchMedia() ou checagem prefers-reduced-motion.",
                )

        if ext in JS_EXTENSIONS or ext in STYLE_EXTENSIONS:
            for idx, line in enumerate(clean_lines, start=1):
                if LINEAR_EASE_RE.search(line):
                    window = "\n".join(clean_lines[max(0, idx - 2): min(len(clean_lines), idx + 2)])
                    if SPATIAL_PROP_RE.search(window) and not SCRUB_OR_LOOP_RE.search(window):
                        add(
                            idx,
                            "MOTION",
                            "MOTION_LINEAR_SPATIAL",
                            "WARNING",
                            "Curva linear aplicada a deslocamento espacial sem scrub ou loop contínuo.",
                            "Substituir por cubic-bezier, power2.out, expo.out ou física spring.",
                        )

        return violations

    def audit_path(self, target: Path, strict: bool = False) -> dict[str, Any]:
        files = collect_target_files(target)
        has_global_reduced_motion = False
        for f in files:
            if f.suffix.lower() in STYLE_EXTENSIONS:
                style_clean = strip_comments_preserve_lines(
                    f.read_text(encoding="utf-8", errors="replace")
                )
                if REDUCED_MOTION_RE.search(style_clean):
                    has_global_reduced_motion = True
                    break

        all_violations: list[dict[str, Any]] = []
        for f in files:
            all_violations.extend(
                self.audit_file(f, has_global_reduced_motion=has_global_reduced_motion)
            )

        sev_rank = {"ERROR": 0, "WARNING": 1}
        all_violations.sort(key=lambda v: (sev_rank.get(v["severity"], 2), v["file"], v["line"], v["rule"]))

        errors = sum(1 for v in all_violations if v["severity"] == "ERROR")
        warnings = sum(1 for v in all_violations if v["severity"] == "WARNING")
        by_domain: dict[str, int] = {}
        for v in all_violations:
            by_domain[v["domain"]] = by_domain.get(v["domain"], 0) + 1

        if errors > 0 or (strict and warnings > 0):
            status, exit_code = "FAILED", 1
        elif warnings > 0:
            status, exit_code = "WARNING", 2
        else:
            status, exit_code = "PASSED", 0

        return {
            "status": status,
            "strict": strict,
            "exit_code": exit_code,
            "files_scanned": len(files),
            "summary": {
                "errors": errors,
                "warnings": warnings,
                "by_domain": by_domain,
            },
            "violations": all_violations,
        }


def format_compact_summary(payload: dict[str, Any], report_path: Path) -> str:
    """Formata sumário compacto de até 10 linhas para stdout."""
    s = payload["summary"]
    domains_str = ", ".join(f"{k}:{v}" for k, v in sorted(s["by_domain"].items())) or "none"
    lines = [
        f"UI_CODE_GATE [{payload['status']}] files={payload['files_scanned']} strict={payload['strict']} exit={payload['exit_code']}",
        f"Summary: errors={s['errors']} warnings={s['warnings']} domains=({domains_str})",
        f"Report: {report_path.as_posix()}",
    ]
    for v in payload["violations"][:5]:
        fname = Path(v["file"]).name
        lines.append(f"- {fname}:L{v['line']} [{v['severity']}/{v['domain']}] {v['rule']}: {v['message']}")
    if len(payload["violations"]) > 5:
        lines.append(f"... +{len(payload['violations']) - 5} more violations in report.")
    return "\n".join(lines[:10])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Static UI/STRIDE/SOLID/WCAG/DTCG Quality Gate CLI")
    parser.add_argument("--path", "-p", required=True, help="File or directory path to audit")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as exit code 1 (FAILED)")
    parser.add_argument(
        "--report-path",
        default=DEFAULT_GATE_REPORT_PATH,
        help=f"Output path for full JSON report (default: {DEFAULT_GATE_REPORT_PATH})",
    )
    parser.add_argument(
        "--allow-outside-cwd",
        action="store_true",
        help="Allow writing the JSON report outside the current working directory",
    )
    parser.add_argument("--json-output", action="store_true", help="Print full JSON report to stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    target = Path(args.path)
    if not target.exists():
        sys.stderr.write(f"Error: Path not found: {args.path}\n")
        return 3

    try:
        report_path = validate_report_path(
            Path(args.report_path),
            allow_outside_cwd=args.allow_outside_cwd,
        )
        gate = UICodeGate()
        payload = gate.audit_path(target, strict=args.strict)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (ValueError, OSError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 3

    if args.json_output:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(format_compact_summary(payload, report_path))
    return int(payload["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
