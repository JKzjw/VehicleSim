"""Measure 1920x1080 V07 S03 gameplay frame times after warmup."""

import json
import math
import os
import time

import unreal


REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "B_V07_RuntimePerformance.json",
)
WARMUP_SECONDS = 6.0
MEASURE_SECONDS = 12.0

state = {
    "start": time.perf_counter(),
    "samples": [],
    "finished": False,
    "handle": None,
}


def percentile(values, fraction):
    if not values:
        return 0.0
    index = min(
        len(values) - 1,
        max(0, int(math.ceil(len(values) * fraction)) - 1),
    )
    return values[index]


def finish_measurement():
    if state["finished"]:
        return
    state["finished"] = True
    samples = sorted(state["samples"])
    total_seconds = sum(samples)
    report = {
        "status": (
            "PASS"
            if len(samples) >= 120 and total_seconds > 0.0
            else "FAIL"
        ),
        "scope": "V07 S03 gameplay runtime performance at 1920x1080",
        "vehicleId": "V07",
        "warmupSeconds": WARMUP_SECONDS,
        "measurementSeconds": total_seconds,
        "frameCount": len(samples),
        "averageFps": (
            len(samples) / total_seconds if total_seconds else 0.0
        ),
        "averageFrameTimeMs": (
            1000.0 * total_seconds / len(samples) if samples else 0.0
        ),
        "p95FrameTimeMs": percentile(samples, 0.95) * 1000.0,
        "p99FrameTimeMs": percentile(samples, 0.99) * 1000.0,
        "onePercentLowFps": (
            1.0 / percentile(samples, 0.99)
            if samples and percentile(samples, 0.99) > 0.0
            else 0.0
        ),
        "minFps": (
            1.0 / samples[-1] if samples and samples[-1] > 0.0 else 0.0
        ),
        "maxFps": (
            1.0 / samples[0] if samples and samples[0] > 0.0 else 0.0
        ),
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
    unreal.log(
        f"B_V07_RUNTIME_PERF={report['status']} "
        f"avgFps={report['averageFps']:.2f} "
        f"onePercentLow={report['onePercentLowFps']:.2f} "
        f"p95ms={report['p95FrameTimeMs']:.2f} "
        f"frames={report['frameCount']} report={REPORT_PATH}"
    )
    if state["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(state["handle"])
    unreal.SystemLibrary.execute_console_command(None, "quit")


def on_tick(delta_seconds):
    now = time.perf_counter()
    elapsed = now - state["start"]
    if elapsed >= WARMUP_SECONDS and delta_seconds > 0.0:
        if delta_seconds <= 0.5:
            state["samples"].append(float(delta_seconds))
    if elapsed >= WARMUP_SECONDS + MEASURE_SECONDS:
        finish_measurement()


state["handle"] = unreal.register_slate_post_tick_callback(on_tick)
unreal.log(
    "B_V07_RUNTIME_PERF_START "
    f"warmup={WARMUP_SECONDS} measure={MEASURE_SECONDS}"
)
