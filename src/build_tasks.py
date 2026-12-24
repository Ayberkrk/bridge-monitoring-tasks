"""Generate the four Harbor tasks. Run: python3 -B src/build_tasks.py [output folder]"""
import csv
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

import numpy as np

import bridge

N_BASE, N_MON, RAMP, LATE = 28, 14, 6, 8   # baseline and monitoring records, fault growth, late records
HERE = Path(__file__).resolve().parent
TASKS = HERE.parent / "tasks" / "condition-monitoring"
IMAGE = "python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2"

# Hidden conditions. Task names carry no hint, and seeds and sizes differ between tasks.
CASES = {
    "bridge-frequency-alarm-01": {"scenario": "thermometer_drift", "seed": 4101, "drift": -5.5, "damage": 0.0, "at": 15.0, "reference": True},
    "bridge-frequency-alarm-02": {"scenario": "damage_and_drift", "seed": 4202, "drift": -4.5, "damage": 0.13, "at": 7.5, "reference": True},
    "bridge-frequency-alarm-03": {"scenario": "local_damage", "seed": 4303, "drift": 0.0, "damage": 0.11, "at": 15.0, "reference": True},
    "bridge-frequency-alarm-04": {"scenario": "drift_without_reference", "seed": 4404, "drift": -5.0, "damage": 0.0, "at": 15.0, "reference": False},
}
DECISION = {  # inspect_structure, check_sensor, request_measurement, suspect_sensor
    "local_damage": (True, False, False, None), "thermometer_drift": (False, True, False, "T1"),
    "drift_without_reference": (False, False, True, None), "damage_and_drift": (True, True, False, "T1"),
}


def stiffness(loss, at):
    ei = np.full(bridge.NEL, bridge.EI0)
    x = (np.arange(bridge.NEL) + 0.5) * bridge.L / bridge.NEL
    ei[np.abs(x - at) < 1.5] *= 1 - loss
    return ei


def make_case(case, seed):
    rng = np.random.default_rng(seed)
    start = dt.date(2025, 4, 7)
    dates = [start + dt.timedelta(days=13 * i) for i in range(N_BASE)]
    dates += [dates[-1] + dt.timedelta(days=21 + 7 * i) for i in range(N_MON)]
    day = np.array([d.timetuple().tm_yday for d in dates])
    deck = np.clip(13 - 13 * np.cos(2 * np.pi * (day - 20) / 365) + rng.normal(0, 2, day.size), 0, 26)
    ramp = np.r_[np.zeros(N_BASE), np.minimum(np.arange(1, N_MON + 1) / RAMP, 1)]
    temp = {"T1": deck + case["drift"] * ramp + rng.normal(0, 0.2, day.size)}
    t2, t3 = deck + rng.normal(0, 0.2, day.size), deck + rng.normal(0, 0.8, day.size)
    if case["reference"]:
        temp |= {"T2": t2, "T3": t3}
    temp = {k: v.round(2) for k, v in temp.items()}
    state = {r: bridge.modes(stiffness(case["damage"] * r, case["at"]), bridge.MASS) for r in set(ramp)}
    freq = np.array([state[r][0] * np.sqrt(1 + bridge.KE * (t - 15)) for r, t in zip(ramp, deck)])
    acc = [bridge.record(f, state[r][1], rng) for f, r in zip(freq, ramp)]
    # noise-free reference for the requested quantity, independent of any frequency estimator
    x = np.c_[np.ones(day.size), temp["T1"]]
    beta = np.linalg.lstsq(x[:N_BASE], freq[:N_BASE], rcond=None)[0]
    change = 100 * (freq / (x @ beta) - 1)[-LATE:].mean(axis=0)
    return dates, temp, acc, change


