# Gaia Workspace Service

**Service identity:** `gaia.v1`  
**Namespace:** `kloks_blood.gaia_contract`, `kloks_blood.gaia_service`

Gaia is the standalone logical workspace and filesystem service. A workspace is an owned, named, path-addressable working space with a lifecycle, a root, file and directory operations, and a selectable storage destination.

## Storage is a user choice

Each workspace selects exactly one storage mode at creation:

1. **Direct provider storage** — store workspace data directly in a provider-native resource. Initial supported targets are Google Drive and Backblaze B2. Gaia uses the corresponding independent provider service and a Pandora-scoped grant. In this mode, Gaia does not silently create Hydra Heads, mirrors, backups, or recovery copies.
2. **Hydra-managed storage** — Gaia creates or attaches a Hydra Folder and maps its workspace root and paths into that Folder. Hydra owns the Folder → Head → Shard model, Main Head authority, replication, provider diversity, integrity checks, backup, and recovery. Gaia exposes workspace semantics and delegates storage operations.

This is a mutually exclusive per-workspace selection, not a mandatory Hydra pipeline. A user who chooses Google Drive or Backblaze directly receives that provider's storage behavior only. A user who chooses Hydra opts into Hydra's durability and backup features.

## Responsibilities

Gaia owns:
- Workspace identity, owner isolation, metadata and lifecycle.
- Persistent and temporary workspace creation, lookup, listing, update and deletion.
- Logical root and path semantics, directory creation, file read/write/list/delete.
- Local/working-area lifecycle and synchronization to the selected authoritative storage.
- Clone/sync workflow coordination where supported by the selected backend.
- Temporary workspace expiry and cleanup without deleting unrelated provider data.
- Storage selection and stable references to provider accounts/resources or Hydra Folders.

Gaia does not own:
- Provider-specific HTTP/authentication/pagination (provider services own this).
- Permanent credentials (Pandora owns accounts and scoped grants).
- Hydra Head/Shard replication, mirror selection, integrity, backup or recovery.
- Compute execution (Karma), resource placement (Gravity), development workflows (Ferna), or workflow graph execution (Techne).

## Storage routing

```text
Application / Techne node
          |
         Gaia
          |
    workspace.storage.mode
       /             \
DirectProvider     HydraManaged
     |                 |
Pandora grant       Hydra service
     |                 |
Google Drive       Folder -> Main Head -> Shards
Backblaze B2       replication / integrity / backup / recovery
     |
provider-native resource
```

Gaia must not route direct-provider operations through Hydra. Hydra-managed operations must not bypass Hydra by calling a provider directly. All provider access is through the independent provider service and Pandora authorization boundary.

## Workspace lifecycle and data model

- `Temporary`: explicitly temporary workspace with a required expiry; expiry cleanup removes Gaia metadata and temporary working data. Remote data deletion follows explicit ownership and retention policy, never broad recursive deletion by assumption.
- `Persistent`: durable workspace with no automatic expiry.
- Workspace metadata is owner-scoped and persisted through an injected durable store; no process-global in-memory registry as the production source of truth.
- File paths are normalized and traversal-safe. Every operation verifies owner access and workspace state.
- Storage selection is immutable after creation unless an explicit migration operation is implemented with a copy, verification and cutover protocol. Do not silently reinterpret existing storage references.
- Sync results distinguish success, conflict and partial failure; do not report success when a target write failed.

## Migration from Kloks Workspace

The implementation must use the original Kloks sources as behavioral references, not assume the current workspace subsystem is complete or copy it blindly:

- `packages/backend/src/workspace/WorkspaceService.ts`
- `packages/backend/src/workspace/WorkspaceFS.ts`
- `packages/backend/src/workspace/WorkingWorkspaceService.ts`
- `packages/backend/src/workspace/RemoteWorkspaceService.ts`
- `packages/backend/src/workspace/SyncEngine.ts`
- `packages/backend/src/workspace/WorkspaceCloneSyncEngine.ts`
- `packages/backend/src/workspace/types.ts`
- `packages/backend/src/core/workspaceCore.ts`
- `packages/backend/src/core/workspaceSyncEngine.ts`
- `packages/backend/src/core/workspaceCloneSyncCore.ts`
- `packages/backend/src/core/workspaceFileCore.ts`
- `packages/backend/src/core/workspaceDataCore.ts`
- `packages/backend/src/provider-services/storage` and Google Drive storage integration.

Preserve and improve actual behaviors: local working directory, remote-backed persistent storage, temporary workspace lifecycle, CRUD, directory/file operations, sync, clone replication, provider-specific storage selection, conflict handling and owner isolation.

## Verification expectations

The implementation PR must provide deterministic tests for both storage modes, temporary and persistent lifecycle, path traversal, owner isolation, file CRUD, folder creation, sync failures/conflicts, clone behavior, and explicit proof that direct-provider work never invokes Hydra. Hydra-mode tests must prove Gaia delegates to Hydra and does not implement replication itself. Test with injected fakes; live provider credentials are not required for unit tests.

## Versioning and status

This PR establishes the service identity, public contracts and architectural boundary only. It does not claim that Gaia is fully implemented. The follow-on implementation must complete and verify the service before it is considered production-ready.
