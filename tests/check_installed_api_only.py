"""Explicit r81 gate: run with clean installed Terminan, no sibling wheel.

python -I tests/check_installed_api_only.py WebIsolationTests
python -I tests/check_installed_api_only.py CompanionIsolationTests
The latter requires installed companion extras. No provider fixture or fallback.
An admitted remote Math API needs a separate exact-provider acceptance test.
"""
import ast
import http.client
from importlib import import_module, metadata, util
import json
import os
from pathlib import Path
import sys
import sysconfig
import threading
import unittest
from unittest.mock import patch

# Root modules from pinned Math and Grid package manifests, plus legacy peers.
# Update this inventory when the admitted peer artifact package roster changes.
FOREIGN = frozenset({
    "math_backtest", "math_paper", "math_research", "market_data",
    "financial_structure", "full_operation_v16", "funding_oracles",
    "history_causal", "history_contract", "history_graph_core", "history_metric_core",
    "history_nonlinear", "history_pearson", "history_scientific_worker", "history_spherical",
    "history_statistics", "history_stochastic", "history_timed_worker", "history_timeseries",
    "history_topology", "history_worker", "market_compute_api", "market_math",
    "market_profile_math", "market_math_crossing", "market_math_l2_absorption",
    "market_math_wall_tracker", "math_resource_budget", "math_universe_diagnostics",
    "math_universe_research_engine", "math_universe_research_kernel", "meta_admission_v18",
    "numerical_sdk", "orderflow_metrics", "research_ml", "research_ml_market_features",
    "structural_diagnostics", "grid", "unified_system", "strattester", "meta_analyse",
})


def foreign_imports(source):
    found = []
    for node in ast.walk(ast.parse(source)):
        names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                 else [node.module] if isinstance(node, ast.ImportFrom)
                 and node.level == 0 and node.module else [])
        found.extend((node.lineno, name) for name in names
                     if name.split(".")[0] in FOREIGN)
    return sorted(found)


class ScannerTests(unittest.TestCase):
    def test_lazy_and_aliased_imports_detected(self):
        self.assertEqual(foreign_imports("import grid.api as g\ndef f():\n    from market_compute_api import compute_batch\n"),
                         [(1, "grid.api"), (3, "market_compute_api")])

    def test_stdlib_and_relative_imports_allowed(self):
        self.assertEqual(foreign_imports("import math\nfrom . import grid\nfrom .math_backtest import view\n"), [])


    def test_pinned_peer_roots_detected(self):
        source = ("import market_data.cli as md\n"
                  "from market_math import price_bucket\n"
                  "from history_scientific_worker import main\n"
                  "import numerical_sdk, research_ml_market_features\n"
                  "from math_resource_budget import BudgetCounter\n")
        self.assertEqual(foreign_imports(source), [
            (1, "market_data.cli"), (2, "market_math"), (3, "history_scientific_worker"),
            (4, "numerical_sdk"), (4, "research_ml_market_features"),
            (5, "math_resource_budget"),
        ])

    def test_relative_peer_named_modules_still_allowed(self):
        self.assertEqual(foreign_imports("from .market_data import view\nfrom . import numerical_sdk\n"), [])


class InstalledOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not sys.flags.isolated:
            raise AssertionError("Use python -I in a clean installed environment")
        cls.dist = metadata.distribution("unified-terminan")
        roots = {Path(sysconfig.get_path(key)).resolve() for key in ("purelib", "platlib")}
        cls.sources = [Path(cls.dist.locate_file(p)).resolve() for p in cls.dist.files or ()
                       if str(p).startswith("terminan/") and p.suffix == ".py"]
        if not cls.sources or not all(any(p.is_relative_to(r) for r in roots) for p in cls.sources):
            raise AssertionError("Terminan must resolve from installed distribution RECORD")
        spec = util.find_spec("terminan")
        if not spec or Path(spec.origin).resolve() not in cls.sources:
            raise AssertionError("Terminan import is not from its installed distribution")
        leaked = sorted(name for name in FOREIGN if util.find_spec(name) is not None)
        if leaked:
            raise AssertionError(f"Foreign runtime modules installed: {leaked}")


class WebIsolationTests(InstalledOnly):
    def test_no_static_foreign_imports_in_installed_runtime(self):
        found = [(str(p), line, name) for p in self.sources
                 for line, name in foreign_imports(p.read_text(encoding="utf-8"))]
        self.assertEqual(found, [], "Direct imports must move to the admitted service boundary")

    def test_peerless_http_handler_remains_read_only(self):
        from http.server import ThreadingHTTPServer
        from terminan.server import Handler
        env = {k: v for k, v in os.environ.items() if not k.startswith("TERMINAN_")}
        with patch.dict(os.environ, env, clear=True), ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def get(path):
                    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    try:
                        conn.request("GET", path)
                        response = conn.getresponse()
                        return response.status, response.read()
                    finally:
                        conn.close()
                for path in ("/", "/monitor"):
                    status, body = get(path)
                    self.assertEqual(status, 200)
                    self.assertTrue(body)
                status, raw = get("/api/status")
                self.assertEqual(status, 200)
                body = json.loads(raw)
                self.assertIs(body["control_enabled"], False)
                self.assertEqual(body["mode"], "READ_ONLY")
                self.assertEqual(body["grid_source"]["connection"], "NOT_CONFIGURED")
                self.assertIs(body["grid_source"]["execution_authority"], False)
                for path in ("/api/compute/jobs", "/api/grid/health"):
                    status, raw = get(path)
                    self.assertEqual(status, 200)
                    body = json.loads(raw)
                    self.assertEqual(body["state"], "NOT_CONFIGURED")
                    self.assertIsNone(body["data"])
            finally:
                server.shutdown()
                thread.join(timeout=5)


class CompanionIsolationTests(InstalledOnly):
    def test_companion_imports_without_math_wheel(self):
        # Import actual installed native entrypoint; not a native GUI launch.
        for name in ("terminan.companion.desktop", "terminan.companion.runtime"):
            with self.subTest(module=name):
                module = import_module(name)
                self.assertIn(Path(module.__file__).resolve(), self.sources)


if __name__ == "__main__":
    unittest.main()
