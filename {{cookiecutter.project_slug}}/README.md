# {{cookiecutter.project_name}}

> {{cookiecutter.description}}

---

## Project Structure

```
{{cookiecutter.project_slug}}/
├── workflow_generator.py   ← run this first
├── pegasus.conf            ← Pegasus engine config
├── metadata.yml            ← project metadata (GitHub, license, topics …)
├── bin/                    ← job scripts  (edit the # TODO sections)
├── Docker/                 ← container image  (if use_docker=yes)
│   ├── Dockerfile
│   └── requirements.txt
├── data/
│   ├── input/              ← input files / folders land here
│   └── output/             ← final outputs land here
├── test_workflow.py        ← unit tests  (if include_tests=yes)
└── README.md
```

---

## Quick Start

```bash
# 1. Edit bin/ scripts  (look for # TODO)

# 2. Generate Pegasus catalog files
python3 workflow_generator.py

# 3. Plan and submit
pegasus-plan --conf pegasus.conf --dax workflow.yml \
             --dir submit --output-site local --submit

# 4. Monitor
watch -n 5 pegasus-status submit/

# 5. Debug failures
pegasus-analyzer submit/
```

---

## File Descriptions

| File | Purpose |
|---|---|
| `workflow_generator.py` | Pegasus Python API — generates `workflow.yml`, `tc.yml`, `rc.yml`, `sites.yml` |
| `pegasus.conf` | Pegasus engine configuration |
| `metadata.yml` | Project metadata (GitHub info, license, topics, Pegasus version) |
| `bin/*.sh / *.py` | Executable job scripts, one per workflow step |
| `Docker/Dockerfile` | Container image definition |
| `data/input/` | Input files registered in the Replica Catalog |
| `data/output/` | Staged-out final outputs |
| `test_workflow.py` | Unit tests for all bin/ scripts |

---

## How to Run

```bash
# Clone (after pushing to GitHub)
git clone {{cookiecutter.project_slug}}

# Generate the workflow
python3 workflow_generator.py

# Submit
pegasus-plan --conf pegasus.conf \
             --dax workflow.yml \
             --dir submit \
             --output-site local \
             --submit
```

---

## Common Issues

| Error | Fix |
|---|---|
| `executable not found` | Check `BIN_DIR` in `workflow_generator.py` |
| `input file not found` | Check RC entries + `data/input/` contents |
| `job held` | Lower `request_memory` in `workflow_generator.py` |
| `permission denied` | `chmod +x bin/*` |
