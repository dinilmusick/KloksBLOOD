# Gaia Workspace Service

**Service identity:** `gaia.v1`  
**Module family:** `kloks_blood.gaia_contract*`, `kloks_blood.gaia_store*`, `kloks_blood.gaia_backends*`, `kloks_blood.gaia_service*`, `kloks_blood.gaia_integrations`

Gaia is the standalone logical workspace and filesystem service in KloksBLOOD. A workspace is an owned, named, path-addressable working space with a persistent or temporary lifecycle, a logical root, a local working area, file and directory operations, bidirectional synchronization, clone replication, and an explicit per-workspace storage backend.

## Storage is a user choice

Each workspace selects exactly one storage mode at creation:

1. **Direct provider storage (`GaiaStorageMode.DirectProvider`)** — store workspace data directly in a provider-native resource. Initial supported targets are **Google Drive** (`GaiaProviderFamily.GoogleDrive`) and **Backblaze B2** (`GaiaProviderFamily.BackblazeB2`). Gaia communicates through independent provider storage ports (`GaiaDirectStoragePort`) and authorizes every operation through Pandora scoped credential grants (`PandoraCredentialResolver`). In this mode, Gaia never creates Hydra Folders, Heads, or Shards and never activates Hydra replication, mirroring, backup, or recovery.
2. **Hydra-managed storage (`GaiaStorageMode.HydraManaged`)** — Gaia creates or attaches a Hydra Folder and maps its workspace root and paths into that Folder through `GaiaHydraStoragePort` (backed by `kloks_blood.hydra`). Hydra owns the Folder → Head → Shard architecture, Main Head authority, replication, provider diversity, integrity verification, backup, and recovery. In this mode, Gaia delegates all remote storage operations to Hydra and never bypasses Hydra to call direct provider services.

Storage mode is immutable after creation unless the owner invokes the explicit storage backend migration workflow (`migrate_storage_backend`), which copies all files from source to target, verifies deterministic `fnv1a64:` checksums, and performs an explicit cutover.

## Module Architecture

- **`gaia_contract.blood`, `gaia_contract_p2.blood`, `gaia_contract_p3.blood`** — Public domain contracts: `GaiaWorkspace`, `GaiaWorkspaceKind`, `GaiaWorkspaceState`, `GaiaStorageMode`, `GaiaProviderFamily`, `GaiaStorageSelection`, `GaiaSyncPolicy`, `GaiaConflictStrategy`, `GaiaSyncResult`, `GaiaSyncReport`, `GaiaCloneDestination`, `GaiaCloneSyncReport`, `GaiaStorageMigrationResult`, `GaiaFileEntry`, `GaiaErrorCode`, `GaiaDirectStoragePort`, `GaiaHydraStoragePort`, path normalization and traversal rejection, deterministic checksums, secret redaction, and validation helpers.
- **`gaia_store.blood`, `gaia_store_p2.blood`, `gaia_store_p3.blood`, `gaia_store_p4.blood`** — Injectable durable persistence (`GaiaWorkspaceStore`, `DurableGaiaWorkspaceStore` with JSON snapshot export/reload) and local working-area store (`InMemoryWorkingAreaStore`) so workspace metadata and temporary workspace state never rely on process-global in-memory registries.
- **`gaia_backends.blood`, `gaia_backends_p2.blood`, `gaia_backends_p3.blood`, `gaia_backends_p4.blood`** — Independent storage port boundaries:
  - `GaiaDirectProviderPort<P>` (Google Drive & Backblaze B2) with Pandora grant validation (`verify_pandora_direct_grant`), expiry/revocation enforcement, and fault injection hooks.
  - `GaiaHydraAdapter` delegating directly to `kloks_blood.hydra.HydraStore` with explicit call tracking to prove backend isolation.
