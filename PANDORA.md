# Pandora — Standalone Account and Credential Management Service (`pandora.v1`)

**Pandora** is the central, independently reusable account management, secure credential vault, and account-access broker service for the Kloks ecosystem in native **Blood** (`.blood`).

Pandora replaces the legacy **SRKL** concept. It is usable by any application or service—such as **Terra**, **Hydra**, **Ferna**, **Karma**, or external standalone applications—with zero dependency on Karma, Gravity, or ATAX.

---

## 1. Architecture & Boundaries

Pandora separates account ownership, encrypted secret storage, and scoped access brokering into three logical subsystems behind one stable public contract (`pandora.v1`):

| Subsystem | Module | Responsibility |
| :--- | :--- | :--- |
| **Public Contract** | `pandora_contract.blood` | Typed requests, responses, non-secret references (`ProviderAccountRecord`, `CredentialRef`, `ScopedAccessGrant`), structured `PandoraError` taxonomy, and secret redaction utilities. |
| **Persistence & Crypto** | `pandora_storage.blood` | Isolated `KeyManagementService` trait (`InMemoryKms`), AAD-bound `VaultCipher` trait (`AuthenticatedStreamCipher`), durable `PandoraStore` trait (`MemoryPandoraStore` with JSON snapshot recovery), and canonical Supabase/PostgreSQL RLS schema (`supabase_canonical_schema_ddl`). |
| **Core Service & Broker** | `pandora_service.blood` | `PandoraService<S, K, C>` implementing Account Registry, Secure Credential Vault, Account Access Broker, `PandoraSingleGrantResolver` (implementing `PandoraCredentialResolver`), and `KloksProviderVerifier` integrating all six provider services. |
| **Verification Suite** | `pandora_tests.blood` | Deterministic unit tests, 6-provider verification tests, consumer integration tests, `std.Tape` property-based tests, and exhaustive 16-state broker authorization verification. |

### Architectural Boundaries

- **Pandora** owns accounts, encrypted credentials, service principals, scoped access grants, and access audit logs.
- **Provider services** (`github.blood`, `gitlab.blood`, `backblaze.blood`, `cloudflare.blood`, `neon.blood`, `supabase.blood`) own provider-specific HTTP APIs and never maintain separate permanent credential vaults.
- **Karma** owns generalized workload execution.
- **Gravity** owns resource routing.
- **ATAX** is a consumer, not a dependency.

### Replacing Legacy SRKL

The legacy TypeScript SRKL design (`SrklVaultAccessClient` / `SrklCredentialRegistry`) issued a presigned cloud storage URL plus decryption key material to clients, which downloaded the entire encrypted SQLite vault and populated plaintext credentials into client RAM.

Pandora eliminates this weakness by design:

- Consumers **never** receive bulk vault exports, presigned vault URLs, or encryption keys.
- Account discovery and vault inspection return **metadata and non-secret references only** (`ProviderAccountRecord`, `CredentialRef`, `ScopedAccessGrant`).
- Secret decryption happens strictly inside Pandora's vault boundary only when resolving a single valid, authorized, non-expired, non-revoked `ScopedAccessGrant` into a short-lived `PandoraCredentialGrant` wrapped in `PandoraSingleGrantResolver`.

---

## 2. Public Service Contract (`kloks_blood.pandora_contract`)

Contract version: `PANDORA_CONTRACT_VERSION = "pandora.v1"`.

### Operations Exposed by `PandoraService<S, K, C>`

- **Account Registry**:
  - `register_account(mut svc, RegisterAccountRequest, now_ms) -> ProviderAccountRecord`
  - `update_account(mut svc, UpdateAccountRequest, now_ms) -> ProviderAccountRecord`
  - `remove_account(mut svc, owner_id, account_id, now_ms) -> bool`
  - `get_account(svc, owner_id, account_id) -> ProviderAccountRecord`
  - `discover_accounts(svc, AccountDiscoveryQuery) -> Vec<ProviderAccountRecord>`
  - `list_accounts(svc, owner_id) -> Vec<ProviderAccountRecord>`
  - `verify_account(mut svc, owner_id, account_id, mut verifier, now_ms) -> AccountVerificationResult`
- **Secure Credential Vault**:
  - `register_credential(mut svc, RegisterCredentialRequest, now_ms) -> CredentialRef`
  - `rotate_credential(mut svc, RotateCredentialRequest, now_ms) -> CredentialRef`
  - `reencrypt_active_credential(mut svc, owner_id, account_id, now_ms) -> CredentialRef`
  - `revoke_credential(mut svc, owner_id, credential_id, now_ms) -> CredentialRef`
  - `delete_credential(mut svc, owner_id, credential_id, now_ms) -> bool`
  - `list_credential_refs(svc, owner_id, account_id) -> Vec<CredentialRef>`
