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
