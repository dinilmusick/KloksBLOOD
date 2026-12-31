# Service Shards — Shared Semantics, Service-Owned Domains

Contract: `service-shard.v1`

A shard is the independently addressable composition unit owned by a service. The shared contract provides only a stable identity (`service_id`, `shard_id`, `kind`). It does not flatten service-specific data, lifecycle, policy, persistence, or execution behavior into one generic shard implementation.

| Service | Canonical shard | Identity source | Meaning |
| --- | --- | --- | --- |
| Hydra | Storage shard | `HydraShard.shard_id` | A provider-backed storage resource attached to a Head |
| Indra | Model shard | `IndraModelRecord.candidate_key()` | One model, including provider and optional Poseidon instance identity |
| Agora | Conversation shard | `Conversation.id` | One direct or group conversation, including its own participants and message history |
| Karma | Compute-site shard | `KarmaComputeShard.shard_ref` | One compute site exposed through a Karma Server |

## Invariants

- Provider is not an Indra shard. One provider may expose many model shards.
- A Poseidon instance is a model host/server and may expose many Indra model shards.
- A direct conversation and a group conversation are both Agora conversation shards. `ConversationKind` remains domain metadata.
- A Karma compute shard identifies a site, not an individual worker process. A site may expose multiple existing Karma resource candidates.
- `KarmaWorkerDescriptor` remains an execution-worker descriptor internal to a server. It is not a Karma Server.
- Hydra's Folder → Head → Shard hierarchy and Main Head semantics remain unchanged.
- The common reference is non-secret and is not a replacement for any service-owned record.

The first change is additive: it introduces stable cross-service references without changing existing persisted IDs or requiring a database migration.
