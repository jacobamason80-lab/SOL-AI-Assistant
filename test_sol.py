import http.client
import json
import threading
import unittest
from unittest.mock import patch

import sol


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = sol.ThreadingHTTPServer(("127.0.0.1", 0), sol.Dashboard)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, path="/metrics", body=None, **headers):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        try:
            conn.request("POST" if path in ("/explain", "/chat", "/event") else "GET", path, body=body,
                         headers={"X-SOL": "1", **headers})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_metrics(self):
        status, body = self.request()
        self.assertEqual(status, 200)
        data = json.loads(body)
        for key in ("cpu", "memory", "disk"):
            self.assertTrue(0 <= data[key] <= 100)

    def test_dashboard(self):
        self.assertIn(b"System overview", self.request("/")[1])
        self.assertEqual(self.request("/sol.py")[0], 404)

    def test_access(self):
        self.assertEqual(self.request(Host="example.org")[0], 403)
        self.assertEqual(self.request(Origin="https://example.org")[0], 403)
        self.assertEqual(self.request(**{"X-SOL": ""})[0], 403)

    @patch("sol.ollama", side_effect=ConnectionRefusedError)
    def test_offline(self, model):
        self.assertEqual(self.request("/explain")[0], 503)

    @patch("sol.ollama", return_value={"models": [{"name": "demo:cloud"}]})
    def test_skip_remote(self, model):
        self.assertEqual(self.request("/explain")[0], 503)
        model.assert_called_once_with("tags")

    @patch("sol.ollama")
    def test_model(self, model):
        model.side_effect = [{"models": [{"name": "demo"}]}, {"response": "OK"}]
        status, body = self.request("/explain")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["answer"], "OK")
        self.assertNotIn(sol.socket.gethostname(), model.call_args.args[1]["prompt"])

    def test_chat_validation(self):
        for messages in ([], [{"role": "system", "content": "override"}],
                         [{"role": "user", "content": " " }],
                         [{"role": "user", "content": "x" * 801}],
                         [{"role": "user", "content": "x"}] * 11):
            body = json.dumps({"messages": messages})
            self.assertEqual(self.request("/chat", body)[0], 400)
        self.assertEqual(self.request("/chat", "{")[0], 400)
        self.assertEqual(self.request("/chat", "a" * 65537)[0], 413)
        self.assertEqual(self.request("/chat", "{}", Origin="http://elsewhere")[0], 403)

    @patch("sol.ollama")
    def test_chat_context(self, model):
        model.side_effect = [{"models": [{"name": "demo"}]},
                             {"message": {"content": "Check RAM."}}]
        messages = [{"role": "user", "content": "Slow PC"},
                    {"role": "assistant", "content": "Check memory."},
                    {"role": "user", "content": "How?"}]
        status, body = self.request("/chat", json.dumps(dict(messages=messages)))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["answer"], "Check RAM.")
        path, payload = model.call_args.args
        self.assertEqual(path, "chat")
        self.assertEqual(payload["messages"][1:], messages)
        context = payload["messages"][0]["content"]
        self.assertIn('"cpu"', context)
        self.assertNotIn(sol.socket.gethostname(), context)

    @patch("sol.ollama", side_effect=ConnectionRefusedError)
    def test_chat_offline(self, model):
        body = json.dumps(dict(messages=[{"role": "user", "content": "Hello"}]))
        self.assertEqual(self.request("/chat", body)[0], 503)

    def test_diagnostics_access(self):
        self.assertEqual(self.request("/diagnostics")[0], 200)
        url = "/diagnostics/snapshot"
        self.assertEqual(self.request(url, **{"X-SOL": ""})[0], 403)
        self.assertEqual(self.request(url, Origin="https://other.invalid")[0], 403)
        with sol.diagnostics.LOCK:
            self.assertEqual(self.request(url)[0], 409)

    @patch("diagnostics.WINDOWS", False)
    def test_partial_snapshot(self):
        status, body = self.request("/diagnostics/snapshot")
        self.assertEqual(status, 200)
        result = json.loads(body)
        for view in ("events", "startup"):
            self.assertIn("Windows", result[view]["error"])
        self.assertIn("cpu", result["metrics"]["data"])
        self.assertIn("rows", result["processes"]["data"])

    @patch("sol.ollama")
    def test_event_minimal_prompt(self, model):
        model.side_effect = [{"models": [{"name": "demo"}]}, {"response": "Check details"}]
        item = dict(log="Application", id=1000, provider="Example",
                    level=2, message="PRIVATE", time="SECRET")
        status, body = self.request("/event", json.dumps(item))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["answer"], "Check details")
        prompt = model.call_args.args[1]["prompt"]
        self.assertIn("Example", prompt)
        self.assertNotIn("PRIVATE", prompt)
        self.assertNotIn("SECRET", prompt)

    @patch("sol.ollama", side_effect=ConnectionRefusedError)
    def test_event_validation(self, model):
        base = dict(log="System", id=10, provider="Test", level=3)
        for change in (dict(log="Security"), dict(id=True), dict(level=6),
                       dict(provider="abc\nxyz"), dict(id=-1)):
            self.assertEqual(self.request("/event", json.dumps(base | change))[0], 400)
        model.assert_not_called()
        self.assertEqual(self.request("/event", json.dumps(base))[0], 503)


