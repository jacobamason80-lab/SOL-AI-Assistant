# SOL 1.0 RC1 · release review

**Pending verification. No release sign-off.** All timestamps UTC on 2026-12-12.

- 22:13 · Verified v0.5 base b6154aaf569e543a6c6153957d93c61a50684e8b. Linux baseline passed 21 tests. Native Windows check skipped.
- 22:16:46 · NSIS 3.11 produced a 10,596,857-byte x64 candidate from the working tree. Initial SHA-256 99430170803dab03f26a5e6c6fedb15fc517653c594fc5bed4e129872e0ef905.
- 22:16:51 · Review began. Deadline 23:16:51. Extracted the installer with 7-Zip and matched all 59 runtime and application files against its SHA-256 manifest. Linux regression rerun passed 21 tests with one Windows skip. Native launch is pending.
- 22:17:15 · Started continuous metrics and synthetic ticket concurrency checks with a temporary user data folder.
- 22:19 · [Windows run 1](https://github.com/jacobamason80-lab/SOL-AI-Assistant/actions/runs/49033461755) for d4a0503524c218ad3f560cf3aabaaf3559369f72 failed before install because the Windows NSIS distribution lacked the amd64 stub. Switched to its standard Unicode bootstrap with a 64-bit Windows check. The embedded application remains x64.
- 22:21 · [Windows run 2](https://github.com/jacobamason80-lab/SOL-AI-Assistant/actions/runs/49033664358) passed the compiler architecture check but failed to expand a forward-slash file wildcard. Changed paths to NSIS backslashes and rebuilt locally.
- 22:22:47 · [Native Windows run 3](https://github.com/jacobamason80-lab/SOL-AI-Assistant/actions/runs/49033815700) at 5b73cb8c9b13007bf6e8b425fe466eb33fa1cb73 passed 22 tests, install, embedded launch with system Python excluded from PATH, hash comparison, reinstall and uninstall using synthetic data. Initial artifact 16641463555 is superseded by further fixes.
- 22:22–22:24 · Chromium viewport checks from 320 to 1440 pixels and automated axe checks (WCAG A/AA subset) reported no findings in three views and two dialogs. Local Ollama 0.40.22 with smollm2:135m accepted all three requests. A synthetic comparison of 2%, 30%, 40% returned an incorrect ranking. Added direct calculations for common comparisons, sample values and explicit cautions for generated text. Retest correctly ranked disk at 40%. Free-form interpretation can still be wrong.
- 22:25:29 · Reproduced lost edits during a delayed SQLite save. The submitted title stayed unchanged but further typing was accepted. Locked editing during the request, then retested successfully with an 800 ms delay at 22:25:48. Added a browser regression and a v0.5 database migration check to the Windows workflow.
