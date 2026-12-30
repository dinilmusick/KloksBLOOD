# Techne Workflow Service (KloksBLOOD)

## Purpose

Implement **Techne** as KloksBLOOD's canonical, standalone workflow definition, validation, composition, persistence, execution, and recovery service. This is a native Blood implementation of the mature ATAX Techne workflow architecture.

Techne is the workflow engine. It is not an agent framework. Do not port Aiko's agent directory, agent identities, natural-language agent invocation, agent intelligence/key management, or agent runtime into this service. Those concerns remain outside this PR.

The public service must be reusable by ATAX and other applications without depending on ATAX.

## Ownership and boundaries

- **Techne** owns workflow contracts, typed graph validation, workflow composition, nested workflow invocation, execution lifecycle, persistence contracts, checkpoints, run history, cancellation, retries, and workflow-node adapter dispatch.
- **Mycelium Alpha** provides local service discovery and capacity-aware service-instance routing. Techne may use it to locate a registered executor, but must not duplicate its registry or routing implementation.
- **Mycelium Omega** remains the cross-application bridge contract. Do not build a second network/transport stack inside Techne.
- **Gravity** selects compute placement. Techne must not reimplement placement scoring or routing.
- **Karma** delivers and executes provider-independent workloads. Techne must not call provider APIs directly or duplicate Karma's lifecycle, leases, worker queue, receipts, or recovery.
- **Pandora** supplies scoped, short-lived credentials when an adapter needs provider access. Techne must not store raw credentials.
- **Hydra** owns durable artifact/storage references. Workflow payloads should carry bounded values or Hydra references, not duplicate artifact storage.
- Existing module services (Ferna, Hydra, Terra, Indra/Poseidon, providers) expose typed workflow-node adapters. Techne invokes adapters through a registry; it does not absorb their domain logic.

## Canonical public model

Use versioned, explicit Blood contracts. Names below are conceptual until reconciled with the existing Blood naming conventions:

- `WorkflowDefinition`: workflow ID, owner/scope, revision, metadata, typed inputs/outputs, nodes, edges, and policy.
- `WorkflowNode`: stable node ID, category, kind, operation, configuration, typed input/output ports, and bounded execution settings.
- `WorkflowEdge`: source/target node and port identifiers, optional field mapping, and explicit merge semantics.
- `WorkflowRun`: immutable definition/revision snapshot, principal/owner, status, timestamps, node summaries, output summary, and failure details.
- `WorkflowCheckpoint`: bounded, redacted resume state tied to run, node, and definition revision.
- `WorkflowReceipt`: structured terminal/intermediate result with status, output/artifact references, evidence, and provenance.
- `WorkflowNodeAdapter`: versioned adapter registration declaring category, node kinds, operations, port specifications, validation, and execution.
- `WorkflowStore` / `WorkflowDispatchStore`: persistence interfaces with in-memory reference implementations and durable adapter boundaries.

Use typed schemas and explicit compatibility rules. Never silently coerce incompatible ports or overwrite fan-in values without a declared merge strategy.

## Required capabilities

1. **Graph contracts and validation**
   - Validate definition shape, unique IDs, node kinds, supported operations, port schemas, required values, edge references, and source/target compatibility.
   - Reject direct graph cycles and report actionable diagnostics.
   - Enforce node, edge, fan-out, payload, execution-time, and nested-depth limits.
   - Reject embedded credentials; redact secret-bearing fields from outputs, receipts, logs, and checkpoints.

2. **Composition and reusable workflows**
   - Support draft/compose/edit/validate/save operations.
   - Support saved workflows as first-class nested workflow nodes.
   - Map parent inputs to child inputs and child outputs back to parent outputs with typed mappings and defaults.
   - Pin child revisions in execution snapshots.
   - Detect direct and transitive dependency cycles across the full workflow dependency graph at compose, validate, save, and execute time.
   - Enforce maximum nested depth and total expanded-node budgets.
   - Preserve caller/callee provenance and invocation traces.

3. **Execution lifecycle**
   - Support temporary and saved workflows, immutable run snapshots, append-only run history, node-level status, structured failures, and inspect/debug.
   - Support queued, running, completed, failed, blocked, cancelled, and expired states as appropriate.
   - Provide managed cancel, rerun, resume, and checkpoint operations.
   - Cancellation must propagate through nested workflows and adapter execution.
   - Retries must be bounded, policy-aware, and idempotent; do not retry non-idempotent side effects without an explicit safe policy.
   - Temporary workflow retention/expiry must be explicit and deterministic.

