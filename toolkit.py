"""Read-only local environment inventory. Python 3.10+."""
import argparse
import json
import platform
import shutil
from pathlib import Path
from hardware import hardware_inventory
from advisor import vram_inventory, recommend
from diagnostics import cpu_guidance, ollama_check, export_report
from readiness import readiness_report, installed_models
from comparison import compare_reports
from model_plan import nemotron_plan
from audit_summary import summarize_audit

VERSION = "0.2.0"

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
    parser.add_argument("--version", action="version", version=f"Local AI Toolkit {VERSION}")
    parser.add_argument("--json", action="store_true", help="Print JSON")
    parser.add_argument("--hardware", action="store_true", help="Include Windows hardware inventory")
    parser.add_argument("--advisor", action="store_true", help="Estimate NVIDIA GPU model memory budgets")
    parser.add_argument("--ollama", action="store_true", help="Check local Ollama version endpoint")
    parser.add_argument("--readiness", action="store_true", help="Check fixed local Ollama, Docker, n8n and AlumiCitadel services")
    parser.add_argument("--models", action="store_true", help="List installed Ollama model names and sizes without inference")
    parser.add_argument("--nemotron-plan",action="store_true",help="Offline advisory from reviewed Nemotron catalog and hardware inventory")
    parser.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"), help="Compare two saved JSON reports offline")
    parser.add_argument("--audit-summary", metavar="REPORT", help="Summarize selected AlumiCitadel audit JSON locally without inference")
    parser.add_argument("--output", help="Create a new JSON or TXT report")
    args = parser.parse_args()
    if args.audit_summary:
        if any((args.compare,args.hardware,args.advisor,args.ollama,args.readiness,args.models,args.nemotron_plan)):
            parser.error("--audit-summary cannot be combined with comparison or live inventory options")
        try:
            report = summarize_audit(args.audit_summary)
        except (OSError, ValueError, TypeError, RecursionError):
            parser.error("Unable to summarize audit; select a valid bounded AlumiCitadel audit JSON file")
    elif args.compare:
        if any((args.hardware,args.advisor,args.ollama,args.readiness,args.models,args.nemotron_plan)):
            parser.error("--compare cannot be combined with live inventory options")
        try:
            report = compare_reports(*args.compare)
        except (OSError, ValueError, RecursionError):
            parser.error("Unable to compare reports; check that both are valid bounded toolkit JSON files")
    else:
        report = inventory()
        if args.hardware or args.advisor or args.nemotron_plan:
            report['hardware'] = hardware_inventory()
        if args.advisor:
            report['vram'] = vram_inventory()
            report['advisor'] = recommend(report['vram'])
        if args.advisor:
            report['cpu_advisor'] = cpu_guidance(report['hardware'])
        if args.ollama:
            report['ollama'] = ollama_check()
        if args.readiness:
            report['readiness'] = readiness_report()
        if args.models:
            report['ollama_models'] = installed_models()
        if args.nemotron_plan:
            report["nemotron_plan"] = nemotron_plan(report["hardware"],report["disk_free_bytes"])
    if args.output:
        try:
            export_report(report, args.output)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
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
