# Agent Handoff — Complete Techne Workflow Service in KloksBLOOD

## Assignment

Complete the implementation in **dinilmusick/KloksBLOOD**, branch **`feat/techne-workflow-service`**, PR **[link to be added after PR creation]**.

Implement the canonical **Techne Workflow Service** in native Blood, using the ATAX Techne implementation as the behavioral and contract reference. Techne is the mature workflow engine to consolidate into KloksBLOOD. Do **not** port Aiko or add agent capabilities.

The foundation specification is in `docs/TECHNE.md`. Read it fully before changing code.

## Repository coordination

- Work only on `feat/techne-workflow-service`.
- Base is `main`. Do not rebase onto or merge the open parallel PR branches.
- Do not modify or absorb work from:
  - PR #8 / `feat/hydra-service-alignment`
  - PR #9 / `feat/indra-poseidon-services`
- Do not merge any PR. The repository owner handles merges.
- Do not edit unrelated modules.
- Preserve the repository's Blood architecture rules, especially the enforced function-size/decomposition limits and pre-compile architecture gate.
- Existing root-level service file conventions should be followed; split modules into cohesive parts and keep within the enforced <=200-substantive-line limit.

## Required source audit before coding

Inspect current `main` and the exact ATAX source files below. Also inspect current Blood service contracts and tests before defining any integration boundary.

ATAX references:
- `shared/techne-workflow-contract.mjs`
- `shared/capability-workflow-contract.mjs`
- `shared/distributed-workflow-contract.mjs`
- `tools/atax-mcp/capability-workflow-service.mjs`
- `tools/atax-mcp/distributed-workflow-dispatcher.mjs`
- `docs/techne-workflow-adapter-contract.md`

KloksBLOOD modules to inspect and integrate through their public contracts:
- Graph: `graph.blood` and related tests.
- Mycelium Alpha/Omega: `mycelium*.blood` and docs.
- Gravity: `gravity.blood`.
- Karma: `karma_contract.blood`, `karma_engine.blood`, related adapters/storage/tests.
- Pandora: `pandora_contract.blood`, `pandora_service.blood`.
- Hydra: `hydra_domain*.blood`, `hydra_adapter*.blood`, `hydra_engines*.blood`.
- Ferna: `ferna_contract.blood`, `ferna_service*.blood`, `ferna_backends.blood`.
- Terra: inspect its actual current contract and service files; do not invent a Terra adapter if no implemented contract exists.
- Indra/Poseidon: inspect current PR #9 only if a concrete adapter boundary is required; do not add agent/model-provider logic to Techne.

Reconcile exact current names, types, traits, effects, import syntax, service registration conventions, and tests. Do not assume the suggested filenames in `docs/TECHNE.md` are already implemented.

## Architecture invariants

1. **Techne owns workflow semantics**: definitions, typed graph validation, composition, nested workflows, execution lifecycle, history, checkpoints, recovery, and adapter dispatch.
2. **Gravity decides WHERE**: use its existing placement API; never implement a parallel scorer/router.
3. **Karma handles HOW**: submit provider-independent workload/chunk requests through the existing Karma service; do not call providers directly or reproduce Karma's queues, leases, retry engine, execution receipts, or provider dispatch.
4. **Pandora handles credentials**: use scoped short-lived grants through existing boundaries; never persist or expose raw secrets.
5. **Hydra handles durable artifacts**: use typed artifact references and integrity metadata; do not build a second artifact store.
6. **Mycelium handles service discovery/routing**: use Alpha for local service-instance discovery/capacity routing and respect Omega's cross-application contract. Do not create a second service registry or transport.
7. **Module adapters own domain behavior**: Techne dispatches through a formal versioned adapter registry. Initial categories are Techne, Neura, Hydra, Ferna, Terra, and Agora. Register only real supported operations; unsupported modules/operations must fail clearly.
8. **No agent framework**: no Aiko, agent directory, agent identity/alias layer, natural-language agent parser, agent intelligence/key management, or agent runtime.
9. **No ATAX runtime dependency**: KloksBLOOD remains standalone. Port behavior/contracts into Blood; do not add JavaScript/ATAX imports.
10. **No central scheduler**: durable ready-work dispatch should be claimable by workers according to capacity; the worker that admitted/created the workflow must not be the mandatory executor.

## Implementation work (complete all)

### A. Contracts and graph validation
- Define versioned workflow, node, edge, port, run, checkpoint, receipt, error, policy, and adapter contracts.
- Validate IDs, node kinds, operations, required inputs, schemas, port compatibility, edge references, fan-in merge behavior, DAG acyclicity, and all resource limits.
- Reject embedded credentials and redact secrets from persisted/returned data.
- Produce stable, actionable diagnostics.

