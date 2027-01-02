"""Optional Tkinter desktop interface."""
import json
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from toolkit import inventory, VERSION
from hardware import hardware_inventory
from advisor import vram_inventory, recommend
from diagnostics import cpu_guidance, ollama_check, export_report
from readiness import readiness_report, installed_models

def collect(check_ollama=False, check_readiness=False, check_models=False):
    report = inventory()
    report["hardware"] = hardware_inventory()
    report["vram"] = vram_inventory()
    report["advisor"] = recommend(report["vram"])
    report["cpu_advisor"] = cpu_guidance(report["hardware"])
    if check_ollama:
        report["ollama"] = ollama_check()
    if check_readiness:
        report["readiness"] = readiness_report()
    if check_models:
        report["ollama_models"] = installed_models()
    return report

def main():
    root = tk.Tk()
    root.title(f"Local AI Toolkit {VERSION} — Preview")
    root.geometry("800x600")
    controls = ttk.Frame(root, padding=10)
    controls.pack(fill="x")
    local = tk.BooleanVar(value=False)
    ttk.Checkbutton(controls, text="Ollama version", variable=local).pack(side="left")
    services = tk.BooleanVar(value=False)
    models = tk.BooleanVar(value=False)
    ttk.Checkbutton(controls, text="Local readiness", variable=services).pack(side="left")
    ttk.Checkbutton(controls, text="Installed models", variable=models).pack(side="left")
    output = tk.Text(root, wrap="word", state="disabled")
    output.pack(fill="both", expand=True, padx=10, pady=10)
    status = tk.StringVar(value="Ready")
    ttk.Label(root, textvariable=status).pack()
    results = queue.Queue()
    report = None

    def worker(check, check_readiness, check_models):
        try:
            results.put((collect(check, check_readiness, check_models), None))
        except Exception as exc:
            results.put((None, type(exc).__name__))

    def poll():
        nonlocal report
        try:
            data, error = results.get_nowait()
        except queue.Empty:
            root.after(100, poll)
            return
        run.configure(state="normal")
        if error is not None:
            status.set("Diagnostic failed")
            messagebox.showerror("Diagnostic failed", error)
            return
        report = data
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("end", json.dumps(report, indent=2, ensure_ascii=False))
        output.configure(state="disabled")
        save.configure(state="normal")
        status.set("Complete — review before sharing")

    def start():
        run.configure(state="disabled")
        save.configure(state="disabled")
        status.set("Collecting local diagnostics...")
        threading.Thread(target=worker, args=(local.get(), services.get(), models.get()), daemon=True).start()
        root.after(100, poll)

    def export():
        if report is None:
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json"), ("Text", "*.txt")])
        if path:
            try:
                export_report(report, path)
                status.set("Report saved locally")
            except (OSError, ValueError) as exc:
                messagebox.showerror("Export failed", str(exc))

    run = ttk.Button(controls, text="Run diagnostics", command=start)
    run.pack(side="left", padx=8)
    save = ttk.Button(controls, text="Export report", command=export, state="disabled")
    save.pack(side="left")
    root.mainloop()

if __name__ == "__main__":
    main()
