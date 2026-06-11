#!/usr/bin/env python3
"""
post_gen_project.py — Runs AFTER the project folder is created.

  1.  Create bin/ scripts
  2.  Handle data inputs  (copy / move / register)
  3.  Write  <project_slug>.yml  (frontmatter metadata, no spaces in keys/values)
  4.  Patch  workflow_generator.py
        - __SITE_CATALOG__   execution-site blocks
        - __RC_ENTRIES__     replica catalog entries
        - __TC_ENTRIES__     transformation catalog entries
        - __FILE_DECLS__     input File declarations
        - __OUTPUT_DECLS__   output File declarations
        - __JOB_STUBS__      job definitions with inputs/outputs wired
        - __ADD_JOBS__       wf.add_jobs(...)
        - __JOB_DEPS__       wf.add_dependency(...) chain
        - __WF_METADATA__    wf.add_metadata(...)
  5.  Patch  README.md  with metadata header
  6.  Git init + remote + optional commit
  7.  Remove Docker/ or test_workflow.py if not wanted
  8.  Create scratch/ directory
  9.  Print getting-started guide
"""

import os, sys, stat, shutil, json, re, textwrap, tempfile, subprocess, datetime

PROJECT_DIR     = os.getcwd()
PROJECT_NAME    = "{{cookiecutter.project_name}}"
PROJECT_SLUG    = "{{cookiecutter.project_slug}}"
AUTHOR          = "{{cookiecutter.author_name}}"
AUTHOR_EMAIL    = "{{cookiecutter.author_email}}"
DESCRIPTION     = "{{cookiecutter.description}}"
VERSION         = "{{cookiecutter.version}}"
CONTAINER_TYPE  = "{{cookiecutter.container_type}}"          # none / docker / singularity
USE_CONTAINER   = CONTAINER_TYPE != "none"
CONTAINER_IMAGE = "{{cookiecutter.container_registry}}/{{cookiecutter.container_image_name}}:{{cookiecutter.version}}"
INCLUDE_TESTS   = "{{cookiecutter.include_tests}}" == "yes"

BIN_DIR    = os.path.join(PROJECT_DIR, "bin")
INPUT_DIR  = os.path.join(PROJECT_DIR, "data", "input")
OUTPUT_DIR = os.path.join(PROJECT_DIR, "data", "output")
SCRATCH_DIR = os.path.join(PROJECT_DIR, "scratch")
GEN_PY     = os.path.join(PROJECT_DIR, "workflow_generator.py")
README     = os.path.join(PROJECT_DIR, "README.md")
META_YML   = os.path.join(PROJECT_DIR, f"{PROJECT_SLUG}.yml")

# ── Load wizard state ─────────────────────────────────────────────────────────
state_path = os.path.join(tempfile.gettempdir(), ".pegasus_cc_state.json")
try:
    with open(state_path) as f:
        state = json.load(f)
    os.remove(state_path)
except FileNotFoundError:
    print("Warning: State file missing — using empty defaults.")
    state = {}

BIN_SCRIPTS         = state.get("bin_scripts",          [])
SCRIPT_OUTPUTS      = state.get("script_outputs",        [])
AUTO_CHAIN          = state.get("auto_chain",            False)
DATA_ENTRIES        = state.get("data_entries",          [])
DATA_MODE           = state.get("data_mode",             "files")
META                = state.get("metadata",              {})
GIT                 = state.get("git_config",            {"setup": "no"})
EXEC_SITES          = state.get("execution_sites",       ["local", "condorpool"])
SINGULARITY_IMAGE   = state.get("singularity_image_uri", CONTAINER_IMAGE)

# Pad outputs list to match scripts
SCRIPT_OUTPUTS = (SCRIPT_OUTPUTS + [""] * len(BIN_SCRIPTS))[:len(BIN_SCRIPTS)]


def slugify(s):
    return re.sub(r"[^\w\-\.\@\:/]", "", s.replace(" ", "-"))

def safe_var(s):
    return re.sub(r"[^a-zA-Z0-9_]", "_", s)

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

