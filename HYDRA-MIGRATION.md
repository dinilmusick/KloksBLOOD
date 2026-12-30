# Hydra Folder / Head / Shard Architecture & Migration Guide (`kloks_blood`)

## Architecture Overview

`kloks_blood` implements the canonical **Folder → Head → Shard** storage model across three separated modules:

1. **`kloks_blood.hydra` (`hydra_domain.blood`)** — Provider-agnostic domain model:
   - **Folder (`HydraFolder`)**: Logical collection of assets (`GitRepository`, `Photography`, `Documents`, `SoftwareProject`, `GeneralFiles`, `Custom(str)`). Creating a Folder never provisions storage or Heads automatically.
   - **Head (`HydraHead`)**: Complete, independently stored representation of a Folder backed by 1+ Shards.
   - **Shard (`HydraShard`)**: Underlying storage resource, provider account alias (`account_ref`, credential-guarded), and storage namespace (`namespace_ref`). Provider families are normalized generic strings—no concrete providers are hardcoded in the domain model.
   - **Main Head Semantics**: Whenever a Folder has Heads configured, exactly one Head is designated `HeadRole.Main`. All normal reads (`read_from_main_head`) and writes (`write_asset_to_main_head`) use the Main Head. Secondary Heads are synchronization destinations (`MAIN HEAD -> SECONDARY HEADS`). Reassignment (`reassign_main_head`) is always explicit and blocks promoting a stale Head unless explicitly authorized.

2. **`kloks_blood.hydra_adapter` (`hydra_adapter.blood`)** — Provider-agnostic storage adapter boundary:
   - Native Blood `trait HeadStorageAdapter` (`adapter_name`, `write_head_snapshot`, `read_head_snapshot`, `sync_head_from_snapshot`, `read_head_checksum`).
   - Deterministic `MemoryHeadStorageAdapter` reference implementation with fault-injection hooks for verification.

3. **`kloks_blood.hydra_engines` (`hydra_engines.blood`)** — Separated engines:
   - **Integrity Engine**: `compare_head_versions`, `verify_head_integrity`, deterministic `fnv1a64:` manifest checksums.
   - **Synchronization Engine**: `plan_sync`, `execute_sync` (`OnDemand` and `Scheduled`), `resume_interrupted_sync` with durable `SyncCheckpoint` recovery and per-Head failure isolation.
   - **Diversification Engine**: `assess_folder_diversification` (detects single-Head lack of redundancy, same-provider-family Heads, and specifically flags different accounts under the same provider family as non-independent) and `DiversificationAdvisor` (`evaluate_new_provider`, `approve_recommendation`, `reject_recommendation`). Recommendations are strictly `Pending` until explicitly approved by the owner—no automatic Head creation or data copying ever occurs.

## Removed Obsolete Concepts

The following legacy concepts and invariants have been removed (not merely renamed):

- `Hydrive` / drive-per-copy storage layouts
- `Primary Drive` / `Mirror Drive` / `Third Mirror`
- `Mirror Drive Visualizer`
- Equal-capacity mirror matching & mirror capacity parity
- Intra-drive mirroring & fixed mirror counts
- Mandatory provider-family separation blocking between two drive layouts (replaced by non-blocking diversification warnings + owner-authorized recommendations)

## Migration from `kloks_blood.hydrive`

| Legacy Concept (`hydrive.blood` 0.3.0) | Canonical Replacement (`kloks_blood.hydra` / `hydra_engines`) |
|---|---|
| `HydriveRecord` / `register_drive` | `HydraFolder` (`create_folder`) + `HydraHead` (`add_head`) |
| `HydraShard` with `role: Primary \| Mirror` | `HydraShard` (provider-agnostic resource) attached to a `HydraHead` (`HeadRole.Main \| Secondary`) |
| `ProviderIndependenceViolation` hard block | `assess_folder_diversification` (`DiversificationWarning`) + `DiversificationAdvisor` |
| `place_asset` + `record_verified_replica` | `write_asset_to_main_head` + `execute_sync` (`MAIN -> SECONDARY`) + `verify_head_integrity` |

### Temporary Compatibility Boundary

`kloks_blood.hydrive` (`hydrive.blood`) is retained as a thin, deprecated `HydriveCompatAdapter` delegating directly to `kloks_blood.hydra.HydraStore` without obsolete mirror-parity invariants.

- **Removal boundary**: `kloks_blood` **`0.4.0`** (`COMPAT_REMOVAL_VERSION = "0.4.0"`).
- Consumers should migrate imports from `kloks_blood.hydrive` to `kloks_blood.hydra`, `kloks_blood.hydra_adapter`, and `kloks_blood.hydra_engines` before `0.4.0`.

## Service Alignment Reference

For the aligned KloksBLOOD service architecture—including Pandora account/grant authority, Gravity storage & mirror selection, normalized provider adapters (`backblaze`, `cloudflare`, `supabase`, `github`, `gitlab`, and the `neon` boundary), Karma compute-only delegation, and unified asset/shard discovery—see [`HYDRA.md`](HYDRA.md).
