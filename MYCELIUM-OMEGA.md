# Mycelium Alpha and Omega — Service Networking

## Alpha: one application's internal network

Each Skipo application owns an independent Mycelium Alpha network. Alpha contains the application's local service registry, Fiber routing, Pods, and service-instance lifecycle. Local service addresses remain unqualified, for example `service-A`.

- **Fiber** performs local service discovery, routing, capacity-aware selection, and call reservation/release.
- **Pods** supervise instances of one service type. A Pod may host multiple instances of that type.
- Alpha owns only its application's registry and runtime state.

## Omega: bridge between Alpha networks

Mycelium Omega connects independent Alpha networks. It does not merge registries, transfer ownership, or expose every service automatically. Each application continues to own its services, Pods, instances, lifecycle, and access policy.

A remote service is addressed with an application namespace:

- `service-A` — local service in the caller's Alpha.
- `appZ/service-A` — service-A exposed by App Z to a connected application.

The application name is a namespace added for remote resolution; it does not rename the service in its owning application.

## Cross-application invocation and composition

A service may invoke a remote service using the same service-invocation model used for local services. The application namespace determines that Omega must bridge the request to the destination Alpha. The destination Alpha performs final local Fiber routing.

A caller may compose sequential or nested service calls across multiple applications and receive the final result. Omega supplies cross-application addressing, bridge routing, transport handoff, and response/error propagation. It is not a separate workflow engine and does not decide the business logic or composition plan.

## Error contract

Remote calls preserve the Alpha service error model. Omega adds bridge-specific failure categories without replacing the originating service error. Errors must retain origin application, origin service, category/code, safe details, and call-correlation context.

The caller must be able to distinguish:
- destination application or service not found;
- remote service or Pod unavailable;
- capacity/backpressure rejection;
- authentication or authorization denial;
- transport/bridge failure;
- timeout or cancellation;
- failure returned by the destination service.

A bridge failure must never be misreported as an arbitrary service failure. The original remote error remains available as structured error context.

## Kernel transport boundary

Omega consumes the transport and protocol primitives provided by KrnlBLOOD. Krnl owns protocol/transport contracts and adapters; Omega owns application-peer selection, namespaced service resolution, bridge policy, and mapping between Alpha networks. Omega must not create a parallel HTTP, WebSocket, UDP, P2P, or MCP transport stack.

The current Krnl connectivity module provides endpoint protocol resolution and transport envelopes. Actual network I/O must be supplied by the selected host/runtime adapter; the in-memory transport is a test/local adapter, not a claim of production networking.

## Security and isolation

- A bridge exposes only explicitly published services.
- The remote application remains the authority for its own service access decisions.
- Application and service identity must remain attached to every bridged call.
- Transport selection does not grant authorization.
- Credentials remain with the established credential/access subsystem; Omega must not become a credential vault.

## Responsibility boundaries

| Layer | Responsibility |
|---|---|
| Krnl | Reusable transport/protocol contracts and runtime adapters |
| Mycelium Alpha | Local service registry, Fiber routing, Pods and instances |
| Mycelium Omega | Application discovery, peer/bridge management, namespaced remote resolution, cross-Alpha routing and error propagation |
| Skipo application | Application identity/configuration and service composition |
| Gravity | External compute placement; not application networking |
| Karma | Workload execution; not a replacement for Mycelium service routing |

## Current implementation status

The Alpha implementation currently provides in-memory Pod/instance registration, readiness-aware routing, capacity checks, and in-flight reservations. The Omega document defines the cross-application contract; a production bridge requires a concrete Krnl runtime transport adapter and application-level wiring. Do not treat the documented contract as proof that remote calls are already executable.
