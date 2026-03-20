#!/usr/bin/env python3
"""
pre_gen_project.py — Full interactive wizard for Pegasus WMS cookiecutter.

  SECTION 1 — Bin scripts       (how many, name each)
  SECTION 2 — Data inputs       (folder or files, copy/move/no)
  SECTION 3 — Project metadata  (GitHub, Pegasus version, topic, license, image)
  SECTION 4 — Git setup         (init + remote, or skip)
"""

import sys, os, re, json, tempfile, subprocess

# ── Colour helpers ─────────────────────────────────────────────────────────────
def bold(s):   return f"\033[1m{s}\033[0m"
def green(s):  return f"\033[32m{s}\033[0m"
def yellow(s): return f"\033[33m{s}\033[0m"
def red(s):    return f"\033[31m{s}\033[0m"
def cyan(s):   return f"\033[36m{s}\033[0m"
def dim(s):    return f"\033[2m{s}\033[0m"
def blue(s):   return f"\033[34m{s}\033[0m"

def header(title):
    print()
    print(bold(cyan("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")))
    print(bold(cyan(f"  {title}")))
    print(bold(cyan("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")))
    print()

def ask(prompt, default="", choices=None, validator=None, optional=False):
    while True:
        hint = ""
        if choices: hint = f" ({'/'.join(choices)})"
        if default: hint += f" [{default}]"
        if optional and not default: hint += " [skip]"
        try:
            raw = input(f"  {prompt}{hint}: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n❌  Cancelled."); sys.exit(1)
        value = raw if raw else default
        if optional and not value: return ""
        if choices:
            if value.lower() in [c.lower() for c in choices]:
                return value.lower()
            print(red(f"    ✗  Choose: {', '.join(choices)}")); continue
        if validator:
            ok, msg = validator(value)
            if not ok: print(red(f"    ✗  {msg}")); continue
        return value

def ask_int(prompt, min_val=1, max_val=999, default=1):
    while True:
        raw = ask(prompt, default=str(default))
        try:
            v = int(raw)
            if min_val <= v <= max_val: return v
            print(red(f"    ✗  Enter a number between {min_val} and {max_val}."))
        except ValueError:
            print(red("    ✗  Please enter a whole number."))

def valid_script(name):
    if not name: return False, "Name cannot be empty."
    if "." not in name: return False, f"'{name}' needs an extension: .sh or .py"
    ext = name.rsplit(".", 1)[-1].lower()
    if ext not in ("sh", "py"): return False, f"Use .sh or .py  (got .{ext})"
    if not re.match(r'^[a-zA-Z0-9_\-]+\.[a-zA-Z]+$', name):
        return False, "Letters, numbers, hyphens and underscores only."
    return True, ""

def valid_path(p):
    if not p: return False, "Path cannot be empty."
    return True, ""

def valid_url(u):
    if not u: return True, ""   # optional
    if not (u.startswith("http://") or u.startswith("https://")):
        return False, "URL must start with http:// or https://"
    return True, ""

def valid_semver_constraint(v):
    if not v: return False, "Version cannot be empty."
    return True, ""

def scan_folder(path):
    items = []
    try:
        for name in sorted(os.listdir(path)):
            full = os.path.join(path, name)
            items.append({"name": name, "path": full,
                          "kind": "folder" if os.path.isdir(full) else "file"})
    except PermissionError:
        print(red(f"    ✗  Cannot read: {path}"))
    return items

def git_available():
    try:
        subprocess.run(["git", "--version"], capture_output=True, check=True)
        return True
    except Exception:
        return False

# ══════════════════════════════════════════════════════════════════════════════
header("🔧  Pegasus WMS — Workflow Setup Wizard")

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 1 — BIN SCRIPTS
# ─────────────────────────────────────────────────────────────────────────────
print(bold("📝  Section 1 — Bin Scripts"))
print(dim("    Each script = one job step in your Pegasus DAG."))
print()

num_scripts = ask_int("How many bin scripts do you need?", min_val=1, max_val=50, default=1)
print()
bin_scripts = []
for i in range(1, num_scripts + 1):
    name = ask(f"  Script {i}/{num_scripts} — filename (e.g. preprocess.sh  align.py)",
               validator=valid_script)
    bin_scripts.append(name)
    print(green(f"    ✓  bin/{name}"))
print()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 2 — DATA INPUTS
# ─────────────────────────────────────────────────────────────────────────────
print(bold("📂  Section 2 — Data Inputs"))
print()
print(f"  Are your inputs in {bold('one folder')} or {bold('individual files')}?")
print()
print(f"    {bold('folder')} → one folder path; all contents registered automatically")
print(f"    {bold('files')}  → individual paths, one by one")
print()

