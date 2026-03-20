#!/usr/bin/env python3
"""
test_workflow.py — Unit tests for {{cookiecutter.project_name}}
Run:  python3 -m pytest test_workflow.py -v
"""

import os
import sys
import subprocess
import tempfile
import unittest

BIN_DIR = os.path.join(os.path.dirname(__file__), "bin")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def tmp(content="line1\nline2\nline3\n"):
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".dat", delete=False)
    f.write(content)
    f.close()
    return f.name


class TestBinScriptsExist(unittest.TestCase):
    """Every bin/ script must exist and be executable."""

    def _check(self, name):
        path = os.path.join(BIN_DIR, name)
        self.assertTrue(os.path.exists(path),    f"bin/{name} not found")
        self.assertTrue(os.access(path, os.X_OK), f"bin/{name} not executable")

    def test_all_scripts(self):
        for fname in os.listdir(BIN_DIR):
            with self.subTest(script=fname):
                self._check(fname)


class TestScriptsSmokeTest(unittest.TestCase):
    """Each script must not crash with a basic temp-file invocation."""

    def _invoke(self, script_path, *args):
        ext = os.path.splitext(script_path)[1].lower()
        if ext == ".py":
            return run([sys.executable, script_path] + list(args))
        else:
            return run(["bash", script_path] + list(args))

    def test_scripts_exit_cleanly_or_with_usage_error(self):
        for fname in os.listdir(BIN_DIR):
            path = os.path.join(BIN_DIR, fname)
            if not os.path.isfile(path):
                continue
            inp = tmp()
            out = inp + ".out"
            try:
                r = self._invoke(path, inp, out)
                # Accept 0 (success) or 1 (usage/TODO) — reject crashes (>1)
                self.assertIn(r.returncode, [0, 1],
                    f"bin/{fname} crashed (exit {r.returncode}):\n{r.stderr}")
            finally:
                for f in [inp, out]:
                    if os.path.exists(f): os.unlink(f)


class TestWorkflowGeneratorSyntax(unittest.TestCase):
    def test_syntax(self):
        path = os.path.join(os.path.dirname(__file__), "workflow_generator.py")
        r = run([sys.executable, "-m", "py_compile", path])
        self.assertEqual(r.returncode, 0,
            f"Syntax error in workflow_generator.py:\n{r.stderr}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
