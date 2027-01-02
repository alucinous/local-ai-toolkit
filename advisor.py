"""Conservative memory-only guidance; not a compatibility guarantee."""
import shutil
import subprocess
import csv

def vram_inventory():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {"status": "unavailable", "gpus": []}
    try:
        result = subprocess.run([exe, "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits"], capture_output=True, encoding="utf-8", errors="replace", timeout=10, check=True)
        gpus = []
        for name, total, free in csv.reader(result.stdout.splitlines()):
            total, free = int(total), int(free)
            if not name.strip() or not name.isprintable() or len(name) > 256 or not 0 <= free <= total or not 0 < total <= 2**31-1:
                raise ValueError("Invalid memory")
            gpus.append({"name": name.strip(), "total_mib": total, "free_mib": free})
        return {"status": "ok" if gpus else "unavailable", "gpus": gpus}
    except (OSError, ValueError, subprocess.SubprocessError, csv.Error):
        return {"status": "unavailable", "gpus": []}

def recommend(vram):
    # Approximate budgets for quantized weights plus runtime overhead.
    budgets = [(3, 4096), (7, 8192), (14, 14336), (32, 28672)]
    free = max((g["free_mib"] for g in vram.get("gpus", [])), default=0)
    return {"basis": "single NVIDIA GPU free memory; approximate 4-bit model sizes",
            "free_mib": free if vram.get("status") == "ok" else None,
            "candidate_parameter_billions": [size for size, budget in budgets if free >= budget],
            "warning": "Memory estimate only. Runtime, architecture, driver, context and model format must be checked. CPU and other GPUs are not evaluated."}
