# Review a frequency alarm on a highway bridge

The monitoring system of a simply supported highway bridge has raised an alarm: after temperature correction with thermometer `T1`, the natural frequencies are lower than in the baseline period. Decide what the bridge operator should do. Use only the files in `/app/data`. Python 3 with NumPy and SciPy is available.

## Data

- `bridge.json`: span, accelerometer positions, sampling rate, the factor that converts stored counts to m/s², and approximate baseline frequencies of the first three vertical bending modes.
- `records.csv`: one row per vibration record, with its date, its period (`baseline` or `monitoring`) and the reading of every installed thermometer in °C.
- `acceleration/record_NNN.npy`: vertical acceleration under ambient excitation, `int16` counts, shape (accelerometer, sample), in the order given in `bridge.json`.

## What is known about the site

- All sensors worked correctly and the bridge was undamaged during the baseline period.
- `T1` and, where installed, `T2` measure the temperature of the deck. `T3`, where installed, measures the air next to the deck, which follows the deck temperature with more scatter.
- Temperature acts on the bridge only through the elastic modulus, which changes uniformly over the whole deck and close to linearly over the recorded range.
- No mass was added, the supports did not change, and every record was taken in light traffic.
- A structural change, if there is one, is a loss of bending stiffness. It may be confined to a short length or spread over the whole span.
- At most one sensor is faulty. A faulty thermometer reads with an offset that can grow over time.

## Frequency change

For each of the three modes, fit the natural frequency linearly against the `T1` reading over the baseline records. Then take the last 8 monitoring records and report the mean deviation of the natural frequency from that fit, in percent of the fitted value. A decrease is negative. Use the `T1` readings as recorded, even if you conclude that `T1` is faulty.

## Decision

- `inspect_structure`: true if the records show a structural change that a sensor fault cannot explain.
- `check_sensor`: true if the records show that a particular sensor is faulty.
- `request_measurement`: true if the records cannot tell whether a sensor fault or a structural change caused the alarm, so an independent temperature measurement is needed first. In that case set the other two to false.

`inspect_structure` and `check_sensor` can both be true.

## Answer

Write `/app/output/answer.json` with exactly these keys:

```json
{
  "inspect_structure": false,
  "check_sensor": false,
  "request_measurement": false,
  "suspect_sensor": null,
  "frequency_change_percent": {"mode_1": 0.0, "mode_2": 0.0, "mode_3": 0.0}
}
```

`suspect_sensor` is the name of the faulty sensor if `check_sensor` is true, otherwise `null`. Each frequency change must be within 0.25 percentage points of the reference. All fields must be correct.
