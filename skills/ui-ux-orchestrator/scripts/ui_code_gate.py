#!/usr/bin/env python3
"""
Gate estático pós-código de interfaces (heurísticas STRIDE/SOLID/a11y/DTCG).

Inspeciona arquivos `.html`, `.tsx`, `.jsx`, `.ts`, `.js`, `.vue`, `.svelte`, `.css` e `.scss`
com Python 3.10+ stdlib, grava relatório JSON e imprime sumário <= 10 linhas.
Heurística estática: não certifica WCAG/CWV (medição real é outro instrumento).

Exit codes (unificados nos cinco scripts da Skill):
  0 = PASSED | 1 = FAILED (erros, ou warnings com --strict) | 2 = WARNING
  3 = uso/IO (incl. zero arquivos elegíveis: files_scanned=0 é FAILED exit 3)
  4 = SKIPPED (não usado por este gate; reservado ao STE)
"""

from __future__ import annotations

import argparse
import html as _html
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from _version import VERSION  # noqa: E402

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

# Diretiva auditável: ui-gate-ignore: RULE_ID -- justificativa (>= 12 caracteres)
# Só regras da allowlist podem ser suprimidas; STRIDE_* (segurança) nunca.
# Toda supressão aplicada é registrada no relatório (payload["suppressions"]);
# diretiva inválida (regra fora da allowlist ou justificativa curta) é ERROR.
IGNORE_DIRECTIVE_RE = re.compile(
    r"ui-gate-ignore:\s*([A-Z0-9_,\s]+?)\s*(?:--\s*(.*))?$"
)
MIN_SUPPRESSION_JUSTIFICATION = 12
SUPPRESSIBLE_RULES: frozenset[str] = frozenset({
    "SOLID_ANY_TYPE", "SOLID_INLINE_FETCH_JSX",
    "A11Y_NON_SEMANTIC_CLICK", "A11Y_OUTLINE_REMOVED", "A11Y_IMG_MISSING_ALT",
    "A11Y_INPUT_NO_LABEL", "A11Y_VIEWPORT_ZOOM_BLOCKED", "A11Y_ICON_BUTTON_NO_NAME",
    "A11Y_CANVAS_NO_FALLBACK", "A11Y_TOUCH_TARGET", "A11Y_TOUCH_TARGET_TOUCH",
    "A11Y_SMALL_CHECKBOX",
    "CWV_IMG_NO_DIMENSIONS", "THREE_NO_DISPOSE",
    "MOTION_LAYOUT_THRASHING", "MOTION_NO_REDUCED_QUERY",
    "MOTION_NO_REDUCED_GUARD_JS", "MOTION_LINEAR_SPATIAL",
    "GSAP_REACT_NO_CONTEXT", "GSAP_MISSING_REGISTER_PLUGIN",
    "DTCG_HARDCODED_COLOR",
})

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

# Alvo de toque (severidade documentada):
#   altura explícita < 32px em controle interativo  -> ERROR A11Y_TOUCH_TARGET
#     (viola o mínimo desktop de 32px e o touch de 44px da própria Skill)
#   32px <= altura < 44px sem variante responsiva >= 44px
#     -> WARNING A11Y_TOUCH_TARGET_TOUCH (passa desktop, falha touch)
#   checkbox/radio com tamanho explícito < 24px -> WARNING A11Y_SMALL_CHECKBOX
#     (WCAG 2.2 AA 2.5.8 exige 24px; o <label> ao redor pode ampliar a área,
#     por isso warning e não error; sem tamanho explícito, não mede)
#   py-* pequeno sem altura explícita >= 32px -> WARNING A11Y_TOUCH_TARGET_TOUCH
#     (padding vertical sozinho não garante 44px; estimativa, não medição)
TOUCH_MIN_DESKTOP_PX = 32.0
TOUCH_MIN_TOUCH_PX = 44.0
CHECKBOX_MIN_PX = 24.0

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


def mask_string_literals(content: str) -> str:
    """Mascara o conteúdo de strings JS/CSS com espaços (mesmo comprimento).

    Valores de atributo dentro de tag (className="h-8", href="javascript:...")
    são preservados: são dados auditáveis, não texto livre. Template literals
    têm as partes literais mascaradas e as expressões ${...} preservadas.
    Apóstrofo após letra (don't em texto JSX) não abre string.
    """
    out = list(content)
    n = len(content)
    i = 0
    in_tag = False
    brace_depth = 0
    while i < n:
        ch = content[i]
        if ch == "<" and i + 1 < n and (content[i + 1].isalpha() or content[i + 1] == "/"):
            in_tag = True
            i += 1
            continue
        if in_tag and ch == "{":
            brace_depth += 1
            i += 1
            continue
        if in_tag and ch == "}":
            brace_depth = max(0, brace_depth - 1)
            i += 1
            continue
        if in_tag and ch == ">" and brace_depth == 0:
            in_tag = False
            i += 1
            continue
        if ch in ("'", '"', "`"):
            if ch == "'" and i > 0 and (content[i - 1].isalnum() or content[i - 1] == "_"):
                i += 1
                continue
            keep = in_tag
            quote = ch
            i += 1
            while i < n:
                c = content[i]
                if c == "\\" and i + 1 < n:
                    if not keep:
                        out[i] = " "
                        if content[i + 1] != "\n":
                            out[i + 1] = " "
                    i += 2
                    continue
                if quote == "`" and c == "$" and i + 1 < n and content[i + 1] == "{":
                    # expressão ${...}: código real, preserva (strings internas idem)
                    depth = 1
                    i += 2
                    while i < n and depth > 0:
                        if content[i] == "{":
                            depth += 1
                        elif content[i] == "}":
                            depth -= 1
                        i += 1
                    continue
                if c == quote:
                    i += 1
                    break
                if quote != "`" and c == "\n":
                    break  # string não terminada na linha: não mascara o resto
                if not keep and c != "\n":
                    out[i] = " "
                i += 1
            continue
        i += 1
    return "".join(out)


