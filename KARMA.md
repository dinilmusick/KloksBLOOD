# Karma — Generalized Compute Execution Service (`karma.v2`)

**Karma** is the provider-independent compute execution engine for the Kloks ecosystem (`DINILMUSICK/KloksBLOOD`). Higher-level applications and services submit normalized workloads to Karma without invoking Gravity manually, managing provider credentials, or knowing provider-specific execution APIs.

---

## 1. Core Architecture & Boundaries

The ecosystem separates four independent responsibilities:

| Service | Responsibility | Module(s) |
|---|---|---|
| **Gravity** | Decides **WHERE** a workload should run (Magni scoring + YangZ routing). | `gravity.blood` |
| **Pandora** | Provides authorized provider-account access and least-privilege scoped credential grants. | `pandora_contract.blood`, `pandora_storage.blood`, `pandora_service.blood` |
| **Provider Services** | Handle actual provider APIs and infrastructure communication. | `github.blood`, `gitlab.blood`, `cloudflare.blood`, `supabase.blood`, `backblaze.blood`, `neon.blood` |
| **Karma** | Handles **HOW** computational work is validated, queued, dispatched, monitored, recovered, and persisted. | `karma.blood`, `karma_contract.blood`, `karma_storage.blood`, `karma_adapters.blood`, `karma_engine.blood` |

**Invariant:** *Gravity decides WHERE. Karma handles HOW.* Consumers submit workloads directly to `KarmaEngine`; Karma coordinates Gravity, Pandora, and the selected provider adapter internally while keeping each layer independently reusable.

---

## 2. Public Execution Contract (`karma_contract.blood`)

Consumers submit a provider-independent `WorkloadSubmission`:

- **Caller identity**: `KarmaCallerAuth { service_id, owner_id, auth_token }`
- **Workload specification**: `workload_kind` (`Code`, `Script`, `Command`, `BuildTest`, `Artifact`, `Deploy`), `runtime`, `entrypoint`, optional inline `source_code` (capped at 1 MiB), and `input_refs: Vec<KarmaDataRef>`
- **Resources & constraints**: `KarmaResourceRequirements` (`cpu_millicores`, `memory_mb`, `disk_mb`, `requires_gpu`, `repo_scoped`, `lightweight_edge`, `requires_persistent_host`), `timeout_ms`, `async_preferred`, `max_retries`
- **Configuration & secrets**: `env_vars` (plaintext secrets rejected) and `secret_refs: Vec<KarmaSecretRef>` (Pandora aliases/scopes only, never plaintext)
- **Artifacts & routing hints**: `expected_artifacts: Vec<KarmaArtifactExpectation>` and optional `KarmaRoutingConstraints` (`preferred_provider`, `preferred_family`, `preferred_account_alias`, `excluded_providers`, repository/project refs, and explicit FMRL approval + account selection)

Karma returns a normalized `KarmaExecutionResult`:

- `execution_id`, `accepted`, `status: KarmaLifecycleState`
- `routing: KarmaRoutingRecord` (preserved Gravity decision)
- `provider_ref: Option<KarmaProviderExecutionRef>` (external run ID, adapter, account alias, grant ID, reference URL)
- `exit_code`, `output_summary`, `output_refs`
- `logs: Vec<KarmaLogEntry>` (secret-redacted) and `artifacts: Vec<KarmaArtifactRecord>` (owner/SHA-256/size verified)
- `attempt_count`, structured `error_code: Option<KarmaErrorCode>`, redacted `error_message`, and lifecycle timestamps

---

## 3. Internal Execution Lifecycle & State Machine

`KarmaEngine` enforces an explicit 9-state lifecycle (`KarmaLifecycleState`):

```
Accepted -> Queued -> Preparing -> Dispatched -> Running -> Succeeded
   |          |           |            |            |         Failed
   |          |           |            |            |         Cancelled
   +----------+-----------+------------+------------+-------> TimedOut
```