# ── Site catalog generator ─────────────────────────────────────────────────────
def build_site_catalog(sites):
    blocks = []
    site_vars = []
    for site in sites:
        if site == "local":
            blocks.append(textwrap.dedent("""\
                local_site = Site("local", arch=Arch.X86_64, os_type=OS.LINUX)
                local_site.add_directories(
                    Directory(Directory.SHARED_SCRATCH, f"{BASE_DIR}/scratch")
                        .add_file_servers(FileServer(f"file://{BASE_DIR}/scratch", Operation.ALL)),
                    Directory(Directory.LOCAL_STORAGE, OUTPUT_DIR)
                        .add_file_servers(FileServer(f"file://{OUTPUT_DIR}", Operation.ALL)),
                )"""))
            site_vars.append("local_site")
        elif site == "condorpool":
            blocks.append(textwrap.dedent("""\
                condor_site = Site("condorpool", arch=Arch.X86_64, os_type=OS.LINUX)
                condor_site.add_profiles(Namespace.PEGASUS, style="condor")
                condor_site.add_profiles(Namespace.CONDOR,  universe="vanilla")
                condor_site.add_profiles(Namespace.DAGMAN,  maxidle="50", maxjobs="100")"""))
            site_vars.append("condor_site")
        elif site == "osg":
            blocks.append(textwrap.dedent("""\
                osg_site = Site("osg", arch=Arch.X86_64, os_type=OS.LINUX)
                osg_site.add_profiles(Namespace.PEGASUS, style="condor")
                osg_site.add_profiles(Namespace.CONDOR,  universe="vanilla")
                osg_site.add_profiles(Namespace.CONDOR,  requirements='OSGVO_OS_STRING == "RHEL 7"')
                osg_site.add_profiles(Namespace.CONDOR,  **{"+ProjectName": "TODO_YOUR_OSG_PROJECT"})
                # TODO: add osg_site scratch/storage directories"""))
            site_vars.append("osg_site")
        elif site == "slurm":
            blocks.append(textwrap.dedent("""\
                slurm_site = Site("slurm", arch=Arch.X86_64, os_type=OS.LINUX)
                slurm_site.add_profiles(Namespace.PEGASUS, style="ssh", change_dir="true")
                slurm_site.add_profiles(Namespace.PEGASUS, **{"glite-arguments": "--partition=TODO --time=01:00:00"})
                slurm_site.add_profiles(Namespace.ENV,     PEGASUS_HOME="/TODO/path/to/pegasus")
                # TODO: add slurm_site shared scratch directories for your cluster"""))
            site_vars.append("slurm_site")
        elif site == "aws":
            blocks.append(textwrap.dedent("""\
                aws_site = Site("aws", arch=Arch.X86_64, os_type=OS.LINUX)
                aws_site.add_profiles(Namespace.PEGASUS, style="condor")
                aws_site.add_profiles(Namespace.CONDOR,  universe="vanilla")
                # TODO: configure S3 staging — add Directory with s3:// FileServer
                # aws_site.add_directories(
                #     Directory(Directory.SHARED_SCRATCH, "s3://your-bucket/scratch")
                #         .add_file_servers(FileServer("s3://your-bucket/scratch", Operation.ALL))
                # )"""))
            site_vars.append("aws_site")
    blocks.append(f'sc.add_sites({", ".join(site_vars)})')
    return "\n\n".join(blocks)

# ── Workflow wiring (outputs, job stubs, deps) ────────────────────────────────
def build_output_decls(bin_scripts, script_outputs):
    lines = []
    for out in script_outputs:
        if out:
            var = safe_var(os.path.splitext(out)[0])
            lines.append(f'{var}_file = File("{out}")')
    return "\n".join(lines) if lines else "# No output files declared — add manually"

def build_job_stubs(bin_scripts, script_outputs, auto_chain, rc_entries):
    stubs = []
    for i, (name, out) in enumerate(zip(bin_scripts, script_outputs)):
        job_var  = "job_" + safe_var(os.path.splitext(name)[0])
        tr_name  = os.path.splitext(name)[0]
        is_final = (i == len(bin_scripts) - 1)

        lines = [f"# Step {i+1} — {name}",
                 f"{job_var} = add_resources(",
                 f'    Job("{tr_name}")']

        # inputs
        if auto_chain and i == 0 and rc_entries:
            in_vars = ", ".join(safe_var(lfn) for lfn, _ in rc_entries)
            lines.append(f"    .add_inputs({in_vars})")
        elif auto_chain and i > 0 and script_outputs[i - 1]:
            prev_var = safe_var(os.path.splitext(script_outputs[i - 1])[0]) + "_file"
            lines.append(f"    .add_inputs({prev_var})")
        else:
            lines.append("    # .add_inputs(...)   TODO: add input File objects")

        # outputs
        if out:
            out_var  = safe_var(os.path.splitext(out)[0]) + "_file"
            stage    = "True"  if is_final else "False"
            register = "True"  if is_final else "False"
            lines.append(f"    .add_outputs({out_var}, stage_out={stage}, register_replica={register})")
        else:
            lines.append("    # .add_outputs(...)   TODO: add output File objects")

        lines.append("    # .add_args(...)       TODO: add positional arguments")
        lines.append(")")
        stubs.append("\n".join(lines))

    return "\n\n".join(stubs)