4. **Distributed execution**
   - Decompose eligible graphs into bounded execution chunks while preserving dependency/dataflow semantics.
   - Persist dispatch intent before dispatch; use durable outbox/event records.
   - Use stable idempotency keys, leases, fencing/ownership tokens, bounded attempts, and structured execution receipts.
   - Delegate placement to Gravity and workload delivery/execution to Karma.
   - Permit other workers to claim ready chunks according to provider capacity. A workflow-creating worker must not become a mandatory single-worker executor.
   - Handle stale leases, duplicate events, worker loss, retries, cancellation, and late receipts without double-applying side effects.
   - Keep local deterministic execution as a test/reference path, not a competing production scheduler.

5. **Module adapter registry**
   - Define a versioned registry with register/unregister/discover/resolve operations.
   - Initial categories: `techne`, `neura`, `hydra`, `ferna`, `terra`, and `agora`.
   - Techne built-ins include capability operations, nested workflow invocation, and control/data nodes.
   - Other modules own their node implementations and register adapters. Do not hardcode their domain logic into Techne.
   - Each adapter declares supported kinds/operations, typed ports, validation, execution, cancellation behavior, and side-effect confirmation requirements.

6. **Persistence**
   - Define durable storage interfaces for workflow definitions/revisions, runs, checkpoints, history, dispatch/outbox records, and receipts.
   - Provide deterministic in-memory implementations for tests.
   - Add Supabase persistence only through a clearly isolated adapter with schema/RLS documentation and owner/tenant isolation. Do not make Supabase a hard dependency of the pure workflow core.
   - Persist immutable snapshots and enforce optimistic revision/conflict checks.

## Implementation strategy

Port behavior and invariants from ATAX, not JavaScript source line-for-line. Translate the contracts into idiomatic Blood and use native Blood types, traits, effects, error handling, and test facilities.

Use ATAX as the behavioral reference:
- `shared/techne-workflow-contract.mjs`
- `shared/capability-workflow-contract.mjs`
- `shared/distributed-workflow-contract.mjs`
- `tools/atax-mcp/capability-workflow-service.mjs`
- `tools/atax-mcp/distributed-workflow-dispatcher.mjs`
- `docs/techne-workflow-adapter-contract.md`

Before implementing each behavior, inspect the current source and tests in ATAX and the existing KloksBLOOD contracts for Gravity, Karma, Pandora, Hydra, Mycelium, Ferna, and Terra. Do not infer a contract from a filename alone.

## Suggested module layout

Follow the repository's established root-level, <=200-substantive-line Blood file convention and split larger modules into cohesive parts:

- `techne_contract.blood` and numbered parts: public versioned data contracts, enums, limits, errors.
- `techne_graph.blood` and parts: graph normalization, validation, topological planning, typed port compatibility.
- `techne_workflow_store.blood` and parts: workflow/revision/run/checkpoint persistence traits and in-memory store.
- `techne_adapter_registry.blood` and parts: module adapter registration, discovery, validation, dispatch.
- `techne_composition.blood` and parts: workflow composition, typed mappings, nested workflow expansion and cycle detection.
- `techne_execution.blood` and parts: deterministic execution engine and lifecycle.
- `techne_dispatch.blood` and parts: chunking, durable dispatch/outbox, idempotency, lease/fencing and receipts, integrated through Gravity/Karma contracts.
- `techne_service.blood` and parts: authenticated public service facade.
- `techne_tests.blood` and split test files; property tests where the repository's test conventions support them.

This is a proposed decomposition, not permission to create empty placeholder modules. Adjust after inspecting existing conventions and line-count constraints.

## Required tests and acceptance

- Contract round-trip/normalization and malformed-input tests.
- Typed port compatibility, required input, fan-in merge, unknown operation, and unsupported adapter tests.
- DAG ordering, missing-node/edge, direct cycle, transitive nested cycle, pinned revision, depth, and expanded-node-limit tests.
- Deterministic node dataflow and structured failure propagation tests.
- Save/edit/revision conflict, immutable run snapshot, history, checkpoint, resume, cancel, rerun, and expiry tests.
- Secret detection/redaction and owner/tenant isolation tests.
- Duplicate dispatch, idempotency, lease expiry, fencing-token rejection, retry bounds, stale/late receipt, worker-loss recovery, and cancellation propagation tests.
- Adapter contract tests for each registered category, using mocks where external systems are involved.
- End-to-end integration tests proving a workflow can compose nodes from multiple existing KloksBLOOD services without bypassing their service boundaries.
- Run the repository's required gates: `python3 scripts/check_blood_architecture.py`, `blood check`, `blood lint`, `blood test --engine vm`, and the CI-defined native/property/effect checks. Report actual results; never claim an unrun gate passed.

