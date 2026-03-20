#!/usr/bin/env python3
"""
post_gen_project.py — Runs AFTER the project folder is created.

  1.  Create bin/ scripts
  2.  Handle data inputs  (copy / move / register)
  3.  Write  <project_slug>.yml  (frontmatter metadata, no spaces in keys/values)
  4.  Patch  workflow_generator.py  (RC, TC, File decls, job stubs)
  5.  Patch  README.md  with metadata header
  6.  Git init + remote + optional commit
  7.  Remove Docker/ or test_workflow.py if not wanted
  8.  Print getting-started guide
"""

import os, sys, stat, shutil, json, re, textwrap, tempfile, subprocess, datetime

PROJECT_DIR   = os.getcwd()
PROJECT_NAME  = "{{cookiecutter.project_name}}"
PROJECT_SLUG  = "{{cookiecutter.project_slug}}"
AUTHOR        = "{{cookiecutter.author_name}}"
AUTHOR_EMAIL  = "{{cookiecutter.author_email}}"
DESCRIPTION   = "{{cookiecutter.description}}"
VERSION       = "{{cookiecutter.version}}"
USE_DOCKER    = "{{cookiecutter.use_docker}}"    == "yes"
INCLUDE_TESTS = "{{cookiecutter.include_tests}}" == "yes"

BIN_DIR    = os.path.join(PROJECT_DIR, "bin")
INPUT_DIR  = os.path.join(PROJECT_DIR, "data", "input")
OUTPUT_DIR = os.path.join(PROJECT_DIR, "data", "output")
GEN_PY     = os.path.join(PROJECT_DIR, "workflow_generator.py")
README     = os.path.join(PROJECT_DIR, "README.md")
META_YML   = os.path.join(PROJECT_DIR, f"{PROJECT_SLUG}.yml")  # e.g. my-workflow.yml

# ── Load wizard state ─────────────────────────────────────────────────────────
state_path = os.path.join(tempfile.gettempdir(), ".pegasus_cc_state.json")
try:
    with open(state_path) as f:
        state = json.load(f)
    os.remove(state_path)
except FileNotFoundError:
    print("⚠️   State file missing — using empty defaults.")
    state = {}

BIN_SCRIPTS  = state.get("bin_scripts",  [])
DATA_ENTRIES = state.get("data_entries", [])
DATA_MODE    = state.get("data_mode",    "files")
META         = state.get("metadata",     {})
GIT          = state.get("git_config",   {"setup": "no"})

def slugify(s):
    """Remove spaces and special chars — safe for YAML values and filenames."""
    return re.sub(r"[^\w\-\.\@\:/]", "", s.replace(" ", "-"))

