"""Opt-in fixed local readiness probes, without service startup or credentials."""
import json
import http.client
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request

_ENDPOINTS = {
    "ollama_version": "http://127.0.0.1:11434/api/version",
    "ollama_models": "http://127.0.0.1:11434/api/tags",
    "n8n": "http://127.0.0.1:5678/healthz/readiness",
    "alumicitadel": "http://127.0.0.1:8765/health",
}

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def _get_json(endpoint, limit):
    url = _ENDPOINTS[endpoint]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    request = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
    with opener.open(request, timeout=3) as response:
        if response.status != 200:
            raise OSError("Local service not ready")
        raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Response exceeds limit")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate field")
            result[key] = value
        return result
    def reject_constant(_):
        raise ValueError("Non-finite number")
    data = json.loads(raw, object_pairs_hook=unique, parse_constant=reject_constant)
    if not isinstance(data, dict):
        raise ValueError("Unexpected response")
    return data

def ollama_version():
    try:
        data = _get_json("ollama_version", 4096)
        version = data.get("version")
        if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+_-]{0,79}", version):
            raise ValueError("Invalid version")
        return {"status": "ok", "version": version}
    except (OSError, http.client.HTTPException):
        return {"status": "unavailable"}
    except (ValueError, RecursionError):
        return {"status": "unexpected_response"}

def installed_models():
    """Read installed model names and sizes only; never pull or run a model."""
    try:
        rows = _get_json("ollama_models", 1024 * 1024).get("models")
        if not isinstance(rows, list) or len(rows) > 256:
            raise ValueError("Unexpected inventory")
        models = []
        names = set()
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Unexpected model")
            name = row.get("name", row.get("model"))
            size = row.get("size")
            if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", name)
                    or name in names or type(size) is not int or not 0 <= size <= 2**63-1):
                raise ValueError("Invalid model inventory")
            names.add(name)
            # These optional fields indicate that an inventory entry may be a
            # remote stub. Never include the remote address in reports.
            tag = name.rsplit(":",1)[1].lower() if ":" in name else ""
            remote = tag == "cloud" or tag.endswith("-cloud") or any(
                row.get(key) not in (None, "") for key in ("remote_model", "remote_host"))
            models.append({"name": name, "size_bytes": size, "remote_marked": remote})
        return {"status": "ok", "models": sorted(models, key=lambda row: row["name"])}
    except (OSError, http.client.HTTPException):
        return {"status": "unavailable", "models": []}
    except (ValueError, RecursionError):
        return {"status": "unexpected_response", "models": []}

def _health(service):
    try:
        return {"status": "ready" if _get_json(service, 4096).get("status") == "ok" else "unexpected_response"}
    except (OSError, http.client.HTTPException):
        return {"status": "unavailable"}
    except (ValueError, RecursionError):
        return {"status": "unexpected_response"}

def docker_readiness():
    """Read the server OS through an explicit local endpoint, never a remote context."""
    exe = shutil.which("docker")
    if not exe:
        return {"status": "cli_unavailable"}
    host = "npipe:////./pipe/docker_engine" if os.name == "nt" else "unix:///var/run/docker.sock"
    env = {key: os.environ[key] for key in ("PATH","SYSTEMROOT","WINDIR","HOME","USERPROFILE","TEMP","TMP") if key in os.environ}
    try:
        with tempfile.TemporaryDirectory() as clean_config:
            output = subprocess.run(
                [str(Path(exe).resolve()), "--config", clean_config, "--host", host,
                 "version", "--format", "{{.Server.Os}}"],
                cwd=clean_config, env=env, capture_output=True, timeout=5, check=True, shell=False,
            ).stdout.strip()
        if output == b"linux":
            return {"status": "ready", "engine_os": "linux"}
        if output == b"windows":
            return {"status": "unsupported_engine", "engine_os": "windows"}
        return {"status": "unexpected_response"}
    except (OSError, subprocess.SubprocessError):
        return {"status": "unavailable"}

def readiness_report():
    """No credentials, arbitrary addresses, model inference or container commands."""
    return {"ollama": ollama_version(), "docker": docker_readiness(),
            "n8n": _health("n8n"), "alumicitadel": _health("alumicitadel"),
            "scope": "fixed local readiness checks only; no inference or workflow execution"}
