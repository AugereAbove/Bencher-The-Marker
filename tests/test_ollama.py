import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

from bencher.adapters.ollama import DiscoveryError, MAX_RESPONSE_BYTES, discover, discovery_report, inspect_model, inspection_report, local_endpoint
from tests.factories import encoded


def tags_document() -> dict:
    return {"models": [
        {"model": "namespace/custom:latest", "digest": "a" * 64, "size": 1234, "details": {"private": "ignored"}},
        {"model": "cloud-labelled:cloud", "digest": "b" * 64, "size": 0},
    ]}


class OllamaTests(unittest.TestCase):
    def setUp(self) -> None:
        responses = self.responses = {
            "/api/version": (200, encoded({"version": "0.5.1"}), {}),
            "/api/tags": (200, encoded(tags_document()), {}),
        }
        requests = self.requests = []
        bodies = self.bodies = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                bodies.append((self.headers.get("Content-Type"), self.rfile.read(int(self.headers["Content-Length"]))))
                self.do_GET()

            def do_GET(self) -> None:
                requests.append((self.command, self.path, self.headers.get("Authorization")))
                status, body, headers = responses.get(self.path, (404, b"private error", {}))
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                for key, value in headers.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: object) -> None:
                return None

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join, 5)
        self.addCleanup(server.shutdown)
        self.endpoint = f"http://127.0.0.1:{server.server_port}"

    def test_discovers_only_version_and_model_metadata(self) -> None:
        result = discover(self.endpoint)
        self.assertEqual(result.server_version, "0.5.1")
        self.assertEqual([model.model for model in result.models], ["cloud-labelled:cloud", "namespace/custom:latest"])
        self.assertEqual(result.models[1].size_bytes, 1234)
        self.assertEqual(self.requests, [("GET", "/api/version", None), ("GET", "/api/tags", None)])
        report = json.loads(discovery_report(result))
        self.assertEqual(report["inference_location"], "unknown")
        self.assertFalse(report["billing_verified"])
        self.assertFalse(report["execution_authorized"])
        self.assertNotIn("ignored", discovery_report(result).decode())
        self.assertEqual(discovery_report(result), discovery_report(discover(self.endpoint)))

    def test_empty_model_list_is_valid(self) -> None:
        self.responses["/api/tags"] = (200, encoded({"models": []}), {})
        self.assertEqual(discover(self.endpoint).models, ())

    def test_inspection_sends_only_model_name_and_filters_private_fields(self) -> None:
        self.responses["/api/show"] = (200, encoded({
            "capabilities": ["vision", "completion", "future-capability"],
            "remote_host": "https://secret:token@private.example", "remote_model": "private-model",
            "template": "private template", "system": "private prompt", "model_info": {"private": "data"},
        }), {})
        result = inspect_model("namespace/custom:latest", self.endpoint)
        self.assertEqual(self.requests, [("POST", "/api/show", None)])
        self.assertEqual(self.bodies, [("application/json", encoded({"model": "namespace/custom:latest"}))])
        report_bytes = inspection_report(result)
        report = json.loads(report_bytes)
        self.assertEqual(report["operation"], "inspection")
        self.assertEqual(report["metadata"]["advertised_capabilities"], ["completion", "future-capability", "vision"])
        self.assertTrue(report["metadata"]["remote_routing_reported"])
        self.assertEqual(report["metadata"]["requested_model"], "namespace/custom:latest")
        for field in ("capabilities_verified", "model_identity_verified", "billing_verified", "execution_authorized"):
            self.assertFalse(report[field])
        self.assertEqual(report["inference_location"], "unknown")
        self.assertNotIn(b"private", report_bytes)
        self.assertNotIn(b"token", report_bytes)
        self.assertEqual(report_bytes, inspection_report(inspect_model("namespace/custom:latest", self.endpoint)))

    def test_missing_and_empty_capabilities_remain_distinct(self) -> None:
        for metadata, expected in (({}, None), ({"capabilities": []}, [])):
            self.responses["/api/show"] = (200, encoded(metadata), {})
            report = json.loads(inspection_report(inspect_model("test", self.endpoint)))
            self.assertEqual(report["metadata"]["advertised_capabilities"], expected)
            self.assertFalse(report["metadata"]["remote_routing_reported"])
            self.assertEqual(report["inference_location"], "unknown")

    def test_inspection_validates_capability_bounds_types_and_duplicates(self) -> None:
        for value in (None, {}, "vision", [None], [1], [True], [""], ["x" * 65], ["private\ntext"], ["vision"] * 2, [f"c{i}" for i in range(129)]):
            self.responses["/api/show"] = (200, encoded({"capabilities": value}), {})
            with self.subTest(value=value), self.assertRaises(DiscoveryError):
                inspect_model("test", self.endpoint)
        self.responses["/api/show"] = (200, encoded({"capabilities": [f"c{i}" for i in range(128)]}), {})
        self.assertEqual(len(inspect_model("test", self.endpoint).advertised_capabilities), 128)

    def test_routing_indicators_are_validated_without_retaining_values(self) -> None:
        for field in ("remote_host", "remote_model"):
            for value in (None, [], True, 123, "x" * 4097):
                self.responses["/api/show"] = (200, encoded({field: value}), {})
                with self.subTest(field=field, value=value), self.assertRaises(DiscoveryError):
                    inspect_model("test", self.endpoint)
            for value in ("", "remote"):
                self.responses["/api/show"] = (200, encoded({field: value}), {})
                self.assertEqual(inspect_model("test", self.endpoint).remote_routing_reported, bool(value))

    def test_invalid_inspection_inputs_make_no_request(self) -> None:
        for name in ("", "x" * 257, "name\nsecret", "name?query", "name with spaces"):
            with patch("bencher.adapters.ollama.build_opener") as opener:
                with self.assertRaises(DiscoveryError):
                    inspect_model(name, self.endpoint)
                opener.assert_not_called()
        with patch("bencher.adapters.ollama.build_opener") as opener:
            with self.assertRaises(DiscoveryError):
                inspect_model("test", "https://ollama.com")
            opener.assert_not_called()

    def test_inspection_redirects_never_follow_or_retry(self) -> None:
        for status in (301, 302, 303, 307, 308):
            self.responses["/api/show"] = (status, b"", {"Location": self.endpoint + "/target"})
            self.requests.clear()
            with self.subTest(status=status), self.assertRaises(DiscoveryError):
                inspect_model("test", self.endpoint)
            self.assertEqual(self.requests, [("POST", "/api/show", None)])

    def test_inspection_rejects_malformed_oversized_and_error_responses(self) -> None:
        for status, body in ((404, b"private-token"), (500, b"private-token"), (200, b" " * (MAX_RESPONSE_BYTES + 1)), (200, b"[]"), (200, b'{} garbage'), (200, b'{"capabilities":[],"capabilities":[]}')):
            self.responses["/api/show"] = (status, body, {})
            with self.subTest(status=status, length=len(body)), self.assertRaises(DiscoveryError):
                inspect_model("test", self.endpoint)

    def test_inspection_cli_publishes_exclusively_and_sanitizes_errors(self) -> None:
        self.responses["/api/show"] = (200, encoded({"capabilities": ["completion"]}), {})
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "inspection.json"
            command = [sys.executable, "-B", "-m", "bencher", "inspect", "ollama", "--model", "test", "--endpoint", self.endpoint, "--report", str(report)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            original = report.read_bytes()
            self.assertEqual(json.loads(original)["operation"], "inspection")
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(report.read_bytes(), original)
            report.unlink()
            self.responses["/api/show"] = (500, b"private-token", {})
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(report.exists())
            for secret in ("private-token", self.endpoint, "Traceback"):
                self.assertNotIn(secret, result.stderr)

    def test_only_explicit_http_loopback_literals_are_accepted(self) -> None:
        self.assertEqual(local_endpoint(self.endpoint + "/"), self.endpoint)
        self.assertEqual(local_endpoint("http://[::1]:11434"), "http://[::1]:11434")
        for endpoint in (
            "https://ollama.com", "http://example.com:11434", "http://localhost:11434",
            "http://192.168.1.2:11434", "http://0.0.0.0:11434", "http://127.0.0.1",
            "http://127.0.0.1:0", "http://127.0.0.1:99999", "http://user:secret@127.0.0.1:11434",
            self.endpoint + "/api", self.endpoint + "?secret=value", self.endpoint + "#fragment",
            "\n" + self.endpoint, self.endpoint + "/\t", "file:///private", "http://[broken",
        ):
            with self.subTest(endpoint=endpoint), patch("bencher.adapters.ollama.build_opener") as opener:
                with self.assertRaises(DiscoveryError):
                    discover(endpoint)
                opener.assert_not_called()

    def test_redirects_are_never_followed(self) -> None:
        for status in (301, 302, 303, 307, 308):
            self.responses["/api/version"] = (status, b"", {"Location": self.endpoint + "/redirect-target"})
            self.requests.clear()
            with self.subTest(status=status), self.assertRaises(DiscoveryError):
                discover(self.endpoint)
            self.assertEqual(self.requests, [("GET", "/api/version", None)])

    def test_environment_proxies_hosts_and_credentials_are_not_used(self) -> None:
        self.responses["/api/show"] = (200, encoded({}), {})
        environment = {**os.environ,
            "HTTP_PROXY": self.endpoint, "http_proxy": self.endpoint,
            "HTTPS_PROXY": self.endpoint, "https_proxy": self.endpoint,
            "NO_PROXY": "", "no_proxy": "", "OLLAMA_HOST": "https://ollama.com",
            "OLLAMA_API_KEY": "secret-token",
        }
        result = subprocess.run([
            sys.executable, "-B", "-c",
            "import sys; from bencher.adapters.ollama import discover, inspect_model; discover(sys.argv[1]); inspect_model('test', sys.argv[1])",
            self.endpoint,
        ], env=environment, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.requests, [("GET", "/api/version", None), ("GET", "/api/tags", None), ("POST", "/api/show", None)])

    def test_http_and_socket_failures_are_discovery_errors(self) -> None:
        self.responses["/api/version"] = (500, b"private exception", {})
        with self.assertRaises(DiscoveryError):
            discover(self.endpoint)
        with patch("bencher.adapters.ollama.build_opener") as build:
            build.return_value.open.side_effect = TimeoutError("private endpoint")
            with self.assertRaises(DiscoveryError):
                discover(self.endpoint)
            self.assertEqual(build.return_value.open.call_args.kwargs["timeout"], 2)

    def test_oversized_and_malformed_json_is_rejected(self) -> None:
        for body in (b" " * (MAX_RESPONSE_BYTES + 1), b"not json", b'[]', b'{"version":"1","version":"2"}', b'{"version":NaN}'):
            self.responses["/api/version"] = (200, body, {})
            with self.subTest(body_size=len(body)), self.assertRaises(DiscoveryError):
                discover(self.endpoint)

    def test_invalid_metadata_fields_are_rejected(self) -> None:
        for version in (None, 1, "", "private\ntext", "x" * 129):
            self.responses["/api/version"] = (200, encoded({"version": version}), {})
            with self.assertRaises(DiscoveryError):
                discover(self.endpoint)
        self.responses["/api/version"] = (200, encoded({"version": "0.5.1"}), {})
        for field, value in (("model", "name\nsecret"), ("model", "x" * 257), ("digest", "invalid"), ("size", True), ("size", -1), ("size", "1234")):
            document = tags_document()
            document["models"][0][field] = value
            self.responses["/api/tags"] = (200, encoded(document), {})
            with self.subTest(field=field), self.assertRaises(DiscoveryError):
                discover(self.endpoint)

    def test_model_lists_are_bounded_and_unique(self) -> None:
        for entries in (None, {}, [{}] * 10001, [None], [tags_document()["models"][0]] * 2):
            self.responses["/api/tags"] = (200, encoded({"models": entries}), {})
            with self.assertRaises(DiscoveryError):
                discover(self.endpoint)

    def test_cli_writes_new_discovery_report_and_preserves_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "discovery.json"
            command = [sys.executable, "-B", "-m", "bencher", "discover", "ollama", "--endpoint", self.endpoint, "--report", str(report)]
            first = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(first.returncode, 0, first.stderr)
            original = report.read_bytes()
            self.assertEqual(json.loads(original)["adapter"], "ollama")
            second = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(second.returncode, 2)
            self.assertEqual(report.read_bytes(), original)

    def test_cli_failure_does_not_expose_provider_payload_or_publish_report(self) -> None:
        self.responses["/api/version"] = (500, b"private-service-token", {})
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "discovery.json"
            result = subprocess.run([
                sys.executable, "-B", "-m", "bencher", "discover", "ollama", "--endpoint", self.endpoint,
                "--report", str(report),
            ], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(report.exists())
            self.assertNotIn("private-service-token", result.stderr)
            self.assertNotIn(self.endpoint, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