# ── Helpers ───────────────────────────────────────────────────────────────────
def make_executable(path):
    m = os.stat(path).st_mode
    os.chmod(path, m | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

def sh_body(name, step, total):
    base = os.path.splitext(name)[0]
    return textwrap.dedent(f"""\
        #!/bin/bash
        # ================================================================
        # {name}   —   Step {step} of {total}
        # Project: {PROJECT_SLUG}
        # Args are positional — defined in workflow_generator.py add_args()
        # ================================================================
        set -euo pipefail
        echo "[{base}] started $(date)"
        # TODO: add your logic here
        echo "[{base}] done $(date)"
        """)

def py_body(name, step, total):
    base = os.path.splitext(name)[0]
    return textwrap.dedent(f"""\
        #!/usr/bin/env python3
        \"\"\"
        {name}   —   Step {step} of {total}
        Project: {PROJECT_SLUG}
        Args are positional — defined in workflow_generator.py add_args()
        \"\"\"
        import sys

        def main():
            print("[{base}] started")
            # TODO: add your logic here
            # args = sys.argv[1:]
            print("[{base}] done")

        if __name__ == "__main__":
            main()
        """)

# ─────────────────────────────────────────────────────────────────────────────
# 1. Create bin/ scripts
# ─────────────────────────────────────────────────────────────────────────────
print(f"\n📝  Creating {len(BIN_SCRIPTS)} bin/ script(s) …")
total = len(BIN_SCRIPTS)
for i, name in enumerate(BIN_SCRIPTS, 1):
    ext  = os.path.splitext(name)[1].lower()
    body = py_body(name, i, total) if ext == ".py" else sh_body(name, i, total)
    path = os.path.join(BIN_DIR, name)
    with open(path, "w") as f:
        f.write(body)
    make_executable(path)
    print(f"  ✅  bin/{name}")

# ─────────────────────────────────────────────────────────────────────────────
# 2. Handle data inputs
# ─────────────────────────────────────────────────────────────────────────────
print(f"\n📂  Handling data inputs  (mode: {DATA_MODE}) …")
rc_entries = []

def handle_entry(entry):
    src    = entry["path"]
    kind   = entry["kind"]
    name   = entry["name"]
    action = entry["action"]
    dest   = os.path.join(INPUT_DIR, name)

    if action in ("copy", "move") and not os.path.exists(src):
        print(f"  ⚠️   source not found, skipping {action}: {src}")
        rc_entries.append((name, f"file://{dest}"))
        return

    if action == "copy":
        if kind == "folder":
            if os.path.exists(dest): shutil.rmtree(dest)
            shutil.copytree(src, dest)
            print(f"  📋  copied folder  {src} → data/input/{name}/")
        else:
            shutil.copy2(src, dest)
            print(f"  📋  copied file    {src} → data/input/{name}")
        rc_entries.append((name, f"file://{dest}"))
    elif action == "move":
        if kind == "folder":
            if os.path.exists(dest): shutil.rmtree(dest)
            shutil.move(src, dest)
            print(f"  🚚  moved folder  {src} → data/input/{name}/")
        else:
            shutil.move(src, dest)
            print(f"  🚚  moved file    {src} → data/input/{name}")
        rc_entries.append((name, f"file://{dest}"))
    else:
        print(f"  🔗  registered [{kind}] {name} → file://{src}")
        rc_entries.append((name, f"file://{src}"))

for entry in DATA_ENTRIES:
    handle_entry(entry)

# ─────────────────────────────────────────────────────────────────────────────
# 3. Write <project_slug>.yml  — no spaces in keys or values
# ─────────────────────────────────────────────────────────────────────────────
github_owner    = slugify(META.get("github_owner",    AUTHOR))
github_repo     = slugify(META.get("github_repo",     PROJECT_SLUG))
github_url      = META.get("github_url",  f"https://github.com/{github_owner}/{github_repo}")
pegasus_version = META.get("pegasus_version", ">=5.0.0").replace(" ", "")
topics          = [slugify(t) for t in META.get("topics", [])]
license_str     = slugify(META.get("license", "Apache-2.0"))
last_verified   = META.get("last_verified", datetime.date.today().isoformat())
image_url       = META.get("image_url", "")

topics_block = "\n".join(f"  - {t}" for t in topics) if topics else "  []"

image_line = f'image: "{image_url}"' if image_url else '# image: ""'

yml_content = f"""\
---
github_owner: "{github_owner}"
github_repo: "{github_url}"
pegasus_version: "{pegasus_version}"
topics:
{topics_block}
license: "{license_str}"
last_verified: "{last_verified}"
{image_line}
---
# {PROJECT_SLUG}

## Description
{DESCRIPTION}

## File Description
"""

# Append one bullet per bin script
for name in BIN_SCRIPTS:
    yml_content += f"* **{name}:** TODO — describe what this script does.\n"

yml_content += f"""\

## How to run?
```bash
# Clone the repository
git clone {github_url}

# Generate the workflow
python3 workflow_generator.py

# Plan and submit
pegasus-plan --conf pegasus.conf --dax workflow.yml \\
  --dir submit --output-site local --submit
```
"""

# Write to <project_slug>.yml  (overwrite the placeholder)
with open(META_YML, "w") as f:
    f.write(yml_content)
print(f"\n🏷️   Written {PROJECT_SLUG}.yml")

# ─────────────────────────────────────────────────────────────────────────────
# 4. Patch workflow_generator.py
# ─────────────────────────────────────────────────────────────────────────────
if os.path.exists(GEN_PY):
    with open(GEN_PY) as f:
        src = f.read()

    src = src.replace(
        "# __RC_ENTRIES__",
        "\n".join(f'rc.add_replica("local", "{lfn}", "{pfn}")' for lfn, pfn in rc_entries)
    )
    src = src.replace(
        "# __TC_ENTRIES__",
        ",\n    ".join(
            f'make_tr("{os.path.splitext(n)[0]}", "{os.path.splitext(n)[1].lstrip(".")}")  # step {i}'
            for i, n in enumerate(BIN_SCRIPTS, 1)
        )
    )
    src = src.replace(
        "# __FILE_DECLS__",
        "\n".join(
            f'{re.sub(r"[^a-zA-Z0-9_]","_",lfn)} = File("{lfn}")'
            for lfn, _ in rc_entries
        )
    )
    stubs = []
    for i, name in enumerate(BIN_SCRIPTS, 1):
        base = re.sub(r"[^a-zA-Z0-9_]", "_", os.path.splitext(name)[0])
        stubs.append(textwrap.dedent(f"""\
            # Step {i} — {name}
            job_{base} = add_resources(
                Job("{os.path.splitext(name)[0]}")
                # .add_args(...)     TODO
                # .add_inputs(...)   TODO
                # .add_outputs(...)  TODO
            )"""))
    src = src.replace("# __JOB_STUBS__", "\n\n".join(stubs))
    job_vars = ", ".join(
        f"job_{re.sub(r'[^a-zA-Z0-9_]','_', os.path.splitext(n)[0])}"
        for n in BIN_SCRIPTS
    )
    src = src.replace("# __ADD_JOBS__", f"wf.add_jobs({job_vars})")
    with open(GEN_PY, "w") as f:
        f.write(src)
    print("🔧  Patched workflow_generator.py")

# ─────────────────────────────────────────────────────────────────────────────
# 5. Prepend metadata header to README.md
# ─────────────────────────────────────────────────────────────────────────────
readme_header = f"""\
---
github_owner: "{github_owner}"
github_repo: "{github_url}"
pegasus_version: "{pegasus_version}"
topics: "{','.join(topics)}"
license: "{license_str}"
last_verified: "{last_verified}"
{f'image: "{image_url}"' if image_url else ''}
---

"""

if os.path.exists(README):
    with open(README) as f:
        existing = f.read()
    if not existing.startswith("---"):
        with open(README, "w") as f:
            f.write(readme_header + existing)
        print(f"📄  Updated README.md with metadata header")

# ─────────────────────────────────────────────────────────────────────────────
# 6. Git setup
# ─────────────────────────────────────────────────────────────────────────────
git_setup  = GIT.get("setup",  "no")
git_remote = GIT.get("remote", github_url)
git_branch = GIT.get("branch", "main")

if git_setup != "no" and git_remote:
    print(f"\n🐙  Setting up git …")
    cmds = [
        ["git", "init", "-b", git_branch],
        ["git", "remote", "add", "origin", git_remote],
    ]
    if git_setup == "init+commit":
        cmds += [
            ["git", "add", "."],
            ["git", "commit", "-m",
             f"chore: initial scaffold [{PROJECT_SLUG}] via cookiecutter-pegasus-wms"],
        ]
    for cmd in cmds:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=PROJECT_DIR)
        label  = " ".join(cmd[:3])
        if result.returncode == 0:
            print(f"  ✅  {label}")
        else:
            print(f"  ⚠️   {label} — {result.stderr.strip()}")
    print(f"\n  Remote  → {git_remote}")
    print(f"  Branch  → {git_branch}")
    print(f"  To push → git push -u origin {git_branch}")

