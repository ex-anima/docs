"""Measure the v0.1.2 Core CLI on fixed Sandbox observations on Windows."""

import argparse
import csv
import ctypes
import json
import math
import os
import platform
import statistics
import sys
import winreg
from ctypes import wintypes
from pathlib import Path
from time import perf_counter_ns

TRIALS = 3
WARMUP_ROUNDS = 2
MEASURED_ROUNDS = 96


class ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def process_usage(pid):
    windows = ctypes.WinDLL("kernel32", use_last_error=True)
    windows.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    windows.OpenProcess.restype = wintypes.HANDLE
    windows.GetProcessTimes.argtypes = (wintypes.HANDLE, *(ctypes.POINTER(wintypes.FILETIME),) * 4)
    windows.K32GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD)
    windows.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = windows.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        created, exited, kernel, user = [wintypes.FILETIME() for _ in range(4)]
        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        if not windows.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited), ctypes.byref(kernel), ctypes.byref(user)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not windows.K32GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        cpu_intervals = sum((time.dwHighDateTime << 32) | time.dwLowDateTime for time in (kernel, user))
        return {"cpu_seconds": cpu_intervals / 10_000_000, "peak_working_set_bytes": counters.PeakWorkingSetSize}
    finally:
        windows.CloseHandle(handle)


def frames(path):
    with path.open(encoding="ascii", newline="") as stream:
        return list(csv.DictReader((line for line in stream if not line.startswith("#")), delimiter="\t"))


def write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def benchmark(package, standard, output):
    sys.path.insert(0, str(package / "source/experiment-suite"))
    from core_candidate import MODEL_FILES, read_bundle
    from core_style import inference, sha256
    from sandbox_decisions import INTERVAL, STYLES, observations

    bundle = package / "models"
    infer = package / "bin/exanima-infer.exe"
    manifest = read_bundle(bundle)
    protocol_path = standard / "protocol.json"
    protocol = json.loads(protocol_path.read_bytes())
    if (protocol["layout"] != "standard" or protocol["candidate_sha256"] != sha256(bundle / "candidate.json")
            or protocol["inference_sha256"] != sha256(infer) or protocol["seeds"] != manifest["seeds"]):
        raise ValueError("The workload must use the matching standard-layout candidate run")
    records = json.loads((standard / "summary.json").read_bytes())
    if sha256(protocol_path) != records["protocol_sha256"]:
        raise ValueError("The integration protocol hash changed")
    transcript = {(run["style"], run["seed"]): run for run in records["runs"]}
    corpus, inputs = [], []
    for seed in protocol["seeds"][:4]:
        for style in STYLES:
            run = transcript[style, seed]
            record = standard / run["record"]
            if sha256(record) != run["record_sha256"]:
                raise ValueError(f"Recorded observation workload changed: {record}")
            rows = frames(record)[0:8 * INTERVAL:INTERVAL]
            if len(rows) != 8:
                raise ValueError(f"Not enough recorded decision ticks: {record}")
            corpus.extend(observations(row) for row in rows)
            inputs.append({"style": style, "seed": seed, "record_sha256": run["record_sha256"],
                           "ticks": [int(row["tick"]) for row in rows]})
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        cpu_name = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    output.mkdir()
    write_json(output / "workload.json", corpus)
    write_json(output / "protocol.json", {
        "candidate_sha256": protocol["candidate_sha256"], "inference_sha256": sha256(infer),
        "standard_summary_sha256": sha256(standard / "summary.json"),
        "workload_sha256": sha256(output / "workload.json"), "inputs": inputs,
        "observations": len(corpus), "warmup_rounds": WARMUP_ROUNDS, "measured_rounds": MEASURED_ROUNDS,
        "trials_per_style": TRIALS, "order": [list(STYLES[::1 if trial % 2 == 0 else -1]) for trial in range(TRIALS)],
        "environment": {"cpu": cpu_name, "logical_processors": os.cpu_count(), "windows": platform.version(),
                        "python": sys.version.split()[0]},
        "latency": "One warm JSONL request and parsed response via Core CLI, wall clock in nanoseconds",
        "cpu": "Core child user and kernel seconds through the end of the trial, including load and warmup",
        "memory": "Core child lifetime peak working set bytes sampled before stdin closes",
    })
    trials = {style: [] for style in STYLES}
    for trial in range(TRIALS):
        for style in STYLES[::1 if trial % 2 == 0 else -1]:
            usage, elapsed = {}, []
            with inference(infer, bundle / style, before_close=lambda pid: usage.update(process_usage(pid))) as predict:
                for row in corpus * WARMUP_ROUNDS:
                    predict(row)
                for row in corpus * MEASURED_ROUNDS:
                    start = perf_counter_ns()
                    predict(row)
                    elapsed.append(perf_counter_ns() - start)
            trials[style].append({**usage, "latency_ns": elapsed})
    write_json(output / "samples.json", trials)
    summary = {}
    for style, measurements in trials.items():
        ordered = sorted(value for trial in measurements for value in trial["latency_ns"])
        summary[style] = {
            "samples": len(ordered), "p50_ns": statistics.median(ordered),
            "p95_ns": ordered[math.ceil(len(ordered) * 0.95) - 1],
            "cpu_seconds_by_trial": [trial["cpu_seconds"] for trial in measurements],
            "peak_working_set_bytes": max(trial["peak_working_set_bytes"] for trial in measurements),
            "model_bytes": sum((bundle / style / name).stat().st_size for name in MODEL_FILES),
        }
    write_json(output / "summary.json", {"protocol_sha256": sha256(output / "protocol.json"),
                                         "samples_sha256": sha256(output / "samples.json"), "styles": summary})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("package", type=Path, help="Extracted v0.1.2 Windows x64 package")
    cli.add_argument("standard", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    benchmark(args.package.resolve(), args.standard.resolve(), args.output.resolve())
