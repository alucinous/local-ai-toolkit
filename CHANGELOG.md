# Changelog

## 0.2.0 — public preview

- Add explicit local readiness checks for Docker, Ollama, n8n and AlumiCitadel, plus bounded installed-model inventory.
- Keep all checks opt-in, reject unexpected responses, ignore proxies and remote Docker contexts, and expose the options in CLI and desktop UI.

- Add offline comparison of two explicitly selected diagnostic JSON reports; distinguish absent and unavailable data from removals, validate bounded inputs and preserve no-overwrite export.

- Add offline Nemotron RAM/disk planning based on dated advertised model sizes; flag explicit cloud tags as well as remote inventory metadata. No hosted calls, downloads or compatibility guarantee.

- Add offline AlumiCitadel model audit summary for schemas 1 and 2, with bounded validation, mismatch categories and provider timing/memory sample counts; no model calls or automatic routing.

- Add advisory per-capability routing candidates from exact audit groups, excluding cloud-tagged entries and never altering model configuration.

- Validate Windows hardware fields and reject malformed GPU memory rows; handle interrupted HTTP responses without crashing.
- Add a CLI version command, desktop version label, synthetic examples and release verification.
- Retain the read-only default, offline comparisons and all opt-in behavior. Non-NVIDIA VRAM and external provider support remain out of scope.

## 0.1.0 — 2026-12-31

- Local environment and Windows hardware inventory.
- NVIDIA VRAM detection and approximate model-size guidance.
- CPU/RAM memory-budget estimates.
- Optional loopback Ollama version check.
- JSON and TXT report export with no overwrite.
- Windows CI and unit tests.
- Optional Tkinter desktop preview.

Published as a pre-release; a stable release has not yet been published.

### Validation

- 17 unit tests passed on a Windows desktop.
- Desktop diagnostic collection and JSON export confirmed.
- CLI TXT export, overwrite rejection, and local Ollama connectivity confirmed.
- NVIDIA VRAM unavailable path confirmed; live VRAM detection on supported hardware remains unverified.
