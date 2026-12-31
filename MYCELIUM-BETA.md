# Mycelium Beta — Centralized Application Coordination

**Contract:** `mycelium.beta.v1`

Mycelium Beta is the reusable, durable coordination plane shared by independently deployed applications (ATAX Cloud, ATAX Remote, and other independent Blood/JS/TS apps). Each participating application instantiates a Beta client (`BetaApplicationClient`) against a centralized Beta Hub (`BetaHub<S>`) backed by a durable store (`MyceliumBetaStore`). External database providers (`kloks_blood.supabase.SupabaseService` and `kloks_blood.neon.NeonService`) are registered and contacted as separate external services, with all credentials and scoped grants managed exclusively by Pandora (`PandoraCredentialResolver`).

## 1. Three complementary Mycelium boundaries

| Component | Scope | State | Responsibility |
|---|---|---|---|
| **Alpha** | Within one application | Ephemeral/in-memory | Local service registry, discovery, fiber routing, capacity-aware instance selection, transient `FiberQueue` |
| **Beta** | Across applications | Durable/shared | Application & worker registration, service publication & discovery, peer endpoint metadata, durable job queues, atomic claims, leases, monotonic fencing, receipts, transactional outbox, dead-lettering, expired-lease reconciliation, observability |
| **Omega** | Between peers | Live connection state | Independent peer authentication, direct peer-to-peer communication over Krnl transports (Beta provides discovery bootstrap only and is never a mandatory payload proxy) |

## 2. Implemented Blood Modules (`kloks_blood`)

- `mycelium_beta_contract.blood` & `mycelium_beta_contract_p2.blood`: versioned `mycelium.beta.v1` contracts, auth grants (`BetaAuthGrant`), worker registrations (`BetaWorkerRegistration`), endpoint scopes (`Localhost`/`Lan`/`Wan`), reconciliation reports, safe audit logs, and secret redaction.
- `mycelium_beta_storage.blood` & `mycelium_beta_storage_p2..p5.blood`: backend-neutral `MyceliumBetaStore` trait and reference atomic state machine (`InMemoryBetaStore`) enforcing priority+FIFO claims, monotonic fencing tokens, lease renewal/expiry, stale-receipt rejection, duplicate idempotency rejection, bounded retries, outbox dead-lettering (5 attempts), and expired-lease reconciliation.
- `mycelium_beta_providers.blood`: separate external service registration & discovery for Pandora (`kloks-pandora`), Supabase (`kloks-supabase`), and Neon (`kloks-neon`), plus Pandora/provider error mapping.
- `mycelium_beta_supabase.blood`, `mycelium_beta_supabase_p2.blood`, `mycelium_beta_supabase_p3.blood`: PostgreSQL RLS schema SQL, atomic `FOR UPDATE SKIP LOCKED` RPCs, and `BetaSupabaseServiceAdapter<T, P>` contacting `kloks_blood.supabase.SupabaseService<T, P>` with Pandora-managed credentials.
- `mycelium_beta_neon.blood`: `BetaNeonServiceAdapter<T, P>` contacting `kloks_blood.neon.NeonService<T, P>` with Pandora-managed credentials and password-redacted connection metadata.
- `mycelium_beta_hub.blood` & `mycelium_beta_hub_p2.blood`: centralized `BetaHub<S>` enforcing `BetaAuthGrant` authentication, revocation/expiry checks, scoped authorization, owner/application isolation, explicit service exposure checks, redacted audit logging, and `BetaCoordinationHealth`.
- `mycelium_beta_service.blood` & `mycelium_beta_client.blood`: public `MyceliumBeta<S>` facade, `MyceliumBetaClient` trait, and reusable `BetaApplicationClient` SDK.
- `mycelium_beta_omega.blood`: Beta-to-Omega discovery (`discover_peer_for_omega`) with Localhost/LAN/WAN endpoint preference, staleness rejection, and `bootstrap_omega_direct_connection` requiring independent peer authentication before connecting `MyceliumOmega`.
- `mycelium_beta_tests.blood`, `mycelium_beta_tests_p2.blood`, `mycelium_beta_tests_p3.blood`: unit, integration, and `std.Tape` property-based verification suite.

## 3. ATAX Coordination Migration Matrix

