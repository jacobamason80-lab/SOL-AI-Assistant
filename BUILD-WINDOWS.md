# Building SOL for Windows x64

The installer can be built on a separate machine from the one running SOL. End users only need 64-bit Windows and a modern browser. Python, SQLite, psutil and all three HTML screens are included. No account, service, Ollama download or system PATH change is part of setup.

## Windows build from a clean source checkout

Use Python 3.12 x64 and the standard NSIS 3.11 distribution on the build computer. From the repository root in PowerShell, run the following commands. Stop if any command fails.

```powershell
py -3.12 -m venv .build-env
.\.build-env\Scripts\python.exe -m pip install -r requirements.txt
.\.build-env\Scripts\python.exe -m unittest -v
.\.build-env\Scripts\python.exe packaging\build.py "${env:ProgramFiles(x86)}\NSIS\makensis.exe"
Get-FileHash .\dist\*.exe -Algorithm SHA256
Get-Content .\dist\SHA256SUMS.txt
```

The installer filename, hash list and payload manifest are under `dist`. Compare the computed hash with the first field of the hash list from **the same build**. The build downloads only the pinned Windows embedded CPython 3.14.11 distribution and psutil 7.2.2 Windows wheel. It checks their SHA-256 digests before extraction and uses an explicit six-file SOL allowlist. The dependency archives under `build/windows` can be reused offline if both hashes match. The installer includes runtime license files. The architecture check in the Unicode installer runs before the x64 application is installed. A Linux builder with the NSIS 3.11 compiler can run `python3 packaging/build.py`. Building an EXE alone does not exercise its Windows behavior.

Builds are repeatable from the specified inputs. Timestamps and NSIS distributions can change the final executable hash. The source commit, workflow result and package hash are the provenance record. The package is unsigned. Verify provenance before installation and follow local application control policies.

## Private Windows validation

Open [Windows installer builds](https://github.com/jacobamason80-lab/SOL-AI-Assistant/actions/workflows/windows.yml). Choose a successful run for the required revision. The private artifact contains the installer, payload manifest, SHA-256 list and REVISION.txt. The workflow supports manual dispatch if a download expires. It has read-only source access and does not publish a release or commit binaries.

The workflow uses Windows Server 2022, a clean app directory, the disposable runner’s per-user ticket folder and a separate temporary profile with a synthetic database from the v0.5 writer pinned to commit b6154aaf569e543a6c6153957d93c61a50684e8b. It verifies all payload hashes, starts the bundled interpreter by absolute path with system Python excluded from PATH, exercises pages and APIs, tests reinstall and reads retained records after uninstall. It also checks refusal to overwrite a conflicting folder or update a running copy. Browser checks use Edge and Playwright on the build host only. They cover keyboard focus, storage outages and recovery, reduced motion, offline chat, narrow screens and report redaction using synthetic markers. The lifecycle script refuses ordinary personal machines. Do not override this protection. A hosted Windows runner has developer tools installed, so this is an isolated runtime test rather than a machine with all Python installations physically removed.

## Verify a downloaded candidate

Extract the private artifact into a new folder. From that folder, run these checks in PowerShell before launching the installer. Compare the printed revision with the successful Windows job’s full source commit. A later documentation commit can have a different ID. Check the source comparison on GitHub to confirm that only documentation changed.

```powershell
Get-Content .\REVISION.txt
$expected = ((Get-Content .\SHA256SUMS.txt -Raw).Trim() -split '\s+')[0]
$actual = (Get-FileHash .\SOL-1.0.0-rc1-win-x64.exe -Algorithm SHA256).Hash
if ($expected -ne $actual) { throw 'Installer checksum mismatch' }
```

Check the original ZIP separately with Get-FileHash against the SHA-256 digest shown in the matching GitHub Actions upload step. Use the review record for the corresponding commit to cross-check the executable hash. The checksum list inside the ZIP alone cannot establish who produced the package.

## Data and rollback

Close the SOL terminal before replacing files. Back up the entire current user's `%LOCALAPPDATA%\SOL` folder privately. Setup writes program files to `%LOCALAPPDATA%\Programs\SOL`. Uninstall targets the files enumerated at build time, its own registration and shortcut. It does not recursively erase the installation directory. To roll back, uninstall SOL Assistant, install a previously verified build, then check the ticket queue. Keep the backup until records and notes have been verified. Future schema changes require a separate migration check.
