"""Measure a cache-only end-to-end run on Windows without extra dependencies."""
import ctypes
import json
import os
import time
from pathlib import Path
from scientia.workflow_v2 import run


def peak_working_set_mb():
    if os.name != "nt":
        return None
    dword, size_t = ctypes.c_ulong, ctypes.c_size_t
    fields = [("cb", dword), ("PageFaultCount", dword), ("PeakWorkingSetSize", size_t), ("WorkingSetSize", size_t), ("QuotaPeakPagedPoolUsage", size_t), ("QuotaPagedPoolUsage", size_t), ("QuotaPeakNonPagedPoolUsage", size_t), ("QuotaNonPagedPoolUsage", size_t), ("PagefileUsage", size_t), ("PeakPagefileUsage", size_t)]
    counters = type("ProcessMemoryCounters", (ctypes.Structure,), {"_fields_": fields})()
    counters.cb = ctypes.sizeof(counters)
    get_current = ctypes.windll.kernel32.GetCurrentProcess
    get_current.restype = ctypes.c_void_p
    get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
    get_memory.argtypes = (ctypes.c_void_p, ctypes.c_void_p, dword)
    get_memory.restype = ctypes.c_int
    ok = get_memory(get_current(), ctypes.byref(counters), counters.cb)
    return round(counters.PeakWorkingSetSize / (1024 * 1024), 2) if ok else None


if __name__ == "__main__":
    start = time.perf_counter()
    result = run("Alzheimer's disease")
    summary = {"research_id": result["research_id"], "workflow_seconds": round(time.perf_counter()-start, 2), "peak_process_working_set_mb": peak_working_set_mb(), "papers": len(result["scientific_evidence"]), "candidates": len(result["compound_candidates"]), "iterations": len(result["research_iterations"])}
    Path("outputs/phase2_benchmark.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