def write_data(folder, dates, temp, acc):
    (folder / "acceleration").mkdir(parents=True)
    scale = float(f"{max(np.abs(a).max() for a in acc) / 32000:.4g}")
    with (folder / "records.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["record", "date", "period", *temp])
        for i, d in enumerate(dates):
            w.writerow([i + 1, d.isoformat(), "baseline" if i < N_BASE else "monitoring", *(f"{v[i]:.2f}" for v in temp.values())])
            np.save(folder / "acceleration" / f"record_{i + 1:03d}.npy", np.round(acc[i] / scale).astype("<i2"))
    (folder / "bridge.json").write_text(json.dumps({
        "span_m": bridge.L, "structure": "simply supported single span, constant cross-section",
        "accelerometer_positions_m": {f"A{i + 1}": float(x) for i, x in enumerate(bridge.SENSORS)},
        "sampling_rate_hz": bridge.FS, "record_length_s": bridge.DUR, "m_per_s2_per_count": scale,
        "approximate_baseline_frequencies_hz": [3.5, 14.0, 31.5]}, indent=2) + "\n")


TOML = '''schema_version = "1.4"
artifacts = ["/app/output"]

[task]
name = "bridge-monitoring/{name}"
description = "Decide whether a bridge frequency alarm calls for a structural inspection, a sensor check or another measurement."
authors = [{{ name = "Ayberk Korkmaz" }}]
keywords = ["bridge", "structural-health-monitoring", "vibration", "sensor-drift"]

[metadata]
access = "public"
approval_issue = 1  # placeholder until the scenario proposal has an issue number
owner = "Ayberkrk"
task_family = "Condition monitoring and diagnosis"
asset_classes = ["highway bridge"]
capabilities = ["signal-processing", "sensor-validation", "evidence-sufficiency", "maintenance-decision"]
data_provenance = "Synthetic records from src/build_tasks.py with a fixed seed; assumed bridge properties, no field data"

[agent]
timeout_sec = 1800

[environment]
network_mode = "no-network"
cpus = 2
memory_mb = 4096
build_timeout_sec = 600

[verifier]
environment_mode = "separate"
timeout_sec = 60

[verifier.environment]
network_mode = "no-network"
cpus = 1
memory_mb = 512
'''
README = '''# {name}

A bridge operator must decide what to do after a frequency alarm. The agent receives vibration records and thermometer readings and writes one JSON answer. See [instruction.md](instruction.md).

**Difficulty.** The agent has to identify modal frequencies from raw records, apply the temperature correction, compare the change across modes and judge whether the thermometers can be trusted. Some accelerometers sit at nodes of higher modes and carry no signal for them. No model has been run on this task yet, so its difficulty is not measured.

**Data.** Synthetic, from `src/build_tasks.py` in this repository, with assumed properties of a 30 m span. No field data. Uniform temperature action is a simplification that the instruction states.

**Reference.** The decision follows from the simulated condition. The reference frequency changes come from the noise-free frequencies of the finite element model, not from the reference solution.

**Verification.** All decision fields and the suspect sensor must match. Each frequency change must be within 0.25 percentage points.
'''


def build(out):
    for name, case in CASES.items():
        t = out / name
        if t.exists():
            shutil.rmtree(t)
        for sub in ("environment", "solution", "tests"):
            (t / sub).mkdir(parents=True)
        dates, temp, acc, change = make_case(case, case["seed"])
        write_data(t / "environment" / "data", dates, temp, acc)
        d = DECISION[case["scenario"]]
        (t / "tests" / "expected.json").write_text(json.dumps({
            "inspect_structure": d[0], "check_sensor": d[1], "request_measurement": d[2], "suspect_sensor": d[3],
            "frequency_change_percent": {f"mode_{i + 1}": round(float(v), 3) for i, v in enumerate(change)},
            "tolerance": 0.25}, indent=2) + "\n")
        shutil.copy(HERE / "template" / "instruction.md", t / "instruction.md")
        shutil.copy(HERE / "template" / "solve.py", t / "solution" / "solve.py")
        shutil.copy(HERE / "template" / "verify.py", t / "tests" / "verify.py")
        (t / "task.toml").write_text(TOML.format(name=name))
        (t / "README.md").write_text(README.format(name=name))
        (t / "environment" / "Dockerfile").write_text(
            f"FROM {IMAGE}\nRUN pip install --no-cache-dir numpy==2.5.5 scipy==1.18.1\nWORKDIR /app\nCOPY data/ /app/data/\nRUN mkdir -p /app/output\n")
        (t / "tests" / "Dockerfile").write_text(f"FROM {IMAGE}\nCOPY . /tests/\nRUN mkdir -p /app/output /logs/verifier\n")
        (t / "solution" / "solve.sh").write_text('#!/bin/bash\nset -euo pipefail\npython3 "$(dirname "$0")/solve.py"\n')
        (t / "tests" / "test.sh").write_text("#!/bin/bash\nset -euo pipefail\npython3 /tests/verify.py\n")
        for s in ("solution/solve.sh", "tests/test.sh"):
            (t / s).chmod(0o755)
        print(name, change.round(3))


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else TASKS)
