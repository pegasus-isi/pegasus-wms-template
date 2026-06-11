#!/usr/bin/env python3
"""
Pegasus WMS Workflow Generator
Project : {{cookiecutter.project_name}}
Author  : {{cookiecutter.author_name}} <{{cookiecutter.author_email}}>
Version : {{cookiecutter.version}}

This file is auto-patched by the cookiecutter hook with:
  - your bin/ script names  (TC entries + job stubs)
  - your data file/folder paths  (RC entries + File declarations)
  - output File declarations and job dependency chain

Run:
    python3 workflow_generator.py

Then submit:
    pegasus-plan --conf pegasus.conf --dax workflow.yml \\
                 --dir submit --output-site local --submit
"""

import os, sys, datetime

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
    sys.exit("pegasus-wms not installed.\n    Run: pip install pegasus-wms")

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.abspath(os.path.dirname(__file__))
INPUT_DIR  = os.path.join(BASE_DIR, "data", "input")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "output")
BIN_DIR    = os.path.join(BASE_DIR, "bin")

# ── Settings ───────────────────────────────────────────────────────────────────
WORKFLOW_NAME   = "{{cookiecutter.project_slug}}"
CONTAINER_TYPE  = "{{cookiecutter.container_type}}"   # none / docker / singularity
USE_CONTAINER   = CONTAINER_TYPE != "none"
CONTAINER_IMAGE = "{{cookiecutter.container_registry}}/{{cookiecutter.container_image_name}}:{{cookiecutter.version}}"
MAX_RETRIES     = {{cookiecutter.max_retries}}
REQ_CPUS        = "{{cookiecutter.request_cpus}}"
REQ_MEM         = "{{cookiecutter.request_memory}}"
REQ_DISK        = "{{cookiecutter.request_disk}}"

# Execution site determines staging and is_stageable behaviour
# local/condorpool → executables exist on-site; remote sites → stageable=True
REMOTE_SITES  = {"osg", "aws"}
IS_STAGEABLE  = bool(REMOTE_SITES)           # set True if using a remote site
TC_SITE       = "local"

# ── 1. Replica Catalog ────────────────────────────────────────────────────────
rc = ReplicaCatalog()

# __RC_ENTRIES__

# ── 2. Transformation Catalog ─────────────────────────────────────────────────
tc = TransformationCatalog()

if USE_CONTAINER:
    if CONTAINER_TYPE == "docker":
        wf_container = Container(
            "wf-container",
            ContainerType.DOCKER,
            image=CONTAINER_IMAGE,
            mounts=[f"{BASE_DIR}:/workspace"],
        )
    else:  # singularity / apptainer
        wf_container = Container(
            "wf-container",
            ContainerType.SINGULARITY,
            image=CONTAINER_IMAGE,
            mounts=[f"{BASE_DIR}:/workspace"],
        )
    tc.add_containers(wf_container)

def make_tr(name: str, ext: str = "sh") -> Transformation:
    tr = Transformation(
        name,
        site=TC_SITE,
        pfn=f"{BIN_DIR}/{name}.{ext}",
        is_stageable=IS_STAGEABLE,
    )
    if USE_CONTAINER:
        tr.add_profiles(Namespace.PEGASUS, container="wf-container")
    tr.add_profiles(Namespace.ENV,
                    PATH=f"{BIN_DIR}:/usr/local/bin:/usr/bin",
                    PYTHONPATH=BASE_DIR)
    return tr

tc.add_transformations(
    # __TC_ENTRIES__
)

# ── 3. Site Catalog ───────────────────────────────────────────────────────────
sc = SiteCatalog()

# __SITE_CATALOG__

# ── 4. File Declarations ──────────────────────────────────────────────────────
# Input files
# __FILE_DECLS__

# Output files
# __OUTPUT_DECLS__

# ── 5. Workflow Jobs ──────────────────────────────────────────────────────────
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

# ── 6. Job Dependencies ───────────────────────────────────────────────────────
# __JOB_DEPS__

# ── 7. Workflow Metadata ──────────────────────────────────────────────────────
# __WF_METADATA__

# ── 8. Notifications (optional) ───────────────────────────────────────────────
# from Pegasus.api import Invoke
# wf.add_notification(Invoke.ON_ERROR,   "/path/to/notify.sh")
# wf.add_notification(Invoke.ON_SUCCESS, "/path/to/notify.sh")

# ── 9. Write catalogs + workflow ──────────────────────────────────────────────
rc.write("rc.yml")
tc.write("tc.yml")
sc.write("sites.yml")
wf.write("workflow.yml")

print("Generated: workflow.yml  tc.yml  rc.yml  sites.yml")
print(f"Input  -> {INPUT_DIR}/")
print(f"Output -> {OUTPUT_DIR}/")
print("\nSubmit:")
print("    pegasus-plan --conf pegasus.conf --dax workflow.yml "
      "--dir submit --output-site local --submit")