data_mode = ask("Input mode", choices=["folder", "files"], default="folder")
print()

data_entries = []

if data_mode == "folder":
    folder_path = ask("Path to your data folder", validator=valid_path)
    abs_folder  = os.path.abspath(folder_path)
    print()

    if os.path.isdir(abs_folder):
        contents = scan_folder(abs_folder)
        if contents:
            print(yellow(f"    ↳  {len(contents)} item(s) found in  {abs_folder}:"))
            for it in contents:
                icon = "📁" if it["kind"] == "folder" else "📄"
                print(f"       {icon}  {it['name']}  {dim('(' + it['kind'] + ')')}")
        else:
            print(yellow(f"    ↳  Folder is empty: {abs_folder}"))
            contents = []
    else:
        print(yellow(f"    ↳  Folder not found yet: {abs_folder}"))
        print(yellow("       Will be registered as-is in the replica catalog."))
        contents = []

    print()
    print(f"  {bold('What to do with this folder?')}")
    print()
    print(f"    {bold('copy')}  →  copy entire folder into  data/input/  (source kept)")
    print(f"    {bold('move')}  →  move entire folder into  data/input/  (source deleted)")
    print(f"    {bold('no')}    →  register original path only  (nothing is copied)")
    print()
    action      = ask("Action", choices=["copy", "move", "no"], default="copy")
    folder_name = os.path.basename(abs_folder.rstrip("/\\")) or "data"
    data_entries.append({"name": folder_name, "path": abs_folder,
                          "kind": "folder", "action": action, "contents": contents})
    icon = {"copy":"📋 copy","move":"🚚 move","no":"🔗 path only"}[action]
    extra = f"  ({len(contents)} items)" if contents else ""
    print(green(f"    ✓  {icon}  '{folder_name}'{extra}"))

else:
    num_files = ask_int("How many input files/paths do you have?",
                        min_val=1, max_val=500, default=1)
    print()
    collected = []
    for i in range(1, num_files + 1):
        print(f"  {bold(f'Input {i}/{num_files}')}")
        path     = ask("    Path (absolute or relative)", validator=valid_path)
        abs_path = os.path.abspath(path)
        if os.path.exists(abs_path):
            kind = "folder" if os.path.isdir(abs_path) else "file"
            print(yellow(f"    ↳  detected: {kind}"))
        else:
            kind = ask("    Not found yet — file or folder?",
                       choices=["file", "folder"], default="file")
            print(yellow(f"    ↳  will treat as: {kind}"))
        name = os.path.basename(abs_path.rstrip("/\\")) or f"input_{i}"
        collected.append({"name": name, "path": abs_path, "kind": kind})
        print(green(f"    ✓  {name}"))
        print()

    print(f"  {bold(f'Action for all {num_files} input(s):')}")
    print()
    print(f"    {bold('copy')}  →  copy everything into  data/input/  (sources kept)")
    print(f"    {bold('move')}  →  move everything into  data/input/  (sources deleted)")
    print(f"    {bold('no')}    →  register original paths only  (nothing copied)")
    print()
    action = ask("Action", choices=["copy", "move", "no"], default="copy")
    for item in collected:
        data_entries.append({**item, "action": action})
    icon = {"copy":"📋 copy","move":"🚚 move","no":"🔗 path only"}[action]
    print()
    for item in collected:
        print(green(f"    ✓  {icon}  {item['kind']}  '{item['name']}'"))

print()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 3 — PROJECT METADATA
# ─────────────────────────────────────────────────────────────────────────────
print(bold("🏷️   Section 3 — Project Metadata"))
print(dim("    This fills the README header, workflow YAML, and Pegasus config."))
print()

# GitHub owner + repo
project_slug  = "{{cookiecutter.project_slug}}"
author_name   = "{{cookiecutter.author_name}}"

github_owner  = ask("GitHub username / organisation", default=author_name.lower().replace(" ", "-"))
github_repo   = ask("GitHub repository name",         default=project_slug)
github_url    = f"https://github.com/{github_owner}/{github_repo}"
print(green(f"    ✓  repo URL → {github_url}"))
print()

# Pegasus version constraint
pegasus_version = ask("Pegasus version constraint",
                      default=">= 5.0.0",
                      validator=valid_semver_constraint)
print(green(f"    ✓  pegasus_version = {pegasus_version}"))
print()