| Capability | Existing Owner | Existing Tables / RPCs | Existing Callers | Security / Isolation | Mycelium Beta Equivalent | Migration Strategy | Parity Tests | Remaining Dependencies |
|---|---|---|---|---|---|---|---|---|
| Local worker registration, heartbeats, session & availability | ATAX Cloud / Remote | `atax_local_workers` | `tools/atax-mcp/local-worker-store.mjs`, `local-worker/atax-local-worker.mjs`, `server/supabaseSubstrate.ts` | RLS + enrollment/worker token | `mycelium_beta_applications` + `mycelium_beta_workers` + `register_app`/`heartbeat` | Non-destructive dual-write adapter -> switch reads -> retire legacy table | `local-worker-tools.test.mjs` + `mycelium_beta_tests.blood` | Enrollment UI (`workerPairPage.ts`) |
| Local worker job queue, leasing, cancellation & receipts | ATAX Cloud / Remote | `atax_local_worker_jobs` | `tools/atax-mcp/local-worker-store.mjs`, `tools/atax-mcp/local-worker-routes.mjs`, `local-worker/atax-local-worker.mjs` | RLS + `worker_session_id` & `lease_id` fencing | `mycelium_beta_jobs` + `enqueue_job`/`claim_job`/`renew_lease`/`submit_receipt` | Adapter backing `createLocalWorkerStore` -> verify parity -> cut over | `local-worker-tools.test.mjs` + `remote-architecture-e2e.test.mjs` | Git auth broker (`/api/local-workers/git-auth`) |
| Distributed workflow node dispatch, leases & fencing | ATAX Techne | `workflow_node_dispatches`, `atax_mcp_workflow_dispatch_*_v1` | `tools/atax-mcp/distributed-workflow-dispatcher.mjs`, `tools/atax-mcp/capability-workflow-service.mjs` | `SECURITY DEFINER` + `owner_id` + fencing token | `mycelium_beta_jobs` + `mycelium_beta_claim_next_job_v1` / `record_job_receipt_v1` | Keep Techne graph/readiness in Techne; delegate durable queue/lease/fencing to Beta | `unified-gravity-event-workflows.test.mjs` + `mycelium_beta_tests_p2.blood` | Techne DAG decomposition & checkpoints |
| Transactional event outbox, polling, ack & dead-letter | ATAX Techne / Gravity | `workflow_event_outbox`, `atax_mcp_workflow_outbox_poll_v1`, `ack_v1` | `tools/atax-mcp/distributed-workflow-dispatcher.mjs` | `SECURITY DEFINER` + `FOR UPDATE SKIP LOCKED` + 5-attempt DLQ | `mycelium_beta_outbox` + `append_event`/`claim_event`/`ack_event` | Route outbox writes/polls through Beta client; preserve 5-attempt DLQ | `unified-gravity-event-workflows.test.mjs` + `mycelium_beta_tests_p2.blood` | Gravity target class routing |
| Expired lease & stalled run reconciliation | ATAX Techne / Cron | `atax_mcp_workflow_dispatch_reconcile_expired_v1`, `runs_reconcile_stale_v1` | `tools/atax-mcp/distributed-workflow-dispatcher.mjs`, Supabase cron | `SECURITY DEFINER` | `mycelium_beta_reconcile_expired_v1` + `reconcile` | Run Beta reconciler alongside legacy cron until cutover | `mycelium_beta_tests_p2.blood` | Techne run-level status rollup |
| Task ledger claiming & human/agent leases | ATAX Ledger | `task_ledger_claim_next`, `goal_ledger_claim_task`, `task_ledger_claim_human` | `tools/atax-mcp/data-api-ledger.mjs`, `server/humanTaskWorkspace.ts` | Unified principal + claim generation | `mycelium_beta_jobs` (priority + idempotency + fencing) | Compatibility adapter over Beta queues | `data-api-ledger.test.mjs`, `humanTaskWorkspace.test.ts` | Vision/Goal hierarchy semantics |
| Work socket handoffs & browser leases | ATAX Sockets / Browser | `atax_work_socket_handoffs`, `browser_sessions`, `atax_browser_*_lease_v1` | `server/agentHandoffRunner.ts`, `server/browserControlPlane.ts` | Owner RLS + lease TTL | `mycelium_beta_jobs` + `mycelium_beta_peers` | Incremental adapter migration | `agentHandoffRunner.test.ts`, `browserAndCredentials.test.ts` | Browser runtime control plane |
| Realtime wake-up hints | ATAX Cloud / Remote | `supabaseRealtimeBridge.ts` (`atax_local_workers`, `atax_local_worker_jobs`) | `server/supabaseRealtimeBridge.ts`, `local-worker/atax-local-worker.mjs` | Authenticated SSE/Realtime | Advisory wake-up hints; durable Beta tables remain authoritative | Subscribe to `mycelium_beta_jobs`/`outbox` hints with poll fallback | `mycelium_beta_tests.blood` | SSE transport in Cloudflare Worker |

## 4. Verification Evidence

- `blood check`: `ok: check` (all Beta contracts, storage, Hub, client, Supabase adapter, Omega integration, and tests type-check with zero errors).
- `blood test --engine vm mycelium_beta_tests.blood mycelium_beta_tests_p2.blood mycelium_beta_tests_p3.blood mycelium_tests.blood mycelium_omega_tests.blood`: **13/13 passed** (including `std.Tape` property-based monotonic fencing verification across 8 generated cases).
- `python3 scripts/check_blood_architecture.py`: **342 source files checked; 0 violation(s)**.
