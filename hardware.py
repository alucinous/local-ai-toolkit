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
        return {"status": "ok", "cpu": data["cpu"], "gpu": data["gpu"], "ram_bytes": data["ram_bytes"]}
    except (OSError, subprocess.SubprocessError, ValueError):
        return {"status": "unavailable"}
