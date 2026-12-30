#!/usr/bin/env python3
"""
Motor Procedural Three.js (Destilação stdlib de img2threejs/img2threejs).

Executa o pipeline em 8 estágios:
  probe     -> Inspeciona dimensões e proporção de PNG, JPEG, GIF, WEBP ou SVG (stdlib).
  init-spec -> Gera especificação JSON estruturada nos 8 estágios.
  validate  -> Valida primitivas, PBR, orçamento de performance e acessibilidade.
  codegen   -> Emite factory TypeScript `THREE.Group` com `.dispose()` e reduced-motion.

100% Python 3.10+ stdlib (zero pip). Saída de stdout <= 10 linhas.
--out confinado ao cwd (mesma política dos demais scripts; --allow-outside-cwd libera).
NaN/Infinity rejeitados em qualquer campo numérico; negativos rejeitados onde
o valor é magnitude (args de geometria, intensity, camera, PBR). Posição,
rotação e spin admitem negativo (coordenada/sentido), mas não NaN/Infinity.

Exit codes (unificados): 0=ok | 1=FAILED (validate/codegen) | 2=WARNING (n/a)
3=uso/IO | 4=SKIPPED (n/a; reservado ao STE).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _version import VERSION  # noqa: E402

REQUIRED_STAGES: tuple[str, ...] = (
    "blockout",
    "structural",
    "form",
    "material",
    "surface",
    "lighting",
    "interaction",
    "optimization",
)

SUPPORTED_PRIMITIVES: frozenset[str] = frozenset({
    "box", "sphere", "cylinder", "cone", "torus", "capsule", "lathe", "extrude", "plane",
})

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
PASCAL_NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")
MAX_PARTS = 120
MAX_LIGHTS = 4
MAX_RADIAL_SEGMENTS = 64


def _probe_png(data: bytes) -> tuple[int, int] | None:
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        w, h = struct.unpack(">II", data[16:24])
        return int(w), int(h)
    return None


def _probe_gif(data: bytes) -> tuple[int, int] | None:
    if len(data) >= 10 and data[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", data[6:10])
        return int(w), int(h)
    return None


def _probe_jpeg(data: bytes) -> tuple[int, int] | None:
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    idx = 2
    while idx + 9 < len(data):
        if data[idx] != 0xFF:
            idx += 1
            continue
        marker = data[idx + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[idx + 5: idx + 9])
            return int(w), int(h)
        if marker in (0xD8, 0xD9):
            idx += 2
            continue
        seg_len = struct.unpack(">H", data[idx + 2: idx + 4])[0]
        idx += 2 + max(seg_len, 2)
    return None


def _probe_webp(data: bytes) -> tuple[int, int] | None:
    if len(data) < 30 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    chunk = data[12:16]
    if chunk == b"VP8X" and len(data) >= 30:
        w = 1 + int.from_bytes(data[24:27], "little")
        h = 1 + int.from_bytes(data[27:30], "little")
        return w, h
    if chunk == b"VP8 " and len(data) >= 30:
        w, h = struct.unpack("<HH", data[26:30])
        return int(w & 0x3FFF), int(h & 0x3FFF)
    if chunk == b"VP8L" and len(data) >= 25:
        bits = struct.unpack("<I", data[21:25])[0]
        w = (bits & 0x3FFF) + 1
        h = ((bits >> 14) & 0x3FFF) + 1
        return int(w), int(h)
    return None


def _parse_svg_dim(raw: str | None) -> float | None:
    if not raw:
        return None
    m = re.match(r"\s*([0-9]+(?:\.[0-9]+)?)", raw)
    return float(m.group(1)) if m else None


def _probe_svg(path: Path) -> tuple[int, int] | None:
    root = ET.parse(path).getroot()
    vb = root.attrib.get("viewBox")
    if vb:
        parts = re.split(r"[\s,]+", vb.strip())
        if len(parts) == 4:
            return int(round(float(parts[2]))), int(round(float(parts[3])))
    w = _parse_svg_dim(root.attrib.get("width"))
    h = _parse_svg_dim(root.attrib.get("height"))
    if w and h:
        return int(round(w)), int(round(h))
    return None


def probe_image(image_path: Path) -> dict[str, Any]:
    """Lê dimensões e proporção de uma imagem de referência sem dependências externas."""
    if not image_path.exists():
        raise ValueError(f"Image not found: {image_path}")
    ext = image_path.suffix.lower()
    dims: tuple[int, int] | None = None
    if ext == ".svg":
        dims = _probe_svg(image_path)
    else:
        raw = image_path.read_bytes()
        if ext == ".png":
            dims = _probe_png(raw)
        elif ext in (".jpg", ".jpeg"):
            dims = _probe_jpeg(raw)
        elif ext == ".gif":
            dims = _probe_gif(raw)
        elif ext == ".webp":
            dims = _probe_webp(raw)
    if dims is None or dims[0] <= 0 or dims[1] <= 0:
        raise ValueError(f"Unable to read image dimensions from {image_path}")

    width, height = dims
    aspect = round(width / height, 3)
    fov = 40 if aspect >= 1.2 else 48
    return {
        "file": image_path.name,
        "format": ext.lstrip("."),
        "width": width,
        "height": height,
        "aspect_ratio": aspect,
        "camera_fov_suggested": fov,
        "camera_distance_suggested": round(max(3.2, min(6.0, 3.8 * (1.0 / max(aspect, 0.6)))), 2),
    }


def build_default_spec(name: str, image_info: dict[str, Any] | None = None) -> dict[str, Any]:
    """Cria uma especificação procedural válida nos 8 estágios do pipeline img2threejs."""
    if not PASCAL_NAME_RE.match(name):
        raise ValueError(f"Model name must be PascalCase (got '{name}').")

    cam_fov = image_info["camera_fov_suggested"] if image_info else 42
    cam_dist = image_info["camera_distance_suggested"] if image_info else 4.2

    return {
        "schema_version": VERSION,
        "name": name,
        "aria_label": f"Interactive procedural 3D model representing {name}",
        "reduced_motion_fallback": "static-resting-pose",
        "reference_probe": image_info,
        "stages": {
            "blockout": "Core pedestal, inner core, and orbital ring silhouettes.",
            "structural": "Concentric pivot groups for independent idle rotation.",
            "form": "Chamfered torus and low-segment polyhedral core.",
            "material": "PBR standard materials bounded to roughness and metalness [0, 1].",
            "surface": "Subtle emissive accent constrained to semantic brand color.",
            "lighting": "Key directional light, cool rim light, and balanced ambient fill.",
            "interaction": "Slow idle yaw paused when prefers-reduced-motion is active.",
            "optimization": "Segment caps <= 64, <= 4 lights, deterministic recursive dispose.",
        },
        "camera": {
            "fov": cam_fov,
            "distance": cam_dist,
        },
        "lights": [
            {"type": "ambient", "color": "#FFFFFF", "intensity": 0.65},
            {"type": "directional", "color": "#E2E8F0", "intensity": 1.35, "position": [4.0, 6.0, 5.0]},
            {"type": "directional", "color": "#38BDF8", "intensity": 0.75, "position": [-4.0, -2.0, -3.0]},
        ],
        "pivots": [
            {"id": "corePivot", "position": [0.0, 0.2, 0.0], "spin_y_rad_per_sec": 0.35},
            {"id": "ringPivot", "position": [0.0, 0.2, 0.0], "spin_y_rad_per_sec": -0.22},
        ],
        "parts": [
            {
                "id": "pedestalBase",
                "primitive": "cylinder",
                "parent_pivot": "root",
                "args": [0.95, 1.15, 0.28, 32],
                "position": [0.0, -0.78, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "material": {"color": "#1E293B", "roughness": 0.55, "metalness": 0.4},
            },
            {
                "id": "energyCore",
                "primitive": "sphere",
                "parent_pivot": "corePivot",
                "args": [0.62, 32, 24],
                "position": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "material": {"color": "#2563EB", "roughness": 0.25, "metalness": 0.72},
            },
            {
                "id": "outerOrbitRing",
                "primitive": "torus",
                "parent_pivot": "ringPivot",
                "args": [1.05, 0.06, 16, 48],
                "position": [0.0, 0.0, 0.0],
                "rotation": [1.15, 0.35, 0.0],
                "material": {"color": "#38BDF8", "roughness": 0.2, "metalness": 0.85},
            },
        ],
    }


def _check_finite(value: Any, path: str, errors: list[str]) -> None:
    """NaN/Infinity/bool em qualquer campo numérico da spec é erro."""
    if isinstance(value, bool):
        errors.append(f"INVALID_NUMBER ({path}): bool não é número válido.")
    elif isinstance(value, float) and not math.isfinite(value):
        errors.append(f"NON_FINITE_NUMBER ({path}): {value} não é finito.")
    elif isinstance(value, dict):
        for key, item in value.items():
            _check_finite(item, f"{path}.{key}", errors)
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _check_finite(item, f"{path}[{idx}]", errors)


def _check_magnitude(value: Any, path: str, errors: list[str], *, positive: bool = False) -> None:
    """Magnitude (geometria/intensidade/câmera) não admite negativo (nem zero se positive)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        errors.append(f"INVALID_NUMBER ({path}): esperado número, recebido {type(value).__name__}.")
    elif not math.isfinite(value):
        pass  # já reportado por _check_finite
    elif value < 0 or (positive and value == 0):
        errors.append(f"NEGATIVE_MAGNITUDE ({path}): {value} inválido para magnitude.")


