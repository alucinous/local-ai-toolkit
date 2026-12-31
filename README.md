# Local AI Toolkit

A lightweight, open-source environment diagnostic toolkit for local AI development on Windows.

**Status:** [v0.1.0 public preview](https://github.com/alucinous/local-ai-toolkit/releases/tag/v0.1.0); automated tests and initial Windows desktop smoke test passed.

## Features implemented

- OS, architecture and Python version inventory
- Available disk space on the current drive
- PATH checks for Python, Git, Docker, Ollama, PowerShell and NVIDIA SMI
- Human-readable and JSON output, plus optional local JSON/TXT export without overwriting
- CPU model-size estimates based on installed RAM, with reserved headroom
- Optional local Ollama version check
- Optional NVIDIA VRAM total/free inventory via nvidia-smi
- Approximate 4-bit model size guidance based on free VRAM on a single GPU; not a compatibility guarantee
- Optional Windows CPU names, core counts, GPU names and total RAM via CIM 

PATH detection does not confirm that a tool is operational. No external network requests, automatic installation, credentials collection or telemetry are implemented. The optional --ollama flag contacts only the fixed local loopback endpoint.

## Quick start

Requires Python 3.10+ and Git to clone. No third-party Python packages are required.

```powershell
git clone https://github.com/alucinous/local-ai-toolkit.git
cd local-ai-toolkit
python toolkit.py
python toolkit.py --json
python toolkit.py --hardware --json
python toolkit.py --advisor --json
python toolkit.py --ollama --json
python toolkit.py --hardware --advisor --output report.json
python -m unittest discover -s tests
```

## Desktop preview

Run `python gui.py` with a Python installation that includes Tkinter. Diagnostics run in a background thread. Local Ollama checks are opt-in and report exports never overwrite existing files. The desktop interface has been manually smoke-tested on Windows, including diagnostic collection and JSON export.

## Roadmap

- [x] Basic Windows CPU, GPU and RAM inventory
- [x] Preliminary NVIDIA VRAM-based model size guidance
- [x] Preliminary CPU/RAM guidance
- [ ] Non-NVIDIA GPU guidance
- [x] Opt-in local Ollama connectivity check
- [ ] External provider checks
- [x] Local report export
- [x] Windows CI configuration
- [x] Initial Windows CI runs passed
- [x] Expanded CLI tests passed before desktop preview
- [x] Optional desktop interface preview
- [x] Initial Windows desktop smoke test
- [x] Publish v0.1.0 pre-release

## Português

Ferramenta de diagnóstico de ambientes de IA local no Windows. O protótipo identifica o sistema, espaço livre e ferramentas disponíveis no PATH. Não instala programas nem envia dados. Consulte os comandos acima para executar e testar.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under [MIT](LICENSE).
