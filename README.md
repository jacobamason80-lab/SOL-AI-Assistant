# SOL · Systems Operations Liaison

A local PC dashboard for investigating slowdowns. SOL uses Python and psutil to sample the computer running SOL about every two seconds. It opens in a browser and works without AI.

## Windows x64 installer (1.0.0 RC1)

[Download SOL for Windows x64](https://github.com/jacobamason80-lab/SOL-AI-Assistant/releases/download/v1.0.0-rc1/SOL-1.0.0-rc1-win-x64.exe) · [SHA256SUMS.txt](https://github.com/jacobamason80-lab/SOL-AI-Assistant/releases/download/v1.0.0-rc1/SHA256SUMS.txt) · [Release notes](https://github.com/jacobamason80-lab/SOL-AI-Assistant/releases/tag/v1.0.0-rc1)

This release candidate is unsigned. Before running it, compare the output of `Get-FileHash .\SOL-1.0.0-rc1-win-x64.exe -Algorithm SHA256` with SHA256SUMS.txt. Stop if the hashes differ. See the [signed-off review](REVIEW.md) for the tested revision, hashes and limitations.

Close SOL before installing or upgrading. Run the installer under your own Windows account, then open **SOL Assistant** from Start. The bundled Python runtime works without a separate Python installation. Ollama is optional. To uninstall, close SOL and remove **SOL Assistant** from Installed apps. Uninstall leaves the local ticket database in place.

Setup checks for a running SOL interpreter and an unrecognized program folder or Start shortcut before replacing files. If blocked, close the SOL terminal and check the folder and shortcut. Preserve any unrelated files. Back up the data folder before upgrading. See [build and recovery instructions](BUILD-WINDOWS.md).

### Build from source on Windows

For the tested build environment use Python 3.12 x64 and NSIS 3.11 with its standard Unicode compiler. From the repository root in PowerShell, run the following command with internet access for the pinned runtime and psutil downloads.

```powershell
python packaging/build.py "${env:ProgramFiles(x86)}\NSIS\makensis.exe"
```

Find the installer, payload manifest and installer checksum in `dist`. The automated install and removal test requires a fresh disposable GitHub-hosted Windows runner.

## Run from source on Windows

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

## Version 0.5 · Local help desk

Choose **Help desk** on the dashboard, then **New ticket**. Enter a title, describe the issue and select Low, Normal, High or Urgent. Select the ticket in the queue to edit it. Choose Open, In progress, Waiting or Resolved. Resolution notes are required for Resolved. Reopen a ticket by changing its status to Open.

Search by ID, title, description or resolution notes. Select a status count to filter the queue, or combine the status and priority menus. Counts cover all tickets. **Refresh** loads changes from other tabs. If another tab saved first, copy your unsaved edits, cancel, refresh and reopen the ticket. SOL checks revisions to prevent stale edits from overwriting newer ones.

If the queue fails to load, SOL pauses editing and keeps the warning visible while you filter. Any visible rows are from the last successful load. Check folder permissions and available disk space, then choose **Refresh**. If a save times out, copy your notes and check the refreshed list before retrying to avoid a duplicate.

### Local data and upgrades

- Windows uses `%LOCALAPPDATA%\SOL\tickets.sqlite3`.
- Linux and macOS use `$XDG_DATA_HOME/SOL/tickets.sqlite3` or `~/.local/share/SOL/tickets.sqlite3`.
- The database is separate from the app folder. Keep the same OS account and data path when upgrading. Stop SOL before copying the entire SOL data directory for backup. Protect backups and keep them outside Git.
- Ticket contents stay on the computer and are excluded from AI prompts and health reports. SQLite data is not encrypted by SOL. Avoid credentials and sensitive personal information. This is a single-user local queue with no sign-in. Do not expose the server on a network or use it on an untrusted shared computer.

## Version 0.4 · Diagnostics

Select **Diagnostics** in the dashboard. It opens a separate tab so the live graph and chat can stay open. The diagnostics tab takes one snapshot on load. Use **Refresh** to collect another. No service installation, administrator prompt or additional Python package is required.

| View | What to check |
| --- | --- |
| Processes | Filter by name or PID and sort by CPU or resident RAM. CPU is sampled over roughly 350 ms and normalized across logical processors. Exited or inaccessible processes may be skipped. |
| Event logs | Search up to 40 recent critical, error and warning entries across Windows System and Application logs. Expand a row for up to 1,500 characters of its message. Counts cover only this sample. |
| Startup apps | Review entries reported by Windows Win32_StartupCommand. Repeated names are flagged for review. They may refer to different users. Scope is approximate. This list does not measure boot impact or confirm an app ran. |
| Network | Check adapter state, address families, reported link speed and counts of visible local TCP states. No outgoing connectivity test is performed. Link speed is not measured throughput. Access restrictions may limit results. |

**Export health report** downloads a text summary of the captured data, including unavailable sections. It flags CPU and memory usage at 85% and disk usage at 90%. It excludes computer names, app names, PIDs, raw log entries, chat, IP addresses and AI responses. The dashboard's original **Export report** remains separate and includes the computer name.

Windows views use fixed read-only Windows PowerShell commands with profiles disabled and an 18-second timeout per command. Other systems still show supported metrics. If a view is unavailable, check local policies and permissions. SOL never changes startup entries, stops processes, clears logs or alters network settings.

**Explain with Ollama** is optional on each expanded event. SOL sends only the selected log name, provider, event ID and severity to the local model. A provider can identify installed software. The model does not see the message or timestamp. Verify suggestions against the actual event. Avoid sharing the diagnostics screen if event messages contain personal information. SOL holds results in memory and does not persist them unless you export a report.

### Verify on Windows

Run `.venv\Scripts\python.exe -m unittest -v` after setup. The Windows-only smoke test reads both supported event channels and startup inventory under the current account. Restricted access may prevent the test from completing. Compare a few event IDs and timestamps with Event Viewer, then check the exported summary against the unfiltered snapshot. Test optional explanations with a local Ollama model if installed.

## Version 0.3 · Ask SOL

Click **Ask SOL**. Choose a suggested question or type one and press Enter. Shift+Enter inserts a line break. Try “Why is my PC slow?” and then “How do I check that in Windows?” The second question uses the earlier conversation when Ollama is available.

- For conversational replies, run Ollama with a local chat model installed. SOL uses the first eligible model. If it cannot answer, SOL displays labeled built-in tips for performance, memory, disk and Wi-Fi. These tips have no conversation memory.
- Each chat request includes a fresh sample, your question (up to 800 characters), and up to four previous successful exchanges. Leave out passwords, tokens and sensitive details.
- Closing the chat keeps it in this tab. **Clear chat** removes the transcript and discards pending replies. Ollama may finish a request already sent. Reloading also clears the conversation. SOL does not write the transcript to disk or include it in exported reports.
- Ask SOL chat does not receive the process list or network data. Wi-Fi advice is general. Verify suggestions before changing settings.

## Optional AI

Start Ollama on the same machine with a locally installed general-purpose text model. Select **Explain with local AI**. SOL asks the first eligible model for a short explanation of a fresh sample. It skips models labeled as cloud or marked remote. Use a local-only Ollama configuration if offline operation is important.

For chat and dashboard sample explanations, SOL sends five measurements to 127.0.0.1 on port 11434 — CPU, memory and storage usage percentages, available RAM and free disk space. Responses are displayed as text. SOL never runs model-generated commands. Check suggestions against your own measurements.

## Development

Run `python -m unittest -v` with the environment activated. Tests cover live metrics, the dashboard, request restrictions, and simulated model responses and failures. The HTTP server binds to IPv4 loopback on a temporary port. Keep it local. It has no user authentication.

## Version 0.2 · Dashboard controls

The dark interface uses teal for CPU, violet for memory and amber for storage. The animated sphere in **SOL insights** shows monitoring status. It turns violet during a request for an AI explanation. Its shape is decorative and does not measure resource usage.

Select **Pause core** to stop rotation without stopping data collection. **Play core** resumes it. SOL starts paused if the operating system requests reduced motion. Animation also stops while the tab or core is out of view.