- **Account Access Broker & Operations**:
  - `register_service(mut svc, RegisterServiceRequest, now_ms) -> ServicePrincipal`
  - `request_account_access(mut svc, AccountAccessRequest, now_ms) -> AccountAccessResult`
  - `validate_grant(svc, ServiceAuthContext, grant_id, now_ms) -> GrantValidationResult`
  - `revoke_grant(mut svc, owner_id, grant_id, now_ms) -> ScopedAccessGrant`
  - `resolve_scoped_grant(mut svc, ServiceAuthContext, grant_id, now_ms) -> PandoraCredentialGrant`
  - `resolver_for_grant(mut svc, ServiceAuthContext, grant_id, now_ms) -> PandoraSingleGrantResolver`
  - `list_audit_records(svc, owner_id) -> Vec<AuditRecord>`
  - `health(svc, now_ms, supported_verifiers) -> PandoraHealthStatus`

---

## 3. Subsystem Details

### A. Account Registry

- Supports **multiple accounts per provider** per owner, uniquely keyed by `(owner_id, provider_id, alias)`.
- Tracks account status (`Active`, `Disabled`, `Suspended`, `Revoked`), connection status (`Unverified`, `Connected`, `Degraded`, `AuthFailed`, `Unavailable`), service categories (`SourceControl`, `ObjectStorage`, `EdgePlatform`, `ServerlessDatabase`, `BackendPlatform`, `Deployment`, `Compute`, `AiInference`, `General`), auth scheme, capability references, organization, and arbitrary key-value metadata.
- Removing an account automatically revokes all active grants and purges associated encrypted credential records.

### B. Secure Credential Vault

- Supports primary + optional secondary secrets (e.g., Backblaze B2 Key ID + Application Key) serialized into an internal `VaultSecretPayload` and encrypted into an AAD-bound `EncryptedEnvelope`.
- **AAD Binding**: Every envelope binds `pandora:v1|<owner_id>|<account_id>|<provider_id>|<credential_id>|<version>` into both keystream derivation and authentication tag verification. Any tampering with ciphertext, tag, or record ownership/account binding fails closed with `PandoraErrorKind.DecryptionFailed`.
- **Key Management Separation**: Encryption keys are accessed exclusively through `KeyManagementService` (`active_key_id`, `get_key_material`, `key_status`) and are **never** written to `PandoraStore`, snapshots, or Supabase tables.
- **Lifecycle**: Supports credential rotation (marking prior versions `Rotated` and optionally revoking existing grants), KMS envelope re-encryption (`reencrypt_active_credential`), expiry enforcement, cascading revocation (`revoke_credential` revokes all active grants backed by that credential), and permanent deletion.

### C. Account Access Broker

`request_account_access` executes a strict 7-step pipeline:

1. **Authenticate** requesting service (`ServiceAuthContext` checked against hashed `ServicePrincipal.token_hash`, active status, and owner boundary).
2. **Authorize** requested `provider_id`, `ServiceCategory`, and `required_scopes` against the service principal's policy.
3. **Idempotency** check: duplicate/concurrent requests with the same `(service_id, idempotency_key)` return the existing active grant without creating duplicate grants.
4. **Resolve** an eligible active account within `(owner_id, provider_id)`. If multiple accounts match and no `account_id` or `account_alias` disambiguates them, Pandora fails with `Conflict` rather than silently picking an account. Never falls back to a disabled or unauthorized account.
5. **Verify** the account has an active, non-expired, non-revoked credential carrying all requested provider scopes.
6. **Issue** a least-privilege `ScopedAccessGrant` containing **only** the requested scopes, with TTL capped by both `principal.max_grant_ttl_ms` and `credential.expires_at_ms`.
7. **Audit & Return** a sanitized `AuditRecord` and structured `AccountAccessResult` containing the grant handle (never raw secrets).

---

## 4. Security Model

- **Owner Isolation**: Every registry, vault, grant, verification, and audit call validates `owner_id` and fails with `OwnerAccessDenied` on cross-owner access.
- **Service Isolation**: Grants are bound to `(owner_id, service_id)`. Service B cannot validate or resolve a grant issued to Service A.
- **Least Privilege**: Grants carry only the requested scopes; `PandoraSingleGrantResolver` enforces `has_all_scopes`, expiry, and revocation on every downstream provider call.
- **Secret Redaction**: `RegisterCredentialRequest`, `RotateCredentialRequest`, `RegisterServiceRequest`, `ServiceAuthContext`, and `KmsKeyEntry` intentionally omit `@derive(Show)`. All `PandoraError` messages and `AuditRecord.detail` entries pass through `redact_diagnostic_message`.
- **Cipher Plug-in Note**: `AuthenticatedStreamCipher` provides a deterministic, effect-free pure-Blood AAD-authenticated reference cipher for sandboxed VM and native tests. Production deployments plug a native audited AES-256-GCM / ChaCha20-Poly1305 implementation into `VaultCipher` and an external KMS/HSM into `KeyManagementService`.

---

