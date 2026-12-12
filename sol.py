"""SOL local workstation dashboard."""
import http.client
import json
import platform
import socket
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psutil

PAGE = Path(__file__).with_name("index.html")
GIB = 1024**3


def snapshot():
    ram = psutil.virtual_memory()
    drive = psutil.disk_usage(Path.home().anchor)
    return dict(
        host=socket.gethostname(),
        system=f"{platform.system()} {platform.release()}",
        cores=psutil.cpu_count(),
        cpu=psutil.cpu_percent(interval=0.25),
        memory=ram.percent,
        available=round(ram.available / GIB, 1),
        ram=round(ram.total / GIB, 1),
        disk=drive.percent,
        free=round(drive.free / GIB, 1),
        capacity=round(drive.total / GIB, 1),
        drive=Path.home().anchor,
        uptime=max(0, int(time.time() - psutil.boot_time())),
    )


def ollama(path, payload=None):
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=60)
    try:
        conn.request("POST" if payload else "GET", "/api/" + path,
                     json.dumps(payload) if payload else None,
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Model unavailable")
        return json.loads(response.read())
    finally:
        conn.close()


def explain():
    models = [entry for entry in ollama("tags")["models"]
              if not entry.get("remote_host") and not entry.get("remote_model")
              and "cloud" not in entry["name"].lower()]
    if not models:
        raise ValueError("No model")
    model = models[0]["name"]
    data = snapshot()
    metrics = {k: data[k] for k in ("cpu", "memory", "disk", "available", "free")}
    prompt = ("Explain this single PC sample to a beginner in under 65 words. "
              "CPU, memory and disk are percentages used. Available RAM and free "
              "disk are in GiB. Give one safe observation step. No commands, "
              "no speculation about causes. Plain text only. " + json.dumps(metrics))
    result = ollama("generate", dict(model=model, prompt=prompt, stream=False,
                                     options={"num_predict": 220}))
    answer = result["response"].strip()
    if not answer:
        raise ValueError("No response")
    return dict(model=model, answer=answer)


class Dashboard(BaseHTTPRequestHandler):
    def reply(self, status, data):
        html = isinstance(data, bytes)
        body = data if html else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def serve(self):
        address = f"127.0.0.1:{self.server.server_port}"
        if (self.headers.get("Host") != address or
                self.headers.get("Origin", "http://" + address) != "http://" + address):
            return self.reply(403, {})
        if self.command == "GET" and self.path == "/":
            return self.reply(200, PAGE.read_bytes())
        if self.headers.get("X-SOL") != "1":
            return self.reply(403, {})
        if self.command == "GET" and self.path == "/metrics":
            try:
                data = snapshot()
            except (OSError, psutil.Error):
                return self.reply(503, {})
            return self.reply(200, data)
        if self.command == "POST" and self.path == "/explain":
            try:
                result = explain()
            except (OSError, http.client.HTTPException, ValueError, KeyError,
                    TypeError, AttributeError, psutil.Error):
                return self.reply(503, {})
            return self.reply(200, result)
        self.reply(404, {})

    do_GET = do_POST = serve

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), Dashboard) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"SOL is running at {url}  |  Press Ctrl+C to stop.", flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
