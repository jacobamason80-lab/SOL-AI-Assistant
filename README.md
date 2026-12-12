# SOL · Systems Operations Liaison

A local PC dashboard for investigating slowdowns. Version 0.2 uses Python and psutil to sample the computer running SOL about every two seconds. It opens in a browser and works without AI.

## Start on Windows

1. Install Python 3.10 or later with the Python launcher or Python on PATH.
2. Download the repository using **Code → Download ZIP**. Extract the entire folder.
3. Double-click **Start-SOL.bat**. The first run creates a virtual environment and downloads psutil, so it needs internet access.
4. Keep the terminal open. If the browser does not open, copy the printed address into it. Press Ctrl+C in the terminal to stop SOL.

## Linux or macOS

From the extracted folder, run these commands with Python 3.10+ and venv installed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python sol.py
```

## Try a troubleshooting exercise

Watch the chart for 30 seconds, open a large app, and compare CPU and memory before and after. Switch to five minutes to see whether the spike persists. Export a report before closing the session. The report contains the computer name, so review it before sharing.

- The chart fills from the right as samples arrive. Refreshing clears the history.
- Storage covers the drive containing your home folder. On Linux this is the root filesystem.
- Built-in tips use simple thresholds of 85% CPU, 85% memory and 90% storage used. A single high reading does not establish a cause.

## Optional AI

Start Ollama on the same machine with a locally installed general-purpose text model. Select **Explain with local AI**. SOL asks the first eligible model for a short explanation of a fresh sample. It skips models labeled as cloud or marked remote. Use a local-only Ollama configuration if offline operation is important.

SOL sends five numbers to 127.0.0.1 on port 11434 — CPU, memory and storage usage percentages, available RAM and free disk space. Responses are displayed as text. SOL never runs model-generated commands. Check suggestions against your own measurements.

## Development

Run `python -m unittest -v` with the environment activated. Tests cover live metrics, the dashboard, request restrictions, and simulated model responses and failures. The HTTP server binds to IPv4 loopback on a temporary port. Keep it local. It has no user authentication.

## Version 0.2 · Dashboard controls

The dark interface uses teal for CPU, violet for memory and amber for storage. The animated sphere in **SOL insights** shows monitoring status. It turns violet during a request for an AI explanation. Its shape is decorative and does not measure resource usage.

Select **Pause core** to stop rotation without stopping data collection. **Play core** resumes it. SOL starts paused if the operating system requests reduced motion. Animation also stops while the tab or core is out of view.
