"""Offline comparison of explicitly selected diagnostic JSON reports."""
import json
from pathlib import Path
import re

_LIMIT = 2 * 1024 * 1024
_TOOLS = ("python", "git", "docker", "ollama", "pwsh", "nvidia-smi")
_SERVICES = ("ollama", "docker", "n8n", "alumicitadel")
_STATUSES = {"ok", "ready", "unavailable", "unexpected_response",
             "cli_unavailable", "unsupported_engine", "unsupported"}

def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate report field")
        result[key] = value
    return result

def _reject_constant(_):
    raise ValueError("Invalid report number")

def _read(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(_LIMIT + 1)
    if len(raw) > _LIMIT:
        raise ValueError("Report too large")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                      parse_constant=_reject_constant)

def _size(value):
    if type(value) is not int or not 0 <= value <= 2**63-1:
        raise ValueError("Invalid byte count")
    return value

def _text(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._+/-]{0,79}", value):
        raise ValueError("Invalid environment field")
    return value

def _section(report, key):
    if key not in report:
        return None
    data = report[key]
    if not isinstance(data, dict) or not isinstance(data.get("status"), str) or data["status"] not in _STATUSES:
        raise ValueError("Invalid diagnostic status")
    return data

def _environment(record):
    if not isinstance(record, dict) or not isinstance(record.get("tools"), dict):
        raise ValueError("Invalid environment report")
    if any(type(record["tools"].get(tool)) is not bool for tool in _TOOLS):
        raise ValueError("Invalid tool availability")
    fields = {key: _text(record.get(key)) for key in ("os", "architecture", "python_version")}
    fields["disk_free_bytes"] = _size(record.get("disk_free_bytes"))
    fields["tools"] = {tool: record["tools"][tool] for tool in _TOOLS}
    return fields

def _services(record):
    data = record.get("readiness")
    if "readiness" not in record:
        return None
    if not isinstance(data, dict):
        raise ValueError("Invalid readiness section")
    result = {}
    for service in _SERVICES:
        entry = _section(data, service)
        if entry is None:
            raise ValueError("Missing service status")
        value = {"status": entry["status"]}
        if service == "ollama" and entry["status"] == "ok":
            value["version"] = _text(entry.get("version"))
        if service == "docker" and entry["status"] in ("ready", "unsupported_engine"):
            engine = entry.get("engine_os")
            if engine not in ("linux", "windows"):
                raise ValueError("Invalid Docker engine")
            value["engine_os"] = engine
        result[service] = value
    return result

def _models(record):
    data = _section(record, "ollama_models")
    if data is None:
        return ("not collected", {})
    if data["status"] != "ok":
        return (data["status"], {})
    rows = data.get("models")
    if not isinstance(rows, list) or len(rows) > 256:
        raise ValueError("Invalid model inventory")
    models = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid model")
        name = row.get("name")
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", name)
                or name in models or type(row.get("remote_marked")) is not bool):
            raise ValueError("Invalid model metadata")
        models[name] = {"size_bytes": _size(row.get("size_bytes")), "remote_marked": row["remote_marked"]}
    return ("ok", models)

def _changes(before, after):
    return {key: {"before": before[key], "after": after[key]} for key in before if before[key] != after[key]}

def compare_reports(before, after):
    """Read two local JSON files, compare known fields, never probe services."""
    a, b = _read(before), _read(after)
    x, y = _environment(a), _environment(b)
    result = {"schema_version": 1, "scope": "offline selected reports; verify same machine and drive",
              "environment_changes": _changes({k:x[k] for k in ("os","architecture","python_version")},
                                               {k:y[k] for k in ("os","architecture","python_version")}),
              "tool_changes": _changes(x["tools"], y["tools"]),
              "disk_free_delta_bytes": y["disk_free_bytes"] - x["disk_free_bytes"]}
    h1, h2 = _section(a, "hardware"), _section(b, "hardware")
    for h in (h1,h2):
        if h is not None and h["status"] == "ok":
            _size(h.get("ram_bytes"))
    result["ram_delta_bytes"] = (h2["ram_bytes"] - h1["ram_bytes"]
        if h1 is not None and h2 is not None and h1["status"] == h2["status"] == "ok" else None)
    s1, s2 = _services(a), _services(b)
    result["readiness"] = {"before": "collected" if s1 is not None else "not collected",
                           "after": "collected" if s2 is not None else "not collected",
                           "changes": _changes(s1,s2) if s1 is not None and s2 is not None else None}
    status1,m1 = _models(a)
    status2,m2 = _models(b)
    result["models"] = {"before":status1,"after":status2,"changes":None}
    if status1 == status2 == "ok":
        result["models"]["changes"] = {
            "added": sorted(m2.keys()-m1.keys()), "removed": sorted(m1.keys()-m2.keys()),
            "modified": _changes({n:m1[n] for n in sorted(m1.keys()&m2.keys())},m2)}
    return result
