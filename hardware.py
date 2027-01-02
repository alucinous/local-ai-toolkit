"""Read-only Windows hardware inventory."""
import json
import os
from pathlib import Path
import platform
import subprocess

SCRIPT = """
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[pscustomobject]@{
 cpu = @(Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors)
 gpu = @(Get-CimInstance Win32_VideoController | Select-Object Name)
 ram_bytes = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory
} | ConvertTo-Json -Depth 4 -Compress
"""

def hardware_inventory():
    if platform.system() != "Windows":
        return {"status": "unsupported"}
    root = os.environ.get("SystemRoot", r"C:\Windows")
    exe = Path(root) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        result = subprocess.run(
            [str(exe), "-NoProfile", "-NonInteractive", "-Command", SCRIPT],
            capture_output=True, encoding="utf-8", errors="replace",
            timeout=20, check=True,
        )
        data = json.loads(result.stdout)
        if not isinstance(data, dict) or not {"cpu", "gpu", "ram_bytes"} <= data.keys():
            return {"status": "unavailable"}
        ram = data["ram_bytes"]
        if type(ram) is not int or not 0 < ram <= 2**63-1:
            raise ValueError("Invalid RAM capacity")
        cpu, gpu = data["cpu"], data["gpu"]
        if not isinstance(cpu, list) or not isinstance(gpu, list):
            raise ValueError("Invalid hardware inventory")
        if len(cpu) > 256 or len(gpu) > 256:
            raise ValueError("Too many hardware entries")
        def name(row):
            if not isinstance(row, dict):
                raise ValueError("Invalid hardware entry")
            value = row.get("Name")
            if not isinstance(value, str) or not 0 < len(value) <= 256 or not value.isprintable():
                raise ValueError("Invalid hardware name")
            return value
        processors = []
        for row in cpu:
            clean = {"Name": name(row)}
            for key in ("NumberOfCores", "NumberOfLogicalProcessors"):
                count = row.get(key)
                if type(count) is not int or not 1 <= count <= 65536:
                    raise ValueError("Invalid CPU count")
                clean[key] = count
            processors.append(clean)
        return {"status": "ok", "cpu": processors,
                "gpu": [{"Name": name(row)} for row in gpu], "ram_bytes": ram}
    except (OSError, subprocess.SubprocessError, ValueError, RecursionError):
        return {"status": "unavailable"}
