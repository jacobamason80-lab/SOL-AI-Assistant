"""Destructive lifecycle test ONLY for a fresh disposable GitHub Windows runner."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dist" / "SOL-1.0.0-rc1-win-x64.exe"


def require(value, label):
    if not value:
        raise RuntimeError(label)


def exercise(app, user, create):
    # Invoke the bundled interpreter by absolute path with no developer tools in PATH.
    env = {**os.environ, "LOCALAPPDATA": str(user), "PATH": os.environ["SystemRoot"] + r"\System32"}
    for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        env.pop(key, None)
    proc = subprocess.Popen([str(app / "python.exe"), "-B", "-u", str(app / "sol.py"),
                             "--no-browser"], env=env, cwd=user, stdout=subprocess.PIPE,
                            text=True)
    try:
        line = proc.stdout.readline()
        require("127.0.0.1:" in line, "Bundled server did not start")
        port = int(line.split("127.0.0.1:")[1].split("/")[0])

        def call(path, body=None):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=35)
            try:
                conn.request("POST" if body else "GET", path,
                             json.dumps(body) if body else None, {"X-SOL": "1"})
                response = conn.getresponse()
                data = response.read()
                require(response.status == 200, path)
                return data
            finally:
                conn.close()

        for route in ("/", "/diagnostics", "/helpdesk"):
            require(b"<html" in call(route), route)
        require("cpu" in json.loads(call("/metrics")), "Metrics")
        if create:
            require(json.loads(call("/tickets")) == [], "Unexpected existing tickets")
            call("/tickets", dict(title="Synthetic upgrade check", priority="Normal", status="Open"))
        records = json.loads(call("/tickets"))
        require(len(records) == 1 and records[0]["title"] == "Synthetic upgrade check", "Ticket lost")
        results = json.loads(call("/diagnostics/snapshot"))
        for key in ("metrics", "processes", "network", "startup", "events"):
            require("data" in results[key], "Unavailable Windows collector: " + key)
    finally:
        proc.terminate()
        proc.wait(timeout=15)


def main():
    require(sys.platform == "win32" and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and os.environ.get("GITHUB_ACTIONS") == "true", "Disposable hosted Windows runner required")
    local = Path(os.environ["LOCALAPPDATA"])
    app = local / "Programs" / "SOL"
    require(not app.exists() and not (local / "SOL").exists(), "Expected a fresh runner")
    manifest = json.loads((ROOT / "dist" / "manifest.json").read_bytes())
    with tempfile.TemporaryDirectory() as td:
        user = Path(td)
        for create in (True, False):
            subprocess.run([str(PACKAGE), "/S"], check=True, timeout=120)
            for path, sha in manifest.items():
                require(hashlib.sha256((app / path).read_bytes()).hexdigest() == sha, path)
            exercise(app, user, create)
            print("Clean launch passed" if create else "Reinstall preserved synthetic ticket")
        subprocess.run([str(app / "Uninstall.exe"), "/S"], check=True, timeout=120)
        for _ in range(100):
            if not app.exists():
                break
            time.sleep(.2)
        require(not app.exists(), "Uninstall incomplete")
        require((user / "SOL" / "tickets.sqlite3").exists(), "Ticket file missing")
        print("Uninstall preserved separate ticket file")


if __name__ == "__main__":
    main()
