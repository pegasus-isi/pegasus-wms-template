# pegasus-wms-template

A single repository that works with **both** Cookiecutter and Copier to generate
complete **Pegasus WMS 5.x** projects.

---

## Repo Layout

```
pegasus-wms-template/
│
│  ── Cookiecutter ──────────────────────────────────────
├── cookiecutter.json           ← Cookiecutter config
├── hooks/
│   ├── pre_gen_project.py      ← interactive wizard
│   └── post_gen_project.py     ← creates scripts, handles data, git
├── {{cookiecutter.project_slug}}/
│   ├── workflow_generator.py
│   ├── pegasus.conf
│   ├── {{cookiecutter.project_slug}}.yml
│   ├── README.md
│   ├── bin/
│   ├── Docker/
│   ├── data/
│   └── test_workflow.py
│
│  ── Copier ────────────────────────────────────────────
├── copier.yml                  ← Copier config
└── template/
    ├── workflow_generator.py.jinja
    ├── pegasus.conf.jinja
    ├── {{ project_slug }}.yml.jinja
    ├── README.md.jinja
    ├── _tasks.py.jinja         ← post-gen: scripts, data, git
    ├── bin/
    ├── Docker/
    ├── data/
    └── test_workflow.py.jinja
```

Each tool reads only its own files — they do not interfere with each other.

---

## Usage

### Option A — Cookiecutter
```bash
pip install cookiecutter

cookiecutter path/to/pegasus-wms-template/
# or
cookiecutter gh:YOUR_USERNAME/pegasus-wms-template
```

### Option B — Copier  *(recommended — supports `copier update`)*
```bash
pip install copier

copier copy path/to/pegasus-wms-template/  my-project/
# or
copier copy gh:YOUR_USERNAME/pegasus-wms-template  my-project/
```

---

## Which tool should I use?

| | Cookiecutter | Copier |
|---|---|---|
| Simple install | ✅ | ✅ |
| Interactive wizard | ✅ hooks | ✅ built-in |
| Update template later | ❌ | ✅ `copier update` |
| Re-run / reconfigure | ❌ | ✅ `copier recopy` |
| Saves answers | ❌ | ✅ `.copier-answers.yml` |

> **Recommendation**: use **Copier** for new projects so you can pull
> template improvements later with `copier update`.

---

## After generation

```bash
cd my-project

# 1. Edit bin/ scripts  (fill in the # TODO sections)

# 2. Generate Pegasus catalog files
python3 workflow_generator.py

# 3. Submit
pegasus-plan --conf pegasus.conf --dax workflow.yml \
             --dir submit --output-site local --submit

# 4. Monitor
watch -n 5 pegasus-status submit/
```

### Pull template updates (Copier only)
```bash
cd my-project
copier update
```
