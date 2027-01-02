# Synthetic diagnostic reports

Both JSON files are invented fixtures, not measurements from a real computer.
The first depicts services unavailable; the second depicts a ready local
Ollama and Linux Docker engine. Model inventory was unavailable before, so
the comparator correctly does not claim that a model was added.

Run from the repository directory:

```powershell
python toolkit.py --compare examples/before.json examples/after.json --json
```

PATH checks report executable discovery only. A service can be running even
when the corresponding CLI is absent from PATH, and vice versa. CPU guidance
reserves RAM for the system; it is not a benchmark. NVIDIA guidance uses
free VRAM on a single GPU, not total or combined VRAM. On unsupported GPUs
(including AMD/Intel), no VRAM recommendation is made. A missing or
unavailable result is not proof of incompatible hardware.

Do not publish real diagnostics without reviewing machine and model names.