def validate_spec(spec: dict[str, Any], strict: bool = False) -> tuple[list[str], list[str]]:
    """Retorna listas `(errors, warnings)` auditando estrutura, PBR, orçamento e a11y."""
    errors: list[str] = []
    warnings: list[str] = []

    _check_finite(spec, "spec", errors)

    name = str(spec.get("name", ""))
    if not PASCAL_NAME_RE.match(name):
        errors.append("INVALID_NAME: 'name' must be PascalCase.")

    aria_label = str(spec.get("aria_label", "")).strip()
    if len(aria_label) < 8:
        errors.append("MISSING_ARIA_LABEL: 'aria_label' must describe the 3D scene (>= 8 chars).")

    if not spec.get("reduced_motion_fallback"):
        warnings.append("MISSING_REDUCED_MOTION_FALLBACK: declare reduced_motion_fallback.")

    stages = spec.get("stages", {})
    for stage in REQUIRED_STAGES:
        if not isinstance(stages, dict) or not str(stages.get(stage, "")).strip():
            errors.append(f"MISSING_STAGE: stage '{stage}' is empty or missing.")

    camera = spec.get("camera", {})
    if isinstance(camera, dict):
        for cam_key in ("fov", "distance"):
            if cam_key in camera:
                _check_magnitude(camera[cam_key], f"camera.{cam_key}", errors, positive=True)

    lights = spec.get("lights", [])
    if isinstance(lights, list):
        for li, light in enumerate(lights):
            if isinstance(light, dict) and "intensity" in light:
                _check_magnitude(light["intensity"], f"lights[{li}].intensity", errors)
    if not isinstance(lights, list) or len(lights) == 0:
        errors.append("MISSING_LIGHTS: declare at least 1 light.")
    elif len(lights) > MAX_LIGHTS:
        errors.append(f"LIGHT_BUDGET_EXCEEDED: {len(lights)} > {MAX_LIGHTS} lights.")

    pivots = spec.get("pivots", [])
    pivot_ids = {"root"}
    if isinstance(pivots, list):
        for pv in pivots:
            pid = str(pv.get("id", "")).strip()
            if pid:
                pivot_ids.add(pid)

    parts = spec.get("parts", [])
    if not isinstance(parts, list) or len(parts) == 0:
        errors.append("MISSING_PARTS: declare at least 1 procedural part.")
        return errors, warnings
    if len(parts) > MAX_PARTS:
        errors.append(f"PART_BUDGET_EXCEEDED: {len(parts)} > {MAX_PARTS} parts.")

    for idx, part in enumerate(parts):
        pid = str(part.get("id", f"part_{idx}"))
        prim = str(part.get("primitive", ""))
        if prim not in SUPPORTED_PRIMITIVES:
            errors.append(f"UNSUPPORTED_PRIMITIVE ({pid}): '{prim}'.")
        parent = str(part.get("parent_pivot", "root"))
        if parent not in pivot_ids:
            errors.append(f"UNKNOWN_PIVOT ({pid}): '{parent}'.")

        args = part.get("args", [])
        if isinstance(args, list):
            for ai, val in enumerate(args):
                _check_magnitude(val, f"parts.{pid}.args[{ai}]", errors)
                if isinstance(val, (int, float)) and not isinstance(val, bool) and val > MAX_RADIAL_SEGMENTS:
                    errors.append(f"SEGMENT_BUDGET_EXCEEDED ({pid}): arg {val} > {MAX_RADIAL_SEGMENTS}.")
        elif args:
            errors.append(f"INVALID_ARGS ({pid}): 'args' deve ser lista de números.")

        mat = part.get("material", {})
        color = str(mat.get("color", ""))
        if not HEX_COLOR_RE.match(color):
            errors.append(f"INVALID_COLOR ({pid}): '{color}' must be #RRGGBB.")
        for pbr_key in ("roughness", "metalness"):
            if pbr_key in mat:
                val = mat[pbr_key]
                if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or val < 0.0 or val > 1.0:
                    errors.append(f"INVALID_PBR ({pid}): {pbr_key}={val} outside [0, 1].")

    if strict and warnings:
        errors.extend(warnings)
        warnings = []
    return errors, warnings