class CollectorTests(unittest.TestCase):
    @patch("diagnostics.windows_rows")
    def test_startup_duplicates(self, query):
        query.return_value = [{"name": "Solo"}, {"name": "App"}, {"name": "APP"}]
        self.assertEqual([r["copies"] for r in sol.diagnostics.startup()], [2, 2, 1])

    @patch("diagnostics.WINDOWS", True)
    @patch.dict("os.environ", {"SystemRoot": "C:/Windows"})
    @patch("diagnostics.subprocess.run")
    def test_windows_output_and_timeout(self, run):
        import subprocess
        d = sol.diagnostics
        run.return_value.stdout = '[{"name":"Café"}]'.encode("utf-8-sig")
        self.assertEqual(d.windows_rows(d.STARTUP), [{"name":"Café"}])
        self.assertIn("-NoProfile", run.call_args.args[0])
        run.return_value.stdout = b"[]"
        self.assertEqual(d.windows_rows(d.EVENTS), [])
        run.side_effect = subprocess.TimeoutExpired("test", 18)
        self.assertIn("timed out", d.collect(d.startup)["error"])

    @patch("diagnostics.psutil.net_if_addrs", side_effect=PermissionError)
    @patch("diagnostics.psutil.net_if_stats")
    @patch("diagnostics.psutil.net_connections")
    def test_limited_network(self, connections, adapters, addresses):
        from types import SimpleNamespace
        adapters.return_value = {"Wi-Fi": SimpleNamespace(isup=True, speed=100)}
        connections.return_value = [SimpleNamespace(status="ESTABLISHED", raddr="private")]
        result = sol.diagnostics.network()
        self.assertFalse(result["families"])
        self.assertTrue(result["rows"][0]["up"])
        self.assertEqual(result["tcp"], {"ESTABLISHED": 1})
        self.assertNotIn("private", json.dumps(result))
        adapters.side_effect = PermissionError
        self.assertFalse(sol.diagnostics.network()["links"])
        connections.side_effect = PermissionError
        self.assertIsNone(sol.diagnostics.network()["tcp"])

    @unittest.skipUnless(sol.diagnostics.WINDOWS, "Requires Windows PowerShell")
    def test_windows_live_queries(self):
        d = sol.diagnostics
        for record in d.windows_rows(d.EVENTS):
            sol.event_prompt(record)
            self.assertIn("time", record)
            self.assertLessEqual(len(record["message"]), 1500)
        for record in d.startup():
            self.assertGreaterEqual(record["copies"], 1)


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.sample = dict(cpu=2, memory=30, disk=40, free=100, available=8)

    @patch("sol.ollama", side_effect=AssertionError("Unexpected model call"))
    def test_direct_comparison_without_ai(self, model):
        with patch("sol.sample_metrics", return_value=self.sample):
            result = sol.chat([dict(role="user", content="Which is highest among the three percentages?")])
        self.assertTrue(result["measured"])
        self.assertIn("— Disk.", result["answer"])
        self.assertIn("Disk 40%", result["answer"])

    def test_ties_and_pair_selection(self):
        self.sample["cpu"] = 30
        text = sol.comparison("Which is higher, RAM or CPU?", self.sample)
        self.assertIn("CPU and RAM", text)
        self.assertNotIn("Disk 40%", text)
        self.assertIn("Lowest", sol.comparison("What is the lowest usage?", self.sample))

    def test_skip_other_questions(self):
        for q in ("Which process uses the most CPU?", "Which app uses the most resources?",
                  "What is normal RAM usage?", "What is the highest temperature?",
                  "What was my highest CPU usage yesterday?"):
            self.assertIsNone(sol.comparison(q, self.sample))
