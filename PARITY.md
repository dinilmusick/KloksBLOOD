# KloksBLOOD 0.3.0 — TypeScript Parity & Blood Ecosystem Matrix

Pinned TypeScript reference: `dinilmusick/Kloks` (`@ultrst-armada/kloks`) + ATAX Hydra Folder / Head / Shard architecture.

| Kloks TypeScript Package | KloksBLOOD Native Module | Verified GitHub Blood Ecosystem Replacement |
|---|---|---|
| `packages/hydra` (Folder / Head / Shard) | `hydra_domain.blood`, `hydra_adapter.blood`, `hydra_engines.blood`, `hydra_tests.blood` (`hydrive.blood` deprecated compat shim -> `0.4.0`) | Native Blood (`trait HeadStorageAdapter`, `anomalyco/blood/pkg/kv`, `pkg/sql`) |
| `packages/gravity` (Magni + YangZ) | `gravity.blood` | Native Blood (`anomalyco/blood/pkg/math`) |
| `packages/klev` | `klev.blood` | Native Blood (`anomalyco/blood/pkg/schedule`, `pkg/timeline`) |
| `ATAX karma.v1` (PR #2093) | `karma.blood` | `anomalyco/blood/pkg/decimal`, `pkg/verify` |
| `packages/audio-midi` | `clock.blood`, `midi.blood`, `osc.blood` | `anomalyco/blood/pkg/audio` |
| `packages/contracts` | `contracts.blood` | `m-srk/sera` (JSON/TOML/YAML/MsgPack) |
| `packages/functions` | `functions.blood` | `anomalyco/blood/pkg/cache`, `pkg/pool`, `pkg/ratelimit`, `pkg/http` |
| `packages/state-graph` | `state_graph.blood`, `graph.blood` | `anomalyco/blood/pkg/graph`, `elcoosp/cicatrix` (incremental memoized query engine) |
| `packages/aiko` & `packages/semantic-runtime` | `aiko.blood` | `hlix-ai/bloody-agents`, `phren0logy/blood-affinity`, `phren0logy/blood-avidity` |
| `packages/wasm-runtime` | `wasm_backend.blood` | `ilyasakin/bloodywasm` (WebAssembly 1.0 & WASI Preview 1 runtime) |
| `packages/backend`, `packages/client`, `packages/orchestrations`, `packages/services` | `wasm_backend.blood` | `ryuzcorp/blade` (durable actor runtime), `elcoosp/clot`, `immannino/tofu`, `anomalyco/blood/pkg/grpc`, `pkg/otel` |

## Verification
- Toolchain: Blood `v0.0.26`
- Commands: `blood check`, `blood lint` (0 findings), `blood test --engine vm`