def _geometry_expr(primitive: str, args: list[float]) -> str:
    joined = ", ".join(str(a) for a in args)
    mapping = {
        "box": f"new THREE.BoxGeometry({joined})",
        "sphere": f"new THREE.SphereGeometry({joined})",
        "cylinder": f"new THREE.CylinderGeometry({joined})",
        "cone": f"new THREE.ConeGeometry({joined})",
        "torus": f"new THREE.TorusGeometry({joined})",
        "capsule": f"new THREE.CapsuleGeometry({joined})",
        "plane": f"new THREE.PlaneGeometry({joined})",
        "lathe": f"new THREE.CylinderGeometry({joined})",
        "extrude": f"new THREE.BoxGeometry({joined})",
    }
    return mapping[primitive]


def generate_typescript_factory(spec: dict[str, Any]) -> str:
    """Emite factory TypeScript determinística com zero `any`, `.dispose()` e reduced-motion."""
    name = spec["name"]
    aria_label = spec["aria_label"].replace('"', '\\"')
    pivots = spec.get("pivots", [])
    parts = spec.get("parts", [])

    lines: list[str] = [
        f"// Generated by threejs_forge.py (ui-ux-orchestrator v{VERSION}) from procedural 8-stage spec ({name}).",
        "// Zero 'any' contract with deterministic recursive .dispose() and reduced-motion guard.",
        'import * as THREE from "three";',
        "",
        "export interface ProceduralModelHandle {",
        "  readonly group: THREE.Group;",
        "  readonly ariaLabel: string;",
        "  readonly tick: (deltaSeconds: number, prefersReducedMotion?: boolean) => void;",
        "  readonly dispose: () => void;",
        "}",
        "",
        f"export function create{name}Model(): ProceduralModelHandle {{",
        "  const root = new THREE.Group();",
        f'  root.name = "{name}Root";',
        "  const geometries: THREE.BufferGeometry[] = [];",
        "  const materials: THREE.Material[] = [];",
        "",
        "  const pivotMap: Record<string, THREE.Group> = { root };",
    ]

    for pv in pivots:
        pid = pv["id"]
        px, py, pz = pv.get("position", [0.0, 0.0, 0.0])
        lines.extend([
            f"  const {pid} = new THREE.Group();",
            f'  {pid}.name = "{pid}";',
            f"  {pid}.position.set({px}, {py}, {pz});",
            f"  root.add({pid});",
            f"  pivotMap.{pid} = {pid};",
        ])

    lines.append("")
    # Cores como constantes de token nomeadas (camada de tokens, não literal inline)
    for part in parts:
        mat = part["material"]
        hex_num = "0x" + mat["color"].lstrip("#")
        lines.append(f"  const COLOR_{part['id']} = {hex_num};")
    lines.append("")
    for part in parts:
        pid = part["id"]
        prim = part["primitive"]
        parent = part.get("parent_pivot", "root")
        args = part.get("args", [1, 1, 1])
        px, py, pz = part.get("position", [0.0, 0.0, 0.0])
        rx, ry, rz = part.get("rotation", [0.0, 0.0, 0.0])
        mat = part["material"]
        rough = mat.get("roughness", 0.5)
        metal = mat.get("metalness", 0.2)

        lines.extend([
            f"  const {pid}Geometry = {_geometry_expr(prim, args)};",
            f"  const {pid}Material = new THREE.MeshStandardMaterial({{ color: COLOR_{pid}, roughness: {rough}, metalness: {metal} }});",
            f"  const {pid}Mesh = new THREE.Mesh({pid}Geometry, {pid}Material);",
            f'  {pid}Mesh.name = "{pid}";',
            f"  {pid}Mesh.position.set({px}, {py}, {pz});",
            f"  {pid}Mesh.rotation.set({rx}, {ry}, {rz});",
            f"  pivotMap.{parent}.add({pid}Mesh);",
            f"  geometries.push({pid}Geometry);",
            f"  materials.push({pid}Material);",
            "",
        ])

    lines.extend([
        "  const tick = (deltaSeconds: number, prefersReducedMotion = false): void => {",
        "    if (prefersReducedMotion || deltaSeconds <= 0) {",
        "      return;",
        "    }",
    ])
    for pv in pivots:
        spin = pv.get("spin_y_rad_per_sec", 0.0)
        if spin:
            lines.append(f"    {pv['id']}.rotation.y += {spin} * deltaSeconds;")
    lines.extend([
        "  };",
        "",
        "  const dispose = (): void => {",
        "    for (const geometry of geometries) {",
        "      geometry.dispose();",
        "    }",
        "    for (const material of materials) {",
        "      material.dispose();",
        "    }",
        "    root.clear();",
        "  };",
        "",
        "  return {",
        "    group: root,",
        f'    ariaLabel: "{aria_label}",',
        "    tick,",
        "    dispose,",
        "  };",
        "}",
    ])
    return "\n".join(lines) + "\n"


