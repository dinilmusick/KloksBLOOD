# KloksBLOOD

Native **Blood** (`.blood`) variant of the Skipo **Kloks** renderer-neutral service library (`Gut -> Krnl -> Frnl -> Kloks -> Floks -> Skipo`).

## Modules

- `kloks_blood.clock` — Deterministic `ClockService` (BPM tempo, PPQ resolution, time signatures, `CatchUp`/`Skip` missed-tick policy, monotonic `poll(now_ms)`).
- `kloks_blood.midi` — MIDI 1.0 0-based wire codec (`NoteOn`, `NoteOff`, `ControlChange`, `ProgramChange`) and 1-based legacy channel adapter.
- `kloks_blood.osc` — OSC 1.0 4-byte aligned binary string framing and address pattern wildcard matcher (`*`, `?`).
- `kloks_blood.graph` — Directed acyclic graph (DAG) with cycle rejection and topological sort.
- `kloks_blood.gravity` — **Gravity Engine** (`MagniScorer` schema-driven normalized scoring + cutoff admission and `YangZRouter` 5-mode routing with epsilon/softmax normalization and exponential backoff).
- `kloks_blood.klev` — **Klev Engine** pure, entity-agnostic cleaving/partitioning (`symmetric`, `non_symmetric` `Any`/`All`, priority-ordered tag rules, overshoot fallback policies, and binary byte slicing).
- `kloks_blood.karma` — **Karma Engine Service (`karma.v1`)** consolidated from ATAX PR #2093 as a reusable cross-app execution service behind Gravity (policy boundary enforcement, secret-in-env rejection, redaction, idempotency, adapter qualification, and artifact verification).
- `kloks_blood.hydrive` — **Hydrive Service** consolidated from ATAX PR #2092 as a reusable folder-first storage & per-Hydrive database catalogue service (unique per-drive bindings, credential guards, H1 provider-independence, explicit desired-vs-verified replica tracking, and unknown-preserving capacity summaries).

## Verification

```sh
blood check
blood lint
blood test
# Or without Clang:
blood test --engine vm
```
