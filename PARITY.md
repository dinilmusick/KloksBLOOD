# KloksBLOOD 0.3.0 — TypeScript Parity & Blood Ecosystem Matrix

Pinned TypeScript reference: `dinilmusick/Kloks` (`@ultrst-armada/kloks`) + ATAX module contracts and service behavior.

| Kloks TypeScript Package / ATAX Module | KloksBLOOD Native Module | Verified GitHub Blood Ecosystem Replacement |
|---|---|---|
| ATAX Agora Messaging & Collaboration (`src/components/RemoteMessagingView.tsx`, `src/utils/agoraBoard.ts`, `src/utils/agoraConstellation.ts`, remote control store and Agora workflow adapter) | `agora_contract*.blood`, `agora_board*.blood`, `agora_mentions*.blood`, `agora_storage*.blood`, `agora_service*.blood`, `agora_workflow*.blood`, `agora_tests*.blood`, `agora_property_tests.blood` | Native Blood complete `agora.v1` service: direct/group messaging, polls/questionnaires, Plan mode, collaborative boards, scoped mentions, approvals, existing Mycelium Alpha/Omega & Gravity router integration, DB-agnostic storage, and 19-op Techne adapter |
| `packages/hydra` (Folder / Head / Shard) | `hydra_domain.blood`, `hydra_adapter.blood`, `hydra_engines.blood`, `hydra_tests.blood` (`hydrive.blood` deprecated compat shim -> `0.4.0`) | Native Blood (`trait HeadStorageAdapter`, `anomalyco/blood/pkg/kv`, `pkg/sql`) |
| `packages/gravity` (Magni + YangZ) | `gravity.blood` | Native Blood (`anomalyco/blood/pkg/math`) |
| `packages/klev` | `klev.blood` | Native Blood (`anomalyco/blood/pkg/schedule`, `pkg/timeline`) |
| `ATAX karma.v1` (PR #2093) | `karma.blood`, `karma_contract*.blood`, `karma_storage*.blood`, `karma_adapters*.blood`, `karma_engine*.blood` | `anomalyco/blood/pkg/decimal`, `pkg/verify` |
| `ATAX shared coordination substrate` (application/peer registry, task/job ledger, worker dispatch, leases, outbox and recovery) | `mycelium_beta_contract*.blood`, `mycelium_beta_storage*.blood`, `mycelium_beta_service.blood`, `mycelium_beta_hub*.blood`, `mycelium_beta_client.blood`, `mycelium_beta_providers.blood`, `mycelium_beta_supabase*.blood`, `mycelium_beta_neon.blood`, `mycelium_beta_omega.blood`, `mycelium_beta_tests*.blood` | Implemented `BetaHub`, `BetaApplicationClient`, `BetaSupabaseServiceAdapter` & `BetaNeonServiceAdapter` contacting standalone `SupabaseService`/`NeonService` via Pandora (`PandoraCredentialResolver`) + RLS/`SKIP LOCKED` RPCs, Omega discovery bootstrap, and Blood/property verification; incremental ATAX Cloud/Remote cutover tracked in `MYCELIUM-BETA.md` |
| `ATAX techne.v1` (Workflow Service + Distributed Dispatcher + Module Adapter Registry) | `techne_contract*.blood`, `techne_graph*.blood`, `techne_adapter_registry*.blood`, `techne_store*.blood`, `techne_composition*.blood`, `techne_execution*.blood`, `techne_dispatch*.blood`, `techne_mycelium.blood`, `techne_service*.blood`, `techne_indra*.blood` | Native Blood pure DAG + trait-based `WorkflowStore` / `WorkflowDispatchStore` / `WorkflowNodeExecutor` + Gravity/Karma/Pandora/Hydra/Ferna/Indra/Mycelium integration |
| `packages/audio-midi` | `clock.blood`, `midi.blood`, `osc.blood` | `anomalyco/blood/pkg/audio` |
| `packages/contracts` | `contracts.blood` | `m-srk/sera` (JSON/TOML/YAML/MsgPack) |
| `packages/functions` | `functions.blood` | `anomalyco/blood/pkg/cache`, `pkg/pool`, `pkg/ratelimit`, `pkg/http` |
| `packages/state-graph` | `state_graph.blood`, `graph.blood` | `anomalyco/blood/pkg/graph`, `elcoosp/cicatrix` (incremental memoized query engine) |
| `packages/aiko` & `packages/semantic-runtime` | `aiko.blood` (excluded from Techne) | `hlix-ai/bloody-agents`, `phren0logy/blood-affinity`, `phren0logy/blood-avidity` |
| `packages/wasm-runtime` | `wasm_backend.blood` | `ilyasakin/bloodywasm` (WebAssembly 1.0 & WASI Preview 1 runtime) |
| `packages/backend`, `packages/client`, `packages/orchestrations`, `packages/services` | `wasm_backend.blood` | `ryuzcorp/blade` (durable actor runtime), `elcoosp/clot`, `immannino/tofu`, `anomalyco/blood/pkg/grpc`, `pkg/otel` |
| `packages/backend/src/workspace` + `packages/backend/src/core/workspace*.ts` + storage provider integrations | `gaia_contract*.blood`, `gaia_store*.blood`, `gaia_backends*.blood`, `gaia_service*.blood`, `gaia_integrations.blood`, `gaia_tests*.blood`, `gaia_property_tests.blood` | Native Blood `GaiaService` (`gaia.v1`) with injectable `GaiaWorkspaceStore` / `InMemoryWorkingAreaStore`, strictly independent Direct Provider (Google Drive / Backblaze B2 via Pandora) vs. Hydra-managed (`kloks_blood.hydra`) backends, bidirectional sync, clone replication, explicit migration, Mycelium Alpha routing, and Techne adapter (`contract_version = 1`). |

## Verification
- Toolchain: Blood `v0.0.26`
- Commands: `python3 scripts/check_blood_architecture.py`, `blood check`, `blood lint`, `blood test`, `blood test --engine vm`, `blood test --engine vm -k "property:" --seeds 0:16`
