# KloksBLOOD

Native **Blood** (`.blood`) variant of the Skipo **Kloks** renderer-neutral service library (`Gut -> Krnl -> Frnl -> Kloks -> Floks -> Skipo`).

## Modules

- `kloks_blood.clock` — Deterministic `ClockService` (BPM tempo, PPQ resolution, time signatures, `CatchUp`/`Skip` missed-tick policy, monotonic `poll(now_ms)`).
- `kloks_blood.midi` — MIDI 1.0 0-based wire codec (`NoteOn`, `NoteOff`, `ControlChange`, `ProgramChange`) and 1-based legacy channel adapter.
- `kloks_blood.osc` — OSC 1.0 4-byte aligned binary string framing and address pattern wildcard matcher (`*`, `?`).
- `kloks_blood.graph` — Directed acyclic graph (DAG) with cycle rejection and topological sort.
- `kloks_blood.mycelium`, `kloks_blood.mycelium_contract` — **Mycelium Alpha** in-memory service network: Fiber service discovery and least-loaded instance routing, Pod/instance registration and readiness, capacity-aware routing, and in-flight reservation/release. Host runtime adapters own actual process/thread lifecycle. See `MYCELIUM.md` and `MYCELIUM-OMEGA.md` for the Alpha/Omega architecture and cross-application bridge contract.
- `kloks_blood.gravity` — **Gravity Engine** (`MagniScorer` schema-driven normalized scoring + cutoff admission and `YangZRouter` 5-mode routing with epsilon/softmax normalization and exponential backoff).
- `kloks_blood.klev` — **Klev Engine** pure, entity-agnostic cleaving/partitioning (`symmetric`, `non_symmetric` `Any`/`All`, priority-ordered tag rules, overshoot fallback policies, and binary byte slicing).
- `kloks_blood.karma`, `kloks_blood.karma_contract`, `kloks_blood.karma_storage`, `kloks_blood.karma_adapters`, `kloks_blood.karma_engine` — **Karma Generalized Compute Execution Service (`karma.v2` / `karma.v1` compatible)**: provider-independent workload execution orchestrating internal Gravity resource placement, Pandora scoped credential grants, real provider service dispatch (`GitHubService`, `GitLabService`, `CloudflareService`, `SupabaseService`, plus explicit non-compute boundaries for `BackblazeService` and `NeonService`), all six adapter families (`AtaxRemoteNative`, `CloudSandbox`, `NonRepoCi`, `RepoHostedCi`, `EdgeServerless`, `PersistentHosting`), asynchronous worker queue & lease recovery, strict lifecycle transitions, durable receipts/logs/artifacts (with Supabase PostgREST adapter + RLS schema), secret redaction, and hard policy enforcement. See `KARMA.md`.
- `kloks_blood.ferna_contract`, `kloks_blood.ferna_storage`, `kloks_blood.ferna_backends`, `kloks_blood.ferna_service` — **Ferna Independent Coding & Development Service (`ferna.v1`)**: standalone, provider-independent software development engine managing projects, repositories (via Pandora + `GitHubService` / `GitLabService`), development environments / Furnaces (extensible backends for ATAX Remote, Daytona, E2B, and persistent Terra handoff), changeset-tracked coding operations with optimistic conflict detection, Karma-delegated build/test/lint/static-analysis execution (never invoking Gravity directly), structured debugging and re-execution, Hydra-referenced packaging with SHA-256 integrity verification, durable task lifecycle with Supabase RLS schema, strict owner isolation, secret redaction, and a typed Techne workflow node boundary. See `FERNA.md`.
- `kloks_blood.hydra`, `kloks_blood.hydra_adapter`, `kloks_blood.hydra_engines` — **Hydra Storage Architecture (Folder → Head → Shard)**: provider-agnostic logical Folders, multi-Shard Heads with strict Main Head authority (`MAIN HEAD -> SECONDARY HEADS`), `HeadStorageAdapter` trait boundary, Integrity Engine (version comparison & deterministic `fnv1a64:` checksum verification), Synchronization Engine (on-demand/scheduled sync, failure isolation, interrupted-checkpoint recovery), and Diversification Engine (same-provider-family / different-account warnings and owner-authorized new-provider recommendations). See `HYDRA-MIGRATION.md`.
- `kloks_blood.hydrive` — Deprecated temporary compatibility adapter (`COMPAT_REMOVAL_VERSION = "0.4.0"`) delegating to `kloks_blood.hydra.HydraStore` without legacy mirror-parity invariants.
- `kloks_blood.provider_contract`, `kloks_blood.provider_http` — **Provider Integration Foundation**: shared `ProviderService` contract, Pandora-compatible `PandoraCredentialResolver` boundary (multi-account, scoped grants, expiration/revocation, secret redaction), and reusable `ProviderClient<T, P>` HTTP stack (auth injection, retries, rate limits, pagination, tracing, `MockHttpTransport`).
- `kloks_blood.github`, `kloks_blood.gitlab`, `kloks_blood.backblaze`, `kloks_blood.cloudflare`, `kloks_blood.neon`, `kloks_blood.supabase` — **First Six Standardized Provider Integration Services**: independently reusable Blood services for GitHub, GitLab, Backblaze B2, Cloudflare (Workers, R2, KV, Zones/DNS), Neon (Management API vs. Direct Postgres Wire), and Supabase (Management API vs. Direct DB/Storage/Data API). See `PROVIDERS.md`.
- `kloks_blood.pandora_contract`, `kloks_blood.pandora_storage`, `kloks_blood.pandora_service` — **Pandora (`pandora.v1`)**: Standalone Account Registry, Secure Credential Vault (AAD-bound encrypted envelopes with decoupled `KeyManagementService` and canonical Supabase RLS schema), and Account Access Broker (service authentication, least-privilege scoped grants, expiry/revocation, idempotency, secret redaction, and verification across all six provider services). Replaces legacy SRKL. See `PANDORA.md`.

## Verification

```sh
blood check
blood lint
blood test
# Or without Clang:
blood test --engine vm
```