def _balanced_slice(content: str, start: int, open_ch: str = "(", close_ch: str = ")") -> tuple[str, int]:
    """Retorna (trecho balanceado sem os delimitadores externos, índice após o fechamento)."""
    depth = 0
    i = start
    n = len(content)
    while i < n:
        c = content[i]
        if c in ("'", '"', "`"):
            quote = c
            i += 1
            while i < n and content[i] != quote:
                if content[i] == "\\":
                    i += 1
                i += 1
            i += 1
            continue
        if c == open_ch:
            depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0:
                return content[start + 1:i], i + 1
        i += 1
    return content[start + 1:], n


def _split_top_level_args(args: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    cur: list[str] = []
    i = 0
    while i < len(args):
        c = args[i]
        if c in ("'", '"', "`"):
            quote = c
            cur.append(c)
            i += 1
            while i < len(args) and args[i] != quote:
                cur.append(args[i])
                i += 1
            if i < len(args):
                cur.append(args[i])
                i += 1
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if c == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    if cur:
        parts.append("".join(cur))
    return [p.strip() for p in parts]


_SANITIZE_CALL_RE = re.compile(r"DOMPurify\.sanitize\s*\(")


def _sanitized_variables(code_content: str) -> set[str]:
    """Variáveis cujo RHS inteiro é DOMPurify.sanitize(...) (sem concatenação)."""
    sanitized: set[str] = set()
    assign_re = re.compile(r"(?:\b(?:const|let|var)\s+)?\b([A-Za-z_$][\w$]*)\s*=\s*(DOMPurify\.sanitize\s*\()")
    for m in assign_re.finditer(code_content):
        paren = code_content.index("(", m.start(2))
        _inner, after = _balanced_slice(code_content, paren)
        rest = code_content[after:after + 40].lstrip()
        # RHS precisa terminar aqui: ; , ) } ou fim de linha. '+ y' invalida.
        if rest == "" or rest[0] in ";,)}" or rest.startswith("\n"):
            sanitized.add(m.group(1))
    return sanitized


def _expr_is_sanitized(expr: str, sanitized_vars: set[str]) -> bool:
    """True só se a expressão inteira do sink é sanitizada ou literal estático.

    DOMPurify.sanitize(x) + y -> False. Variável sanitizada -> True.
    Literal de string sem interpolação (conteúdo mascarado) -> True.
    """
    e = expr.strip().rstrip(";").strip()
    while e.startswith("(") and e.endswith(")"):
        inner, after = _balanced_slice(e, 0)
        if after != len(e):
            break
        e = inner.strip()
    if re.fullmatch(r"[A-Za-z_$][\w$]*", e):
        return e in sanitized_vars
    if re.fullmatch(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|`[^`$]*`", e, re.DOTALL):
        return True
    m = _SANITIZE_CALL_RE.match(e)
    if m:
        paren = e.index("(", m.start())
        _inner, after = _balanced_slice(e, paren)
        return e[after:].strip() == ""
    return False


def _iter_all_tags(content: str) -> Iterator[tuple[int, str, str]]:
    """Todas as tags de abertura (nome minúsculo, attrs crus), balanceadas."""
    tag_start_re = re.compile(r"<([a-zA-Z][a-zA-Z0-9-]*(?:\.[a-zA-Z][\w]*)?)(?=[\s/>])")
    pos = 0
    while True:
        match = tag_start_re.search(content, pos)
        if match is None:
            return
        name_end = match.end(1)
        close_idx = _scan_opening_tag_end(content, name_end)
        if close_idx is None:
            return
        raw_attrs = content[name_end:close_idx]
        if raw_attrs.endswith("/"):
            raw_attrs = raw_attrs[:-1]
        yield match.start(), match.group(1).lower(), raw_attrs
        pos = close_idx + 1


_ATTR_VALUE_RE = re.compile(
    r"(?P<name>[A-Za-z_:][\w:.-]*)\s*=\s*(?:"
    r"\"(?P<dq>[^\"]*)\"|'(?P<sq>[^']*)'|\{\s*\"(?P<jdq>[^\"]*)\"\s*\}|\{\s*'(?P<jsq>[^']*)'\s*\}"
    r"|\{\s*`(?P<jtpl>[^`]*)`\s*\}|\{(?P<expr>[^}]*)\}|(?P<bare>[^\s\"'>]+))"
)


def _attr_values(attrs: str) -> dict[str, list[str]]:
    """Mapa nome(minúsculo) -> valores literais/expressões dos atributos da tag."""
    result: dict[str, list[str]] = {}
    for m in _ATTR_VALUE_RE.finditer(attrs):
        value = next(
            (m.group(g) for g in ("dq", "sq", "jdq", "jsq", "jtpl", "expr", "bare")
             if m.group(g) is not None),
            "",
        )
        result.setdefault(m.group("name").lower(), []).append(value)
    return result


def _decode_url_value(value: str) -> str:
    """Decodifica entidades HTML e percent-encoding do esquema, remove controles."""
    decoded = value
    for _ in range(3):
        unescaped = _html.unescape(decoded)
        if unescaped == decoded:
            break
        decoded = unescaped
    decoded = re.sub(
        r"%([0-9A-Fa-f]{2})",
        lambda m: chr(int(m.group(1), 16)) if int(m.group(1), 16) < 128 else m.group(0),
        decoded,
    )
    return re.sub(r"[\x00-\x20\x7f]+", "", decoded).lower()


_DANGEROUS_SCHEMES = ("javascript:", "vbscript:", "data:text/html")


def _is_dangerous_url(value: str) -> bool:
    decoded = _decode_url_value(value.strip().strip("\"'`"))
    return decoded.startswith(_DANGEROUS_SCHEMES)


_SENSITIVE_ID_PARTS = frozenset({
    "token", "secret", "password", "passwd", "jwt", "cpf", "cvv", "credential",
})


def _identifier_is_sensitive(identifier: str) -> bool:
    """True se o identificador denota credencial (authToken, access_token, apiKey...)."""
    parts = [p.lower() for p in re.split(r"_+|(?<=[a-z0-9])(?=[A-Z])", identifier) if p]
    if not parts:
        return False
    if parts[-1] in _SENSITIVE_ID_PARTS:
        return True
    if any(parts[i:i + 2] == ["api", "key"] for i in range(len(parts) - 1)):
        return True
    if any(
        part in _SENSITIVE_ID_PARTS and parts[i + 1] in {"value", "data", "string"}
        for i, part in enumerate(parts[:-1])
    ):
        return True
    return len(parts) == 1 and parts[0] in _SENSITIVE_ID_PARTS | {"auth"}


_CLASS_SIZE_RE = re.compile(
    r"(?:^|\s)(?P<variant>[a-z]+:)?(?P<kind>min-h|h|size|py)-"
    r"(?P<val>\d+(?:\.\d+)?|\[(?P<arb>\d+(?:\.\d+)?)(?P<unit>px|rem|em)\])"
    r"(?=\s|$)"
)


def _class_height_px(class_value: str) -> tuple[float | None, float | None, bool]:
    """(altura explícita px, padding vertical total px, tem variante >=44px).

    Escala Tailwind: unidade = 4px (h-8 = 32px, h-11 = 44px, py-1 = 4+4px).
    """
    height: float | None = None
    padding_y: float | None = None
    responsive_ok = False
    for m in _CLASS_SIZE_RE.finditer(" " + class_value + " "):
        if m.group("arb"):
            px = float(m.group("arb")) * (16.0 if m.group("unit") in ("rem", "em") else 1.0)
        else:
            px = float(m.group("val")) * 4.0
        kind = m.group("kind")
        if kind == "py":
            if m.group("variant") is None:
                padding_y = px * 2.0
            continue
        if m.group("variant"):
            if px >= TOUCH_MIN_TOUCH_PX:
                responsive_ok = True
            continue
        height = px if height is None else max(height, px)
    return height, padding_y, responsive_ok


def _parse_suppressions(raw_lines: list[str]) -> tuple[dict[int, dict[str, str]], list[tuple[int, str]]]:
    """Diretivas válidas por linha-alvo e diretivas inválidas (linha, motivo).

    A diretiva vale para a própria linha e para a seguinte. Válida exige
    regra na allowlist e justificativa com >= 12 caracteres.
    """
    valid: dict[int, dict[str, str]] = {}
    invalid: list[tuple[int, str]] = []
    for idx, line in enumerate(raw_lines, start=1):
        m = IGNORE_DIRECTIVE_RE.search(line)
        if not m:
            continue
        justification = (m.group(2) or "").strip()
        for token in m.group(1).split(","):
            rule = token.strip()
            if not rule:
                continue
            if rule not in SUPPRESSIBLE_RULES:
                invalid.append((idx, f"regra '{rule}' fora da allowlist de supressão"))
            elif len(justification) < MIN_SUPPRESSION_JUSTIFICATION:
                invalid.append((
                    idx,
                    f"justificativa de supressão de '{rule}' com {len(justification)} "
                    f"caracteres (< {MIN_SUPPRESSION_JUSTIFICATION})",
                ))
            else:
                valid.setdefault(idx, {})[rule] = justification
                valid.setdefault(idx + 1, {})[rule] = justification
    return valid, invalid


class UICodeGate:
    """Motor estático determinístico de auditoria de código UI (STRIDE + WCAG 2.2 + CWV/DTCG + SOLID)."""

    def audit_file(
        self,
        file_path: Path,
        has_global_reduced_motion: bool = False,
        suppressions_out: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        content = file_path.read_text(encoding="utf-8", errors="replace")
        raw_lines = content.splitlines()
        clean_content = strip_comments_preserve_lines(content)
        clean_lines = clean_content.splitlines()
        # Strings literais mascaradas (valores de atributo preservados):
        # "eval(1) <img>" em string não é sink nem tag.
        code_content = (
            clean_content if file_path.suffix.lower() in {".html", ".vue", ".svelte"}
            else mask_string_literals(clean_content)
        )
        code_lines = code_content.splitlines()
        ext = file_path.suffix.lower()
        rel_str = file_path.as_posix()
        violations: list[dict[str, Any]] = []
        suppressions, invalid_suppressions = _parse_suppressions(raw_lines)

        def add(line_no: int, domain: str, rule: str, severity: str, message: str, fix: str) -> None:
            justification = suppressions.get(line_no, {}).get(rule)
            if justification is not None:
                if suppressions_out is not None:
                    suppressions_out.append({
                        "file": rel_str, "line": line_no, "rule": rule,
                        "justification": justification,
                    })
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

        for line_no, reason in invalid_suppressions:
            violations.append({
                "file": rel_str, "line": line_no, "domain": "GATE",
                "rule": "UI_GATE_INVALID_SUPPRESSION", "severity": "ERROR",
                "message": f"Diretiva ui-gate-ignore inválida: {reason}.",
                "suggestion": "Suprimir só regra da allowlist, com justificativa >= 12 caracteres; STRIDE_* não é suprimível.",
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

        # 1a. Sinks de execução e HTML sobre conteúdo com strings mascaradas.
        # Sanitizer só absolve envolvendo a expressão inteira do sink
        # (ou variável cujo RHS inteiro é a chamada); vizinhança não absolve.
        sanitized_vars = _sanitized_variables(code_content)
        for m in CODE_EXEC_SINK_RE.finditer(code_content):
            add(
                _line_number_at(code_content, m.start()),
                "STRIDE", "STRIDE_CODE_EXEC", "ERROR",
                "Execução dinâmica de código (eval/Function/document.write/timer string) bloqueada.",
                "Remover execução dinâmica de strings e usar lógica declarativa tipada.",
            )
        sink_patterns: list[tuple[re.Pattern[str], str]] = [
            (re.compile(r"\.\s*(?:innerHTML|outerHTML)\s*\+?=\s*"), "assign"),
            (re.compile(r"\.\s*insertAdjacentHTML\s*\("), "second_arg"),
            (re.compile(r"\.\s*createContextualFragment\s*\("), "first_arg"),
            (re.compile(r"\bdangerouslySetInnerHTML\s*=\s*\{\{\s*__html\s*:\s*"), "jsx_expr"),
            (re.compile(r"\bv-html\s*=\s*\"([^\"]*)\""), "attr_expr"),
            (re.compile(r"\{@html\s+"), "svelte_expr"),
            (re.compile(r"\bsrcdoc\s*=\s*"), "assign"),
        ]
        for pattern, kind in sink_patterns:
            for m in pattern.finditer(code_content):
                if kind == "assign":
                    rest = code_content[m.end():]
                    expr = re.split(r"[;\n]", rest, maxsplit=1)[0]
                    # remove fechamento JSX residual de srcdoc={...}
                    expr = expr.strip()
                    if expr.startswith("{") and expr.endswith("}"):
                        expr = expr[1:-1]
                elif kind in ("first_arg", "second_arg"):
                    args_inner, _after = _balanced_slice(code_content, m.end() - 1)
                    args = _split_top_level_args(args_inner)
                    expr = args[1] if kind == "second_arg" and len(args) > 1 else (args[0] if args else "")
                elif kind == "jsx_expr":
                    expr = re.split(r"\}\s*\}", code_content[m.end():], maxsplit=1)[0]
                elif kind == "attr_expr":
                    expr = m.group(1)
                else:  # svelte_expr
                    expr = re.split(r"\}", code_content[m.end():], maxsplit=1)[0]
                if not _expr_is_sanitized(expr, sanitized_vars):
                    add(
                        _line_number_at(code_content, m.start()),
                        "STRIDE", "STRIDE_XSS_SINK", "ERROR",
                        "Injeção dinâmica de HTML sem sanitização envolvendo a expressão do sink.",
                        "Renderizar texto puro escapado ou usar DOMPurify.sanitize(expr) como expressão inteira do sink.",
                    )
        # postMessage com targetOrigin '*'
        for m in re.finditer(r"\.postMessage\s*\(", code_content):
            args_inner, _after = _balanced_slice(code_content, m.end() - 1)
            # args no conteúdo original (mesmos offsets) para ver o literal '*'
            orig_inner = clean_content[m.end():m.end() + len(args_inner)]
            args = _split_top_level_args(orig_inner)
            if len(args) >= 2 and args[1].strip() in ("'*'", '"*"', "`*`"):
                add(
                    _line_number_at(code_content, m.start()),
                    "STRIDE", "STRIDE_WILDCARD_POSTMESSAGE", "ERROR",
                    "Chamada postMessage com targetOrigin curinga '*' expõe dados a origens arbitrárias.",
                    "Especificar targetOrigin exato e validar event.origin contra allowlist.",
                )
        # Storage sensível: chave literal, chave-variável ou valor-variável de credencial
        for m in re.finditer(r"\b(?:localStorage|sessionStorage)\.setItem\s*\(", code_content):
            args_inner, _after = _balanced_slice(code_content, m.end() - 1)
            orig_inner = clean_content[m.end():m.end() + len(args_inner)]
            args = _split_top_level_args(orig_inner)
            if len(args) < 2:
                continue
            key, value = args[0].strip(), args[1].strip()
            key_literal = key.strip("\"'`")
            sensitive = (
                bool(re.search(SENSITIVE_KEYWORDS_PATTERN, key_literal, re.IGNORECASE))
                if key[:1] in "\"'`" else _identifier_is_sensitive(key.split(".")[-1])
            )
            value_idents = re.findall(r"[A-Za-z_$][\w$]*", value)
            if not sensitive:
                sensitive = any(_identifier_is_sensitive(i) for i in value_idents)
            if sensitive:
                add(
                    _line_number_at(code_content, m.start()),
                    "STRIDE", "STRIDE_SENSITIVE_STORAGE", "ERROR",
                    "Persistência de credencial, token ou PII em localStorage ou sessionStorage.",
                    "Utilizar sessão via cookie HttpOnly; Secure ou manter token efêmero apenas em memória.",
                )
        for idx, line in enumerate(code_lines, start=1):
            if SENSITIVE_STORAGE_RE.search(line) and ".setItem" not in line:
                add(
                    idx,
                    "STRIDE", "STRIDE_SENSITIVE_STORAGE", "ERROR",
                    "Persistência de credencial, token ou PII em localStorage ou sessionStorage.",
                    "Utilizar sessão via cookie HttpOnly; Secure ou manter token efêmero apenas em memória.",
                )
            # Atribuição JS a propriedade de URL com esquema executável (entidades decodificadas)
            for m_url in re.finditer(
                r"\.\s*(?:href|src|action|formaction)\s*=\s*[\"'`]([^\"'`]*)[\"'`]",
                clean_lines[idx - 1] if idx - 1 < len(clean_lines) else "",
            ):
                if _is_dangerous_url(m_url.group(1)):
                    add(
                        idx,
                        "STRIDE", "STRIDE_DANGEROUS_URL", "ERROR",
                        "Protocolo executável (javascript:/data:text/html/vbscript:) detectado em atributo de URL.",
                        "Usar <button type='button'> para ações ou validar URLs permitindo apenas https:/mailto:/tel:.",
                    )
            if PUBLIC_SECRET_RE.search(line):
                add(
                    idx,
                    "STRIDE", "STRIDE_PUBLIC_SECRET", "ERROR",
                    "Variável pública de bundle cliente referencia segredo ou chave privada.",
                    "Mover segredo para o backend; nunca expor chaves privadas em NEXT_PUBLIC_*/VITE_*.",
                )
            if ext in {".ts", ".tsx"} and TS_ANY_RE.search(line):
                add(
                    idx,
                    "SOLID", "SOLID_ANY_TYPE", "ERROR",
                    "Uso de tipo inseguro 'any' viola contratos estritos ISP e fronteira de validação.",
                    "Declarar interface concreta, Discriminated Union ou validar 'unknown' na fronteira.",
                )
            if LAYOUT_THRASH_RE.search(line):
                add(
                    idx,
                    "MOTION", "MOTION_LAYOUT_THRASHING", "WARNING",
                    "Transição em 'all' ou propriedade geométrica de layout causa repintura cara.",
                    "Animar exclusivamente transform, opacity ou clip-path com curva cubic-bezier explícita.",
                )
            if OUTLINE_NONE_RE.search(line):
                window = "\n".join(code_lines[max(0, idx - 2): min(len(code_lines), idx + 3)])
                if not FOCUS_VISIBLE_RE.search(window):
                    add(
                        idx,
                        "WCAG", "A11Y_OUTLINE_REMOVED", "ERROR",
                        "Remoção de contorno de foco ('outline: none') sem substituto ':focus-visible' adjacente.",
                        "Preservar foco nativo ou definir anel ':focus-visible' >= 2px com contraste >= 3.0:1.",
                    )


        # 2. Multi-line Markup checks with balanced tag scanner
        if ext in MARKUP_EXTENSIONS:
            # Handler inline, URL perigosa (entidades/JSX/sem aspas), tabnabbing, alvo de toque
            for start, tag_name, attrs in _iter_all_tags(code_content):
                ln = _line_number_at(code_content, start)
                values = _attr_values(attrs)
                for attr_name in re.findall(r"(?<![\w-])(on[a-z]+)\s*=", attrs):
                        add(
                            ln, "STRIDE", "STRIDE_INLINE_HANDLER", "ERROR",
                            f"Handler inline '{attr_name}=' em <{tag_name}> executa string como código.",
                            "Registrar listener com addEventListener ou handler do framework (onClick={fn}).",
                        )
                for url_attr in ("href", "src", "action", "formaction", "xlink:href"):
                    for value in values.get(url_attr, []):
                        if _is_dangerous_url(value):
                            add(
                                ln, "STRIDE", "STRIDE_DANGEROUS_URL", "ERROR",
                                "Protocolo executável (javascript:/data:text/html/vbscript:) detectado em atributo de URL.",
                                "Usar <button type='button'> para ações ou validar URLs permitindo apenas https:/mailto:/tel:.",
                            )
                if tag_name == "a":
                    targets = [v.strip().strip("\"'`").lower() for v in values.get("target", [])]
                    if "_blank" in targets:
                        rel_tokens = set()
                        for rel in values.get("rel", []):
                            rel_tokens.update(rel.strip().strip("\"'`").lower().split())
                        if not rel_tokens & {"noopener", "noreferrer"}:
                            add(
                                ln, "STRIDE", "STRIDE_TABNABBING", "ERROR",
                                "Link externo com target='_blank' sem rel='noopener noreferrer'.",
                                "Adicionar rel='noopener noreferrer' ao elemento <a>.",
                            )
                # Alvo de toque: só controle interativo com classe de tamanho explícita
                class_value = " ".join(values.get("class", []) + values.get("classname", []))
                input_type = (values.get("type", [""])[0].strip().strip("\"'`").lower()
                              if tag_name == "input" else "")
                is_interactive = (
                    tag_name in {"button", "a", "select", "textarea"}
                    or (tag_name == "input" and input_type not in EXCLUDED_INPUT_TYPES)
                    or "button" in [v.strip().strip("\"'`").lower() for v in values.get("role", [])]
                )
                if is_interactive and class_value:
                    height_px, padding_y_px, responsive_ok = _class_height_px(class_value)
                    if input_type in {"checkbox", "radio"}:
                        if height_px is not None and height_px < CHECKBOX_MIN_PX:
                            add(
                                ln, "WCAG", "A11Y_SMALL_CHECKBOX", "WARNING",
                                f"Checkbox/radio com {height_px:.0f}px < {CHECKBOX_MIN_PX:.0f}px (WCAG 2.2 AA 2.5.8).",
                                "Ampliar para >= 24px ou garantir área de toque >= 44px via <label> clicável.",
                            )
                    elif height_px is not None and height_px < TOUCH_MIN_DESKTOP_PX:
                        add(
                            ln, "WCAG", "A11Y_TOUCH_TARGET", "ERROR",
                            f"Alvo de toque com altura {height_px:.0f}px < {TOUCH_MIN_DESKTOP_PX:.0f}px (mínimo desktop).",
                            "Usar min-h-11 (44px) ou, no mínimo desktop, h-8/min-h-8 (32px) com variante touch >= 44px.",
                        )
                    elif (
                        height_px is not None and height_px < TOUCH_MIN_TOUCH_PX
                        and not responsive_ok
                    ):
                        add(
                            ln, "WCAG", "A11Y_TOUCH_TARGET_TOUCH", "WARNING",
                            f"Alvo de toque com altura {height_px:.0f}px passa desktop (32px) e falha touch (44px).",
                            "Adicionar variante responsiva >= 44px (ex.: min-h-11) ou justificar a densidade desktop.",
                        )
                    elif height_px is None and padding_y_px is not None and padding_y_px < 16.0:
                        add(
                            ln, "WCAG", "A11Y_TOUCH_TARGET_TOUCH", "WARNING",
                            f"Controle só com padding vertical total de {padding_y_px:.0f}px, sem altura mínima >= 32px.",
                            "Declarar min-h-11 (44px touch) ou min-h-8 (32px desktop) explícito.",
                        )


            for start, _tag, attrs in iter_balanced_tags(code_content, frozenset({"div", "span"})):
                if CLICK_ATTR_RE.search(attrs):
                    if not (A11Y_INTERACTIVE_ATTRS_RE.search(attrs) and A11Y_KEY_HANDLER_RE.search(attrs)):
                        add(
                            _line_number_at(code_content, start),
                            "WCAG",
                            "A11Y_NON_SEMANTIC_CLICK",
                            "ERROR",
                            "Elemento não semântico (<div> ou <span>) com evento de clique sem suporte nativo a teclado.",
                            "Substituir por <button type='button'> ou <a href='...'>.",
                        )

            for start, _tag, attrs in iter_balanced_tags(code_content, frozenset({"img"})):
                ln = _line_number_at(code_content, start)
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

            has_wrapping_label = "<label" in code_content.lower()
            bound_fors = set(
                re.findall(r"\b(?:for|htmlFor)\s*=\s*['\"]([^'\"]+)['\"]", code_content)
            )
            for start, _tag, attrs in iter_balanced_tags(code_content, frozenset({"input"})):
                type_match = INPUT_TYPE_ATTR_RE.search(attrs)
                if type_match and type_match.group(1).lower() in EXCLUDED_INPUT_TYPES:
                    continue
                if ARIA_LABEL_ATTR_RE.search(attrs):
                    continue
                id_match = ID_ATTR_RE.search(attrs)
                if id_match and id_match.group(1) in bound_fors:
                    continue
                ln = _line_number_at(code_content, start)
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
            for start, _tag, attrs in iter_balanced_tags(code_content, frozenset({"meta"})):
                if META_VIEWPORT_NAME_RE.search(attrs):
                    content_match = META_CONTENT_RE.search(attrs)
                    if content_match and VIEWPORT_ZOOM_BLOCK_RE.search(content_match.group(1)):
                        add(
                            _line_number_at(code_content, start),
                            "WCAG",
                            "A11Y_VIEWPORT_ZOOM_BLOCKED",
                            "ERROR",
                            "Meta viewport bloqueia zoom do usuário (user-scalable=no ou maximum-scale=1).",
                            "Remover user-scalable=no e maximum-scale=1 para cumprir WCAG 2.2 AA (1.4.4).",
                        )

            # Icon-only <button> or <a> without accessible name
            for start, tag_name, attrs in iter_balanced_tags(code_content, frozenset({"button", "a"})):
                if ACCESSIBLE_NAME_ATTR_RE.search(attrs):
                    continue
                self_closing, inner = _find_inner_content(code_content, start, tag_name)
                if self_closing or not inner:
                    continue
                if not SVG_BLOCK_RE.search(inner):
                    continue
                stripped = SVG_BLOCK_RE.sub("", inner)
                stripped = re.sub(r"<[^>]+>", "", stripped).strip()
                if not stripped:
                    add(
                        _line_number_at(code_content, start),
                        "WCAG",
                        "A11Y_ICON_BUTTON_NO_NAME",
                        "ERROR",
                        f"Elemento <{tag_name}> contém apenas ícone SVG sem aria-label, aria-labelledby ou title.",
                        "Adicionar aria-label descritivo ou texto visível/sr-only dentro do controle.",
                    )

            # <canvas> fallback when Three.js is used
            if any(
                code_content[m.start():m.start() + 1].strip()
                for m in THREE_USAGE_RE.finditer(clean_content)
            ):
                for start, tag_name, attrs in iter_balanced_tags(code_content, frozenset({"canvas"})):
                    if ARIA_LABEL_ATTR_RE.search(attrs) or ROLE_IMG_RE.search(attrs):
                        continue
                    self_closing, inner = _find_inner_content(code_content, start, tag_name)
                    text_fallback = "" if self_closing else re.sub(r"<[^>]+>", "", inner).strip()
                    if not text_fallback:
                        add(
                            _line_number_at(code_content, start),
                            "WCAG",
                            "A11Y_CANVAS_NO_FALLBACK",
                            "WARNING",
                            "Elemento <canvas> com Three.js sem aria-label, role='img' ou fallback textual.",
                            "Adicionar aria-label/role='img' no <canvas> ou descrição fallback interna.",
                        )

            for m in INLINE_FETCH_JSX_RE.finditer(code_content):
                add(
                    _line_number_at(code_content, m.start()),
                    "SOLID",
                    "SOLID_INLINE_FETCH_JSX",
                    "WARNING",
                    "Chamada HTTP direta dentro de handler JSX acopla camada visual à infraestrutura (SRP/DIP).",
                    "Extrair transporte para Gateway/Service injetado ou Headless Hook com AbortController.",
                )

        # 3. DTCG: cor literal fora da camada de tokens. Exempção por CONTEÚDO
        # (linha de definição de token), nunca por nome de arquivo: tokens.css
        # com regra comum reprova; card.css definindo --token passa nessa linha.
        token_def_line_re = re.compile(
            r"(?:--?[A-Za-z][\w-]*\s*:\s*#|\$[A-Za-z][\w-]*\s*:\s*#|\$value\s*:\s*[\"']#)"
        )
        if ext in MARKUP_EXTENSIONS or ext in STYLE_EXTENSIONS:
            dtcg_content = _mask_svg_blocks_preserve_lines(code_content) if ext in MARKUP_EXTENSIONS else code_content
            for idx, line in enumerate(dtcg_content.splitlines(), start=1):
                if ext in MARKUP_EXTENSIONS and ("stroke=" in line or "fill=" in line or "stop-color" in line):
                    continue
                if token_def_line_re.search(line):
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
        if ext in JS_EXTENSIONS:
            # Hex numérico Three.js (0xRRGGBB) fora de definição de token nomeada
            # Só definição nomeada de token exime; `color: 0x...` inline não.
            token_const_re = re.compile(
                r"\b(?:const|let|var)\s+\w*(?:COLOR|TOKEN|PALETTE|THEME)\w*\s*=",
                re.IGNORECASE,
            )
            for idx, line in enumerate(code_lines, start=1):
                m_num = re.search(r"\b0x[0-9A-Fa-f]{6}\b", line)
                if m_num and not token_const_re.search(line):
                    add(
                        idx,
                        "DTCG",
                        "DTCG_HARDCODED_COLOR",
                        "WARNING",
                        f"Cor numérica '{m_num.group(0)}' codificada diretamente fora da camada de tokens.",
                        "Definir constante de token nomeada (ex.: const COLOR_PRIMARY = 0x...) e consumi-la.",
                    )

        # 4. Stylesheet reduced-motion check (respects global @media across audited stylesheets)
        if ext in STYLE_EXTENSIONS and CSS_ANIMATION_TRIGGER_RE.search(code_content):
            if not REDUCED_MOTION_RE.search(code_content) and not has_global_reduced_motion:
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
            uses_gsap = any(
                code_content[m.start():m.start() + 1].strip()
                for m in GSAP_IMPORT_OR_REF_RE.finditer(clean_content)
            )
            if ext in REACT_EXTENSIONS and GSAP_CALL_RE.search(code_content) and not GSAP_CONTEXT_GUARD_RE.search(code_content):
                m_gsap = GSAP_CALL_RE.search(code_content)
                add(
                    _line_number_at(code_content, m_gsap.start()) if m_gsap else 1,
                    "MOTION",
                    "GSAP_REACT_NO_CONTEXT",
                    "ERROR",
                    "Uso de gsap.* em componente React sem useGSAP, gsap.context ou gsap.matchMedia.",
                    "Encapsular animações React em useGSAP(() => { ... }, { scope }) para limpeza segura.",
                )

            if uses_gsap and GSAP_PLUGIN_USE_RE.search(code_content) and not GSAP_REGISTER_PLUGIN_RE.search(code_content):
                m_plugin = GSAP_PLUGIN_USE_RE.search(code_content)
                add(
                    _line_number_at(code_content, m_plugin.start()) if m_plugin else 1,
                    "MOTION",
                    "GSAP_MISSING_REGISTER_PLUGIN",
                    "ERROR",
                    "Plugin GSAP referenciado sem gsap.registerPlugin(...) no módulo.",
                    "Registrar plugins explicitamente com gsap.registerPlugin(...) antes do uso.",
                )

            if THREE_RESOURCE_RE.search(code_content) and not DISPOSE_CALL_RE.search(code_content):
                m_three = THREE_RESOURCE_RE.search(code_content)
                add(
                    _line_number_at(code_content, m_three.start()) if m_three else 1,
                    "CWV",
                    "THREE_NO_DISPOSE",
                    "ERROR",
                    "Recursos Three.js instanciados sem rotina .dispose() no módulo (vazamento de VRAM).",
                    "Chamar .dispose() em geometrias, materiais, texturas e WebGLRenderer no cleanup.",
                )

            if JS_MOTION_TRIGGER_RE.search(code_content) and not JS_REDUCED_GUARD_RE.search(code_content):
                m_jm = JS_MOTION_TRIGGER_RE.search(code_content)
                add(
                    _line_number_at(code_content, m_jm.start()) if m_jm else 1,
                    "MOTION",
                    "MOTION_NO_REDUCED_GUARD_JS",
                    "WARNING",
                    "Animação imperativa JS e WebGL sem gsap.matchMedia ou prefers-reduced-motion.",
                    "Proteger loops e tweens com gsap.matchMedia() ou checagem prefers-reduced-motion.",
                )

        if ext in JS_EXTENSIONS or ext in STYLE_EXTENSIONS:
            for idx, line in enumerate(clean_lines, start=1):
                ease_match = LINEAR_EASE_RE.search(line)
                if ease_match and code_lines[idx - 1][ease_match.start():ease_match.start() + 1].strip():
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
        all_suppressions: list[dict[str, Any]] = []
        for f in files:
            all_violations.extend(
                self.audit_file(
                    f,
                    has_global_reduced_motion=has_global_reduced_motion,
                    suppressions_out=all_suppressions,
                )
            )
        if not files:
            # Fail-closed: caminho sem arquivos elegíveis nunca aprova.
            all_violations.append({
                "file": target.as_posix(), "line": 1, "domain": "GATE",
                "rule": "UI_GATE_NO_FILES", "severity": "ERROR",
                "message": "Nenhum arquivo elegível auditado (files_scanned=0).",
                "suggestion": "Apontar --path para arquivo ou diretório com código de interface suportado.",
            })

        sev_rank = {"ERROR": 0, "WARNING": 1}
        all_violations.sort(key=lambda v: (sev_rank.get(v["severity"], 2), v["file"], v["line"], v["rule"]))

        errors = sum(1 for v in all_violations if v["severity"] == "ERROR")
        warnings = sum(1 for v in all_violations if v["severity"] == "WARNING")
        by_domain: dict[str, int] = {}
        for v in all_violations:
            by_domain[v["domain"]] = by_domain.get(v["domain"], 0) + 1

        if not files:
            status, exit_code = "FAILED", 3
        elif errors > 0 or (strict and warnings > 0):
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
            "skill_version": VERSION,
            "summary": {
                "errors": errors,
                "warnings": warnings,
                "suppressions": len(all_suppressions),
                "by_domain": by_domain,
            },
            "violations": all_violations,
            "suppressions": all_suppressions,
        }


def format_compact_summary(payload: dict[str, Any], report_path: Path) -> str:
    """Formata sumário compacto de até 10 linhas para stdout."""
    s = payload["summary"]
    domains_str = ", ".join(f"{k}:{v}" for k, v in sorted(s["by_domain"].items())) or "none"
    lines = [
        f"UI_CODE_GATE [{payload['status']}] files={payload['files_scanned']} strict={payload['strict']} exit={payload['exit_code']}",
        f"Summary: errors={s['errors']} warnings={s['warnings']} suppressions={s.get('suppressions', 0)} domains=({domains_str})",
        f"Report: {report_path.as_posix()}",
    ]
    for v in payload["violations"][:5]:
        fname = Path(v["file"]).name
        lines.append(f"- {fname}:L{v['line']} [{v['severity']}/{v['domain']}] {v['rule']}: {v['message']}")
    if len(payload["violations"]) > 5:
        lines.append(f"... +{len(payload['violations']) - 5} more violations in report.")
    return "\n".join(lines[:10])


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # erro de uso = exit 3, não 2 (WARNING)
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        description=f"Static UI quality gate (heurísticas) ui-ux-orchestrator v{VERSION}",
        epilog="Exit codes: 0=PASSED | 1=FAILED | 2=WARNING | 3=uso/IO/zero arquivos | 4=SKIPPED (STE)",
    )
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
