"""Read-only local environment inventory. Python 3.10+."""
import argparse
import json
import platform
import shutil
from pathlib import Path
from hardware import hardware_inventory
from advisor import vram_inventory, recommend

TOOLS = ("python", "git", "docker", "ollama", "pwsh", "nvidia-smi")

def inventory():
    disk = shutil.disk_usage(Path.cwd())
    return {
        "os": platform.system(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
        "disk_free_bytes": disk.free,
        "tools": {name: shutil.which(name) is not None for name in TOOLS},
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print JSON")
    parser.add_argument("--hardware", action="store_true", help="Include Windows hardware inventory")
    parser.add_argument("--advisor", action="store_true", help="Estimate NVIDIA GPU model memory budgets")
    args = parser.parse_args()
    report = inventory()
    if args.hardware:
        report['hardware'] = hardware_inventory()
    if args.advisor:
        report['vram'] = vram_inventory()
        report['advisor'] = recommend(report['vram'])
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for key, value in report.items():
            if key == "tools":
                for name, found in value.items():
                    print(f"{name}: {'found on PATH' if found else 'not found on PATH'}")
            else:
                print(f"{key}: {value}")

if __name__ == "__main__":
    main()
