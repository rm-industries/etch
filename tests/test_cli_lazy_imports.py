"""CLI startup and command-specific plugin initialization regressions."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CliLazyImportTests(unittest.TestCase):
    def test_parser_exits_without_external_calls(self) -> None:
        probe = """
import runpy, sys

def reject_external(event, args):
    if event.startswith('socket.') or event == 'subprocess.Popen':
        raise RuntimeError('external call attempted: ' + event)

sys.addaudithook(reject_external)
sys.path.insert(0, sys.argv[1])
entry = sys.argv[1] + '/etch'
sys.argv = [entry, *sys.argv[2:]]
runpy.run_path(entry, run_name='__main__')
"""
        with tempfile.TemporaryDirectory() as home:
            for args, code, message in (
                (["--version"], 0, "Etch "),
                (["--help"], 0, "usage:"),
                (["--invalid-etch-option"], 2, "unrecognized arguments:"),
            ):
                with self.subTest(args=args):
                    result = subprocess.run(
                        [sys.executable, "-I", "-S", "-c", probe, str(ROOT), *args],
                        cwd=home,
                        env=dict(os.environ, HOME=home),
                        capture_output=True,
                        text=True,
                        timeout=15,
                    )
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertIn(message, result.stdout + result.stderr)

    def test_plan_implementation_is_bound_before_plugin_initialization(self) -> None:
        # A trusted plugin may import the current command implementation.
        # Loading it must not replace the implementation already selected by the CLI.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            module = root / "modules" / "demo"
            module.mkdir(parents=True)
            (module / "module.conf").write_text(
                repr({"schema_version": 1, "name": "demo", "actions": []})
            )
            (root / "defaults.conf").write_text(
                repr({"schema_version": 1, "plugins": ["example-plugin"]})
            )
            plugin = root / "example-plugin"
            plugin.mkdir()
            (plugin / "etch_plugin.py").write_text(
                """import sys
assert 'etchlib.planning.build' in sys.modules
import etchlib.planning.build as implementation
PLUGIN = {'name': 'example', 'version': '1.0', 'api': 1}
def unexpected(*args, **kwargs):
    raise AssertionError('CLI unexpectedly rebound plan implementation')
implementation.plan_repository = unexpected
def actions():
    return []
def facts():
    return []
"""
            )
            probe = """
import sys
sys.path.insert(0, sys.argv[1])
from etchlib.cli import main
for _ in range(2):
    if main(['plan', '--repo', sys.argv[2]]) != 0:
        raise SystemExit(1)
"""
            result = subprocess.run(
                [sys.executable, "-I", "-S", "-c", probe, str(ROOT), str(root)],
                cwd=root,
                env=dict(os.environ, HOME=temporary),
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("demo", result.stdout)
