# bridge-frequency-alarm-03

A bridge operator must decide what to do after a frequency alarm. The agent receives vibration records and thermometer readings and writes one JSON answer. See [instruction.md](instruction.md).

**Difficulty.** The agent has to identify modal frequencies from raw records, apply the temperature correction, compare the change across modes and judge whether the thermometers can be trusted. Some accelerometers sit at nodes of higher modes and carry no signal for them. No model has been run on this task yet, so its difficulty is not measured.

**Data.** Synthetic, from `src/build_tasks.py` in this repository, with assumed properties of a 30 m span. No field data. Uniform temperature action is a simplification that the instruction states.

**Reference.** The decision follows from the simulated condition. The reference frequency changes come from the noise-free frequencies of the finite element model, not from the reference solution.

**Verification.** All decision fields and the suspect sensor must match. Each frequency change must be within 0.25 percentage points.
