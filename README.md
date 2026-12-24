# Bridge monitoring tasks

Four [Harbor](https://docs.harborframework.com/) tasks that ask one question: **a bridge monitoring system reports lower natural frequencies. Did the bridge change, is a sensor wrong, or can the records not tell?**

They are proposed for [AssetOpsBench](https://github.com/ibm-foundation/AssetOpsBench) in [issue 890](https://github.com/ibm-foundation/AssetOpsBench/issues/890) and have not been accepted there yet.

## The tasks

All four tasks give the agent the same instruction and the same alarm. Only the records differ, and so does the right decision: request a structural inspection, check a sensor, do both, or ask for an independent measurement first.

The agent gets raw acceleration records from five accelerometers, thermometer readings and basic bridge data. It has to identify the first three bending frequencies, correct them for temperature, compare the change across modes and judge whether the thermometers can be trusted. It writes one JSON file, which a separate verifier checks.

Read the [instruction](tasks/condition-monitoring/bridge-frequency-alarm-01/instruction.md) that the agent receives.

> The expected answers and the generator are public in this repository. Do not let an agent under test browse it.

## Run a task

With Docker and Harbor 0.25.0:

```bash
harbor run -p tasks/condition-monitoring/bridge-frequency-alarm-01 --agent oracle
```

## Rebuild and check

```bash
pip install -r requirements.txt
```

```bash
python src/build_tasks.py
```

```bash
python src/check_tasks.py 8
```

`check_tasks.py` runs the reference solution, submits deliberately wrong answers, rebuilds the tasks to compare every file, and repeats the reference solution on records from other seeds. It needs no Docker.

## Validation so far

| Check | Result |
| --- | --- |
| Reference solution in Harbor | 3 of 3 runs pass on each task |
| Agent that does nothing | fails on each task |
| Deliberately wrong answers | none accepted |
| Reference solution on other seeds | 32 of 32 pass |
| Trials with AI models | none yet, so the difficulty is not measured |

Harbor runs were made on arm64 only.

## Limits

- All records are synthetic. The bridge is a 30 m simply supported span with assumed properties, not a real structure.
- Temperature is assumed to change the stiffness uniformly, so it shifts all bending frequencies by the same percentage. Real bridges deviate from this. The instruction states the assumption.
- Traffic load, support faults and wind are not modelled.

## Citation and license

Ayberk Korkmaz, Eskişehir Osmangazi University, [ORCID 0009-0009-0699-090X](https://orcid.org/0009-0009-0699-090X). See [CITATION.cff](CITATION.cff). Code and data are under the [MIT license](LICENSE).
