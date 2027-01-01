"""Offline, conservative Nemotron candidate planning; no model install or API access."""
_GIB = 1024**3
# Rounded advertised local artifact sizes in decimal GB from Ollama's catalog
# on 2027-01-01. Not measured RAM/VRAM and not a live price or inventory feed.
_LOCAL = (
    ("nemotron-mini:4b", 2_700_000_000, "https://ollama.com/library/nemotron-mini:4b"),
    ("nemotron-3-nano:4b", 2_900_000_000, "https://ollama.com/library/nemotron-3-nano:4b"),
    ("nemotron-3-nano:30b", 18_000_000_000, "https://ollama.com/library/nemotron-3-nano/tags"),
    ("nemotron-3-super:120b", 87_000_000_000, "https://ollama.com/library/nemotron-3-super/tags"),
)

def _bytes(value):
    return value if type(value) is int and 0 <= value <= 2**63-1 else None

def nemotron_plan(hardware, disk_free_bytes):
    """Estimate CPU RAM headroom against weight-file sizes; not a fit guarantee."""
    ram = _bytes(hardware.get("ram_bytes")) if hardware.get("status")=="ok" else None
    disk = _bytes(disk_free_bytes)
    # Reserve at least 4 GiB and at least 25% of installed RAM for OS/services;
    # further allowance for model runtime/context; not free-memory measurement.
    usable = max(0, ram-max(4*_GIB,ram//4)) if ram is not None else None
    models=[]
    for name, weights, source in _LOCAL:
        # Extra 50% or 2 GiB (whichever is greater) is a conservative planning
        # allowance, not an empirical minimum, for runtime/context overhead.
        estimate=weights+max(weights//2,2*_GIB)
        status = ("ram unknown" if usable is None else
                  "candidate for local trial" if usable>=estimate else "not recommended on estimated CPU RAM")
        models.append({"tag":name,"advertised_weights_bytes":weights,"planning_ram_bytes":estimate,
                       "cpu_ram_assessment":status,"current_drive_disk_assessment":
                       ("unknown" if disk is None else "below advertised weights" if disk<weights
                        else "above advertised weights; model storage drive not verified"),
                       "source":source})
    return {"catalog_review_date":"2027-01-01","scope":"offline estimates; no downloads or provider calls",
            "installed_ram_bytes":ram,"estimated_cpu_budget_bytes":usable,
            "current_drive_free_bytes":disk,"local_candidates":models,
            "ultra":{"ollama_tag":"nemotron-3-ultra:cloud","local_ollama_tag_verified":False,
                     "assessment":"hosted only in reviewed Ollama catalog; not a local candidate",
                     "billing_or_trial_eligibility_verified":False,
                     "source":"https://ollama.com/library/nemotron-3-ultra/tags"},
            "limitations":["RAM is installed capacity, not live free RAM. Context size and runtime can change requirements.",
                           "GPU compatibility and speed are not inferred from model file size.",
                           "Current drive may not be Ollama's model storage drive.",
                           "Catalog snapshot can change; verify exact tag, quantization and license before download.",
                           "No hosted provider is selected or contacted."]}
