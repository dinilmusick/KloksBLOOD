# Karma Client / Server & Compute-Site Shards

Contract: `karma.server.v1`

## Responsibilities

- **Karma Service** owns workload contracts, admission, orchestration, execution receipts, and integration with Gravity and Pandora.
- **Karma Compute Shard** identifies a compute site such as one Linux host, one Mac host, or one Cloudflare deployment.
- **Karma Server** is the site-facing endpoint that advertises that site's capabilities and executes requests targeted to its shard.
- **Karma Client** submits work to a selected server and consumes execution receipts.
- **Karma Worker** remains a worker process inside a server. Existing `KarmaWorkerDescriptor` health, concurrency, claim, and lease semantics are preserved.

## Placement and execution

1. The service-level placement decision identifies the target compute-site shard and exact existing Karma resource candidate through Gravity.
2. The Karma Client sends that selected shard and candidate ID to the associated Karma Server.
3. The server validates the target shard, candidate membership, workload capability, owner/caller identity, health, and capacity.
4. The server handler executes the exact selected candidate. It must not silently re-run global placement or choose a different site.
5. The existing Karma execution lifecycle, Pandora scoped grants, worker leases, redacted logs, artifact verification, and durable receipts remain authoritative.

The server's published capacity is an advisory snapshot. The server must reserve concurrency atomically when the request is admitted; the preflight check in this contract is not a substitute for that reservation.

## Co-location and peer execution

A single ATAX Remote Karma service may instantiate both a Karma Client and a Karma Server:

- its local client can submit to its own local server through an in-process transport;
- it can submit to another remote's Karma Server through a Mycelium Omega route;
- it can submit to a Cloudflare Karma Server through the appropriate host transport;
- its own server can accept requests from clients running on other machines or deployments.

A Cloudflare deployment can host its own server and publish a compute-site shard. A Linux host can do the same. ATAX Remote is the application/container that composes these roles; it is not the Karma Server abstraction.

## Transport and security

- The client transport is injected. Implementations should use Krnl protocol/transport contracts and Mycelium Omega for namespaced peer routing. This module intentionally does not implement a parallel HTTP, WebSocket, or P2P stack.
- Transport reachability does not grant authorization. The server validates the caller and owner through the existing Karma authorization contract.
- Workload payloads carry credential references only. Provider secrets are resolved on the executing side through Pandora's scoped-grant boundary.
- The server address is a service address/endpoint, not a raw provider credential or an instruction to expose a listener publicly.
- Provider-specific APIs remain inside existing Provider Services and Karma adapters.

## Existing boundaries retained

Mycelium Beta Client/Hub and Mycelium Omega remain the application and peer coordination layers. ProviderClient/ProviderService remains the provider API boundary. Pandora remains the credential authority. Gravity remains the only placement authority. Poseidon remains an independent model-hosting server for Indra's local model shards.
