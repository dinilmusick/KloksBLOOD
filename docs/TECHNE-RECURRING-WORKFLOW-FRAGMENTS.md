# Techne Recurring Workflow Fragment Discovery

## Status

PR foundation / implementation handoff. This feature extends the existing `kloks_blood.techne_service` and its canonical `techne.v1` contracts. It is not a separate orchestrator, agent framework, or independent service.

## Objective

Techne should learn reusable workflow fragments from a rolling 30-day window of actual workflow executions. It must identify recurring connected subgraphs across different workflows, preserve them as reusable, typed workflow templates, and make them discoverable during workflow composition and through the canonical workflow/MCP contract.

Example:

- Workflow A: Search -> Analyse -> Summarise -> Notify
- Workflow B: Search -> Analyse -> Summarise -> Store
- Workflow C: Search -> Analyse -> Summarise -> Publish

The common Search -> Analyse -> Summarise subgraph is a candidate reusable fragment. Runtime inputs and output destinations should not create false structural differences.

## Architectural placement and boundaries

- **Techne owns** execution-history projection, graph normalization, structural fragment mining, fragment lifecycle, fragment registry, retrieval, and reuse during composition.
- **Indra assists** with names, descriptions, intent classes, tags, synonyms, and semantic search metadata. Indra must not decide structural identity or merge graph identities.
- **Existing module adapters remain authoritative** for capability behavior and typed ports. Fragment reuse must resolve against the registered adapter/capability contracts.
- **Existing persistence abstractions remain authoritative.** Extend the appropriate Techne store interfaces and host persistence adapters after auditing their current implementations. Do not introduce a second persistence system or make the pure Blood core depend on Supabase.
- **Cloud and Remote are consumers of the same Techne contract.** Cloud may distribute eligible execution chunks through existing Klev/Mycelium/Karma/Gravity paths; each Remote host must execute the same saved fragment/workflow contract locally. Do not fork the workflow semantics per platform.

## Data and discovery model

### Execution evidence

Use immutable workflow run snapshots and node summaries already represented by Techne run contracts. A run is eligible for the rolling window when its terminal timestamp is within the preceding 30 days. Count one run at most once toward a fragment's support, even if the same motif appears more than once in that run.

The implementation must first verify that the current durable host stores preserve enough graph/revision information to reconstruct each executed graph. If they do not, add a bounded, redacted execution-graph projection at the existing run persistence boundary. Do not reconstruct historical graphs from mutable current workflow definitions.

Retain:
- workflow/run/revision identity and owner/tenant scope;
- node category, kind, operation, relevant adapter/capability version;
- typed input/output port declarations and edge/port mappings;
- execution timestamps and per-node/run outcome;
- source provenance needed to trace each discovered fragment.

Never retain raw credentials, secrets, or run-specific private payloads as fragment identity or metadata. Normalize away runtime values while preserving behaviorally meaningful configuration.

### Structural identity

Represent each workflow snapshot as a directed, typed graph. A node label includes category, kind, operation, adapter/capability identity and behavior-relevant configuration. An edge label includes source/target ports, mapping semantics and merge strategy. Normalize volatile values, generated IDs and runtime data.

Use a deterministic canonical graph representation/signature as a fast candidate key, followed by exact typed directed graph-isomorphism verification. Structural identity must not depend on AI-generated text, node display names, runtime values, or incidental IDs.

Mine bounded connected subgraphs using a deterministic, resource-bounded frequent-subgraph approach. Respect Techne's current graph limits and impose explicit candidate-size, enumeration and execution budgets. Avoid unbounded all-subgraph enumeration. Prefer closed/maximal frequent patterns to reduce redundant storage, but retain smaller motifs when they have independent reuse value or meaningful boundary contracts.

### Candidate evidence and ranking

For each fragment, calculate at least:
- distinct execution support in the rolling 30-day window;
- support ratio against eligible runs in the same owner/tenant scope;
- distinct workflow and intent-class diversity;
- successful, failed, blocked and partial occurrence counts;
- success ratio with the denominator stated explicitly;
- recency-weighted support;
- last observed time and source workflow/run provenance.

Make minimum support, graph-size and diversity thresholds explicit and configurable. Do not silently promote a one-off subgraph as a recurring fragment. Failed executions remain useful evidence but must not be represented as successful reuse.

Use the statistics to rank candidates; keep ranking separate from canonical identity. Document the scoring formula and deterministic tie-breaking.

### Reusable fragment definition

A fragment is a typed workflow template, not a copied execution. It contains:
- stable fragment ID and canonical structural signature;
- versioned graph template with normalized node/edge structure;
- explicit external input/output boundary ports and schemas;
- required capability/adapter versions and compatibility constraints;
- metadata (name, description, intent classes, tags, synonyms);
- rolling-window statistics and provenance;
- lifecycle state (candidate, active, stale/deprecated) and immutable revision history.

A discovered fragment must be instantiable into a normal Techne workflow graph with explicit input/output mappings. Never inject captured run values or secrets. Existing saved workflow revisions and executions must remain unchanged when a fragment is revised.