# Topic / domain tags
print("  Topic tags  (comma-separated, e.g.  machine-learning, genomics, physics)")
topics_raw = ask("Topics", default="scientific-workflow", optional=True)
topics     = [t.strip() for t in topics_raw.split(",") if t.strip()] if topics_raw else []
print(green(f"    ✓  topics = {', '.join(topics) if topics else '(none)'}"))
print()

# License
print("  Common choices:  Apache-2.0  MIT  GPL-3.0  BSD-3-Clause  No license available")
license_str = ask("License", default="Apache-2.0")
print(green(f"    ✓  license = {license_str}"))
print()

# Workflow diagram image URL
print("  Workflow diagram image URL  (e.g. a PNG in your GitHub repo)")
image_url = ask("Image URL", optional=True, validator=valid_url)
if image_url:
    print(green(f"    ✓  image = {image_url}"))
else:
    print(dim("    —  no image URL provided"))
print()

# Last verified date  (auto-filled with today)
import datetime
today = datetime.date.today().strftime("%b %d, %Y")
last_verified = ask("Last verified date", default=today)
print(green(f"    ✓  last_verified = {last_verified}"))
print()

metadata = {
    "github_owner":     github_owner,
    "github_repo":      github_repo,
    "github_url":       github_url,
    "pegasus_version":  pegasus_version,
    "topics":           topics,
    "license":          license_str,
    "image_url":        image_url,
    "last_verified":    last_verified,
}

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 4 — GIT SETUP
# ─────────────────────────────────────────────────────────────────────────────
print(bold("🐙  Section 4 — Git Repository Setup"))
print()

if not git_available():
    print(yellow("    ⚠️   git not found on PATH — skipping git setup."))
    git_config = {"setup": "no"}
else:
    print(f"  Should the wizard initialise a git repo and set the remote?")
    print()
    print(f"    {bold('init')}    →  git init  +  git remote add origin {github_url}")
    print(f"    {bold('init+commit')} →  same, plus an initial commit of all generated files")
    print(f"    {bold('no')}      →  skip git setup entirely")
    print()
    git_choice = ask("Git setup", choices=["init", "init+commit", "no"], default="init")

    branch = "main"
    if git_choice != "no":
        branch = ask("Default branch name", default="main")

    git_config = {
        "setup":    git_choice,
        "remote":   github_url,
        "branch":   branch,
    }
    icon = {"init": "🐙 init + remote", "init+commit": "🐙 init + remote + commit", "no": "—  skip"}[git_choice]
    print(green(f"    ✓  {icon}"))
print()

# ─────────────────────────────────────────────────────────────────────────────
# VALIDATE
# ─────────────────────────────────────────────────────────────────────────────
errors = []
seen = set()
for n in bin_scripts:
    if n in seen: errors.append(f"Duplicate script: '{n}'")
    seen.add(n)
seen = set()
for e in data_entries:
    if e["name"] in seen: errors.append(f"Duplicate data name: '{e['name']}'")
    seen.add(e["name"])

if errors:
    print(red("\n❌  Fix these issues and try again:"))
    for err in errors: print(red(f"   • {err}"))
    sys.exit(1)

# ─────────────────────────────────────────────────────────────────────────────
# SAVE STATE
# ─────────────────────────────────────────────────────────────────────────────
state_path = os.path.join(tempfile.gettempdir(), ".pegasus_cc_state.json")
with open(state_path, "w") as f:
    json.dump({
        "bin_scripts":  bin_scripts,
        "data_entries": data_entries,
        "data_mode":    data_mode,
        "metadata":     metadata,
        "git_config":   git_config,
    }, f, indent=2)

# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────────────────────────────────────
header("✅  Summary — about to generate")
print(bold("  Bin scripts:"))
for i, s in enumerate(bin_scripts, 1):
    print(f"    {i}.  bin/{s}")
print()
print(bold(f"  Data inputs  (mode: {data_mode}):"))
for e in data_entries:
    icon  = {"copy":"📋 copy","move":"🚚 move","no":"🔗 path only"}[e["action"]]
    extra = f"  ({len(e['contents'])} items)" if e.get("contents") else ""
    print(f"    [{e['kind']:6}]  {e['name']:<30} {icon}{extra}")
    print(f"             {dim(e['path'])}")
print()
print(bold("  Metadata:"))
print(f"    GitHub  →  {github_url}")
print(f"    Pegasus →  {pegasus_version}")
print(f"    Topics  →  {', '.join(topics) if topics else '(none)'}")
print(f"    License →  {license_str}")
if image_url: print(f"    Image   →  {image_url}")
print(f"    Verified→  {last_verified}")
print()
print(bold("  Git:"))
print(f"    {git_config.get('setup','no')}")
print()
print("  Generating project …")
print()
