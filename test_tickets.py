import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import sol
import tickets


class HelpDeskTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'SOL' / 'tickets.sqlite3'
        db = patch('tickets.database', return_value=self.path)
        db.start()
        self.addCleanup(db.stop)
        self.server = sol.ThreadingHTTPServer(('127.0.0.1', 0), sol.Dashboard)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.data = dict(title="Printer's Wi-Fi", priority='High', status='Open',
                         description='Room 104', resolution='')

    def call(self, data=None, **headers):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        try:
            body = json.dumps(data) if data is not None else None
            conn.request('POST' if body else 'GET', '/tickets', body=body,
                         headers={'X-SOL': '1', **headers})
            result = conn.getresponse()
            return result.status, json.loads(result.read())
        finally:
            conn.close()

    def test_persistence_and_updates(self):
        self.assertEqual(self.call(), (200, []))
        status, item = self.call(self.data)
        self.assertEqual(status, 200)
        self.assertTrue(self.path.exists())
        self.assertEqual(self.call(), (200, [item]))
        for state in ('In progress', 'Waiting', 'Resolved', 'Open'):
            status, item = self.call(item | dict(status=state, resolution='Reset printer'))
            self.assertEqual(status, 200)
            self.assertEqual(item['status'], state)
        self.assertEqual(item['revision'], 5)
        self.assertEqual(tickets.all_tickets(), [item])

    def test_stale_revision_does_not_overwrite(self):
        _, first = self.call(self.data)
        _, updated = self.call(first | dict(priority="Urgent"))
        self.assertEqual(self.call(first)[0], 409)
        self.assertEqual(self.call()[1], [updated])

    def test_invalid_input(self):
        for change in [dict(title=' '), dict(priority='other'), dict(status='Resolved'),
                       dict(id=1), dict(status='bad'), dict(title='x'*141),
                       dict(description='x'*5001), dict(resolution=123)]:
            self.assertEqual(self.call(self.data | change)[0], 400)
        self.assertEqual(self.call()[1], [])

    def test_no_cross_origin_access(self):
        self.assertEqual(self.call(self.data, Origin='https://example.com')[0], 403)
        self.assertEqual(self.call(**{'X-SOL': ''})[0], 403)
        self.assertFalse(self.path.exists())

    def test_unavailable_storage(self):
        with patch('tickets.connect', side_effect=PermissionError):
            self.assertEqual(self.call()[0], 503)
            self.assertEqual(self.call(self.data)[0], 503)