## Pipeline

```mermaid
flowchart TD
  A[Completed workflow run snapshots] --> B[30-day scoped history projection]
  B --> C[Typed graph normalization]
  C --> D[Canonical signature and exact match]
  D --> E[Bounded frequent connected-subgraph mining]
  E --> F[Support, diversity, outcome and recency analysis]
  F --> G[Candidate registry]
  G --> H[Indra metadata enrichment]
  H --> I[Validated versioned fragment registry]
  I --> J[Techne composition and fragment retrieval]
  J --> K[Normal workflow validation and execution]
```

A rolling-window reconciliation must expire evidence outside 30 days. Prefer incremental updates on terminal run persistence plus a deterministic reconciliation path that can rebuild aggregates from retained eligible run snapshots. Duplicate events and retries must be idempotent.

## Techne integration

Extend the existing Techne service facade and canonical operation/adapter registration using repository naming and contract conventions. Expected internal operations include discovery, search, inspect, statistics and instantiation/consolidation. Do not automatically expose a proliferation of independent public MCP endpoints: clients should continue to express intent through the canonical workflow-first interface, and fragment operations should be invocable as Techne workflow capabilities where appropriate.

Composition should consult active, scope-authorized fragments before rebuilding an equivalent sequence from individual capabilities. Reuse must validate boundary schemas, capability versions, authorization, side-effect policy, and current adapter availability. A stale or incompatible fragment must be rejected or marked for refresh, never silently executed.

## Security and tenancy

Mine and retrieve within the caller's authorized owner/tenant scope. Never expose another owner's private workflow topology, metadata, run counts, or provenance. Cross-owner/shared fragments require an explicit sharing policy and must be built only from safe structural metadata. Apply existing Techne authorization and secret-redaction rules to all new read/write paths.

## Visual density model

The user's transparent-overlay analogy can be represented as an optional graph-density projection: overlay normalized workflow graphs and weight nodes/edges by distinct-run support. Dense regions help explore likely motifs. This visualization is explanatory only; typed graph structure and exact matching remain the authority for fragment identity and consolidation.

## Implementation sequence

1. Audit current Techne graph, run/history, store, Indra, composition and adapter contracts. Confirm the actual durable 30-day history source and host persistence adapters.
2. Add normalized graph projection and deterministic canonical identity with focused tests.
3. Implement bounded connected-subgraph mining, rolling-window support/outcome aggregation, and deterministic ranking.
4. Add versioned fragment contracts, store interfaces/adapters, provenance and lifecycle.
5. Add Indra metadata enrichment behind a typed port; validate and persist metadata separately from structural identity.
6. Integrate retrieval/instantiation into Techne composition and canonical operation discovery.
7. Integrate and verify Ataverse Core, then Cloud and every Remote host using the shared contract. Preserve local Remote execution and Cloud distributed execution semantics.
8. Complete cross-platform CI, compatibility verification and end-to-end tests before merging the coordinated PR set.

## Acceptance criteria

- Identical typed connected subgraphs across distinct workflow runs produce one stable fragment identity.
- Different topology, port mapping, merge semantics, or behavior-relevant configuration never collapse into one identity.
- Runtime values and generated IDs do not split otherwise identical structures.
- Support is distinct-run based, tenant-scoped, rolling 30 days, idempotent, and correctly expires old evidence.
- Success/failure/blocked outcomes and denominators are accurate.
- Fragment instantiation creates an ordinary valid Techne graph with explicit typed boundaries.
- No secrets or captured run payloads enter fragment templates, metadata, logs, or search results.
- Indra enrichment cannot alter canonical structural identity.
- Capability/adapter version drift is detected and safely handled.
- Existing workflow definitions, revisions, nested workflow cycle prevention, dispatch and execution behavior remain compatible.
- Deterministic tests cover graph isomorphism, mining bounds, thresholds, window rollover, concurrency/idempotency, privacy isolation, and reuse.
- Blood CI passes on the canonical toolchain and on the dedicated compatibility toolchain required by the affected Linux Remote machine.

## Linux Blood compatibility requirement

The Linux Remote machine has an observed incompatibility with the current Blood format/toolchain. The implementation agent is explicitly authorized and required to establish a dedicated, reproducible Blood compatibility build/version for that machine. First inspect and record the machine's actual OS, architecture, libc/runtime constraints, installed Blood version, and exact failing command/output. Then select or build the appropriate compatible Blood compiler/runtime release, pin it, and add a separate CI/build/test target and documented install path. Do not guess the machine profile, silently downgrade the canonical toolchain, or weaken the main CI gate. Verify both the canonical toolchain and the dedicated Linux compatibility target.

## Coordination

This PR is intentionally scoped to the KloksBLOOD Techne service. The integration agent must coordinate it with the currently open Indra intent-composer PR and the Ataverse Core/Cloud/Remote integration PRs, then merge the dependency chain in order. Do not merge a dependent app integration before the shared Core contract and Techne implementation are available.
