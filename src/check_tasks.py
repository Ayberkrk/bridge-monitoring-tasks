"""Check the packages without Docker: reference solution, wrong answers, rebuild and other seeds."""
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build_tasks as b

sys.path.insert(0, str(b.HERE / "template"))
from verify import DECISIONS, check


def solve(data):
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(data, Path(d) / "data")
        subprocess.run([sys.executable, "-B", str(b.HERE / "template" / "solve.py")], check=True,
                       env={**os.environ, "APP_ROOT": d, "OPENBLAS_NUM_THREADS": "1"}, stdout=subprocess.DEVNULL)
        return json.loads((Path(d) / "output" / "answer.json").read_text())


def grade(answer, expected):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "answer.json"
        if answer is not None:
            f.write_text(answer if isinstance(answer, str) else json.dumps(answer))
        return check(f, expected) is None


def digest(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()}


def wrong_answers(e, others):
    good = {k: v for k, v in e.items() if k != "tolerance"}
    yield "missing file", None
    yield "not JSON", "inspect the bridge"
    for k in DECISIONS:
        yield f"{k} flipped", {**good, k: not good[k]}
        yield f"{k} as text", {**good, k: str(good[k]).lower()}
    yield "other sensor", {**good, "suspect_sensor": "T2"}
    yield "extra key", {**good, "note": "x"}
    for m in good["frequency_change_percent"]:
        for v in (good["frequency_change_percent"][m] + 0.3, -good["frequency_change_percent"][m] + 1, None, float("nan"), True):
            a = copy.deepcopy(good)
            a["frequency_change_percent"][m] = v
            yield f"{m} = {v}", a
    for name, o in others.items():
        yield f"answer of {name}", {k: v for k, v in o.items() if k != "tolerance"}


def trial(case, seed, expected):
    with tempfile.TemporaryDirectory() as d:
        dates, temp, acc, change = b.make_case(case, seed)
        b.write_data(Path(d) / "data", dates, temp, acc)
        a = solve(Path(d) / "data")
    ref = {**expected, "frequency_change_percent": {f"mode_{i + 1}": float(v) for i, v in enumerate(change)}}
    return grade(a, ref), max(abs(a["frequency_change_percent"][m] - v) for m, v in ref["frequency_change_percent"].items())


if __name__ == "__main__":
    fail = 0
    exp = {n: json.loads((b.TASKS / n / "tests" / "expected.json").read_text()) for n in b.CASES}
    for n, e in exp.items():
        a = solve(b.TASKS / n / "environment" / "data")
        ok = grade(a, e)
        bad = [w for w, x in wrong_answers(e, {k: v for k, v in exp.items() if k != n}) if grade(x, e)]
        edge = copy.deepcopy({k: v for k, v in e.items() if k != "tolerance"})
        edge["frequency_change_percent"]["mode_1"] += 0.2
        ok2 = grade(edge, e)
        fail += (not ok) + len(bad) + (not ok2)
        print(n, "reference", "pass" if ok else f"FAIL {a}", "| wrong answers accepted:", bad or "none", "| within tolerance", "pass" if ok2 else "FAIL")
    with tempfile.TemporaryDirectory() as d:
        b.build(Path(d))
        same = digest(Path(d)) == digest(b.TASKS)
        fail += not same
        print("rebuild identical:", same)
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    with ThreadPoolExecutor(4) as pool:          # each worker waits for one solver process
        runs = {n: [pool.submit(trial, c, 9000 + k, exp[n]) for k in range(seeds)] for n, c in b.CASES.items()}
        for n, r in runs.items():
            r = [x.result() for x in r]
            good = sum(x[0] for x in r)
            fail += seeds - good
            print(f"{n}: other seeds {good}/{seeds}, largest frequency error {max(x[1] for x in r):.3f} points")
    print("PROBLEMS:", fail)
    raise SystemExit(bool(fail))
