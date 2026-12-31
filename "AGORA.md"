# Agora — Messaging & Collaboration Service (`agora.v1`)

## Purpose

Agora is the canonical, standalone, renderer-neutral messaging and collaboration service for Kloks applications in native Blood. It consolidates the existing ATAX Agora capabilities into a consistent service contract reusable by ATAX and independent applications without depending on ATAX UI code or any specific cloud database vendor.

Versioned service contract: `agora.v1`.

## ATAX source-of-truth audit

The implementation preserves the audited behavior from `DINILMUSICK/ATAX` (`main`):

- **Messaging & groups**: `src/components/RemoteMessagingView.tsx`, `tools/atax-mcp/remote-control-store.mjs`, `tools/atax-mcp/local-worker-tools.mjs`, `tools/atax-mcp/remote-messaging-llm.mjs`, `shared/atax-remote-contracts.mjs`.
- **Plan mode & collaborative boards**: `src/utils/agoraConstellation.ts`, `src/utils/agoraBoard.ts`, `src/types/agoraBoard.ts` (migrated away from browser `localStorage` into Agora's durable, database-agnostic `AgoraStore` contract with optimistic revision checks and reconnect reconciliation).
- **Scoped mentions & workflow integration**: `shared/mention-authorization-contract.mjs`, `shared/elements/agora/contract.mjs`, `tools/atax-mcp/elements/agora-workflow-adapter.mjs`, `server/elements/agora/destructiveApprovals.ts`.
- **Schema reference**: `20261212120000_atax_remote_message_board.sql`, `20261214073000_remote_chat_groups.sql`, `20261216140000_remote_execution_lifecycle_v2.sql`, `20261219144500_agora_approval_requests.sql`, `20261224180000_enable_rls_inference_lease_and_agora_approvals.sql`.

## Native Blood Module Map

- **`agora_contract*.blood` (`kloks_blood.agora_contract`)**: Canonical domain contracts for direct/group conversations, membership, messages (`PlainText`, `Markdown`, `Html`), monotonic delivery states (`Accepted -> Queued -> Dispatched -> Delivered -> Displayed -> Read`, plus `Failed`/`Recalled`), Plans (`Conversation -> Plan -> Board`), PlanBoards, collaboration artifacts, polls (`toggle_poll_vote`), questionnaires (`submit_questionnaire_answers`), destructive approvals, HTML sanitization, secret detection/redaction, and pagination/retention constants (`20,000` char body cap, `30`-day rolling TTL, `1..200` page limits).
- **`agora_board*.blood` (`kloks_blood.agora_board`)**: Full collaborative board engine preserving ATAX element kinds (`Text`, `Sticky`, `Shape` with 10 shape kinds, `Arrow`, `Line`, `Stroke`/highlighter, `Browser`, `Frame`, `Group`), arrow bindings with cascading delete cleanup, viewport pan/zoom clamping (`0.2..3.0`), marquee selection, and bounded undo/redo history (`depth 60`).
- **`agora_mentions*.blood` (`kloks_blood.agora_mentions`)**: Scoped resource mention parser (`@Atax`, `@agent:`, `@brain:`, `@vision:`, `@goal:`, `@storage_volume:`/`@volume:`, `@capability_workflow:`/`@workflow:`, `@model:`), legacy `@task:` rejection, explicit allow/deny policy evaluation, TTL-bounded grants (`exposes_credentials: false`), revocation, and audit events.
- **`agora_storage*.blood` (`kloks_blood.agora_storage`)**: Pure, database-agnostic trait ports (`AgoraStore`, `AgoraEventPort`) and reference `InMemoryAgoraStore` + `InMemoryAgoraEventPort` implementing owner isolation, idempotent message submission, optimistic revision conflict checks for conversations/plans/boards/artifacts/approvals, 30-day retention pruning, and sequence-ordered event log replay. Any standard SQL/relational database can implement `AgoraStore` with zero vendor lock-in.
- **`agora_service*.blood` (`kloks_blood.agora_service`)**: Canonical `AgoraService<S, E>` facade enforcing caller/scope validation, owner/participant authorization, non-orphan Plan creation, direct/group lifecycle, messaging, boards, artifacts, approvals, and `reconcile_conversation`, plus direct composition (`agora_service_p6.blood`) with KloksBLOOD's existing `MyceliumAlpha`, `MyceliumOmega`, and `GravityEngine` (`MagniScorer` + `YangZRouter`).
- **`agora_workflow*.blood` (`kloks_blood.agora_workflow`)**: Typed Techne `WorkflowNodeExecutor` adapter (`AgoraTechneAdapter<B>`) and descriptor exposing all 19 Agora workflow operations (10 Gmail + 9 ATAX Remote) with input validation, confirmation gates (including conditional permanent delete), idempotency replay cache, mention authorization checks, secret redaction, output bounding (`32,768` chars), and audit trail.
- **`agora_tests*.blood` & `agora_property_tests.blood`**: 21 unit and `std.Tape` property-based tests covering all 15 service, security, board, mention, approval, reconciliation, Mycelium Alpha/Omega, Gravity routing, and Techne adapter requirements.

## Architecture & Service Reuse (Zero Duplication)

- **Database-agnostic persistence**: Agora has zero hardcoded dependency on Supabase or any specific cloud provider. `AgoraStore` and `AgoraEventPort` are pure traits that any standard relational/SQL database adapter can implement.
- **No separate Agora transport or Mycelium layer**: Agora does not define its own transport, discovery, or peer-delivery runtime. It registers and routes directly through KloksBLOOD's existing `kloks_blood.mycelium.MyceliumAlpha`, invokes cross-application peers directly through `kloks_blood.mycelium_omega.MyceliumOmega`, and leaves generic durable outbox/queues to Mycelium Beta and transport protocols to Krnl.
- **Gravity routing**: Any non-deterministic or multi-candidate target selection (e.g., selecting among eligible delivery targets, peer replicas, or responder candidates) delegates directly to KloksBLOOD's existing `kloks_blood.gravity.GravityEngine` (`MagniScorer` + `YangZRouter`).
- **Zero direct external APIs or services**: No Agora module performs direct HTTP/network I/O or calls any third-party API directly (0 `needs` host effects). Every external capability is abstracted behind Kloks services (`kloks.mail.v1` via `AgoraOperationBackend` for mail operations, `AgoraStore` for database-agnostic persistence, `MyceliumAlpha`/`MyceliumOmega` for discovery/peer invocation, `GravityEngine` for non-deterministic routing, and `Pandora` `CredentialGrantRef` for scoped credentials).
- **Techne & Pandora boundaries**: Techne owns workflow orchestration (no Techne core changes); Pandora owns provider credentials (zero secrets embedded in messages, boards, artifacts, or approvals).

## Remaining Limitations (Explicitly Out of Scope)

- **SQL database driver adapter & migrations**: `AgoraStore` ships with an in-memory reference implementation; wiring a concrete SQL database adapter (e.g., standard PostgreSQL/SQLite via Blood's `sql` package) and DDL migrations for `agora_plans` and `agora_plan_boards` is deferred to the runtime persistence integration PR.
- **CRDT concurrent board merging**: Boards currently enforce optimistic revision concurrency checks with reconnect reconciliation; fine-grained CRDT element merging is deferred.
- **Frontend UI**: No Agora UI, FLOKS components, ATAX frontend migration, or FRNL/Ferna renderer work is included.