## Non-goals

- Do not add Aiko/agent orchestration capabilities.
- Do not create a new provider API client, compute scheduler, credential vault, artifact store, graph editor, or transport protocol.
- Do not duplicate Gravity, Karma, Pandora, Hydra, or Mycelium responsibilities.
- Do not add ATAX runtime dependencies to KloksBLOOD.
- Do not change unrelated services or merge the parallel Hydra/Indra/Poseidon work into this branch.

## Completion standard

The PR is complete only when the native Blood service is implemented, documented, tested, integrated with existing service contracts, and all required CI gates pass. A documentation-only foundation is not the completed service.

---

## Implemented Native Blood Architecture (`techne.v1`)

All Techne modules follow KloksBLOOD's root-level `<=200`-line file decomposition and pure zero-host-effect (`0 needs {}`) architecture:

- `techne_contract.blood`, `techne_contract_p2.blood`, `techne_contract_p3.blood`, `techne_contract_p4.blood`: Versioned `techne.v1` contracts, typed ports/mappings, fan-in merge strategies (`Reject`, `CollectList`, `MergeLastWins`, `MergeFirstWins`), placement/dispatch/outbox enums, caller auth/policy, credential & Hydra artifact references, runs/checkpoints/receipts/history, and secret detection/redaction helpers.
- `techne_graph.blood`, `techne_graph_p2.blood`: Node normalization, port compatibility & runtime type checking, DAG cycle rejection via `kloks_blood.graph.Dag`, fan-out/size/secret validation, and deterministic topological ordering.
- `techne_adapter_registry.blood`, `techne_adapter_registry_p2.blood`, `techne_adapter_registry_p3.blood`: Formal versioned adapter registry (`contractVersion = 1`) with `register`, `unregister`, `discover_by_category`, and `resolve`, pre-registering canonical built-in `techne.builtin.v1`, `ferna.furnace.v1` (`ferna_furnace`), and `hydra.drive.v1` (`hydra_drive`) adapters, plus Pandora `ScopedAccessGrant` verification (`verify_pandora_grant_for_node`) and `BuiltinTechneExecutor`.
- `techne_store.blood`, `techne_store_p2.blood`, `techne_store_p3.blood`, `techne_store_p4.blood`: `WorkflowStore` trait, `InMemoryWorkflowStore` (optimistic revision conflict detection, immutable revision archive, append-only history, bounded redacted checkpoints, temporary workflow expiry cleanup), and `SupabaseTechnePersistenceClient<T: HttpTransport>` isolated PostgREST persistence adapter.
- `techne_composition.blood`, `techne_composition_p2.blood`: Workflow editing (`add_node`, `update_node`, `remove_node`, `add_edge`, `remove_edge`, `promote_temporary_to_saved`), transitive nested-workflow cycle detection (A → B → A / deep chains), nesting depth & expanded-node budget enforcement, and child revision pinning.
- `techne_execution.blood`, `techne_execution_p2.blood`, `techne_execution_p3.blood`, `techne_execution_p4.blood`, `techne_execution_p5.blood`: Deterministic topological execution, node-to-node dataflow with explicit fan-in merge strategies, typed input/output port mappings, bounded redacted checkpoints, bounded retry guard (blocking retries on non-idempotent side effects), inspection views, resume from checkpoint, rerun pinned revision, and cancellation with nested child run propagation.
- `techne_dispatch.blood`, `techne_dispatch_p2.blood`, `techne_dispatch_p3.blood`, `techne_dispatch_p4.blood`, `techne_dispatch_p5.blood`: Distributed chunk decomposition, `WorkflowDispatchStore` trait + `InMemoryWorkflowDispatchStore`, Gravity placement scoring (`kloks_blood.karma_engine.build_default_compute_gravity` + `GravityEngine.route`), Karma workload envelope construction & validation (`validate_workload_submission`), durable outbox-before-dispatch, logical & attempt idempotency keys, worker-independent lease claim/renewal, monotonic fencing tokens, stale/late receipt rejection, stale-lease/worker-loss recovery, and distributed cancellation propagation.
- `techne_mycelium.blood`: Mycelium Alpha pod/service/instance registration and routing for `techne.v1`.
- `techne_service.blood`, `techne_service_p2.blood`: Public `TechneService<S, D, E>` facade enforcing caller service authentication, owner/tenant isolation, validation, execution, inspection, distributed dispatch, cancellation, and temporary workflow cleanup.
- `techne_tests.blood`, `techne_tests_p2.blood`, `techne_tests_p3.blood`, `techne_tests_p4.blood`, `techne_property_tests.blood`: Unit, integration, and `std.Tape` property-based test suites.

