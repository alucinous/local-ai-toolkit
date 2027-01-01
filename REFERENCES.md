# Engineering references

The toolkit is an independent standard-library implementation. References below
identify public interfaces or design ideas, not bundled code or dependencies.

| Project | Repository license | Relevant use |
|---|---|---|
| [Ollama](https://github.com/ollama/ollama) | MIT | Version and installed-model inventory endpoints |
| [psutil](https://github.com/giampaolo/psutil) | BSD-3-Clause | Future cross-platform resource monitoring design |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | MIT | Hardware-aware local inference; memory estimates are not compatibility guarantees |
| [n8n](https://github.com/n8n-io/n8n) | Sustainable Use / other terms | Readiness HTTP endpoint only; no source redistribution |
| [AlumiCitadel](https://github.com/alucinous/alumicitadel) | MIT | Independent companion project; fixed loopback health check and local Docker readiness pattern |

Ollama's [public inventory fields](https://github.com/ollama/ollama/blob/main/api/types.go)
include model name, size and optional remote metadata. Reports intentionally
omit remote addresses, other metadata and credentials. The default n8n
[readiness interface](https://github.com/n8n-io/n8n/blob/master/packages/cli/src/abstract-server.ts)
reports readiness separately from basic health. The toolkit never installs,
starts, stops, pulls, or executes inference or workflows.

Future ideas: optional cross-platform hardware utilization, non-NVIDIA memory
inventory, model-aware guidance using verified model metadata, and local report
comparison. None should add network access by default.

## Nemotron catalog snapshot (2027-01-01)

- [Mini 4B](https://ollama.com/library/nemotron-mini:4b): local artifact ~2.7 GB.
- [Nano tags](https://ollama.com/library/nemotron-3-nano/tags): 4B ~2.8–2.9 GB, 30B ~18–24 GB.
- [Super tags](https://ollama.com/library/nemotron-3-super/tags): reviewed 120B Q4 ~87 GB.
- [Ultra tags](https://ollama.com/library/nemotron-3-ultra/tags): cloud-only in this review.
- [Ollama device requirements](https://docs.ollama.com/gpu): capability and driver checks are separate from weights and RAM.

These are snapshot planning inputs, not a live model catalog or provider price
information. No model weights or source code are included. The operator should
review current artifact metadata, license, free RAM, model storage drive and
actual execution before relying on a recommendation.