- Terminal states (`Succeeded`, `Failed`, `Cancelled`, `TimedOut`) cannot transition to any other state (`KarmaLifecycleState.can_transition_to` returns `false`, yielding `KarmaErrorCode.InvalidTransition`).
- Invalid jumps (e.g., `Accepted -> Succeeded` or `Queued -> Succeeded` bypassing dispatch) are rejected.
- On `Preparing -> Queued` or `Dispatched -> Queued`, retryable transient failures and expired worker leases safely requeue within `max_retries`.

### 13-Step Execution Flow

1. Receive `WorkloadSubmission`.
2. Validate contract, size limits, secret-free `env_vars`, `secret_refs`, and hard policy boundaries.
3. Authenticate and authorize caller via `KarmaCallerPolicy`.
4. Check idempotency key (`(owner_id, idempotency_key)`) to prevent duplicate execution.
5. Filter catalog resources by health, quota, hardware fit, and policy, then invoke `GravityEngine.route(...)` internally.
6. Request a scoped, purpose-bound (`karma.execute:<execution_id>`), time-bounded `ScopedAccessGrant` from `PandoraService`.
7. Persist the `Accepted -> Queued` execution record and publish a durable `KarmaQueueEvent`.
8. Claim the event on a compatible, healthy `KarmaWorkerDescriptor` (immediately when `async_preferred == false`, or asynchronously via `worker_claim_and_execute`).
9. Resolve a narrow `PandoraSingleGrantResolver` via `PandoraService.resolver_for_grant` (never bulk vault access).
10. Dispatch through the selected provider service or external adapter (`Preparing -> Dispatched`).
11. Track progress (`poll_execution`), enforce timeouts, and collect secret-redacted logs.
12. Retrieve and verify artifacts (`verify_artifact_record`: owner match, 64-hex SHA-256 format, size cap).
13. Persist the final receipt, audit entry, and automatically revoke the Pandora grant on terminal completion or cancellation.

---

## 4. Gravity Integration

Karma reuses `kloks_blood.gravity.GravityEngine` (`MagniScorer` + `YangZRouter` + `MagniCutoff`) directly via `build_default_compute_gravity`—never duplicating Magni/YangZ algorithms inside Karma.

- Only healthy (`healthy == true`), quota-available (`available_quota > 0`), policy-compliant, hardware-compatible resources are submitted to Gravity.
- If no compatible resource passes policy and Gravity cutoff, Karma fails cleanly with `NoCompatibleResource` rather than silently falling back to an incompatible or disallowed provider.
- The resulting `KarmaRoutingRecord` (`decision_id`, `candidate_id`, `provider`, `account_alias`, `gravity_score`, `admitted_candidates`, `filtered_candidates`, `routing_mode`) is durably persisted on the execution record.

---

## 5. Pandora Integration

Karma never stores permanent provider credentials and never exposes plaintext secrets in logs, errors, or receipts:

- Calls `PandoraService.request_account_access` with `AccountSelectionCriteria.by_alias(selected.account_alias)`, purpose `karma.execute:<execution_id>`, required provider scopes, and bounded TTL (`timeout_ms + 60_000 ms`).
- Calls `PandoraService.resolver_for_grant` right before dispatch/poll to obtain a single-grant `PandoraSingleGrantResolver`, which is passed directly into KloksBLOOD provider services (`GitHubService`, `GitLabService`, `CloudflareService`, `SupabaseService`, etc.).
- Automatically calls `PandoraService.revoke_grant` upon terminal completion (`Succeeded`, `Failed`, `TimedOut`) or cancellation (`Cancelled`).
- Maps Pandora failures cleanly to `MissingAccount`, `MissingCredentialScope`, `ExpiredOrRevokedGrant`, and `UnauthorizedCaller`.

---

## 6. Provider Adapter Architecture (`karma_adapters.blood`)

Karma preserves and implements all six execution adapter families without forcing identical execution semantics across providers:

| Adapter Family | Providers | Integration Path & Semantics |
|---|---|---|
| **ATAX Remote Native** | `atax_remote`, `local_worker`, `remote_native` | `KarmaExternalAdapter` — direct native worker execution. |
| **Cloud Sandbox** | `daytona`, `e2b`, `modal`, `blaxel` | `KarmaExternalAdapter` — ephemeral sandboxed code/build execution. |
| **Non-Repository CI** | `circleci`, `semaphore`, `buildkite`, `appveyor` | `KarmaExternalAdapter` — pipeline execution without repo-host lock-in. |
| **Repository CI** | `github_actions`, `gitlab_ci`, `gitea_actions` | `GitHubService` (`dispatch_workflow`, `list_workflow_runs`, `list_artifacts`), `GitLabService` (`trigger_pipeline`, `get_pipeline_status`), and external adapter for Gitea. Restricted to `repo_scoped == true`. |
| **Edge Serverless** | `cloudflare_workers`, `supabase_edge` | `CloudflareService` (`put_worker_script`) and `SupabaseService` (`deploy_edge_function`, strictly gated on `lightweight_edge == true`). |
| **Persistent Hosting** | `render`, `fly`, `railway`, `fmrl` | `KarmaExternalAdapter` — long-lived deployments (`fmrl` requires `fmrl_explicit_approved == true` + `fmrl_account_alias`). |

**Explicit Non-Compute Provider Boundaries:**
- **`backblaze`** (`BackblazeService`): Explicitly returns `UnsupportedOperation` for compute execution; object storage belongs to Hydra. Karma exposes `verify_backblaze_artifact_metadata` for optional artifact verification.
- **`neon`** (`NeonService`): Explicitly returns `UnsupportedOperation` for general compute execution (serverless Postgres database service only).

---

## 7. Asynchronous Dispatch & Worker Execution Model

Workload acceptance (`submit_workload`) is decoupled from execution (`worker_claim_and_execute`):

- Accepting a workload persists a `KarmaExecutionRecord` and publishes a `KarmaQueueEvent` (`Pending`).
- A lightweight edge worker (e.g., Cloudflare Worker) can accept and enqueue workloads without being responsible for executing heavy compute itself.
- Capable execution workers (`KarmaWorkerDescriptor`) declare supported adapter families, providers, and `max_concurrency`, claim compatible `Pending` events with a time-bounded lease (`worker_lease_ms`), and execute them.
- `recover_stale_workers(now_ms)` detects expired `Claimed` leases (e.g., crashed workers), safely requeuing within `max_retries` or transitioning to `Failed (WorkerUnavailable)` when retries are exhausted.

---

## 8. Durable Receipts, Logs & Artifacts (`karma_storage.blood`)

- `KarmaStore` durably persists `KarmaExecutionRecord`, `KarmaLogEntry`, `KarmaArtifactRecord`, `KarmaQueueEvent`, and `KarmaAuditEntry`.
- `InMemoryKarmaStore` provides fault injection (`fail_reads`, `fail_writes`, `fail_queue`) and full JSON snapshot export/restore (`export_snapshot_json` / `from_snapshot_json`).
- `SupabaseKarmaPersistenceClient` implements the PostgREST HTTP wire contract over `HttpTransport` alongside `KARMA_SUPABASE_SCHEMA_SQL` (with PostgreSQL Row-Level Security owner isolation)—strictly for durable state persistence, never for heavy compute.
- Large artifacts are stored as durable `storage_ref` URIs (e.g., `hydra://...` or provider artifact URLs) with verified SHA-256 digests and size limits rather than embedding raw blobs in receipts.

---

## 9. Security, Policy Enforcement & Failure Recovery

- **Owner Isolation**: Cross-owner `get_execution`, `get_logs`, `get_artifacts`, `poll_execution`, and `cancel_execution` fail with `OwnerAccessDenied`.
- **Hard Provider Restrictions**:
  - **GitHub Codespaces** is categorically rejected at both resource registration and workload submission.
  - **FMRL** is never used as an automatic fallback and requires explicit `fmrl_explicit_approved == true` and `fmrl_account_alias`.
  - **Supabase** is forbidden for heavy compute (`lightweight_edge == false`).
  - **Repository CI** is restricted to `repo_scoped == true` workloads.