def validate_out_path(out_path: Path, allow_outside_cwd: bool = False) -> Path:
    """Confina --out ao cwd e rejeita symlink (mesma política dos demais scripts)."""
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
            raise ValueError(f"Symlink ancestor is not allowed in output path: {parent}")
    return resolved


def _cmd_probe(args: argparse.Namespace) -> int:
    info = probe_image(Path(args.image))
    print(
        f"THREE_PROBE [PASSED] file={info['file']} format={info['format']} "
        f"size={info['width']}x{info['height']} aspect={info['aspect_ratio']}"
    )
    print(
        f"Camera Suggestion: fov={info['camera_fov_suggested']} distance={info['camera_distance_suggested']}"
    )
    return 0


def _cmd_init_spec(args: argparse.Namespace) -> int:
    image_info = probe_image(Path(args.image)) if args.image else None
    spec = build_default_spec(args.name, image_info=image_info)
    out = validate_out_path(Path(args.out), allow_outside_cwd=args.allow_outside_cwd)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"THREE_SPEC_INIT [PASSED] name={args.name} stages=8 parts={len(spec['parts'])}")
    print(f"Out: {out.as_posix()}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    errors, warnings = validate_spec(spec, strict=args.strict)
    if errors:
        print(f"THREE_VALIDATE [FAILED] errors={len(errors)} warnings={len(warnings)}")
        for err in errors[:6]:
            print(f"- {err}")
        return 1
    print(f"THREE_VALIDATE [PASSED] name={spec.get('name')} parts={len(spec.get('parts', []))} warnings={len(warnings)}")
    return 0


def _cmd_codegen(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    errors, _warnings = validate_spec(spec, strict=True)
    if errors:
        print(f"THREE_CODEGEN [FAILED] errors={len(errors)}")
        for err in errors[:6]:
            print(f"- {err}")
        return 1
    ts_code = generate_typescript_factory(spec)
    out = validate_out_path(Path(args.out), allow_outside_cwd=args.allow_outside_cwd)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(ts_code, encoding="utf-8")
    print(f"THREE_CODEGEN [PASSED] factory=create{spec['name']}Model lines={len(ts_code.splitlines())}")
    print(f"Out: {out.as_posix()}")
    return 0


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # erro de uso = exit 3
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        description=f"Procedural Three.js forge ui-ux-orchestrator v{VERSION}",
        epilog="Exit codes: 0=ok | 1=FAILED | 2=WARNING (n/a) | 3=uso/IO | 4=SKIPPED (n/a)",
    )
    sub = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)

    p_probe = sub.add_parser("probe", help="Inspect image dimensions and camera framing via stdlib")
    p_probe.add_argument("--image", required=True)
    p_probe.set_defaults(func=_cmd_probe)

    p_init = sub.add_parser("init-spec", help="Generate 8-stage procedural 3D JSON spec")
    p_init.add_argument("--name", required=True, help="PascalCase model name")
    p_init.add_argument("--image", default="", help="Optional reference image path")
    p_init.add_argument("--out", required=True, help="Output JSON spec path")
    p_init.add_argument("--allow-outside-cwd", action="store_true")
    p_init.set_defaults(func=_cmd_init_spec)

    p_val = sub.add_parser("validate", help="Validate 8-stage spec against PBR, budgets, and a11y")
    p_val.add_argument("--spec", required=True)
    p_val.add_argument("--strict", action="store_true")
    p_val.set_defaults(func=_cmd_validate)

    p_gen = sub.add_parser("codegen", help="Emit TypeScript THREE.Group factory with dispose()")
    p_gen.add_argument("--spec", required=True)
    p_gen.add_argument("--out", required=True)
    p_gen.add_argument("--allow-outside-cwd", action="store_true")
    p_gen.set_defaults(func=_cmd_codegen)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, OSError, json.JSONDecodeError, ET.ParseError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 3


if __name__ == "__main__":
    sys.exit(main())
