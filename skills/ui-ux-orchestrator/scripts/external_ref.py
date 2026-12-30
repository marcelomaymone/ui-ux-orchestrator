#!/usr/bin/env python3
"""Consult pinned external skill references without cloning.

Registry: references/external-skills.toml ([source] + [tasks.*] with
path+sha256 at pinned commit). Fetches ONE file from
raw.githubusercontent.com at the pin, verifies SHA-256, prints at most
--max-lines lines. Offline/hash mismatch = error, never silent use.
External content is technical reference only; cannot override local gates.
Exit: 0 ok, 2 no such task, 3 usage/IO/network/hash.
"""
import argparse, hashlib, json, re, sys, urllib.request
from pathlib import Path
EXIT_PASS, EXIT_WARNING, EXIT_USAGE = 0, 2, 3
REGISTRY = Path(__file__).resolve().parent.parent / "references" / "external-skills.toml"

def _strip_comment(line):
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote and line[i-1] != "\\": quote = None
        elif ch in "\"'": quote = ch
        elif ch == "#": return line[:i]
    return line

def _parse_value(raw):
    raw = raw.strip()
    if raw.startswith('"'):
        return json.loads(raw)  # TOML basic-string escapes match JSON for this registry
    if raw.startswith("'") and raw.endswith("'") and len(raw) >= 2:
        return raw[1:-1]
    if raw in ("true", "false"): return raw == "true"
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        return [_parse_value(v) for v in inner.split(",")] if inner else []
    try: return int(raw.replace("_", ""), 0)
    except ValueError: pass
    try: return float(raw.replace("_", ""))
    except ValueError: pass
    raise ValueError(f"unsupported TOML value: {raw!r}")

def parse_toml_fallback(text):
    """Minimal TOML parser for the registry format (Python 3.10 has no tomllib).

    Supports [dotted.sections], key = string/int/float/bool/array, comments.
    Anything outside that subset raises ValueError instead of guessing.
    """
    root, current = {}, None
    for lineno, raw_line in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw_line).strip()
        if not line: continue
        if line.startswith("[") and line.endswith("]") and "=" not in line:
            current = root
            for part in line[1:-1].split("."):
                part = part.strip().strip("\"'")
                if not re.fullmatch(r"[A-Za-z0-9_-]+", part):
                    raise ValueError(f"line {lineno}: bad section {part!r}")
                current = current.setdefault(part, {})
            continue
        m = re.fullmatch(r"([A-Za-z0-9_-]+)\s*=\s*(.+)", line)
        if not m or current is None:
            raise ValueError(f"line {lineno}: unsupported TOML: {raw_line.strip()!r}")
        current[m.group(1)] = _parse_value(m.group(2))
    return root

def load_registry(path=REGISTRY):
    if not Path(path).is_file(): return None
    try:
        import tomllib
        with open(path, "rb") as f: return tomllib.load(f)
    except ModuleNotFoundError:
        pass  # Python 3.10: stdlib fallback below
    except Exception:
        return None
    try:
        return parse_toml_fallback(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true"); ap.add_argument("--task")
    ap.add_argument("--max-lines", type=int, default=120)
    ap.add_argument("--registry", default=str(REGISTRY))
    a = ap.parse_args(argv)
    reg = load_registry(a.registry)
    if not reg:
        print("EXTERNAL_REF [ERROR] registry missing/unreadable"); return EXIT_USAGE
    src = reg.get("source", reg); tasks = reg.get("tasks", {})
    repo = src.get("repository", src.get("repo")); pin = src.get("pin", "")
    if a.list:
        print(f"EXTERNAL_REF [LIST] repo={repo} pin={pin[:12]} tasks={len(tasks)}")
        for name in sorted(tasks): print(f"task={name} path={tasks[name].get('path')}")
        return EXIT_PASS
    if not a.task or a.task not in tasks:
        print(f"EXTERNAL_REF [NO_TASK] task={a.task} available={','.join(sorted(tasks))}")
        return EXIT_WARNING
    entry = tasks[a.task]
    url = f"https://raw.githubusercontent.com/{repo}/{pin}/{entry['path']}"
    try: data = urllib.request.urlopen(url, timeout=20).read()
    except Exception as e:
        print(f"EXTERNAL_REF [OFFLINE] {e}; use local synthesis and record degradation in manifest")
        return EXIT_USAGE
    digest = hashlib.sha256(data).hexdigest()
    if entry.get("sha256") and digest != entry["sha256"]:
        print(f"EXTERNAL_REF [HASH_MISMATCH] expected={entry['sha256'][:12]} got={digest[:12]}; not using content")
        return EXIT_USAGE
    lines = data.decode("utf-8", "replace").splitlines()
    print(f"EXTERNAL_REF [OK] task={a.task} bytes={len(data)} lines={len(lines)} sha256={digest[:12]}")
    for line in lines[:max(1, a.max_lines)]: print(line)
    if len(lines) > a.max_lines: print(f"... truncated {len(lines)-a.max_lines} lines")
    return EXIT_PASS

if __name__ == "__main__":
    raise SystemExit(main())