## 5. Persistence Model & Canonical Supabase Schema

`PandoraStore` defines the durable persistence contract for accounts, encrypted credentials, grants, service principals, and audit records, plus full JSON snapshot export/import (`export_snapshot_json` / `import_snapshot_json`).

`supabase_canonical_schema_ddl()` provides the canonical PostgreSQL/Supabase DDL for:

- `public.pandora_accounts` (`UNIQUE (owner_id, provider_id, alias)`)
- `public.pandora_credentials` (stores `envelope_json JSONB` only — **no encryption key columns**)
- `public.pandora_service_principals` (stores `token_hash` only — **no raw tokens**)
- `public.pandora_grants` (`UNIQUE (service_id, idempotency_key)`)
- `public.pandora_audit_log`
- Row-Level Security (`ENABLE ROW LEVEL SECURITY`) enabled on all owner-scoped tables.

---

## 6. Provider Service Integration

Pandora integrates with all six KloksBLOOD provider services through `ProviderVerifier` and `KloksProviderVerifier<T: HttpTransport + std.Storable>`:

- `kloks_blood.github.GitHubService`
- `kloks_blood.gitlab.GitLabService`
- `kloks_blood.backblaze.BackblazeService`
- `kloks_blood.cloudflare.CloudflareService`
- `kloks_blood.neon.NeonService`
- `kloks_blood.supabase.SupabaseService`

During `verify_account`, Pandora issues an ephemeral internal verification grant, wraps it in `PandoraSingleGrantResolver`, and delegates to the provider service's `ProviderService.verify_account` contract. If a provider has no registered verifier, Pandora cleanly returns `PandoraErrorKind.UnsupportedProvider` and remains fully functional for account storage and access brokering.

---

## 7. Consumer Integration Examples

### Terra requesting a Cloudflare account for deployment

```blood
let access = pandora.request_account_access(
    kloks_blood.pandora_contract.AccountAccessRequest {
        auth: terra_auth
        provider_id: "cloudflare"
        selection: kloks_blood.pandora_contract.AccountSelectionCriteria.by_alias("edge-prod")
        purpose: "deploy worker release v1.4"
        required_scopes: ["workers:write"]
        requested_ttl_ms: 120000u64
        idempotency_key: .Some("terra-deploy-v1.4")
    },
    now_ms,
)?
let grant_id = access.grant.unwrap().grant_id
let resolver = pandora.resolver_for_grant(terra_auth, grant_id, now_ms)?
let cf = kloks_blood.cloudflare.CloudflareService.new(move transport, move resolver)
```

### Hydra requesting a Backblaze B2 account for storage operations

```blood
let access = pandora.request_account_access(
    kloks_blood.pandora_contract.AccountAccessRequest {
        auth: hydra_auth
        provider_id: "backblaze"
        selection: kloks_blood.pandora_contract.AccountSelectionCriteria.by_alias("b2-primary")
        purpose: "sync shard snapshot"
        required_scopes: ["b2:readBuckets", "b2:writeFiles"]
        requested_ttl_ms: 180000u64
        idempotency_key: .Some("hydra-sync-42")
    },
    now_ms,
)?
let resolver = pandora.resolver_for_grant(hydra_auth, access.grant.unwrap().grant_id, now_ms)?
let b2 = kloks_blood.backblaze.BackblazeService.new(move transport, move resolver)
```

### Ferna requesting a GitHub account for repository operations

```blood
let access = pandora.request_account_access(
    kloks_blood.pandora_contract.AccountAccessRequest {
        auth: ferna_auth
        provider_id: "github"
        selection: kloks_blood.pandora_contract.AccountSelectionCriteria.by_alias("org-prod")
        purpose: "open feature pull request"
        required_scopes: ["read:user", "repo:write"]
        requested_ttl_ms: 60000u64
        idempotency_key: .Some("ferna-pr-91")
    },
    now_ms,
)?
let resolver = pandora.resolver_for_grant(ferna_auth, access.grant.unwrap().grant_id, now_ms)?
let gh = kloks_blood.github.GitHubService.new(move transport, move resolver)
```

### Karma requesting a compute/database provider grant

```blood
let access = pandora.request_account_access(
    kloks_blood.pandora_contract.AccountAccessRequest {
        auth: karma_auth
        provider_id: "neon"
        selection: kloks_blood.pandora_contract.AccountSelectionCriteria.by_category(.ServerlessDatabase)
        purpose: "provision ephemeral test branch"
        required_scopes: ["projects:read", "branches:write"]
        requested_ttl_ms: 90000u64
        idempotency_key: .Some("karma-exec-77")
    },
    now_ms,
)?
```

---

## 8. Testing & Verification

```sh
blood check
blood lint
blood test
blood test --engine vm
blood test --engine vm -k "property:" --seeds 0:16
```

All Pandora modules pass the repository's zero-host-effect audit (`0 needs {` declarations) and are verified deterministically without live provider credentials.
