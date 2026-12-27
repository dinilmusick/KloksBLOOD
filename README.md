# KloksBLOOD

Native **Blood** (`.blood`) variant of the Skipo **Kloks** renderer-neutral service library (`Gut -> Krnl -> Frnl -> Kloks -> Floks -> Skipo`).

## Modules

- `kloks_blood.clock` — Deterministic `ClockService` (BPM tempo, PPQ resolution, time signatures, `CatchUp`/`Skip` missed-tick policy, monotonic `poll(now_ms)`).
- `kloks_blood.midi` — MIDI 1.0 0-based wire codec (`NoteOn`, `NoteOff`, `ControlChange`, `ProgramChange`) and 1-based legacy channel adapter.
- `kloks_blood.osc` — OSC 1.0 4-byte aligned binary string framing and address pattern wildcard matcher (`*`, `?`).
- `kloks_blood.graph` — Directed acyclic graph (DAG) with cycle rejection and topological sort.

## Verification

```sh
blood check
blood test
```
