"""Optional local-only diagnostics and report export."""
import json
from pathlib import Path
from readiness import ollama_version

def cpu_guidance(hardware):
    ram = hardware.get("ram_bytes")
    if hardware.get("status") != "ok" or type(ram) is not int or not 0 < ram <= 2**63-1:
        return {"status": "unavailable"}
    # Reserve at least 4 GiB and 25% of installed RAM for other uses.
    budget = max(0, ram - max(4 * 1024**3, ram // 4))
    return {"status": "estimate", "budget_bytes": budget,
            "candidate_parameter_billions": [n for n, gib in [(3,4),(7,8),(14,14),(32,28)] if budget >= gib * 1024**3],
            "warning": "Installed RAM estimate, not free RAM. CPU instruction support and speed are not verified."}

def ollama_check():
    return ollama_version()

def export_report(report, destination):
    path = Path(destination)
    if path.suffix.lower() not in (".json", ".txt"):
        raise ValueError("Use a .json or .txt destination")
    content = json.dumps(report, indent=2, ensure_ascii=False) if path.suffix.lower() == ".json" else "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k,v in report.items())
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content + "\n")
