# Christos Brain Service (christos.v1)

## Purpose

Christos is the standalone, reusable Brain and semantic-space service extracted from ATAX. It provides the canonical Brain model and operations that ATAX currently exposes through its Brain, Working Brain, Vision/Goal and semantic-domain facilities. Multiple applications must be able to use the same service without importing ATAX or depending on ATAX runtime state.

Christos owns **what a Brain is, how Brain state is stored and composed, and how Vision/Goal knowledge is represented**. Techne owns **how workflows are defined and executed**. Christos delegates Goal workflow execution to Techne; it must not become a second workflow engine.

This document is the foundation and behavioral contract for the implementation handoff. The ATAX source remains the parity reference until each behavior is ported and independently verified.

## Source of truth and parity references

Inspect the current DINILMUSICK/ATAX default branch, not an old snapshot. The initial source map is:

- shared/brain-definition.mjs — versioned BrainDefinition, normalization, sparse 64D distortion deltas, mount composition and Semantic Zone Mask evaluation.
- shared/semantic-nlp-kernel.mjs — canonical 64D semantic vector space, fabric distortion, similarity and tag normalization.
- tools/atax-mcp/brain-store.mjs — persistent Brain and Working Brain state, graph state, lifecycle, mount/unmount/eject, history, promotion, masks and consolidation.
- tools/atax-mcp/brain-tools.mjs and tools/atax-mcp/visual-tools.mjs — externally visible Brain, graph, node, edge, mask and viewport operations.
- tools/atax-mcp/context-service.mjs — semantic Brain resonance, composite context selection and bounded context retrieval.
- server/domainSpaceService.ts, src/utils/domainSpace.ts — Vision/Goal domain-space operations, semantic grouping, similarity and projections.
- shared/vision-to-system.mjs — Vision/Goal/Task hierarchy conversion behavior; inspect to preserve any currently exposed conversion operation.
- Relevant ATAX Brain algebra, Working Brain, Vision/Goal and domain-space tests.

Do not blindly port ATAX's storage or HTTP implementation. Extract behavior and contracts, then implement them using KloksBLOOD's service and trait conventions.

## Core concepts

### Brain definitions

Preserve the modular, versioned BrainDefinition model. A definition contains:

- Stable identity, owner/tenant, name, description, kind, tags, scope and lifecycle timestamps.
- A lossless graph slice: viewport, node layouts, custom domain nodes, sticky notes, edges, attached capabilities, grouping boxes and branching nodes.
- Mount lineage: referenced Brain IDs, add/subtract operation, bounded weight and source/provenance.
- Semantic Zone Masks: anchor tags, radius, intensity, inversion, enabled state and optional target Brain.
- A sparse distortion delta over the shared canonical 64-dimensional semantic base space, including pinned tags, tag deltas, warp pairs and a deterministic version/signature.

Long-Term Brains are durable reusable knowledge structures. Working Brains are independent temporary workspaces that compose local graph state with explicitly mounted Long-Term Brains. Episodic history/archive behavior must preserve the ATAX retention and restoration semantics (currently 30 days), after verifying the exact lifecycle implementation.

### Semantic-space algebra

Preserve ATAX's Brain Algebra rather than inventing a new embedding system:

- Every Brain uses the same canonical 64D base semantic space.
- Local graph relationships and semantic fabric produce a sparse distortion delta.
- Mounts compose other Brain distortions using add or subtract with normalized weights (ATAX currently bounds mount weights to 0.1–2.0).
- Semantic Zone Masks selectively amplify, attenuate, mute or invert semantic regions. Preserve ATAX's actual gain/radius math and mask targeting semantics; do not replace it with a generic tag filter.
- Composition is deterministic and explainable. Persist compact deltas and lineage, not redundant full vector databases.
- Keep 3D domain-space projection and visual layout separate from the canonical 64D distortion algebra. A 3D projection is a view, not the semantic source of truth.

The implementation must preserve parity vectors and edge cases from ATAX, including overlapping masks, inversion, zero intensity, weighted subtraction, missing mounted brains and deterministic normalization.

## Vision and Goal nodes

Christos owns the strategic knowledge graph represented by Brain scopes:

- Create, read, update, list and delete Vision nodes and Goal nodes.
- Preserve Vision-to-Goal containment, Goal dependencies/relationships, typed inputs/outputs, domain tags, node metadata and graph edges where present in the current ATAX contract.
- Preserve node identity, graph topology, coordinates/layout, semantic relationships and scope.
- Preserve the ability to create nodes within the appropriate Brain or nested Vision/Goal scope.
- Maintain semantic fabric recalculation, proximity relationships and compatible-node suggestions where those are part of the current ATAX behavior.
- Do not silently attach capabilities or change graph topology as a side effect of suggestions.

Do not reduce the current ATAX hierarchy to a generic flat list. Inspect actual persistence and graph models before choosing Blood structures. If the ATAX implementation has intermediate node types or data that are not visible in this summary, retain them when required for behavioral parity.

## Brain lifecycle and operations

The public service must support, at minimum:

- Create, list, inspect, update, archive/delete and version Brain definitions with owner isolation.
- Create, list, inspect, update and expire multiple independent Working Brains.
- Explicitly select/bind a Working Brain per caller session or request context. Never use a process-global active Brain, implicit default Working Brain or cross-client selection.
- Mount and unmount Long-Term Brains into a Working Brain; eject a mount; preserve mount ordering, operation, weight and provenance.
- Add/update/delete/list Semantic Zone Masks, including target-specific masks.
- Recompute and inspect semantic distortions, semantic fabric, domain projections and bounded suggestions.
- Save/restore episodic history; promote or consolidate a Working Brain into a Long-Term Brain, including dry-run/preview where ATAX supports it.
- Merge, compare, clone and derive Brain state without mutating source Brains unless the operation explicitly requests mutation. Preserve source provenance and explain the resulting mount/distortion lineage.
- Maintain per-owner isolation and concurrent independent Working Brain state.

Use explicit IDs for every Brain-scoped operation. A missing, stale, expired or unauthorized Brain ID must fail closed with a structured error.

## Techne integration

Christos does not execute Goal workflows itself. It integrates with the canonical kloks_blood.techne_service contract supplied by the Techne PR:

1. A Goal may own or reference a Techne workflow definition/instance according to the existing ATAX behavior.
2. Christos creates or updates the Goal and its workflow association through its own domain API.
3. Christos validates or persists workflow definitions by calling Techne's public service boundary; it must not implement graph execution, dispatch, retries, checkpoints, leases or workflow history.
4. When a Goal workflow is invoked, Christos delegates execution to Techne and returns a bounded typed run reference/receipt.
5. Christos reads workflow/run status through Techne's inspection APIs and projects relevant status onto the Goal without duplicating Techne's canonical run state.
6. Preserve Goal ownership, authorization and provenance across the Christos → Techne call.

Define a narrow injectable Blood trait/port for Techne integration so Christos can be tested with a deterministic mock and does not hard-code an in-process singleton. Use the actual Techne public API from the PR branch; do not invent method names or couple to Techne internals.

## Service architecture

Expected module family (adapt names only when repository conventions require it):

- christos_contract*.blood — versioned contracts, Brain/Graph/Node/Mask/Mount models, errors and bounds.
- christos_semantic*.blood — canonical 64D tag vectors, distortion extraction/composition, mask math and parity helpers.
- christos_graph*.blood — Vision/Goal graph models, validation, hierarchy and deterministic graph operations.
- christos_store*.blood — persistence traits, in-memory reference store and storage adapters.
- christos_service*.blood — owner-scoped service façade and lifecycle operations.
- christos_techne*.blood — narrow Techne client trait and Goal workflow delegation.
- christos_tests*.blood / property tests — behavioral and parity coverage.

Keep cohesive files within the repository architecture gate (currently a maximum of 200 substantive lines per source file). Split implementation into focused modules instead of growing a monolith.

Persistence must be behind a trait. Provide an in-memory implementation for deterministic tests and an adapter boundary suitable for durable storage. Do not assume a Supabase schema or embed provider credentials in the core. Use the repository's established provider/Pandora patterns only if durable storage actually needs them.

## Explicit boundaries

- Christos: Brain definitions, Brain lifecycle, Working Brain composition, semantic algebra/masks, Vision/Goal graph and Goal-to-workflow association.
- Techne: workflow definitions, validation, graph execution, nested workflow semantics, run lifecycle, dispatch, checkpoints, retries, cancellation and execution receipts.
- Neura/Indra: model discovery, model scoring and inference. Christos may consume an inference capability through an explicit adapter if the parity audit proves it is required, but it must not absorb model routing.
- Hydra: durable files/artifacts and storage management; Christos must not create a competing object-storage subsystem.
- Pandora: provider accounts and scoped credential grants where a storage/inference adapter requires them.
- ATAX: consumer application only. No ATAX imports, runtime globals, endpoint assumptions or ATAX-specific persistence in Christos.

No agent spawning, scheduling or resident-agent runtime is part of Christos.

## Required implementation sequence

1. Audit ATAX source and tests; produce a behavior inventory and parity matrix before porting.
2. Audit the exact Techne branch/API and current KloksBLOOD Blood conventions. Confirm dependency and PR base.
3. Implement the versioned contracts and persistence/Techne ports.
4. Port semantic algebra and BrainDefinition normalization with deterministic parity tests.
5. Port Brain and Working Brain lifecycle, mounts, masks, history and consolidation.
6. Port Vision/Goal graph operations and semantic domain-space behavior.
7. Implement Goal workflow association and Techne delegation without duplicating execution.
8. Add service-level authorization, owner isolation, failure handling, docs and full tests.

## Acceptance criteria

- Christos is a first-class standalone native Blood service with no ATAX runtime dependency.
- Multiple independent applications/callers can use it concurrently with strict owner and session isolation.
- Long-Term and multiple temporary Working Brains support the full lifecycle and Brain algebra.
- 64D semantic distortions and Semantic Zone Masks match ATAX behavior through parity vectors and property tests.
- Vision and Goal nodes retain ATAX hierarchy, graph topology, typed data and semantic behavior.
- Goal workflows are delegated to the Techne service; Christos contains no workflow execution engine.
- Persistence and Techne are injectable traits with deterministic mocks; no hidden global state.
- Blood architecture gate, blood check, blood lint, native tests, VM tests and relevant property tests pass.
- Documentation identifies supported contracts, limitations and any intentional parity differences.
- PR remains open and unmerged for owner review.
