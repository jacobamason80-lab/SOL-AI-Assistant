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

    def request(self, path="/metrics", **headers):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        try:
            conn.request("POST" if path == "/explain" else "GET", path,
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