# ─────────────────────────────────────────────────────────────────────────────
# 7. Remove optional extras
# ─────────────────────────────────────────────────────────────────────────────
if not USE_DOCKER:
    d = os.path.join(PROJECT_DIR, "Docker")
    if os.path.isdir(d): shutil.rmtree(d)
    print("  🗑   removed Docker/  (use_docker=no)")

if not INCLUDE_TESTS:
    t = os.path.join(PROJECT_DIR, "test_workflow.py")
    if os.path.exists(t): os.remove(t)
    print("  🗑   removed test_workflow.py  (include_tests=no)")

# ─────────────────────────────────────────────────────────────────────────────
# 8. Getting-started guide
# ─────────────────────────────────────────────────────────────────────────────
scripts_row = "  ".join(f"bin/{n}" for n in BIN_SCRIPTS)
data_lines  = ""
for e in DATA_ENTRIES:
    icon  = {"copy":"📋copy","move":"🚚move","no":"🔗path-only"}[e["action"]]
    extra = f"({len(e['contents'])}items)" if e.get("contents") else ""
    data_lines += f"\n║  [{e['kind']:6}] {e['name']:<28} {icon} {extra}"
    data_lines += f"\n║           {e['path']}"

git_push = (f"\n║  6. git push -u origin {git_branch}"
            if git_setup != "no" else "")

print(f"""
╔══════════════════════════════════════════════════════════════╗
║  ✅  {PROJECT_SLUG}  created
╠══════════════════════════════════════════════════════════════╣
║  📝 Scripts ({len(BIN_SCRIPTS)}): {scripts_row}
║  📂 Data (mode:{DATA_MODE}):{data_lines}
║  🏷️  {PROJECT_SLUG}.yml  written
║  📄  README.md  updated
╠══════════════════════════════════════════════════════════════╣
║  Next:
║  1. cd {PROJECT_SLUG}
║  2. Edit bin/ scripts  (#TODO sections)
║  3. python3 workflow_generator.py
║  4. pegasus-plan --conf pegasus.conf --dax workflow.yml \\
║       --dir submit --output-site local --submit
║  5. watch -n 5 pegasus-status submit/{git_push}
╚══════════════════════════════════════════════════════════════╝
""")
