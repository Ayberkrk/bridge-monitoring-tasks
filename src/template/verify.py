"""Reward 1 if the decision, the suspect sensor and the frequency changes are right, otherwise 0."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
DECISIONS = ("inspect_structure", "check_sensor", "request_measurement")
MODES = {"mode_1", "mode_2", "mode_3"}


def check(answer_file, expected):
    """Return what is wrong with the answer, or None."""
    try:
        answer = json.loads(Path(answer_file).read_text())
    except (OSError, ValueError) as error:
        return f"no readable answer.json: {error}"
    if not isinstance(answer, dict) or set(answer) != {*DECISIONS, "suspect_sensor", "frequency_change_percent"}:
        return "answer.json does not have exactly the required keys"
    for key in DECISIONS:
        if answer[key] is not expected[key]:
            return f"wrong {key}"
    if answer["suspect_sensor"] != expected["suspect_sensor"]:
        return "wrong suspect_sensor"
    change = answer["frequency_change_percent"]
    if not isinstance(change, dict) or set(change) != MODES:
        return "frequency_change_percent must have exactly the keys mode_1, mode_2 and mode_3"
    for mode, value in change.items():
        if type(value) not in (int, float) or not math.isfinite(value):
            return f"{mode} is not a finite number"
        if abs(value - expected["frequency_change_percent"][mode]) > expected["tolerance"]:
            return f"{mode} is outside the tolerance"
    return None


if __name__ == "__main__":
    problem = check("/app/output/answer.json", json.loads((HERE / "expected.json").read_text()))
    print(problem or "correct")
    Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
    Path("/logs/verifier/reward.txt").write_text("0" if problem else "1")
