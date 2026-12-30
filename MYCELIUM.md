# Mycelium Alpha — In-Memory Service Network

Mycelium Alpha is the reusable, in-memory service coordination network for KloksBLOOD. Any larger service or application that coordinates multiple internal services can use it; it is not owned by Skipo and is not a compute execution engine.

## Components

- **Fiber** is the networking component: service discovery, selecting an eligible service instance, and tracking in-flight calls through route/release.
- **Pods** are the hosting and supervision component. A Pod is assigned one service type and may host multiple instances of that type. It owns instance lifecycle, health reporting, crash recovery, and desired/minimum/maximum instance policy.
- **Service instances** are the concrete running implementations registered under a Pod.

## Existing responsibility boundaries

| Existing module | Keep its responsibility | Mycelium relationship |
|---|---|---|
| `gravity.blood` | Score and select external compute resources | Not used for in-process service routing |
| `karma*.blood` | Workload validation, provider dispatch, durable execution queue, leases, retry/recovery, receipts and artifacts | Karma may use Mycelium to coordinate its own internal services; Mycelium does not replace Karma's workload queue or workers |
| `pandora*.blood` | Account registry, scoped credentials and grants | Remains the credential/access broker |
| `provider_*.blood` and provider services | Provider API contracts and HTTP transport | Remain provider integrations |
| `graph.blood` | DAG structure, cycle rejection and topological ordering | Remains workflow/dependency graph functionality |
| `functions.blood` | General utilities including TTL cache and retry policy | Reuse these utilities where their semantics fit; do not create parallel generic cache/backoff frameworks |

Mycelium therefore does **not** implement provider selection, credential management, durable workload execution, workflow DAGs, or a second generic retry engine.

## Initial Blood implementation

- `mycelium_contract.blood` defines Pod, instance, state, route, and error contracts.
- `mycelium.blood` provides an in-memory Pod/instance registry, readiness-aware least-loaded routing, capacity checks, and in-flight reservation/release.
- A route is a routing decision, not execution of the target service. The host integration invokes the selected instance and releases the reservation when the call completes or fails.
- Pod registration records desired/minimum/maximum instance counts. It does not pretend that the portable Blood core can create OS processes or threads. A platform runtime adapter must perform actual start/stop/restart and report observed state back to Mycelium.

## Deliberate first-version limits

This first version is a single-process, in-memory coordination core. It does not claim cross-process or distributed networking, persistence, automatic process spawning, timers, or background health checks. It exposes state and routing primitives so host runtimes can implement those effects without coupling the core to a platform.

Retries are not performed inside Fiber. A caller or higher-level service owns retry policy and idempotency. The existing Karma retry/lease machinery remains authoritative for Karma workloads.

## Integration model

A service registers a Pod for its service type, registers the instances hosted by that Pod, updates Pod/instance state as the host observes lifecycle changes, routes calls through Fiber, and releases in-flight reservations after completion. Instances in Starting, Draining, Unavailable, Failed, or Stopped states are never selected. Pods not in Ready state are never selected.

## Verification

Run the repository's standard checks:

```sh
blood check
blood lint
blood test
blood test --engine vm
```
