# Local AI Toolkit

A lightweight, open-source environment diagnostic toolkit for local AI development on Windows.

**Version:** 0.2.0 experimental preview. See [GitHub Releases](https://github.com/alucinous/local-ai-toolkit/releases) for published builds. The [previous v0.1.0 public preview](https://github.com/alucinous/local-ai-toolkit/releases/tag/v0.1.0) remains available. The current version is experimental, not a production compatibility certification.

## Features implemented

- OS, architecture and Python version inventory
- Available disk space on the current drive
- PATH checks for Python, Git, Docker, Ollama, PowerShell and NVIDIA SMI
- Human-readable and JSON output, plus optional local JSON/TXT export without overwriting
- Offline comparison of two previously saved JSON reports
- CPU model-size estimates based on installed RAM, with reserved headroom
- Optional local Ollama version and installed-model inventory checks (including remote-entry markers)
- Opt-in service readiness for Docker, n8n, Ollama and AlumiCitadel
- Optional NVIDIA VRAM total/free inventory via nvidia-smi
- Approximate 4-bit model size guidance based on free VRAM on a single GPU; not a compatibility guarantee
- Opt-in offline Nemotron model planning, with explicit host-trial exclusion
- Optional Windows CPU names, core counts, GPU names and total RAM via CIM 

PATH detection does not confirm that a tool is operational. No external network requests, automatic installation, credentials collection or telemetry are implemented. The optional `--ollama`, `--models` and `--readiness` flags contact only fixed loopback endpoints or the explicitly local Docker engine. Readiness does not prove real inference or workflow execution; no model or image is downloaded. Model inventory reports names, sizes and remote markers, never remote addresses; a non-marked entry is not proof of offline execution.

## Quick start

Requires Python 3.10+ (and Git only if cloning). No third-party Python packages are required. Download a versioned source ZIP from [GitHub Releases](https://github.com/alucinous/local-ai-toolkit/releases), or clone the repository. Use the release tag for reproducible installation; the main branch may contain newer development changes.

```powershell
git clone https://github.com/alucinous/local-ai-toolkit.git
cd local-ai-toolkit
python toolkit.py --version
python toolkit.py
python toolkit.py --json
python toolkit.py --hardware --json
python toolkit.py --advisor --json
python toolkit.py --ollama --json
python toolkit.py --readiness --models --json
python toolkit.py --nemotron-plan --json
python toolkit.py --hardware --advisor --output report.json
python -m unittest discover -s tests
```

## Offline AlumiCitadel audit summary

Select a JSON report created by the AlumiCitadel `audit-models` command
(schema 1 or its `--extended` schema 2). The Toolkit validates known fields
and scores, reports narrowly tested experimental routing candidates (no automatic activation), summarizes token counts, elapsed time, mismatch categories and
available provider timing/memory samples. It does not rerun inference or
inspect a workspace, and never treats a passing audit as production approval.

```powershell
python toolkit.py --audit-summary E:\Audits\citadel-audit.json --json
```

Use the documented `--output` flag to create a new report, without
overwriting existing files. The reader does not echo prompt or response
text. Token counts are not directly comparable across tokenizers; memory
samples are system-wide, not model peak memory. This option is mutually
exclusive with live inventory and comparison options.

## NVIDIA model planning

```powershell
python toolkit.py --nemotron-plan --json
```

This read-only advisory compares a dated snapshot of advertised local model
file sizes against conservative installed-RAM headroom and the current drive's
free disk. Nano 4B is a candidate for constrained systems; larger variants
may exceed the estimate. Weights are not full memory requirements and disk
on the current drive may differ from Ollama's model storage location. The
reviewed Ollama Ultra entry is cloud-only; the toolkit never selects it,
downloads models, checks account billing or invokes a provider. See
[model review](https://github.com/alucinous/alumicitadel/blob/main/docs/nvidia-model-audit.md)
and [engineering references](REFERENCES.md).

## Compare diagnostics

Collect a report before changing the local environment, then collect another
afterwards from the same machine and current drive. Compare them without
probing any service:

```powershell
python toolkit.py --hardware --readiness --models --output before.json --json
# Make the intended environment changes separately.
python toolkit.py --hardware --readiness --models --output after.json --json
python toolkit.py --compare before.json after.json --json --output comparison.json
```

The comparison reports changed tool availability, Python/OS/architecture,
disk and total RAM deltas, fixed-service readiness changes and model names
added/removed/modified (including remote markers). If optional data was not
collected or model inventory was unavailable, it is not treated as a removal.
Legacy JSON reports without the newer optional sections are accepted. The
comparison reads only the selected files (up to 2 MiB each), validates known
fields, ignores unknown fields and does not copy credentials or paths.
Live collection flags cannot be combined with `--compare`. Model names
and environment details may still be private: review before sharing. The
reported deltas assume the same machine and drive; the toolkit cannot verify
that identity and does not infer performance or actual inference from readiness.

## Desktop preview

Run `python gui.py` with a Python installation that includes Tkinter. Diagnostics run in a background thread. Local service and model inventory checks are opt-in and report exports never overwrite existing files. The earlier v0.1.0 desktop interface was manually smoke-tested on Windows, including diagnostic collection and JSON export. For 0.2.0, automated collection tests cover opt-in behavior; a fresh manual Windows UI acceptance remains open. Comparison, Nemotron planning, and audit summary are currently CLI features.

## Scope and known limits

- Readiness probes use fixed default ports: Ollama 11434, n8n 5678, AlumiCitadel 8765. A service on another port may be running even if this report says unavailable. The Docker check uses a fixed local engine endpoint, not the active context.
- Non-NVIDIA GPU capacity/free memory is not estimated. Windows CIM reports GPU names only. Do not treat shared system memory as dedicated VRAM.
- No cloud provider, model download, inference, workflow execution, or cost check is performed. A local model entry does not guarantee offline execution.
- See [synthetic examples](examples/README.md) for report comparison and interpreting unavailable results.

## Roadmap

- [x] Basic Windows CPU, GPU and RAM inventory
- [x] Preliminary NVIDIA VRAM-based model size guidance
- [x] Preliminary CPU/RAM guidance
- [ ] Non-NVIDIA GPU guidance
- [x] Opt-in local Ollama connectivity check
- [x] Opt-in fixed-service readiness and installed model inventory
- [ ] External provider checks (optional future research; no external calls in this release)
- [x] Local report export
- [x] Offline report comparison
- [x] Windows CI configuration
- [x] Initial Windows CI runs passed
- [x] Windows CI matrix for Python 3.10 and 3.12
- [x] Expanded CLI tests passed before desktop preview
- [x] Optional desktop interface preview
- [x] Initial Windows desktop smoke test
- [x] Publish v0.1.0 pre-release
- [x] Offline audit summary and advisory routing
- [x] Synthetic diagnostic examples
- [ ] Fresh manual Windows desktop acceptance for 0.2.0

## Português

Ferramenta de diagnóstico de ambientes de IA local no Windows. O protótipo identifica o sistema, espaço livre e ferramentas disponíveis no PATH. Não instala programas nem envia dados. Consulte os comandos acima para executar e testar.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under [MIT](LICENSE).

See [engineering references](REFERENCES.md) for upstream interface and design references.
