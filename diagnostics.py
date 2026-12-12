"""Read-only local snapshots. Never run a command supplied by a browser or model."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time

import psutil

WINDOWS = sys.platform == "win32"
LOCK = threading.Lock()
EVENTS = r"""
$items = Get-WinEvent -FilterHashtable @{LogName='Application','System';Level=1,2,3} -MaxEvents 40 -ErrorAction SilentlyContinue -ErrorVariable issues
$unexpected = @($issues | Where-Object { $_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*' })
if ($unexpected.Count -gt 0) { throw 'Cannot read logs' }
foreach ($e in $items) {
    $msg = ''
    try { $msg = [string]$e.Message } catch {}
    [pscustomobject]@{
        time=$e.TimeCreated.ToUniversalTime().ToString('o')
        log=$e.LogName
        provider=$e.ProviderName
        id=$e.Id
        level=$e.Level
        message=$msg.Substring(0,[Math]::Min(1500,$msg.Length))
    }
}
"""
STARTUP = r"""
Get-CimInstance -ClassName Win32_StartupCommand -ErrorAction Stop | ForEach-Object {
    $scope = if ($_.Location -match '^(HKLM|Common Startup)') {'Machine'} else {'User or other'}
    [pscustomobject]@{name=[string]$_.Name; scope=$scope}
}
"""


def windows_rows(script):
    if not WINDOWS:
        raise NotImplementedError
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    code = ("$ErrorActionPreference='Stop'; [Console]::OutputEncoding="
            "[System.Text.UTF8Encoding]::new($false); $rows=@(& {\n" + script +
            "\n}); ConvertTo-Json -InputObject $rows -Compress -Depth 4")
    output = subprocess.run(
        [str(exe), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", code],
        capture_output=True, check=True, timeout=18,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout
    rows = json.loads(output.decode("utf-8-sig"))
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError
    return rows


def startup():
    rows = windows_rows(STARTUP)
    counts = Counter(r["name"].casefold() for r in rows)
    for row in rows:
        row["copies"] = counts[row["name"].casefold()]
    return sorted(rows, key=lambda r: (-r["copies"], r["name"].casefold()))


def processes():
    before = []
    skipped = 0
    for proc in psutil.process_iter():
        if proc.pid == 0:
            continue
        try:
            t = proc.cpu_times()
            before.append((proc, t.user + t.system, time.monotonic()))
        except (psutil.Error, OSError):
            skipped += 1
    time.sleep(0.35)
    rows = []
    cores = psutil.cpu_count() or 1
    for proc, initial, start in before:
        try:
            if not proc.is_running():
                skipped += 1
                continue
            t = proc.cpu_times()
            usage = (t.user + t.system - initial) / (time.monotonic() - start) / cores
            rows.append(dict(pid=proc.pid, name=proc.name(),
                             cpu=round(max(0, min(100, 100 * usage)), 1),
                             mib=round(proc.memory_info().rss / 2**20, 1)))
        except (psutil.Error, OSError):
            skipped += 1
    return dict(rows=sorted(rows, key=lambda r: (-r["cpu"], -r["mib"])), skipped=skipped)


def network():
    try:
        addresses = psutil.net_if_addrs()
    except (OSError, psutil.Error, NotImplementedError):
        addresses = None
    try:
        interfaces = psutil.net_if_stats()
    except (OSError, psutil.Error, NotImplementedError):
        interfaces = None
    rows = []
    for name, stats in (interfaces or {}).items():
        families = {a.family for a in (addresses or {}).get(name, [])}
        rows.append(dict(name=name, up=stats.isup, speed=stats.speed,
                         ipv4=socket.AF_INET in families, ipv6=socket.AF_INET6 in families))
    try:
        counts = dict(Counter(c.status for c in psutil.net_connections(kind="tcp")))
    except (OSError, psutil.Error, NotImplementedError):
        counts = None
    return dict(rows=rows, tcp=counts, links=interfaces is not None,
                families=addresses is not None)


def collect(fn):
    try:
        return {"data": fn()}
    except NotImplementedError:
        return {"error": "This view requires Windows."}
    except subprocess.TimeoutExpired:
        return {"error": "Windows query timed out. Refresh to try again."}
    except (OSError, psutil.Error, subprocess.SubprocessError, ValueError,
            TypeError, AttributeError, KeyError):
        return {"error": "Unavailable. Check local permissions and system support."}


def capture(metrics):
    if not LOCK.acquire(blocking=False):
        return None
    try:
        jobs = dict(metrics=metrics, processes=processes, network=network,
                    events=lambda: windows_rows(EVENTS), startup=startup)
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            futures = {k: pool.submit(collect, fn) for k, fn in jobs.items()}
            result = {k: f.result() for k, f in futures.items()}
        result["time"] = datetime.now(timezone.utc).isoformat()
        return result
    finally:
        LOCK.release()
