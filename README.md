# SOL · Systems Operations Liaison

A local PC dashboard for investigating slowdowns. Version 0.3 uses Python and psutil to sample the computer running SOL about every two seconds. It opens in a browser and works without AI.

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

## Version 0.3 · Ask SOL

Click **Ask SOL**. Choose a suggested question or type one and press Enter. Shift+Enter inserts a line break. Try “Why is my PC slow?” and then “How do I check that in Windows?” The second question uses the earlier conversation when Ollama is available.

- For conversational replies, run Ollama with a local chat model installed. SOL uses the first eligible model. If it cannot answer, SOL displays labeled built-in tips for performance, memory, disk and Wi-Fi. These tips have no conversation memory.
- Each chat request includes a fresh sample, your question (up to 800 characters), and up to four previous successful exchanges. Leave out passwords, tokens and sensitive details.
- Closing the chat keeps it in this tab. **Clear chat** removes the transcript and discards pending replies. Ollama may finish a request already sent. Reloading also clears the conversation. SOL does not write the transcript to disk or include it in exported reports.
- SOL cannot inspect individual apps or network traffic. Wi-Fi advice is general. Verify suggestions before changing settings.

## Optional AI

Start Ollama on the same machine with a locally installed general-purpose text model. Select **Explain with local AI**. SOL asks the first eligible model for a short explanation of a fresh sample. It skips models labeled as cloud or marked remote. Use a local-only Ollama configuration if offline operation is important.

For both chat and explanations, SOL sends five measurements to 127.0.0.1 on port 11434 — CPU, memory and storage usage percentages, available RAM and free disk space. Responses are displayed as text. SOL never runs model-generated commands. Check suggestions against your own measurements.

## Development

Run `python -m unittest -v` with the environment activated. Tests cover live metrics, the dashboard, request restrictions, and simulated model responses and failures. The HTTP server binds to IPv4 loopback on a temporary port. Keep it local. It has no user authentication.

## Version 0.2 · Dashboard controls

The dark interface uses teal for CPU, violet for memory and amber for storage. The animated sphere in **SOL insights** shows monitoring status. It turns violet during a request for an AI explanation. Its shape is decorative and does not measure resource usage.

Select **Pause core** to stop rotation without stopping data collection. **Play core** resumes it. SOL starts paused if the operating system requests reduced motion. Animation also stops while the tab or core is out of view.
