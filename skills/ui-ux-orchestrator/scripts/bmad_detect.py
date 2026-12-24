#!/usr/bin/env python3
"""Detect BMAD installation/version in a workspace. Read-only.

States: BMAD_OK / BMAD_OUTDATED / BMAD_ABSENT. Never installs anything.
Exit: 0 ok, 2 outdated/absent (warning), 3 usage/IO.
"""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _version import BMAD_REQUIRED
EXIT_PASS, EXIT_WARNING, EXIT_USAGE = 0, 2, 3
VER_RE = re.compile(r'(?:version|bmad_version)\s*=\s*"?v?(\d+\.\d+\.\d+)', re.I)

def _ver(s): return tuple(int(x) for x in s.split("."))

def detect(root: Path):
    markers, version, commands = [], None, []
    cfg = root / "_bmad" / "config.toml"
    if cfg.is_file():
        markers.append("_bmad/config.toml")
        m = VER_RE.search(cfg.read_text(errors="ignore"))
        if m: version = m.group(1)
    if (root / "_bmad-output").is_dir(): markers.append("_bmad-output/")
    for p in sorted(root.glob("_bmad/**/bmod.toml"))[:20]:
        markers.append(str(p.relative_to(root)))
        m = re.search(r'skill\s*=\s*"bmad"[^}]*version\s*=\s*"(\d+\.\d+\.\d+)"', p.read_text(errors="ignore"))
        if m and not version: version = m.group(1)
    for name in ("bmad-ux", "bmad-agent-ux-designer"):
        if markers and list(root.glob(f"**/{name}*"))[:1]: commands.append("/" + name)
    if not markers: return "BMAD_ABSENT", None, []
    if version and _ver(version) < _ver(BMAD_REQUIRED): return "BMAD_OUTDATED", version, commands
    return "BMAD_OK", version or "unknown", commands

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--workspace", default=".")
    a = ap.parse_args(argv); root = Path(a.workspace)
    if not root.is_dir():
        print(f"BMAD_DETECT [ERROR] workspace not found: {a.workspace}"); return EXIT_USAGE
    state, version, commands = detect(root.resolve())
    mode = "bmad" if state == "BMAD_OK" else "host"
    print(f"BMAD_DETECT [{state}] installed={version or '-'} required={BMAD_REQUIRED} mode={mode}")
    if state == "BMAD_OK":
        print("commands=" + (",".join(commands) if commands else "none-found-verify-in-host"))
        print("action=integrate: activate /bmad-ux or /bmad-agent-ux-designer for UX/UI artifacts; run STE/code gates at handoffs")
        return EXIT_PASS
    print("action=suggest install/update BMAD to " + BMAD_REQUIRED + " (official BMAD setup); do not install silently; refusal does not block")
    print("action=proceed in host workflow (standalone tiers+gates); record mode=host in manifest")
    return EXIT_WARNING

if __name__ == "__main__":
    raise SystemExit(main())
