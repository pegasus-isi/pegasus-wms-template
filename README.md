# cookiecutter-pegasus-wms

A [Cookiecutter](https://github.com/cookiecutter/cookiecutter) template that
generates a complete **Pegasus WMS 5.x** project interactively — asking you
exactly how many scripts and data inputs you need, whether each input is a
**file or folder**, and what to do with it.

---

## Install & generate

```bash
pip install cookiecutter

# from local folder (after extracting the zip)
cookiecutter path/to/cookiecutter-pegasus-wms/

# or from GitHub
cookiecutter gh:YOUR_USERNAME/cookiecutter-pegasus-wms
```

---

## What you are asked

### Standard cookiecutter prompts
```
project_name, project_slug, author_name, author_email,
description, version, python_version, execution_site,
use_docker, docker_image_name, docker_registry,
max_retries, request_cpus, request_memory, request_disk,
include_tests
```

### Then the wizard asks:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  🔧  Pegasus WMS — Workflow Setup Wizard
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📝  Step 1 — Bin Scripts
  How many bin scripts do you need? [1]: 3
  Script 1/3 — filename: trim.sh
  Script 2/3 — filename: align.sh
  Script 3/3 — filename: count.py

📂  Step 2 — Data Inputs
  How many data inputs do you have? (files or folders) [1]: 2

  Input 1/2
    Path: /home/user/data/reads/
    ↳  detected: folder  (/home/user/data/reads)
    Logical name for Pegasus (LFN) [reads]: reads
    Action (copy/move/no) [copy]: copy
    ✓  📋  folder  'reads'  (copy)

  Input 2/2
    Path: /home/user/ref/hg38.fa
    ↳  detected: file  (/home/user/ref/hg38.fa)
    Logical name for Pegasus (LFN) [hg38.fa]: hg38.fa
    Action (copy/move/no) [copy]: no
    ✓  🔗  file  'hg38.fa'  (path only)
```

### Per data input — three action choices

| Action | What happens |
|---|---|
| `copy` | File or folder is **copied** into `data/input/`  (source kept) |
| `move` | File or folder is **moved** into `data/input/`  (source deleted) |
| `no`   | Nothing is copied — original path is **registered** in the replica catalog |

---

## What gets generated

```
my-workflow/
├── workflow_generator.py   ← patched with your scripts + data paths
├── pegasus.conf
├── bin/
│   ├── trim.sh             ← created with correct shebang + # TODO
│   ├── align.sh
│   └── count.py
├── Docker/                 ← only if use_docker=yes
│   ├── Dockerfile
│   └── requirements.txt
├── data/
│   ├── input/              ← files/folders copied or moved here
│   └── output/
├── test_workflow.py        ← only if include_tests=yes
└── README.md
```

The **post-generation hook** automatically:
- Creates every `bin/` script you named (`.sh` or `.py` with correct template)
- Copies, moves, or registers each data input based on your per-input choice
- Detects automatically whether a path is a **file or a folder**
- Patches `workflow_generator.py` with real LFNs, TC entries, and job stubs
- Removes Docker/ and test_workflow.py if not wanted
- Prints a getting-started guide