- **`gaia_service.blood` .. `gaia_service_p7.blood`** — Canonical `GaiaService<D, H>` implementing `GaiaServicePort`:
  - Workspace lifecycle: `create_workspace`, `get_workspace`, `list_workspaces`, `update_workspace`, `delete_workspace`, `expire_temporary_workspaces`.
  - Filesystem CRUD: `mkdir`, `write_file`, `write_text_file`, `read_file`, `read_text_file`, `list_files`, `stat_file`, `delete_file` (text and binary payloads, normalized traversal-safe paths, strict owner isolation, active-state enforcement).
  - Local working area & synchronization: `sync` and `sync_detailed` (manual, on-write when configured, upload/download reconciliation, `PrimaryWins`/`BackupWins`/`NewestWins`/`FailOnConflict` conflict handling, partial failure isolation where any failure sets `success = false`).
  - Clone replication: `add_clone_destination`, `remove_clone_destination`, `list_clone_destinations`, `sync_clones` (multi-destination direct-provider replication with per-destination status, `last_synced_ms`, failure isolation, partial success reporting, and retry; explicitly rejected on `HydraManaged` workspaces so Gaia never competes with Hydra's own replication engine).
  - Explicit storage migration: `migrate_storage_backend` (`copy -> checksum verify -> cutover`).
- **`gaia_integrations.blood`** — KloksBLOOD service integrations:
  - **Mycelium Alpha**: `register_gaia_with_mycelium`, `route_gaia_request`, and `release_gaia_route` (`gaia.v1` service discovery and least-loaded instance routing).
  - **Techne**: `GaiaTechneExecutor<D, H>` implementing `WorkflowNodeExecutor` (`contract_version = 1`, `adapter_id = "gaia.v1"`, `node_kinds = ["gaia_workspace"]`).

## Responsibilities & Boundaries

Gaia owns:
- Workspace identity, owner isolation, durable metadata, and lifecycle transitions.
- Persistent and temporary workspace creation, lookup, listing, metadata update, expiry cleanup, and safe deletion.
- Logical root and path semantics, directory creation, binary/text file CRUD, and path traversal rejection.
- Local working-area management and bidirectional synchronization with conflict strategies and failure isolation.
- Direct-provider clone replication coordination.
- Explicit storage backend migration with copy, checksum verification, and cutover.

Gaia does not own:
- Provider-specific HTTP transport, pagination, or wire auth (provider services own this).
- Permanent credentials (Pandora owns accounts, vault envelopes, and scoped grants).
- Hydra Head/Shard replication, mirror selection, integrity, backup, or recovery.
- Compute execution (Karma), resource placement (Gravity), development workflows (Ferna), or workflow graph execution (Techne).

## Storage Routing

```text
Application / Techne node / Mycelium Alpha
                 |
            Gaia (gaia.v1)
                 |
       workspace.storage.mode
          /               \
   DirectProvider      HydraManaged
        |                   |
  Pandora grant       Hydra service
        |                   |
  Google Drive      Folder -> Main Head -> Shards
  Backblaze B2      replication / integrity / backup / recovery
        |
 provider-native resource
```

## Behavioral Parity with Original Kloks

Gaia ports the workspace capabilities from `DINILMUSICK/Kloks` (`WorkspaceService.ts`, `WorkspaceFS.ts`, `WorkingWorkspaceService.ts`, `RemoteWorkspaceService.ts`, `SyncEngine.ts`, `WorkspaceCloneSyncEngine.ts`, `workspaceSyncEngine.ts`, `workspaceCloneSyncCore.ts`, `workspaceFileCore.ts`, `workspaceStorageDetailsCore.ts`, and storage provider contracts) into a standalone, effect-pure native Blood service.

## Verification

Covered by `gaia_tests.blood` .. `gaia_tests_p4.blood` and `gaia_property_tests.blood`:
- Persistent and temporary workspace lifecycles, expiry enforcement, and safe cleanup.
- Owner isolation across all workspace, filesystem, sync, clone, and migration operations.
- Binary and text file CRUD, directory creation, path normalization, and traversal rejection.
- Direct Google Drive and Backblaze B2 storage via mocked provider ports with zero Hydra invocations.
- Hydra-managed workspace creation and file operations delegating to `kloks_blood.hydra` with zero direct provider invocations.
- Bidirectional sync, conflict strategies, and partial failure reporting (`success == false`).
- Multi-destination clone replication with per-destination status, failure isolation, and Hydra-mode rejection.
- Explicit storage backend migration (`DirectProvider -> HydraManaged`) with checksum verification.
- Restart/reload recovery from durable workspace metadata snapshots.
- Expired/revoked Pandora grant rejection and credential redaction in error messages.
- Mycelium Alpha registration/routing and Techne workflow node execution.
- Deterministic property-based tests (`property:` prefix) for path safety, normalization idempotency, and checksum determinism.
