# Mycelium Beta — Centralized Application Coordination

**Contract:** `mycelium.beta.v1`

Mycelium Beta is the reusable, durable coordination plane shared by independently deployed applications. Each participating application embeds or instantiates a Beta client and connects to a Beta Hub backed by a durable store. Supabase/PostgreSQL is the initial ATAX integration target, not a required dependency of the public contract.

## 1. Three complementary Mycelium capabilities

| Component | Scope | State | Responsibility |
|---|---|---|---|
| Alpha | Within one application | Ephemeral/in-memory | Local service registry, discovery, routing, capacity and transient FiberQueue |
| Beta | Across applications | Durable/shared | Application and service registry, peer discovery metadata, durable job queues, claims, leases, outbox, notifications and recovery |
| Omega | Between peers | Live connection state | Direct peer communication and remote service invocation |

They are independently usable. Beta does not replace Alpha or Omega.

## 2. Beta topology

- **Beta Client:** reusable application-side client/service facade. ATAX Cloud, ATAX Remote and other applications use the same versioned contracts and operations.
- **Beta Hub:** hosted coordination endpoint that authenticates clients and enforces application/owner/service access policies.
- **Beta Store:** durable persistence adapter. Supabase/PostgreSQL is the first intended backend, but backend-specific details stay behind the storage port.
- **Consumers/workers:** applications or registered worker processes claim eligible jobs and events through Beta.

The hub is a centralized coordination point, not necessarily a payload proxy. Large job payloads and artifacts should be stored by reference in the appropriate storage system.

## 3. Initial capability areas

1. Application registration, identity, heartbeat, health and revocation.
2. Service publication and access-controlled discovery.
3. Peer endpoint/capability metadata for Omega bootstrap and rendezvous.
4. Durable job submission and named queues.
5. Atomic job claiming, lease renewal, fencing tokens, bounded attempts and receipts.
6. Transactional outbox, event claims, acknowledgments and dead-letter handling.
7. Worker/consumer registration and capacity/availability metadata.
8. Expired lease reconciliation, retry/recovery and audit history.
9. Notifications/change delivery as wake-up hints; durable records remain authoritative.

## 4. Relationship with Omega

Beta can help peers discover one another and exchange identity, endpoint and connection metadata. Omega then negotiates and establishes the direct connection using Krnl transport/protocol adapters.

Normal peer payload traffic should travel directly through Omega when a direct route is available. Beta may provide a mediated fallback for coordination messages or payload references, but must not be assumed to proxy all Omega traffic.

Beta discovery is not proof of trust. Omega and the destination application must authenticate peers and authorize each exposed service independently. A registry record or endpoint does not grant invocation permission.

## 5. Responsibility boundaries

- Alpha owns local in-process service routing and its transient queue.
- Beta owns shared durable coordination primitives and their public client contract.
- Omega owns peer connection lifecycle, remote addressing and direct communication semantics.
- Krnl owns transport/protocol primitives and runtime adapters; Omega must not create a parallel transport stack.
- Karma owns compute workload execution, provider dispatch, execution lifecycle, receipts and compute recovery. Beta may provide reusable coordination primitives, but must not absorb Karma's execution semantics.
- Techne owns workflow definitions, graph validation, decomposition, node readiness and workflow lifecycle. Beta does not become a workflow engine.
- Pandora remains the account/credential vault and scoped-access authority.
- Hydra remains storage durability and replication.

## 6. ATAX migration direction

ATAX Cloud and ATAX Remote should converge on the same Beta client contracts instead of maintaining separate custom implementations for application registration, worker coordination, durable queue access, leases, outbox delivery and recovery.

Migration must be incremental and parity-driven. Existing Supabase tables, RPCs, RLS policies, idempotency behavior, lease/fencing semantics, event delivery and reconciliation must remain operational until an equivalent Beta implementation is independently verified. Do not perform a destructive schema rewrite as part of the foundation.

The initial Supabase/PostgreSQL adapter must preserve:
- atomic claims (e.g. row locking / `SKIP LOCKED`);
- owner, tenant, application and service isolation;
- idempotency and duplicate-delivery safety;
- lease expiry, renewal and monotonic fencing;
- transactional admission/outbox writes;
- receipt validation and stale-receipt rejection;
- bounded retries, dead-letter behavior and recovery reconciliation;
- auditability and secret/payload redaction.

## 7. Security and operational requirements

- Authenticate every Beta client and bind requests to an application/service identity.
- Authorize each operation and scope every record by owner/tenant/application.
- Treat peer endpoint metadata as untrusted until authenticated.
- Store payloads and artifacts by reference; avoid placing secrets or large payloads in registry/outbox rows.
- Support revocation, heartbeat expiry, rate limits, queue bounds and observable health.
- Notifications are hints; consumers must be able to recover by reading durable state.
- Define backend availability, backup, restore, migration and disaster-recovery expectations.

## 8. Current implementation status

This foundation establishes versioned domain contracts, a persistence port, a public client facade and architecture boundaries. It does **not** yet implement a production Beta Hub, Supabase adapter, HTTP client, authentication middleware, schema migrations, notification transport, queue worker or recovery runtime. Those are the implementation handoff scope.
