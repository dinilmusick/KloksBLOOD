# Agora — Messaging & Collaboration Service

## Purpose

Agora is the canonical, reusable messaging and collaboration service for Kloks applications. It is not a chat widget and not merely a workflow-node adapter. It owns the domain model and service APIs for conversations, messages, group membership, per-conversation Plan mode, collaborative boards and approval workflows.

Versioned service contract: `agora.v1`.

## ATAX source-of-truth audit

The current ATAX implementation is the behavioral reference:

- `src/components/RemoteMessagingView.tsx`: direct worker conversations, group chat, message composition and history, model/entity mentions, polls/questionnaires, Plan creation and board navigation.
- `src/utils/agoraConstellation.ts`: Plan records tethered to a parent chat (`parentChatId`), currently browser-local.
- `src/utils/agoraBoard.ts` and `src/types/agoraBoard.ts`: board documents, board operations, history, view state, local persistence.
- `src/components/elements/agora/AgoraBoardCanvas.tsx`, `AgoraBoardToolbar.tsx`, `AgoraBrowserNode.tsx`, `src/components/elements/agora/AgoraMiniChatWidget.tsx`: UI behavior reference only; UI is explicitly out of scope for this service PR.
- `tools/atax-mcp/remote-control-store.mjs`: durable message/group storage and Realtime event integration.
- `tools/atax-mcp/local-worker-tools.mjs`, `remote-messaging-llm.mjs`: message operations, polls, questionnaires, mention parsing and model participation.
- `shared/mention-authorization-contract.mjs`: scoped resource mention authorization.
- `shared/elements/agora/contract.mjs`, `tools/atax-mcp/elements/agora-workflow-adapter.mjs`, `docs/agora-workflow-nodes.md`: typed Techne workflow integration, Gmail operations, confirmations, idempotency and output redaction.
- `server/elements/agora/destructiveApprovals.ts` and `supabase/migrations/20261219144500_agora_approval_requests.sql`: explicit destructive-action approval lifecycle.

## Domain responsibilities

1. **Direct conversations** — one-to-one conversation identity, participants, message history, replies and delivery state.
2. **Group conversations** — create/update/archive, membership, metadata/topic and participant authorization.
3. **Messages** — text/Markdown/HTML, bounded payloads, replies, idempotent sends, status/acknowledgment, retention policy and pagination.
4. **Plan mode** — a planning surface associated with a conversation. A Plan is never an orphan: it must be attached to a parent direct or group conversation.
5. **Plan boards** — one or more named boards associated with a Plan/conversation; preserve the existing board document semantics and support revisioned collaborative edits.
6. **Board elements** — preserve current element types and operations (text, sticky notes, shapes, strokes, arrows/lines, browser frames, links/references, flowcharts, grouping, viewport/zoom, selection and history) by storing a versioned opaque document at the service boundary initially.
7. **Collaboration artifacts** — polls, questionnaires, replies, mentions and references to ATAX entities.
8. **Scoped mentions** — mentioning a person, model, agent, Brain, Vision, Goal, Storage Volume or Workflow identifies a target; it never grants ambient permissions or exposes credentials. Authorization remains explicit and separately auditable.
9. **Approvals** — pending/approved/rejected/expired/executed/failed records for destructive actions. No destructive operation executes solely because it was requested or composed.
10. **Workflow integration** — expose a typed adapter boundary for Techne; preserve the existing Gmail and ATAX Remote operations without copying their business logic into Techne.

## Persistence and delivery boundaries

- Agora owns conversation/message/board domain semantics and the `AgoraStore` port.
- Durable data must not live only in browser localStorage. The existing ATAX Plan-node and board persistence is localStorage-only and must be migrated to shared durable storage.
- The initial implementation may use Supabase/PostgreSQL behind an adapter. Do not expose Supabase-specific details in the public service contract.
- Mycelium Beta may supply generic durable coordination, outbox, queue and event primitives. Do not reimplement Beta's generic job ledger inside Agora. Agora still owns the semantic records and their authorization.
- Mycelium Omega may provide direct peer delivery. Beta-mediated delivery/notification is a fallback/coordination path, not a reason to route all message payloads through a central hub.
- Do not store secrets, provider credentials or service tokens in message bodies, board documents, mentions or workflow definitions.

## Security invariants

- Every record is owner-scoped and every operation checks the caller and conversation membership.
- Direct conversation participants must be exactly two distinct actors.
- Group membership changes require authorization and are revisioned/audited.
- Enforce size limits, pagination, retention and safe HTML handling.
- Use idempotency keys for retried message sends and mutation requests.
- Board saves use optimistic revision checks to prevent lost updates.
- Mention references never imply permission grants; use scoped grants and record allow/deny audit events.
- Externally visible sends and destructive actions require explicit confirmation according to the operation policy.
- Never expose Supabase service-role credentials to clients or remote apps.
- Event notifications are hints; durable state is authoritative. Reconcile after reconnect.

## Explicitly out of scope for this foundation PR

- Production Supabase adapter and migrations.
- Network delivery implementation, transport selection and peer negotiation.
- Full collaboration conflict-free merge algorithm / CRDT (first preserve revisioned optimistic concurrency and board operation history).
- Techne core wiring changes.
- ATAX UI extraction or FLOKS UI work.
- FRNL/Ferna UI renderer/runtime completeness work.

## Implementation source map

The follow-on implementation must inspect the current ATAX main branch and port actual behavior, not infer it from this document. Preserve the source semantics and add independent tests for every migrated capability.
