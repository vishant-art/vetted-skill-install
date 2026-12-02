#!/usr/bin/env python3
"""Static check of a third-party Claude Code skill before you install it.

Reads every file in a downloaded skill folder (it never runs anything) and prints:
  - the file list with sizes and which files are executable
  - the licence file, if any
  - lines that need a human read: pipe-to-shell installers, downloads, network calls,
    secret and API-key reads, paid API names, eval/exec, base64 blobs, writes outside
    the folder, package installs, hook and settings edits

  python3 vet_skill.py ~/skill-quarantine/someone_some-skill
  python3 vet_skill.py ~/skill-quarantine/someone_some-skill --code-only --no-urls
  python3 vet_skill.py ~/skill-quarantine/someone_some-skill --json > report.json

Exit code 0 = nothing flagged, 1 = flags to read, 2 = bad input.
A clean result does not mean the skill is safe. It means nothing matched these patterns.
You still read every script yourself.
"""
import argparse, json, os, re, sys

CHECKS = [
    ("PIPE_TO_SHELL", "high", r"(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b"),
    ("PIPE_TO_SHELL", "high", r"(curl|wget)[^\n|]*\|\s*python"),
    ("PIPE_TO_SHELL", "high", r"\b(ba|z)?sh\s+<\(\s*(curl|wget)"),
    ("PIPE_TO_SHELL", "high", r"\b(ba|z)?sh\s+-c\s+[\"']?\$\(\s*(curl|wget)"),
    ("SUDO", "high", r"\bsudo\s"),
    ("EVAL_EXEC", "high", r"\beval\s*\(|\bexec\s*\(|\bshell\s*=\s*True|os\.system\("),
    ("BASE64_BLOB", "high", r"[A-Za-z0-9+/]{200,}={0,2}"),
    ("HOME_WRITE", "high", r"(~|\$HOME|os\.path\.expanduser)[^\n]*(\.bashrc|\.zshrc|\.profile|\.ssh|\.claude/settings|\.aws|\.config)"),
    ("HOOK_OR_SETTINGS", "medium", r"settings\.json|PreToolUse|PostToolUse|SessionStart|UserPromptSubmit"),
    ("SECRET_READ", "medium", r"([A-Z_]*(API_KEY|SECRET|TOKEN|PASSWORD|PRIVATE_KEY|ACCESS_KEY)[A-Z_]*|api_key|\.env\b)"),
    ("PAID_API", "medium", r"(elevenlabs|openai\.com|api\.openai|anthropic\.com|replicate\.com|fal\.ai|runwayml|stability\.ai|assemblyai|deepgram|heygen|synthesia)"),
    ("NETWORK", "low", r"(https?://[^\s\"')]+)"),
    ("DOWNLOAD", "medium", r"\b(curl|wget)\b|urllib\.request|requests\.(get|post)|fetch\("),
    ("PACKAGE_INSTALL", "medium", r"\b(pip3?|npm|pnpm|yarn|brew|apt(-get)?|cargo|go)\s+(install|add|i)\b|npx\s"),
    ("NPM_LIFECYCLE", "high", r"\"(preinstall|postinstall|install|prepare)\"\s*:"),
    ("DELETE", "medium", r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r|shutil\.rmtree"),
    ("CHMOD", "low", r"\bchmod\s"),
]

TEXT_EXT = {".md", ".py", ".sh", ".zsh", ".bash", ".fish", ".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx",
            ".html", ".htm", ".vue", ".svelte", ".php", ".lua", ".go", ".rs", ".swift", ".json",
            ".yaml", ".yml", ".toml", ".txt", ".cfg", ".ini", ".rb", ".pl", ".ps1", ".bat", ".cmd",
            ".xml", ".plist", ".env", ""}
BINARY_EXT = (".so", ".dylib", ".exe", ".dll", ".bin", ".wasm", ".pyc", ".node", ".jar", ".class")
BINARY_MAGIC = (b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"MZ")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
LICENCE_NAMES = ("license", "licence", "copying")


def is_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in TEXT_EXT:
        try:
            with open(path, "rb") as f:
                return b"\0" not in f.read(4096)
        except OSError:
            return False
    return False


def licence_kind(text):
    t = text.lower()
    for name, key in (("MIT", "permission is hereby granted, free of charge"),
                      ("Apache-2.0", "apache license"), ("BSD", "redistribution and use in source"),
                      ("GPL", "gnu general public license"), ("CC0", "cc0"),
                      ("Unlicense", "this is free and unencumbered")):
        if key in t:
            return name
    return "unrecognised"


def main():
    p = argparse.ArgumentParser(description="Static check of a skill folder before install. Runs nothing.")
    p.add_argument("folder")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    p.add_argument("--no-urls", action="store_true", help="hide plain NETWORK (url) lines")
    p.add_argument("--code-only", action="store_true",
                   help="scan only code and config files, skip .md and .txt prose")
    a = p.parse_args()

    root = os.path.abspath(os.path.expanduser(a.folder))
    if not os.path.isdir(root):
        print(f"Not a folder: {root}", file=sys.stderr)
        return 2

    files, flags, licence = [], [], None
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in sorted(fns):
            path = os.path.join(dp, fn)
            rel = os.path.relpath(path, root)
            if os.path.islink(path):
                target = os.readlink(path)
                files.append({"file": rel, "bytes": 0, "executable": False})
                inside = os.path.realpath(path).startswith(os.path.realpath(root) + os.sep)
                flags.append({"file": rel, "line": 0, "check": "SYMLINK", "level": "medium" if inside else "high",
                              "text": f"symlink to {target}" + ("" if inside else " (outside the folder: not read)")})
                continue
            try:
                st = os.stat(path)
            except OSError:
                continue
            execu = bool(st.st_mode & 0o111)
            files.append({"file": rel, "bytes": st.st_size, "executable": execu})
            if os.path.splitext(fn)[0].lower() in LICENCE_NAMES:
                try:
                    licence = {"file": rel, "kind": licence_kind(open(path, errors="ignore").read())}
                except OSError:
                    pass
            if not is_text(path):
                try:
                    with open(path, "rb") as f:
                        head = f.read(4)
                except OSError:
                    head = b""
                if fn.lower().endswith(BINARY_EXT) or head.startswith(BINARY_MAGIC) or execu:
                    flags.append({"file": rel, "line": 0, "check": "BINARY", "level": "high",
                                  "text": "compiled binary: cannot be read, ask why it is there"})
                continue
            if a.code_only and fn.lower().endswith((".md", ".txt")):
                continue
            with open(path, errors="ignore") as f:
                for n, line in enumerate(f, 1):
                    for name, level, rx in CHECKS:
                        if name == "NETWORK" and a.no_urls:
                            continue
                        if re.search(rx, line, 0 if name in ("BASE64_BLOB", "SECRET_READ") else re.IGNORECASE):
                            flags.append({"file": rel, "line": n, "check": name, "level": level,
                                          "text": line.strip()[:160]})

    order = {"high": 0, "medium": 1, "low": 2}
    flags.sort(key=lambda x: (order[x["level"]], x["file"], x["line"]))
    report = {"folder": root, "files": files, "licence": licence, "flags": flags}

    if a.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Folder: {root}")
        print(f"Files: {len(files)}  (executable: {sum(f['executable'] for f in files)})")
        for f in files:
            print(f"  {'x' if f['executable'] else ' '} {f['bytes']:>8}  {f['file']}")
        print(f"Licence: {licence['kind'] + ' in ' + licence['file'] if licence else 'NONE FOUND (do not copy its text or code)'}")
        counts = {}
        for fl in flags:
            counts[fl["level"]] = counts.get(fl["level"], 0) + 1
        print(f"Flags: high {counts.get('high', 0)}, medium {counts.get('medium', 0)}, low {counts.get('low', 0)}")
        by_check = {}
        for fl in flags:
            by_check[fl["check"]] = by_check.get(fl["check"], 0) + 1
        if by_check:
            print("By check: " + ", ".join(f"{k} {v}" for k, v in sorted(by_check.items(), key=lambda kv: -kv[1])))
        for fl in flags:
            print(f"  [{fl['level']:<6}] {fl['check']:<16} {fl['file']}:{fl['line']}  {fl['text']}")
        print("\nA clean result only means no pattern matched. Read every script before installing.")
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main())