### Canonical Supabase Persistence & RLS Schema

```sql
create table if not exists public.techne_workflows (
  workflow_id text not null,
  owner_id text not null,
  revision bigint not null,
  payload_json jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (workflow_id, revision)
);
alter table public.techne_workflows enable row level security;
create policy techne_workflows_owner_isolation on public.techne_workflows
  using (owner_id = auth.uid()::text)
  with check (owner_id = auth.uid()::text);

create table if not exists public.techne_runs (
  run_id text primary key,
  workflow_id text not null,
  owner_id text not null,
  status text not null,
  payload_json jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.techne_runs enable row level security;
create policy techne_runs_owner_isolation on public.techne_runs
  using (owner_id = auth.uid()::text)
  with check (owner_id = auth.uid()::text);
```

### Host-Runtime & Verification Boundaries

- **Pure Blood Core (`0 needs {}`)**: All Techne modules are deterministic and effect-free; wall-clock timestamps (`now_ms`), storage (`WorkflowStore`, `WorkflowDispatchStore`), HTTP transport (`HttpTransport`), and node executors (`WorkflowNodeExecutor`) are injected through traits so host runtimes own actual sockets, timers, and OS processes.
- **No Aiko / Agent Framework**: No agent identity, natural-language agent invocation, or agent runtime is included.
- **Local Native Backend Note**: Native `blood test` requires `clang`/`lld` on the host. When `clang` is unavailable, full behavioral and 16-seed property verification runs on `blood test --engine vm`, while GitHub Actions CI executes both native and VM suites.

### First-Class Indra Workflow Node (`indra.inference.v1` / `indra.v1`)

Techne integrates with **Indra (`indra.v1`)** as a first-class workflow node without duplicating any model catalogue, intelligence scoring, provider registry, provider routing, or agent runtime inside Techne:

- **Adapter Identity**: Category `ModuleCategory.Indra` (`"indra"`), node kind `"indra"`, adapter ID `"indra.inference.v1"`, operations `infer`, `reason`, `generate`, `classify`, `extract`, `decide` (registered in `register_default_kloks_adapters`).
- **Typed Input & Upstream Dataflow (`techne_indra.blood`, `techne_indra_p2.blood`)**: `IndraNodeInputSpec` merges upstream node outputs (`prompt`, `system_prompt`, `context`, `input_data`, `max_tokens`) and Indra controls (`RankingProfile`, `IndraOperationClass`, `IntelligenceRequirement`, `allow_cloud`, `allow_local`, `preferred_provider_id`, `allow_fallback`, `stream`, `account_alias`, `timeout_ms`, and `StructuredOutputSchema`). Raw secrets/keys in node config fail immediately with `TechneErrorCode.SecretViolation`.
- **Structured Output Enforcement**: `StructuredOutputSchema` is passed through Indra (`IndraService.infer_structured_with_transport`) into concrete provider JSON Schema request payloads (`generationConfig.responseSchema` for Gemini, `response_format.json_schema` for OpenAI/Groq/OpenRouter, schema-constrained system instructions for Anthropic) and validated deterministically against the declared schema both inside Indra and at the Techne boundary (`validate_structured_json_against_schema`). Malformed or non-conforming output fails with typed `TechneErrorCode.InvalidStructuredOutput` and never propagates downstream.
- **Typed Output Ports (`techne_indra_p3.blood`)**: `IndraAwareTechneExecutor<R, T, Inner>` delegates `"indra"` nodes to `IndraService.infer_structured_with_transport` and forwards all other nodes to `Inner`. Emits redacted `output_text`, `structured_output`, flattened `<field>` and `structured.<field>` ports, `model_id`, `provider_id`, `instance_id`, `request_id`, `execution_status`, `ranking_summary`, and privacy-safe `observability_summary`.
- **Mock vs. Real Provider Verification**: All unit, integration, and property tests verify full HTTP request/response envelopes, schema validation, Pandora scoped grants, retry/timeout handling, and secret redaction via `MockIndraHttpTransport` and `MockPandoraResolver`. Live cloud/Poseidon network inference requires a host-runtime `HttpTransport` implementation and live Pandora credentials (not present in sandbox CI).
