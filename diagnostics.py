"""Optional local-only diagnostics and report export."""
import json
from pathlib import Path
import urllib.request
import urllib.error

def cpu_guidance(hardware):
    ram = hardware.get("ram_bytes")
    if hardware.get("status") != "ok" or not isinstance(ram, int) or ram <= 0:
        return {"status": "unavailable"}
    # Reserve at least 4 GiB and 25% of installed RAM for other uses.
    budget = max(0, ram - max(4 * 1024**3, ram // 4))
    return {"status": "estimate", "budget_bytes": budget,
            "candidate_parameter_billions": [n for n, gib in [(3,4),(7,8),(14,14),(32,28)] if budget >= gib * 1024**3],
            "warning": "Installed RAM estimate, not free RAM. CPU instruction support and speed are not verified."}

def ollama_check():
    # Fixed loopback endpoint, no proxies or redirects, no credentials.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open("http://127.0.0.1:11434/api/version", timeout=3) as response:
            data = json.loads(response.read(4096))
        version = data.get("version") if isinstance(data, dict) else None
        return {"status": "ok", "version": version} if isinstance(version, str) else {"status": "unexpected_response"}
    except (OSError, ValueError):
        return {"status": "unavailable"}

def export_report(report, destination):
    path = Path(destination)
    if path.suffix.lower() not in (".json", ".txt"):
        raise ValueError("Use a .json or .txt destination")
    content = json.dumps(report, indent=2, ensure_ascii=False) if path.suffix.lower() == ".json" else "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k,v in report.items())
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content + "\n")
