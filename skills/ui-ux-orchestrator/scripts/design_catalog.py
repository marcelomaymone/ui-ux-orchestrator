#!/usr/bin/env python3
"""
Motor Determinístico de Descoberta de Domínio, Contraste WCAG 2.2 e Exportação W3C DTCG.

Substitui bancos pesados por consulta instantânea stdlib sobre `resources/ui-ux-catalog.json`,
emitindo sumário compacto de até 10 linhas no stdout para máxima economia de tokens.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parent.parent / "resources" / "ui-ux-catalog.json"
HEX_RE = re.compile(r"^#?[0-9A-Fa-f]{6}$")


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return ascii_only.lower()


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]{2,}", _normalize(text))


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Converte string hexadecimal `#RRGGBB` em tupla inteira `(R, G, B)`."""
    cleaned = hex_color.strip()
    if not HEX_RE.match(cleaned):
        raise ValueError(f"Invalid 6-digit hex color: {hex_color}")
    raw = cleaned.lstrip("#")
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)


def relative_luminance(hex_color: str) -> float:
    """Calcula luminância relativa conforme fórmula oficial W3C WCAG 2.2."""
    r, g, b = hex_to_rgb(hex_color)
    channels: list[float] = []
    for channel in (r / 255.0, g / 255.0, b / 255.0):
        if channel <= 0.04045:
            channels.append(channel / 12.92)
        else:
            channels.append(((channel + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    """Retorna razão de contraste WCAG `(L1 + 0.05) / (L2 + 0.05)` entre duas cores."""
    lum_a = relative_luminance(fg_hex)
    lum_b = relative_luminance(bg_hex)
    lighter, darker = (lum_a, lum_b) if lum_a >= lum_b else (lum_b, lum_a)
    return (lighter + 0.05) / (darker + 0.05)


def validate_output_path(out_path: Path, allow_outside_cwd: bool = False) -> Path:
    """Garante ausência de symlinks e confinamento do arquivo exportado ao workspace."""
    if out_path.is_symlink():
        raise ValueError(f"Output path cannot be a symlink: {out_path}")
    cwd_resolved = Path.cwd().resolve()
    resolved = out_path.resolve()
    if not allow_outside_cwd and not resolved.is_relative_to(cwd_resolved):
        raise ValueError(
            f"Output path '{out_path}' resolves outside current working directory. "
            "Use --allow-outside-cwd to override."
        )
    for parent in resolved.parents:
        if parent == cwd_resolved.parent:
            break
        if parent.exists() and parent.is_symlink():
            raise ValueError(f"Symlink ancestor is not allowed: {parent}")
    return resolved


def load_catalog(catalog_path: Path | None = None) -> dict[str, Any]:
    """Carrega e valida o catálogo JSON de verticais UI/UX."""
    target = catalog_path or DEFAULT_CATALOG_PATH
    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("verticals"), list):
        raise ValueError(f"Invalid catalog schema at {target}")
    return data


def verify_vertical_contrasts(vertical: dict[str, Any]) -> list[str]:
    """Valida se todos os pares semânticos light e dark cumprem WCAG 2.2 AA."""
    failures: list[str] = []
    vid = vertical.get("id", "unknown")
    for mode_key in ("tokens_light", "tokens_dark"):
        tokens = vertical.get(mode_key, {})
        text_pairs = [
            ("text_primary", "bg_canvas", 4.5),
            ("text_primary", "bg_surface", 4.5),
            ("text_primary", "bg_elevated", 4.5),
            ("text_secondary", "bg_canvas", 4.5),
            ("text_secondary", "bg_surface", 4.5),
            ("text_secondary", "bg_elevated", 4.5),
            ("action_primary_fg", "action_primary", 4.5),
            ("status_danger", "bg_surface", 4.5),
            ("status_success", "bg_surface", 4.5),
            ("border_focus", "bg_canvas", 3.0),
            ("border_focus", "bg_surface", 3.0),
        ]
        for fg_key, bg_key, threshold in text_pairs:
            ratio = contrast_ratio(tokens[fg_key], tokens[bg_key])
            if ratio < threshold:
                failures.append(
                    f"{vid}.{mode_key}: {fg_key}({tokens[fg_key]}) vs {bg_key}({tokens[bg_key]}) = {ratio:.2f}:1 (< {threshold}:1)"
                )
    return failures


def score_verticals(
    verticals: list[dict[str, Any]],
    query: str = "",
    archetype: str = "",
) -> list[tuple[float, dict[str, Any]]]:
    """Classifica verticais combinando IDF lexical estilo BM25 leve e filtro de arquétipo."""
    q_tokens = _tokenize(query)
    arch_norm = _normalize(archetype).replace("-", "")
    n_docs = max(len(verticals), 1)

    doc_bags: list[set[str]] = []
    for v in verticals:
        bag = set(_tokenize(v["id"] + " " + v["name"] + " " + " ".join(v.get("keywords", []))))
        bag.update(_tokenize(v.get("primary_archetype", "") + " " + v.get("surface_profile", "")))
        doc_bags.append(bag)

    df_map: dict[str, int] = {}
    for tok in set(q_tokens):
        df_map[tok] = sum(1 for bag in doc_bags if any( tok == w or w.startswith(tok) for w in bag ))

    scored: list[tuple[float, dict[str, Any]]] = []
    for idx, v in enumerate(verticals):
        score = 0.0
        kw_norm = {_normalize(k) for k in v.get("keywords", [])}
        vid_norm = _normalize(v["id"])
        bag = doc_bags[idx]

        for tok in q_tokens:
            idf = math.log(1.0 + (n_docs - df_map.get(tok, 0) + 0.5) / (df_map.get(tok, 0) + 0.5))
            if tok == vid_norm or tok in vid_norm.split("-"):
                score += 4.0 * idf
            elif tok in kw_norm:
                score += 3.0 * idf
            elif any(w.startswith(tok) or tok.startswith(w) for w in bag if len(w) >= 3):
                score += 1.5 * idf

        if arch_norm:
            p_arch = _normalize(v.get("primary_archetype", "")).replace("-", "")
            s_archs = {_normalize(a).replace("-", "") for a in v.get("secondary_archetypes", [])}
            if arch_norm == p_arch:
                score += 3.5
            elif arch_norm in s_archs:
                score += 1.75

        scored.append((round(score, 4), v))

    scored.sort(key=lambda item: (-item[0], item[1]["id"]))
    return scored


def build_dtcg_payload(vertical: dict[str, Any]) -> dict[str, Any]:
    """Gera estrutura oficial W3C Design Tokens (DTCG) com `$type` e `$value`."""
    typo = vertical["typography"]
    payload: dict[str, Any] = {
        "$description": f"W3C DTCG Semantic Tokens for {vertical['name']} ({vertical['id']})",
        "meta": {
            "vertical_id": vertical["id"],
            "surface_profile": vertical["surface_profile"],
            "primary_archetype": vertical["primary_archetype"],
            "density_default": vertical["density_default"],
        },
        "color": {"light": {}, "dark": {}},
        "typography": {
            "font-display": {"$type": "fontFamily", "$value": typo["display"]},
            "font-body": {"$type": "fontFamily", "$value": typo["body"]},
            "font-mono": {"$type": "fontFamily", "$value": typo["mono"]},
            "numeric-variant": {"$type": "string", "$value": typo["numeric_rule"]},
        },
        "spacing": {
            "unit-base": {"$type": "dimension", "$value": "4px"},
            "control-compact": {"$type": "dimension", "$value": "28px"},
            "control-comfortable": {"$type": "dimension", "$value": "36px"},
            "control-spacious": {"$type": "dimension", "$value": "44px"},
        },
        "motion": {
            "ease-out-tactile": {"$type": "cubicBezier", "$value": [0.22, 1.0, 0.36, 1.0]},
            "duration-micro": {"$type": "duration", "$value": "120ms"},
            "duration-overlay": {"$type": "duration", "$value": "200ms"},
        },
    }
    for mode_label, src_key in (("light", "tokens_light"), ("dark", "tokens_dark")):
        for tok_name, hex_val in vertical[src_key].items():
            css_name = tok_name.replace("_", "-")
            payload["color"][mode_label][css_name] = {
                "$type": "color",
                "$value": hex_val,
            }
    return payload


def build_css_tokens(vertical: dict[str, Any]) -> str:
    """Exporta tokens semânticos em CSS Custom Properties com tema dark e reduced-motion."""
    typo = vertical["typography"]
    lines = [
        f"/* W3C DTCG Semantic Tokens — {vertical['name']} ({vertical['id']}) */",
        ":root {",
        "  color-scheme: light dark;",
        f"  --font-display: '{typo['display']}', system-ui, sans-serif;",
        f"  --font-body: '{typo['body']}', system-ui, sans-serif;",
        f"  --font-mono: '{typo['mono']}', ui-monospace, monospace;",
        "  --ease-out-tactile: cubic-bezier(0.22, 1, 0.36, 1);",
        "  --duration-micro: 120ms;",
        "  --duration-overlay: 200ms;",
    ]
    for k, val in vertical["tokens_light"].items():
        lines.append(f"  --{k.replace('_', '-')}: {val};")
    lines.append("}")
    lines.append("")
    lines.append('[data-theme="dark"] {')
    for k, val in vertical["tokens_dark"].items():
        lines.append(f"  --{k.replace('_', '-')}: {val};")
    lines.append("}")
    lines.append("")
    lines.append("@media (prefers-reduced-motion: reduce) {")
    lines.append("  *, *::before, *::after {")
    lines.append("    animation-duration: 0.01ms !important;")
    lines.append("    animation-iteration-count: 1 !important;")
    lines.append("    transition-duration: 0.01ms !important;")
    lines.append("    scroll-behavior: auto !important;")
    lines.append("  }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def build_design_md_dual_spec(vertical: dict[str, Any]) -> str:
    """Exporta DESIGN_SYSTEM.md Dual-Spec (W3C DTCG + schema DESIGN.md da Sally) em STE estrito."""
    tl = vertical["tokens_light"]
    td = vertical["tokens_dark"]
    typo = vertical["typography"]
    cr_primary = contrast_ratio(tl["text_primary"], tl["bg_canvas"])
    cr_cta = contrast_ratio(tl["action_primary_fg"], tl["action_primary"])
    vid = vertical["id"]
    name = vertical["name"]
    archetype = vertical["primary_archetype"]
    profile = vertical["surface_profile"]

    lines = [
        "---",
        "artifact_type: design-system",
        "phase: ux-ui",
        "lang: pt-BR",
        "ste_mode: descriptive",
        f"vertical_catalog_id: {vid}",
        "color_schemes: light-dark",
        "version: 3.0.0",
        f"name: \"{name}\"",
        f"description: \"Dual-Spec Design System for {name} ({vid}) aligned with W3C DTCG and Sally DESIGN.md.\"",
        "colors:",
        f"  canvas: \"{tl['bg_canvas']}\"",
        f"  surface: \"{tl['bg_surface']}\"",
        f"  elevated: \"{tl['bg_elevated']}\"",
        f"  text-primary: \"{tl['text_primary']}\"",
        f"  text-secondary: \"{tl['text_secondary']}\"",
        f"  action-primary: \"{tl['action_primary']}\"",
        f"  action-primary-fg: \"{tl['action_primary_fg']}\"",
        f"  status-danger: \"{tl['status_danger']}\"",
        f"  status-success: \"{tl['status_success']}\"",
        f"  border-focus: \"{tl['border_focus']}\"",
        f"  dark-canvas: \"{td['bg_canvas']}\"",
        f"  dark-surface: \"{td['bg_surface']}\"",
        "typography:",
        f"  display: \"{typo['display']}\"",
        f"  body: \"{typo['body']}\"",
        f"  mono: \"{typo['mono']}\"",
        "rounded:",
        "  control: \"6px\"",
        "  card: \"12px\"",
        "  dialog: \"16px\"",
        "spacing:",
        "  unit: \"4px\"",
        "  compact: \"28px\"",
        "  comfortable: \"36px\"",
        "  spacious: \"44px\"",
        "components:",
        "  button-primary:",
        "    background: \"{colors.action-primary}\"",
        "    color: \"{colors.action-primary-fg}\"",
        "    radius: \"{rounded.control}\"",
        "  surface-card:",
        "    background: \"{colors.surface}\"",
        "    radius: \"{rounded.card}\"",
        "---",
        "",
        f"# Design System Dual-Spec — {name} (`DESIGN_SYSTEM.md`)",
        "",
        "> Documento canônico unificando W3C DTCG e o contrato `DESIGN.md` da Sally. Valide com `ste_linter.py --phase ux-ui --strict`.",
        "",
        "## 1. Perfil de Superfície e Direção Estética",
        "",
        f"- **Modo Dominante:** `{profile}`.",
        f"- **Arquétipo Primário:** `{archetype}`.",
        f"- **Densidade Padrão:** `{vertical['density_default']}`.",
        f"- **Direção Visual:** {vertical['aesthetic_direction']}",
        "",
        "## 2. Tipografia e Contraste Verificado",
        "",
        "| Papel Tipográfico | Tipo | Família | Métrica |",
        "| :--- | :--- | :--- | :--- |",
        f"| **Display** | `string` | `{typo['display']}` | Contraste texto base `{cr_primary:.1f}:1` (WCAG 2.2 AA). |",
        f"| **Corpo** | `string` | `{typo['body']}` | Largura entre `60ch` e `75ch`. |",
        f"| **Dados** | `string` | `{typo['mono']}` | `{typo['numeric_rule']}`. |",
        "",
        "## 3. Tokens Semânticos de Cor (W3C DTCG)",
        "",
        "| Token Semântico | Tipo | Claro | Escuro |",
        "| :--- | :--- | :--- | :--- |",
        f"| `--bg-canvas` | `color` | `{tl['bg_canvas']}` | `{td['bg_canvas']}` |",
        f"| `--bg-surface` | `color` | `{tl['bg_surface']}` | `{td['bg_surface']}` |",
        f"| `--bg-elevated` | `color` | `{tl['bg_elevated']}` | `{td['bg_elevated']}` |",
        f"| `--text-primary` | `color` | `{tl['text_primary']}` | `{td['text_primary']}` |",
        f"| `--text-secondary` | `color` | `{tl['text_secondary']}` | `{td['text_secondary']}` |",
        f"| `--action-primary` | `color` | `{tl['action_primary']}` ({cr_cta:.1f}:1) | `{td['action_primary']}` |",
        f"| `--status-danger` | `color` | `{tl['status_danger']}` | `{td['status_danger']}` |",
        f"| `--border-focus` | `color` | `{tl['border_focus']}` | `{td['border_focus']}` |",
        "",
        "## 4. Espaçamento e Motion",
        "",
        "- **Grade Espacial:** Unidade base de `4px` com controles em `28px`, `36px` ou `44px`.",
        "- **Física de Motion:** Animar apenas `transform`, `opacity` ou `clip-path` com `cubic-bezier(0.22, 1, 0.36, 1)`.",
        "- **Proteção Vestibular:** Respeitar `@media (prefers-reduced-motion: reduce)` em `0.01ms`.",
        "",
        "## 5. Segurança STRIDE e Padrão Global de Estados",
        "",
        f"- **Foco Prioritário:** {vertical['stride_focus'].replace('/', ' e ')}",
        "- **Estados e Fluxos de Navegação:** todo componente interativo implementa estados de carregamento (`skeleton`), vazio, erro e foco por teclado.",
        "",
    ]
    return "\n".join(lines)


def format_compact_match(score: float, vertical: dict[str, Any], exported: list[str]) -> str:
    """Formata saída estritamente <= 10 linhas para consumo econômico pelo LLM."""
    tl = vertical["tokens_light"]
    typo = vertical["typography"]
    cr_primary = contrast_ratio(tl["text_primary"], tl["bg_canvas"])
    cr_cta = contrast_ratio(tl["action_primary_fg"], tl["action_primary"])
    lines = [
        f"CATALOG [MATCH] id={vertical['id']} score={score:.2f} profile=\"{vertical['surface_profile']}\" archetype={vertical['primary_archetype']} density={vertical['density_default']}",
        f"Aesthetic: {vertical['aesthetic_direction']}",
        f"Typography: display=\"{typo['display']}\" body=\"{typo['body']}\" mono=\"{typo['mono']}\" ({typo['numeric_rule']})",
        f"Light Tokens: canvas={tl['bg_canvas']} surface={tl['bg_surface']} text={tl['text_primary']} ({cr_primary:.1f}:1) cta={tl['action_primary']} ({cr_cta:.1f}:1)",
        f"Charts: {vertical['chart_guidelines']}",
        f"STRIDE Focus: {vertical['stride_focus']}",
    ]
    if exported:
        lines.append("Exported: " + ", ".join(exported))
    return "\n".join(lines[:10])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deterministic UI/UX Domain & W3C DTCG Catalog CLI")
    parser.add_argument("--query", "-q", default="", help="Domain or product keywords (pt-BR or eng-US)")
    parser.add_argument("--archetype", "-a", default="", help="Target archetype (Dashboard, DataGrid, Formulario, Ecommerce, Editorial, LMS, Workspace)")
    parser.add_argument("--id", help="Exact vertical id to select")
    parser.add_argument("--list", action="store_true", help="List available vertical IDs compactly")
    parser.add_argument("--verify-contrast", action="store_true", help="Audit all catalog palettes against WCAG 2.2 AA")
    parser.add_argument("--pair", nargs=2, metavar=("FG_HEX", "BG_HEX"), help="Compute WCAG contrast ratio between two hex colors")
    parser.add_argument("--export-dtcg", help="Write W3C DTCG JSON tokens to path")
    parser.add_argument("--export-css", help="Write CSS Custom Properties tokens to path")
    parser.add_argument("--export-design-md", help="Write Dual-Spec DESIGN_SYSTEM.md (W3C DTCG + Sally DESIGN.md)")
    parser.add_argument("--allow-outside-cwd", action="store_true", help="Allow exporting files outside current working directory")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.pair:
            ratio = contrast_ratio(args.pair[0], args.pair[1])
            aa_normal = "PASS" if ratio >= 4.5 else "FAIL"
            aa_ui = "PASS" if ratio >= 3.0 else "FAIL"
            print(f"WCAG_CONTRAST fg={args.pair[0]} bg={args.pair[1]} ratio={ratio:.2f}:1 text_AA={aa_normal} ui_AA={aa_ui}")
            return 0 if ratio >= 4.5 else 1

        catalog = load_catalog()
        verticals: list[dict[str, Any]] = catalog["verticals"]

        if args.verify_contrast:
            all_failures: list[str] = []
            for v in verticals:
                all_failures.extend(verify_vertical_contrasts(v))
            if all_failures:
                print(f"CATALOG_CONTRAST [FAILED] failures={len(all_failures)}")
                for item in all_failures[:8]:
                    print(f"- {item}")
                return 1
            print(f"CATALOG_CONTRAST [PASSED] verticals={len(verticals)} pairs_checked={len(verticals) * 22} min_text=4.5:1 min_focus=3.0:1")
            return 0

        if args.list:
            ids = ", ".join(f"{v['id']}({v['primary_archetype']})" for v in verticals)
            print(f"CATALOG [LIST] count={len(verticals)}")
            print(f"Verticals: {ids}")
            return 0

        selected: dict[str, Any] | None = None
        top_score = 1.0
        if args.id:
            for v in verticals:
                if v["id"] == args.id.strip().lower():
                    selected = v
                    top_score = 10.0
                    break
            if selected is None:
                sys.stderr.write(f"Error: Unknown vertical id '{args.id}'. Use --list.\n")
                return 3
        else:
            ranked = score_verticals(verticals, query=args.query, archetype=args.archetype)
            top_score, selected = ranked[0]

        exported: list[str] = []
        if args.export_dtcg:
            dtcg_path = validate_output_path(Path(args.export_dtcg), allow_outside_cwd=args.allow_outside_cwd)
            dtcg_path.parent.mkdir(parents=True, exist_ok=True)
            dtcg_path.write_text(json.dumps(build_dtcg_payload(selected), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            exported.append(dtcg_path.as_posix())

        if args.export_css:
            css_path = validate_output_path(Path(args.export_css), allow_outside_cwd=args.allow_outside_cwd)
            css_path.parent.mkdir(parents=True, exist_ok=True)
            css_path.write_text(build_css_tokens(selected), encoding="utf-8")
            exported.append(css_path.as_posix())

        if args.export_design_md:
            md_path = validate_output_path(Path(args.export_design_md), allow_outside_cwd=args.allow_outside_cwd)
            md_path.parent.mkdir(parents=True, exist_ok=True)
            md_path.write_text(build_design_md_dual_spec(selected), encoding="utf-8")
            exported.append(md_path.as_posix())

        print(format_compact_match(top_score, selected, exported))
        return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 3


if __name__ == "__main__":
    sys.exit(main())