### B. Composition and nested workflows
- Implement compose/edit/validate/save and revision-aware workflow storage.
- Support saved workflows as reusable nested nodes with typed input/output mapping and defaults.
- Pin exact child revisions in immutable run snapshots.
- Detect direct and transitive nested workflow cycles at compose, validate, save, and execute.
- Enforce maximum nesting depth and total expanded-node budget.
- Preserve caller/callee provenance and invocation trace.

### C. Execution lifecycle
- Implement deterministic topological/dataflow execution for local/reference mode.
- Implement temporary and saved workflows, append-only run history, immutable execution snapshots, node statuses, bounded checkpoints, inspect/debug, resume, rerun, and managed cancellation.
- Propagate cancellation into nested runs and adapters.
- Bound node/run time, payload sizes, fan-out, retries, and total execution budget.
- Never retry non-idempotent side effects without an explicit safe policy.

### D. Distributed execution
- Implement graph chunk decomposition preserving dependencies and dataflow.
- Persist dispatch intent/outbox records before dispatch.
- Add stable logical and attempt idempotency keys, leases, fencing/ownership tokens, bounded attempts, structured receipts, and crash/lease recovery.
- Use Gravity for placement and Karma for execution.
- Ensure duplicate events and stale/late receipts cannot apply a chunk twice.
- Keep the worker that creates/adopts a workflow independent from the worker that executes its chunks.
- Do not build a new scheduler or worker transport.

### E. Adapter registry and service integrations
- Implement a versioned registry with register, unregister, discover, resolve, validate, and execute.
- Declare node kinds, operations, typed ports, adapter version, cancellation support, and confirmation requirements.
- Implement Techne built-in nodes and adapters for modules only where real public contracts exist.
- Integrate existing module services through their public contracts; do not duplicate domain logic.
- Add negative tests for unknown categories, unsupported operations, and incompatible ports.

### F. Persistence and security
- Define WorkflowStore and WorkflowDispatchStore traits.
- Provide deterministic in-memory implementations for tests.
- Add durable persistence adapter and schema/RLS documentation consistent with KloksBLOOD Supabase conventions; keep core independent of Supabase.
- Enforce owner/tenant isolation, optimistic revision checks, immutable run snapshots, bounded checkpoints, redaction, and authorization at execution time.
- Treat credentials as references/grants, never raw values.

### G. Documentation, exports, and integration
- Add/update `TECHNE.md`, README module listing, and PARITY.md.
- Export the public service/contract entrypoints using repository conventions.
- Add integration tests with Gravity, Karma, Pandora, Mycelium, and available module adapters.
- Document precisely what is implemented, what is mocked, and what requires a host runtime.

## Required acceptance tests

At minimum, cover:
- Valid and invalid workflow definitions.
- DAG ordering and direct cycles.
- Typed port compatibility and schema validation.
- Fan-in merge strategies.
- Missing node/edge and unsupported operation failures.
- Nested workflow input/output mappings, defaults, pinned revisions, transitive cycles, depth and expansion limits.
- Immutable run snapshot and revision conflicts.
- Deterministic execution, failure propagation, inspect/history.
- Checkpoint, resume, rerun, cancel and cancellation propagation.
- Temporary workflow expiry.
- Secret rejection/redaction and owner isolation.
- Chunk decomposition, idempotency, duplicate dispatch, leases, fencing, retry bounds, stale receipt, crash recovery.
- Adapter registration/discovery/dispatch and cross-service composition.
- Property tests for DAG, lifecycle transitions, idempotency, and state-machine invariants where supported.

## Verification — mandatory

Run and report actual outputs for:
```sh
python3 scripts/check_blood_architecture.py
blood check
blood lint
blood test --engine vm
```

Also run the exact CI-defined native, property, and effect-audit gates. Fix all failures. Do not claim a test or CI run passed unless it actually ran and passed.

## Delivery

- Commit the complete implementation to `feat/techne-workflow-service`.
- Keep commits coherent and scoped.
- Update docs and README/PARITY.
- Open/update the PR as a ready-for-review or draft PR according to actual completion; do not merge.
- PR description must include architecture summary, source parity matrix, integration boundaries, tests run with results, and any honestly stated runtime limitations.
- At completion, provide a concise handoff with changed files, commit SHA, PR URL, test evidence, remaining gaps, and confirmation that PR #8/#9 were untouched.
