# Hydra Storage & Data-Management Service (`kloks_blood`)

Hydra is the storage and data-management service in `KloksBLOOD`. It retains full ownership of storage semantics, Folder → Head → Shard (`HydraStore`) lifecycle, Hydrive compatibility, replication, mirroring, backup/recovery, integrity verification, and storage policies while integrating cleanly with KloksBLOOD's independent provider and infrastructure services.

## Architectural Boundary

```text
Hydra Domain Logic (kloks_blood.hydra, hydra_engines, hydrive)
        │
        ├──► Pandora (kloks_blood.pandora_service)       ── Account discovery & scoped credential grants
        ├──► Gravity (kloks_blood.gravity)               ── Storage resource & mirror selection
        ├──► Hydra Provider Adapter (hydra_provider_adapter)
        │        └──► Independent Provider Services (backblaze, cloudflare, supabase, github, gitlab)
        │                 └──► External Provider APIs
        └──► Karma (kloks_blood.karma_engine)            ── Generalized computational workloads ONLY
```

| Service | Ownership Question | Boundary Rule |
|---|---|---|
| **Hydra** | *What storage lifecycle, replication, integrity, and policy rules apply?* | Owns Folder → Head → Shard, Hydrive compat, primary/mirror sync, backup/recovery, discovery normalization, and metadata. |
| **Pandora** | *Who can access which provider account?* | Sole authority for account discovery, multi-account resolution, and scoped short-lived credential grants. Hydra stores **zero** permanent credentials. |
| **Gravity** | *Which storage resource or mirror destination is appropriate?* | Evaluates storage candidates by durability, capacity, latency, cost, health, and provider-diversity exclusions. No duplicated routing algorithms in Hydra. |
| **Provider Services** | *How do we communicate with the external storage provider?* | `backblaze.blood`, `cloudflare.blood`, `supabase.blood`, `github.blood`, `gitlab.blood` encapsulate all external provider API communication. |
| **Karma** | *How should generalized compute workloads execute?* | Used **only** for heavy computation (bulk transformation, bulk processing, data analysis, computational integrity verification, archive processing). Routine storage ops (`upload`, `download`, `list`, `delete`, `replicate`, `mirror`, `sync`, `backup`, `restore`) are rejected from Karma. |

## Modules

### Preserved Existing Modules (Unchanged Public Contracts)
- `kloks_blood.hydra` (`hydra_domain.blood`..`p5.blood`): Canonical **Folder → Head → Shard** model (`HydraStore`, `HydraFolder`, `HydraHead`, `HydraShard`, `HydraAsset`, `SyncCheckpoint`, `MainHeadReadView`, `compute_manifest_checksum`, `contains_forbidden_secret_pattern`).
- `kloks_blood.hydra_adapter` (`hydra_adapter.blood`..`p3.blood`): `HeadStorageAdapter` trait and `MemoryHeadStorageAdapter`.
- `kloks_blood.hydra_engines` (`hydra_engines.blood`..`p6.blood`): Integrity Engine, Sync Engine, and Diversification Engine (`assess_folder_diversification`, `DiversificationAdvisor`).
- `kloks_blood.hydrive` (`hydrive.blood`): Preserved `HydriveCompatAdapter` delegating to `HydraStore`.

### Newly Added Alignment Modules
- `kloks_blood.hydra_provider_adapter` (`hydra_provider_adapter.blood`..`p7.blood`):
  - **Backblaze B2** (`p2`–`p3`): Bucket discovery/creation, object upload/download, paginated object listing, version listing, version deletion, metadata lookup, and multipart upload via `kloks_blood.backblaze.BackblazeService`.
  - **Cloudflare** (`p4`): Account, R2 bucket, and KV namespace discovery, R2 bucket creation, KV put/get/delete via `kloks_blood.cloudflare.CloudflareService`, plus explicit boundary error (`cloudflare_r2_object_plane_boundary_error`) for S3-signed R2 data-plane operations not yet exposed by `cloudflare.blood`.
  - **Supabase** (`p5`): Project discovery, storage config & bucket discovery via `kloks_blood.supabase.SupabaseService`, plus explicit replication boundary guard (`supabase_replication_boundary_error`) preventing Supabase from being misused as bulk replication infrastructure.
  - **GitHub & GitLab** (`p6`–`p7`): Repository/project discovery, tree listing, and file read/write via `kloks_blood.github.GitHubService` and `kloks_blood.gitlab.GitLabService`, preserving `HydraResourceKind.GitRepository` vs `HydraResourceKind.ObjectBucket`.
  - **Neon Boundary** (`hydra_provider_adapter.blood`): `neon_storage_boundary_error` documents why `neon.blood` is intentionally not integrated as an object/file storage provider (Hydra's storage metadata uses `HydraStore` and has no current Neon-backed relational database requirement).
- `kloks_blood.hydra_service` (`hydra_service.blood`..`p6.blood`):
  - **Pandora Integration** (`p2`): `discover_authorized_accounts`, `request_storage_grant`, `validate_storage_grant`, `revoke_storage_grant`, `resolve_grant_for_provider` enforcing multi-account support, owner isolation, and redacted error messages.
  - **Discovery & Root-Cause Fix for Missing Listings** (`p3`–`p4`): `discover_and_register_backblaze_shards`, `sync_backblaze_bucket_assets`, `discover_and_register_github_shards`, `discover_and_register_gitlab_shards`, `discover_and_register_cloudflare_shards`, `discover_and_register_supabase_shards`, and `list_unified_assets`. Previously, Hydra lacked a Pandora-authorized multi-account discovery and normalization pipeline feeding `HydraStore`, causing GitHub shards and Backblaze bucket assets not to appear in unified listings. Discovered resources are now idempotently normalized into `HydraShard` records and synced bucket objects appear on folder Main Heads with full provider/account attribution.
  - **Gravity Storage & Mirror Selection** (`p5`): `build_default_storage_gravity`, `register_storage_candidate`, `select_storage_resource`, and `select_mirror_destination`. Mirror selection strictly excludes all normalized provider families already used by a folder's heads—ensuring two accounts on the same provider (e.g. `b2-primary` and `b2-secondary`) never satisfy provider diversity.
  - **Karma Computational Offload & Backup/Recovery Lifecycle** (`p6`): `is_routine_storage_operation`, `submit_computational_workload`, `consume_karma_result`, `record_backup`, and `record_recovery`.

## Security & Privacy Guarantees
- Zero permanent provider credentials stored in Hydra.
- All external provider calls resolve short-lived scoped grants through `PandoraSingleGrantResolver`.
- Expired, revoked, or cross-owner grant requests fail explicitly without silent fallback to another account.
- Provider and Pandora errors pass through `kloks_blood.karma_contract.redact_sensitive_text` before surfacing.

## Verification
- Existing Hydra tests (`hydra_tests*.blood`) preserved intact.
- Alignment test suite (`hydra_alignment_tests.blood`..`p4.blood`) covers Pandora multi-account discovery/grants/revocation/expiry/owner isolation, Backblaze/Cloudflare/Supabase/GitHub/GitLab adapter flows, Neon/Supabase/R2 boundaries, GitHub shard + Backblaze asset unified listing root-cause fix, Gravity provider-diversity mirror selection, Karma routine-op rejection + compute offload, and 16-seed `std.Tape` property tests.