def build_job_deps(bin_scripts, auto_chain):
    if len(bin_scripts) < 2:
        return ""
    lines = []
    for i in range(len(bin_scripts) - 1):
        p = "job_" + safe_var(os.path.splitext(bin_scripts[i])[0])
        c = "job_" + safe_var(os.path.splitext(bin_scripts[i + 1])[0])
        if auto_chain:
            lines.append(f"wf.add_dependency({p}, children=[{c}])")
        else:
            lines.append(f"# wf.add_dependency({p}, children=[{c}])  # TODO: uncomment to chain")
    return "\n".join(lines)

# ─────────────────────────────────────────────────────────────────────────────
# 1. Create bin/ scripts
# ─────────────────────────────────────────────────────────────────────────────
print(f"\nCreating {len(BIN_SCRIPTS)} bin/ script(s) ...")
total = len(BIN_SCRIPTS)
for i, name in enumerate(BIN_SCRIPTS, 1):
    ext  = os.path.splitext(name)[1].lower()
    body = py_body(name, i, total) if ext == ".py" else sh_body(name, i, total)
    path = os.path.join(BIN_DIR, name)
    with open(path, "w") as f:
        f.write(body)
    make_executable(path)
    print(f"  ok  bin/{name}")

# ─────────────────────────────────────────────────────────────────────────────
# 2. Handle data inputs
# ─────────────────────────────────────────────────────────────────────────────
print(f"\nHandling data inputs  (mode: {DATA_MODE}) ...")
rc_entries = []

def handle_entry(entry):
    src    = entry["path"]
    kind   = entry["kind"]
    name   = entry["name"]
    action = entry["action"]
    dest   = os.path.join(INPUT_DIR, name)

    if action in ("copy", "move") and not os.path.exists(src):
        print(f"  Warning: source not found, skipping {action}: {src}")
        rc_entries.append((name, f"file://{dest}"))
        return

    if action == "copy":
        if kind == "folder":
            if os.path.exists(dest): shutil.rmtree(dest)
            shutil.copytree(src, dest)
            print(f"  copied folder  {src} -> data/input/{name}/")
        else:
            shutil.copy2(src, dest)
            print(f"  copied file    {src} -> data/input/{name}")
        rc_entries.append((name, f"file://{dest}"))
    elif action == "move":
        if kind == "folder":
            if os.path.exists(dest): shutil.rmtree(dest)
            shutil.move(src, dest)
            print(f"  moved folder  {src} -> data/input/{name}/")
        else:
            shutil.move(src, dest)
            print(f"  moved file    {src} -> data/input/{name}")
        rc_entries.append((name, f"file://{dest}"))
    else:
        print(f"  registered [{kind}] {name} -> file://{src}")
        rc_entries.append((name, f"file://{src}"))

for entry in DATA_ENTRIES:
    handle_entry(entry)

# ─────────────────────────────────────────────────────────────────────────────
# 3. Write <project_slug>.yml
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
image_line   = f'image: "{image_url}"' if image_url else '# image: ""'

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
for name in BIN_SCRIPTS:
    yml_content += f"* **{name}:** TODO — describe what this script does.\n"

yml_content += f"""\

## How to run?
```bash
git clone {github_url}
python3 workflow_generator.py
pegasus-plan --conf pegasus.conf --dax workflow.yml \\
  --dir submit --output-site local --submit
```
"""

with open(META_YML, "w") as f:
    f.write(yml_content)
print(f"\nWritten {PROJECT_SLUG}.yml")

# ─────────────────────────────────────────────────────────────────────────────
# 4. Patch workflow_generator.py
# ─────────────────────────────────────────────────────────────────────────────
if os.path.exists(GEN_PY):
    with open(GEN_PY) as f:
        src = f.read()

    # Site catalog
    src = src.replace("# __SITE_CATALOG__", build_site_catalog(EXEC_SITES))

    # Replica catalog entries
    src = src.replace(
        "# __RC_ENTRIES__",
        "\n".join(f'rc.add_replica("local", "{lfn}", "{pfn}")' for lfn, pfn in rc_entries)
        or "# No input files registered"
    )

    # Input File declarations
    src = src.replace(
        "# __FILE_DECLS__",
        "\n".join(f'{safe_var(lfn)} = File("{lfn}")' for lfn, _ in rc_entries)
        or "# No input File declarations"
    )

    # Output File declarations
    src = src.replace(
        "# __OUTPUT_DECLS__",
        build_output_decls(BIN_SCRIPTS, SCRIPT_OUTPUTS)
    )

    # Transformation catalog entries
    src = src.replace(
        "# __TC_ENTRIES__",
        ",\n    ".join(
            f'make_tr("{os.path.splitext(n)[0]}", "{os.path.splitext(n)[1].lstrip(".")}")  # step {i}'
            for i, n in enumerate(BIN_SCRIPTS, 1)
        ) or "# No transformations"
    )

    # Job stubs with wired inputs/outputs
    src = src.replace(
        "# __JOB_STUBS__",
        build_job_stubs(BIN_SCRIPTS, SCRIPT_OUTPUTS, AUTO_CHAIN, rc_entries)
    )

    # wf.add_jobs(...)
    job_vars = ", ".join("job_" + safe_var(os.path.splitext(n)[0]) for n in BIN_SCRIPTS)
    src = src.replace("# __ADD_JOBS__", f"wf.add_jobs({job_vars})" if job_vars else "# No jobs")

    # Dependency chain
    src = src.replace("# __JOB_DEPS__", build_job_deps(BIN_SCRIPTS, AUTO_CHAIN))

    # Workflow metadata
    wf_meta = textwrap.dedent(f"""\
        wf.add_metadata(
            creator="{AUTHOR}",
            createdOn=datetime.datetime.now().isoformat(),
            description="{DESCRIPTION}",
        )""")
    src = src.replace("# __WF_METADATA__", wf_meta)

    with open(GEN_PY, "w") as f:
        f.write(src)
    print("Patched workflow_generator.py")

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
        print("Updated README.md with metadata header")

