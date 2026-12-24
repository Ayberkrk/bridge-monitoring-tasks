"""Reference solution. It reads only the files that the agent also receives."""
import csv
import json
import os
from pathlib import Path

import numpy as np

APP = Path(os.environ.get("APP_ROOT", "/app"))
DATA = APP / "data"
info = json.loads((DATA / "bridge.json").read_text())
rows = list(csv.DictReader((DATA / "records.csv").open()))
base = np.array([r["period"] == "baseline" for r in rows])
thermo = {k: np.array([float(r[k]) for r in rows]) for k in ("T1", "T2", "T3") if k in rows[0]}
fs, nominal = info["sampling_rate_hz"], info["approximate_baseline_frequencies_hz"]


def spectra(row):
    a = np.load(DATA / "acceleration" / f"record_{int(row['record']):03d}.npy") * info["m_per_s2_per_count"]
    return np.abs(np.fft.rfft(a, axis=1)) ** 2, np.fft.rfftfreq(a.shape[1], 1 / fs)


def frequency(p, fr, f0):
    """Whittle estimate of a resonance from the spectrum summed over the accelerometers."""
    band = np.abs(fr / f0 - 1) < 0.10
    x, q = fr[band][:, None], p[:, band].sum(axis=0)
    g = f0 * np.linspace(0.93, 1.07, 1401)
    best = []
    for zeta in (0.005, 0.01, 0.02):
        s = x**4 / ((g**2 - x**2) ** 2 + (2 * zeta * g * x) ** 2)
        cost = np.log((q[:, None] / s).mean(axis=0)) + np.log(s).mean(axis=0)
        best.append((cost.min(), g[cost.argmin()]))
    return min(best)[1]


freq = []
for row in rows:
    p, fr = spectra(row)
    freq.append([frequency(p, fr, f0) for f0 in nominal])
freq = np.array(freq)
late = np.arange(len(rows)) >= len(rows) - 8


def deviation(t):
    """Mean late deviation from the baseline fit in percent, with standard errors."""
    x = np.c_[np.ones(len(t)), t - t[base].mean()]
    r, se = [], []
    for y in freq.T:
        beta = np.linalg.lstsq(x[base], y[base], rcond=None)[0]
        d = 100 * (y / (x @ beta) - 1)
        xm = x[late].mean(axis=0)
        s = d[base].std(ddof=2)
        r.append(d[late].mean())
        se.append(s * np.sqrt(1 / late.sum() + xm @ np.linalg.inv(x[base].T @ x[base]) @ xm))
    return np.array(r), np.array(se)


# A thermometer is faulty if it moved away from all the others since the baseline.
suspect = None
for k in thermo:
    others = [thermo[j] for j in thermo if j != k]
    moves = [abs((thermo[k] - o)[late].mean() - (thermo[k] - o)[base].mean()) for o in others]
    if moves and min(moves) > 2:
        suspect = k
reported, _ = deviation(thermo["T1"])
trusted = next(k for k in thermo if k != suspect)
left, se = deviation(thermo[trusted])

# A thermometer error moves all modes by the same percentage. A local stiffness loss does not.
w = 1 / se**2
common = (w * left).sum() / w.sum()
local = (w * (left - common) ** 2).sum() > 13.8          # chi-square, 2 degrees of freedom, p = 0.001
uniform = common < -0.4
verified = len(thermo) > 1
answer = {
    "inspect_structure": bool(local or (uniform and verified)),
    "check_sensor": suspect is not None,
    "request_measurement": bool(uniform and not local and not verified),
    "suspect_sensor": suspect,
    "frequency_change_percent": {f"mode_{i + 1}": round(float(v), 3) for i, v in enumerate(reported)},
}
(APP / "output").mkdir(parents=True, exist_ok=True)
(APP / "output" / "answer.json").write_text(json.dumps(answer, indent=2) + "\n")
print(json.dumps(answer))
