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
            conn.request("POST" if path in ("/explain", "/chat") else "GET", path, body=body,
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
