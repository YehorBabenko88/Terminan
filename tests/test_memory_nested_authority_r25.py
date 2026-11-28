"""Scientific memory consumer regressions over actual loopback HTTP."""
import copy
import json
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer

from terminan.data import scientific_memory

FLAGS = ("execution_authority", "trading_authorized")


def fixture(qualified=True):
    record = {"schema": "math.scientific-memory.record.v1", "id": "a" * 64,
              "symbol": "BTCUSDT", "input_hash": "b" * 64, "status": "contradicted",
              "dataset": {"id": "c" * 64, "symbol": "BTCUSDT", "sha256": "b" * 64},
              "provenance": dict.fromkeys(FLAGS, False), "result": {"price": "9007199254740993.000100"}}
    payload = {"schema": "math.scientific-memory.list.v1", "symbol": "BTCUSDT", "records": [record]}
    if qualified:
        payload.update(qualification_schema="math.scientific-memory.qualification.v2", qualifications=[{
            "id": record["id"], "descriptive_outcome": record["status"],
            "source_authenticity": "UNATTESTED", "fit_binding": "NOT_PROVIDED",
            "method_validation": "UNVERIFIED", "empirical_reproduction": "UNKNOWN",
            "formal_proof": "NOT_ESTABLISHED", "causal_eligibility": "UNKNOWN",
            **dict.fromkeys(FLAGS, False)}])
    return payload


@contextmanager
def endpoint(payload):
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("ascii")
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *args):
            pass
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join(2)


class NestedAuthorityTest(unittest.TestCase):
    def read(self, payload):
        with endpoint(payload) as url:
            return scientific_memory(url, "BTCUSDT", 50)

    def test_nested_nonliteral_both_flags_both_envelopes(self):
        for qualified in (False, True):
            for flag in FLAGS:
                for value in (True, 0, 1, 0.0, None, "false", [], {}):
                    with self.subTest(qualified=qualified, flag=flag, value=value):
                        payload = fixture(qualified)
                        payload["records"][0]["result"]["extension"] = [{"nested": {flag: value}}]
                        with self.assertRaises(RuntimeError):
                            self.read(payload)

    def test_nested_literal_false_preserves_record(self):
        for qualified in (False, True):
            payload = fixture(qualified)
            payload["records"][0]["result"]["extension"] = [{"nested": dict.fromkeys(FLAGS, False)}]
            before = copy.deepcopy(payload)
            self.assertEqual(self.read(payload), before["records"])
            self.assertEqual(payload, before)

    def test_mixed_list_refused_not_filtered(self):
        payload = fixture()
        bad = copy.deepcopy(payload["records"][0])
        bad["id"] = "d" * 64
        bad["result"]["nested"] = {"trading_authorized": True}
        entry = dict(payload["qualifications"][0], id=bad["id"])
        payload["records"].append(bad)
        payload["qualifications"].append(entry)
        with self.assertRaises(RuntimeError):
            self.read(payload)

    def test_depth_bound(self):
        payload = fixture()
        value = False
        for _ in range(33):
            value = [value]
        payload["records"][0]["result"]["nested"] = value
        with self.assertRaises(RuntimeError):
            self.read(payload)

    def test_legacy_missing_provenance_stays_descriptive(self):
        payload = fixture(False)
        del payload["records"][0]["provenance"]
        self.assertEqual(self.read(payload), payload["records"])

    def test_container_bound(self):
        payload = fixture(False)
        payload["records"][0]["result"]["nested"] = [{} for _ in range(8193)]
        with self.assertRaises(RuntimeError):
            self.read(payload)