- **Secret Hygiene**: Plaintext secrets in `env_vars` or `secret_refs` are rejected (`PolicyViolation`); all logs, error messages, diagnostics, and audit details pass through `redact_sensitive_text`.
- **Retry & Recovery**: Only `retryable == true` transient dispatch failures and expired worker leases are retried up to `max_retries`; non-retryable failures (`PolicyViolation`, `UnauthorizedCaller`, `UnsupportedOperation`, `ExpiredOrRevokedGrant`) terminate cleanly.

---

## 10. Consumer Integration Example

A consumer (such as Techne, Ferna, Hydra, Terra, or an external service) submits a workload directly to `KarmaEngine` without manually calling Gravity or touching provider credentials:

```blood
let sub = kloks_blood.karma_contract.WorkloadSubmission {
    auth: kloks_blood.karma_contract.KarmaCallerAuth {
        service_id: "techne-orchestrator"
        owner_id: "owner-1"
        auth_token: caller_token
    }
    idempotency_key: .Some("build-pr-42")
    workload_kind: .BuildTest
    runtime: "blood"
    entrypoint: "blood-ci.yml"
    source_code: .None
    input_refs: Vec.new()
    resources: kloks_blood.karma_contract.KarmaResourceRequirements {
        cpu_millicores: 2000u64
        memory_mb: 2048u64
        disk_mb: 4096u64
        requires_gpu: false
        repo_scoped: true
        lightweight_edge: false
        requires_persistent_host: false
    }
    env_vars: Vec.new()
    secret_refs: Vec.new()
    required_provider_scopes: ["actions:write", "actions:read"]
    expected_artifacts: Vec.new()
    timeout_ms: 120000u64
    async_preferred: true
    max_retries: 2u64
    routing: kloks_blood.karma_contract.KarmaRoutingConstraints {
        preferred_provider: .None // Gravity selects the best compatible resource
        preferred_family: .None
        preferred_account_alias: .None
        excluded_providers: Vec.new()
        repo_owner: .Some("dinilmusick")
        repo_name: .Some("KloksBLOOD")
        git_ref: .Some("main")
        workflow_id: .Some("blood-ci.yml")
        project_ref: .None
        fmrl_explicit_approved: false
        fmrl_account_alias: .None
    }
}

// 1. Submit (Karma invokes Gravity + Pandora internally and enqueues)
let accepted = karma.submit_workload(sub, now_ms)?
// 2. Execution worker claims & dispatches to the selected provider service
let _ = karma.worker_claim_and_execute("worker-primary", now_ms + 50u64)?
// 3. Poll later for normalized status, redacted logs, and verified artifacts
let done = karma.poll_execution(accepted.execution_id, "owner-1", now_ms + 5000u64)?
```

---

## 11. Verification & Production Plug-In Boundaries

Run the full Blood verification suite:

```sh
blood check
blood lint
blood test --engine vm
blood test --engine vm -k "property:" --seeds 0:16
```

**Production Plug-In Boundaries:**
1. **Live HTTP Transport**: `dispatch_via_provider_service<T: HttpTransport>` and `poll_via_provider_service<T: HttpTransport>` accept any production `HttpTransport` implementation; `KloksScriptedDispatcher` is provided for deterministic testing.
2. **External Adapter Providers**: Non-core compute providers (Daytona, E2B, Modal, Blaxel, CircleCI, Semaphore, Buildkite, AppVeyor, Gitea Actions, Render, Fly.io, Railway, ATAX Remote Native) plug into `KarmaExternalAdapter` with Pandora's `PandoraSingleGrantResolver` injected per execution.
3. **Durable Persistence**: Apply `KARMA_SUPABASE_SCHEMA_SQL` in PostgreSQL/Supabase and wire `SupabaseKarmaPersistenceClient` (or a custom `KarmaStore`) for multi-worker durable state.
