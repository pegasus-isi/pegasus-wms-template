#!/usr/bin/env python3
"""
Pegasus WMS Workflow Generator
Project : {{cookiecutter.project_name}}
Author  : {{cookiecutter.author_name}} <{{cookiecutter.author_email}}>
Version : {{cookiecutter.version}}

This file is auto-patched by the cookiecutter hook with:
  - your bin/ script names  (TC entries + job stubs)
  - your data file/folder paths  (RC entries + File declarations)

Run:
    python3 workflow_generator.py

Then submit:
    pegasus-plan --conf pegasus.conf --dax workflow.yml \\
                 --dir submit --output-site local --submit
"""

import os
import sys

try:
    from Pegasus.api import (
        Workflow, Job, File,
        ReplicaCatalog,
        TransformationCatalog, Transformation,
        SiteCatalog, Site, Directory, FileServer, Operation,
        Container, ContainerType,
        Namespace, Arch, OS,
    )
except ImportError:
    sys.exit("❌  pegasus-wms not installed.\n    Run: pip install pegasus-wms")

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.abspath(os.path.dirname(__file__))
INPUT_DIR  = os.path.join(BASE_DIR, "data", "input")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "output")
BIN_DIR    = os.path.join(BASE_DIR, "bin")

# ── Settings ───────────────────────────────────────────────────────────────────
WORKFLOW_NAME = "{{cookiecutter.project_slug}}"
USE_DOCKER    = "{{cookiecutter.use_docker}}" == "yes"
DOCKER_IMAGE  = "{{cookiecutter.docker_registry}}/{{cookiecutter.docker_image_name}}:{{cookiecutter.version}}"
MAX_RETRIES   = {{cookiecutter.max_retries}}
REQ_CPUS      = "{{cookiecutter.request_cpus}}"
REQ_MEM       = "{{cookiecutter.request_memory}}"
REQ_DISK      = "{{cookiecutter.request_disk}}"

# ─────────────────────────────────────────────────────────────────────────────
# 1. REPLICA CATALOG  — where input files / folders live
# ─────────────────────────────────────────────────────────────────────────────
rc = ReplicaCatalog()

# __RC_ENTRIES__

# ─────────────────────────────────────────────────────────────────────────────
# 2. TRANSFORMATION CATALOG  — executables
# ─────────────────────────────────────────────────────────────────────────────
tc = TransformationCatalog()

if USE_DOCKER:
    wf_container = Container(
        "wf-container",
        ContainerType.DOCKER,
        image=DOCKER_IMAGE,
        mounts=[f"{BASE_DIR}:/workspace"],
    )
    tc.add_containers(wf_container)

def make_tr(name: str, ext: str = "sh") -> Transformation:
    tr = Transformation(
        name,
        site="local",
        pfn=f"{BIN_DIR}/{name}.{ext}",
        is_stageable=False,
    )
    if USE_DOCKER:
        tr.add_profiles(Namespace.PEGASUS, container="wf-container")
    return tr

tc.add_transformations(
    # __TC_ENTRIES__
)

# ─────────────────────────────────────────────────────────────────────────────
# 3. SITE CATALOG
# ─────────────────────────────────────────────────────────────────────────────
sc = SiteCatalog()

local_site = Site("local", arch=Arch.X86_64, os_type=OS.LINUX)
local_site.add_directories(
    Directory(Directory.SHARED_SCRATCH, f"{BASE_DIR}/scratch")
        .add_file_servers(FileServer(f"file://{BASE_DIR}/scratch", Operation.ALL)),
    Directory(Directory.LOCAL_STORAGE, OUTPUT_DIR)
        .add_file_servers(FileServer(f"file://{OUTPUT_DIR}", Operation.ALL)),
)

condor_site = Site("condorpool", arch=Arch.X86_64, os_type=OS.LINUX)
condor_site.add_profiles(Namespace.PEGASUS, style="condor")
condor_site.add_profiles(Namespace.CONDOR,  universe="vanilla")

sc.add_sites(local_site, condor_site)

# ─────────────────────────────────────────────────────────────────────────────
# 4. FILE DECLARATIONS  (input files / folders as Pegasus File objects)
# ─────────────────────────────────────────────────────────────────────────────

# __FILE_DECLS__

# ─────────────────────────────────────────────────────────────────────────────
# 5. WORKFLOW JOBS
# ─────────────────────────────────────────────────────────────────────────────
wf = Workflow(WORKFLOW_NAME)

def add_resources(job: Job) -> Job:
    return (
        job
        .add_profiles(Namespace.CONDOR,  request_cpus=REQ_CPUS,
                                         request_memory=REQ_MEM,
                                         request_disk=REQ_DISK)
        .add_profiles(Namespace.PEGASUS, max_retries=MAX_RETRIES)
    )

# __JOB_STUBS__

# __ADD_JOBS__

# ─────────────────────────────────────────────────────────────────────────────
# 6. WRITE CATALOGS + WORKFLOW
# ─────────────────────────────────────────────────────────────────────────────
rc.write("rc.yml")
tc.write("tc.yml")
sc.write("sites.yml")
wf.write("workflow.yml")

print("✅  Generated:")
for f in ["workflow.yml", "tc.yml", "rc.yml", "sites.yml"]:
    print(f"    {f}")
print(f"\n📂  Input  → {INPUT_DIR}/")
print(f"📂  Output → {OUTPUT_DIR}/")
print("\n▶   Submit:")
print("    pegasus-plan --conf pegasus.conf --dax workflow.yml "
      "--dir submit --output-site local --submit")