# ─────────────────────────────────────────────────────────────────────────────
# 6. Git setup
# ─────────────────────────────────────────────────────────────────────────────
git_setup  = GIT.get("setup",  "no")
git_remote = GIT.get("remote", github_url)
git_branch = GIT.get("branch", "main")

if git_setup != "no" and git_remote:
    print(f"\nSetting up git ...")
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
            print(f"  ok  {label}")
        else:
            print(f"  warn  {label} — {result.stderr.strip()}")
    print(f"\n  Remote  -> {git_remote}")
    print(f"  Branch  -> {git_branch}")
    print(f"  To push -> git push -u origin {git_branch}")

# ─────────────────────────────────────────────────────────────────────────────
# 7. Remove optional extras
# ─────────────────────────────────────────────────────────────────────────────
if CONTAINER_TYPE == "none":
    d = os.path.join(PROJECT_DIR, "Docker")
    if os.path.isdir(d): shutil.rmtree(d)
    print("  removed Docker/  (container_type=none)")
elif CONTAINER_TYPE == "docker":
    # Remove Singularity .def file
    def_file = os.path.join(PROJECT_DIR, "Docker", f"{PROJECT_SLUG}.def")
    if os.path.exists(def_file): os.remove(def_file)
elif CONTAINER_TYPE == "singularity":
    # Remove Dockerfile
    dockerfile = os.path.join(PROJECT_DIR, "Docker", "Dockerfile")
    if os.path.exists(dockerfile): os.remove(dockerfile)

if not INCLUDE_TESTS:
    t = os.path.join(PROJECT_DIR, "test_workflow.py")
    if os.path.exists(t): os.remove(t)
    print("  removed test_workflow.py  (include_tests=no)")

# ─────────────────────────────────────────────────────────────────────────────
# 8. Create scratch/ directory
# ─────────────────────────────────────────────────────────────────────────────
os.makedirs(SCRATCH_DIR, exist_ok=True)
scratch_keep = os.path.join(SCRATCH_DIR, ".gitkeep")
if not os.path.exists(scratch_keep):
    open(scratch_keep, "w").close()
print("Created scratch/")

# ─────────────────────────────────────────────────────────────────────────────
# 9. Getting-started guide
# ─────────────────────────────────────────────────────────────────────────────
scripts_row = "  ".join(f"bin/{n}" for n in BIN_SCRIPTS)
data_lines  = ""
for e in DATA_ENTRIES:
    icon  = {"copy": "copy", "move": "move", "no": "path-only"}[e["action"]]
    extra = f"({len(e['contents'])}items)" if e.get("contents") else ""
    data_lines += f"\n||  [{e['kind']:6}] {e['name']:<28} {icon} {extra}"
    data_lines += f"\n||           {e['path']}"

git_push = (f"\n||  6. git push -u origin {git_branch}" if git_setup != "no" else "")

print(f"""
+--------------------------------------------------------------+
|  OK  {PROJECT_SLUG}  created
+--------------------------------------------------------------+
|  Scripts ({len(BIN_SCRIPTS)}): {scripts_row}
|  Data (mode:{DATA_MODE}):{data_lines}
|  {PROJECT_SLUG}.yml  written
|  README.md  updated
+--------------------------------------------------------------+
|  Next:
|  1. cd {PROJECT_SLUG}
|  2. Edit bin/ scripts  (#TODO sections)
|  3. python3 workflow_generator.py
|  4. pegasus-plan --conf pegasus.conf --dax workflow.yml \\
|       --dir submit --output-site local --submit
|  5. watch -n 5 pegasus-status submit/{git_push}
+--------------------------------------------------------------+
""")
