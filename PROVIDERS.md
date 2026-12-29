# KloksBLOOD Provider Integration Services

Standardized, independently reusable third-party provider integration services in native **Blood** (`.blood`). Higher-level services—such as **Karma**, **Pandora**, **Ferna**, **Hydra**, and **Terra**—can consume these services directly without implementing provider-specific HTTP, authentication, pagination, rate-limit, or error-normalization logic themselves.

---

## 1. Architecture & Boundaries

### Design Principles

- **Independent Foundation**: Provider services live in `KloksBLOOD` with zero dependency on `karma.blood`, `gravity.blood`, `hydra_*.blood`, or ATAX.
- **No Competing Credential Vault**: Provider services never store permanent credentials. They consume scoped, revocable, short-lived grants through the Pandora boundary (`PandoraCredentialResolver`).
- **Shared Contract, Preserved Specificity**: Every provider implements `kloks_blood.provider_contract.ProviderService`, while preserving native provider semantics (e.g., Backblaze B2 dynamic `apiUrl`/`uploadUrl` sessions, Cloudflare Workers/R2/KV separation, Neon Management API vs. Direct Postgres Wire, Supabase Management API vs. Direct DB/Storage/Data API).
- **Reusable Transport & Communication**: All six services share `kloks_blood.provider_http.ProviderClient<T, P>` over the `HttpTransport` trait, avoiding six duplicated HTTP stacks and enabling deterministic unit tests without live credentials.

### Explicit Non-Goals (Architectural Boundaries)

These modules are **provider integration services only**. They intentionally do **not** implement:
- Karma workload orchestration
- Gravity routing
- Pandora permanent credential storage
- Ferna development workflows
- Terra deployment lifecycle management
- Hydra storage replication

---

## 2. Shared Provider Contract (`provider_contract.blood`)

All provider services implement `kloks_blood.provider_contract.ProviderService`:

```blood
pub trait ProviderService {
    fn provider_identity(svc: Self) -> ProviderIdentity
    fn auth_requirement(svc: Self) -> AuthRequirement
    fn discover_capabilities(svc: Self) -> ProviderCapabilities
    fn supports_operation(svc: Self, operation_id: str) -> bool
    fn list_configured_accounts(svc: Self) -> Vec<str>
    fn verify_account(
        mut svc: Self,
        account_alias: str,
        now_ms: u64,
    ) -> AccountIdentity fails { ProviderError }
    fn check_health(
        mut svc: Self,
        account_alias: str,
        now_ms: u64,
    ) -> ConnectionHealth fails { ProviderError }
}
```

Key contract types:
- **Identity & Discovery**: `ProviderIdentity`, `ProviderFamily`, `ProviderCapabilities`, `CapabilityDescriptor`, `CapabilityCategory`.
- **Account & Auth**: `AccountIdentity` (resolved independently of secret material), `AuthRequirement`, `AuthScheme` (`BearerToken`, `PrivateTokenHeader`, `BasicKeyPair`, `ApiKeyHeader`, `SessionToken`, `CustomHeader`).
- **Pagination**: `PageRequest` (`page`, `per_page`, `cursor`) and `PageInfo` (`page`, `per_page`, `next_cursor`, `has_more`, `total_count`).
- **Rate Limits & Retries**: `RateLimitInfo` (`limit`, `remaining`, `reset_at_ms`, `retry_after_ms`) and `RetryPolicy` (`max_attempts`, `initial_backoff_ms`, `max_backoff_ms`, `retry_on_rate_limit`, `retry_on_server_error`, `retry_on_timeout`).
- **Health & Execution Metadata**: `ConnectionHealth`, `HealthStatus` (`Healthy`, `Degraded`, `Unauthorized`, `Unhealthy`), `OperationStatus`, `OperationState`, `ProviderResponse<T>`.
- **Normalized Errors**: `ProviderError` and `ProviderErrorKind` (`AccountNotFound`, `AuthInvalid`, `AuthExpired`, `CredentialRevoked`, `PermissionDenied`, `NotFound`, `Conflict`, `BadRequest`, `RateLimited`, `Timeout`, `NetworkFailure`, `ProviderUnavailable`, `MalformedResponse`, `UnsupportedOperation`, `Unknown`).

---

## 3. Reusable HTTP Foundation (`provider_http.blood`)

`ProviderClient<T: HttpTransport, P: PandoraCredentialResolver>` centralizes:
- **HTTP Methods & Serialization**: `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` with `std.json.encode` / `decode_json<T>` (mapping parse failures to `ProviderErrorKind.MalformedResponse`).
- **Authentication Injection**: Applies `BearerToken`, `PrivateTokenHeader`, `BasicKeyPair` (pure-Blood RFC 4648 Base64), `ApiKeyHeader`, `SessionToken`, or `CustomHeader` from the resolved Pandora grant. Also exposes `execute_url` with an explicit auth header override for providers that issue session/upload tokens on dynamic hosts (e.g., Backblaze B2).
- **Retry & Rate-Limit Handling**: Retries transient `429`, `5xx`, and transport `Timeout`/`NetworkReset` errors according to `RetryPolicy` while failing fast on `401`, `403`, `404`, `422`, expired grants, revoked grants, and missing scopes. Parses `X-RateLimit-*`, `RateLimit-*`, and `Retry-After` headers.
- **Pagination Utilities**: `build_page_query`, `append_query`, `parse_link_next_url`, `extract_header`, and `url_encode_segment`.
- **Safe Request Tracing**: Records `RequestTrace` entries with all sensitive headers (`Authorization`, `PRIVATE-TOKEN`, `X-Auth-Key`, `Cookie`, etc.) redacted via `redact_secret` and `sanitize_diagnostic_text`.
- **Deterministic Testing**: Provides `MockHttpTransport` for queuing responses and transport faults and inspecting recorded outgoing requests.

---

## 4. Pandora Authentication Integration

All six services accept a generic `P: PandoraCredentialResolver`:

```blood
pub trait PandoraCredentialResolver {
    fn resolve_grant(
        resolver: Self,
        cred_ref: PandoraCredentialRef,
        now_ms: u64,
    ) -> PandoraCredentialGrant fails { ProviderError }

    fn list_account_aliases(
        resolver: Self,
        provider_id: str,
    ) -> Vec<str>
}
```

### Expectations for Pandora

1. **Multi-Account Support**: Multiple aliases per provider (e.g., `"personal"`, `"org-prod"`, `"ci-bot"`) are isolated per request via `account_alias`.
2. **Scoped Grants**: Each provider operation declares its required scopes; `ProviderClient` verifies `grant.has_all_scopes(required_scopes)` before issuing any network call.
3. **Expiration & Revocation**: Expired grants (`now_ms >= expires_at_ms`) fail with `ProviderErrorKind.AuthExpired`; revoked grants fail with `ProviderErrorKind.CredentialRevoked`.
4. **Zero Secret Leakage**: Raw secrets are never written to `RequestTrace`, `ProviderError.message`, `GrantDiagnosticSummary`, or `AccountIdentity`. Error bodies returned by upstream providers are sanitized against the active secret value before surfacing.
5. **Testing**: `MockPandoraResolver` implements `PandoraCredentialResolver` in memory for deterministic CI and unit testing.

---

## 5. Individual Provider Services

| Module | Service | API Version | Default Base URL | Auth Scheme |
| :--- | :--- | :--- | :--- | :--- |
| `github.blood` | `GitHubService<T, P>` | `2022-11-28` | `https://api.github.com` | `BearerToken` (`Authorization`) |
| `gitlab.blood` | `GitLabService<T, P>` | `v4` | `https://gitlab.com/api/v4` | `PrivateTokenHeader` (`PRIVATE-TOKEN`) |
| `backblaze.blood` | `BackblazeService<T, P>` | `b2api/v3` | `https://api.backblazeb2.com` | `BasicKeyPair` -> B2 session & upload tokens |
| `cloudflare.blood` | `CloudflareService<T, P>` | `v4` | `https://api.cloudflare.com/client/v4` | `BearerToken` (`Authorization`) |
| `neon.blood` | `NeonService<T, P>` | `v2` | `https://console.neon.tech/api/v2` | `BearerToken` (`Authorization`) |
| `supabase.blood` | `SupabaseService<T, P>` | `v1` | `https://api.supabase.com/v1` | `BearerToken` (`Authorization`) |

### GitHub (`kloks_blood.github`)
- **Operations**: `verify_account`, `check_health`, `list_repositories`, `get_repository`, `create_repository`, `list_branches`, `get_branch`, `list_commits`, `get_file_content`, `put_file_content`, `list_pull_requests`, `create_pull_request`, `list_issues`, `create_issue`, `list_workflows`, `list_workflow_runs`, `dispatch_workflow`, `list_releases`, `create_release`, `list_artifacts`.
- **Notes**: Sends `X-GitHub-Api-Version: 2022-11-28` and `Accept: application/vnd.github+json`; parses `Link` pagination headers. Supports custom base URLs for GitHub Enterprise Server via `GitHubService.with_base_url`.

### GitLab (`kloks_blood.gitlab`)
- **Operations**: `verify_account`, `check_health`, `list_projects`, `get_project`, `create_project`, `get_repository_tree`, `get_repository_file`, `list_branches`, `create_branch`, `list_commits`, `list_merge_requests`, `create_merge_request`, `list_issues`, `create_issue`, `list_pipelines`, `trigger_pipeline`, `get_pipeline_status`, `list_pipeline_jobs`, `list_releases`, `create_release`.
- **Notes**: URL-encodes project paths (`group/project` -> `group%2Fproject`), reads `X-Next-Page`/`X-Total` pagination headers, and supports self-hosted GitLab instances via `GitLabService.with_base_url`.

### Backblaze B2 (`kloks_blood.backblaze`)
- **Operations**: `authorize_account`, `verify_account`, `check_health`, `list_buckets`, `create_bucket`, `get_upload_url`, `upload_file`, `download_file_by_name`, `list_file_names`, `list_file_versions`, `delete_file_version`, `get_file_info`, `start_large_file`, `get_upload_part_url`, `upload_part`, `finish_large_file`.
- **Provider-Specific Preservation**: Preserves B2's two-step authorization model (`b2_authorize_account` with Basic Auth returning account-specific `apiUrl`, `downloadUrl`, and session `authorizationToken`) and per-bucket/per-part upload URLs (`b2_get_upload_url` / `b2_get_upload_part_url`) with distinct upload tokens and `X-Bz-*` headers.

### Cloudflare (`kloks_blood.cloudflare`)
- **Operations**: `verify_account`, `check_health`, `discover_accounts`, `list_zones`, `list_dns_records`, `create_dns_record`, `list_workers`, `get_worker_script`, `put_worker_script`, `list_worker_deployments`, `list_worker_routes`, `create_worker_route`, `list_r2_buckets`, `create_r2_bucket`, `list_kv_namespaces`, `create_kv_namespace`, `kv_get_value`, `kv_put_value`, `kv_delete_value`, `discover_account_resources`.
- **Provider-Specific Preservation**: Unwraps Cloudflare v4 `{ success, errors, result, result_info }` envelopes (surfacing Cloudflare error codes when `success == false`) and keeps **Workers**, **R2**, **KV**, and **Zones/DNS** explicitly separated both in capability descriptors and in `CloudflareResourceInventory`.

### Neon (`kloks_blood.neon`)
- **Operations**: `verify_account`, `check_health`, `list_projects`, `get_project`, `create_project`, `delete_project`, `list_branches`, `create_branch`, `list_endpoints`, `create_endpoint`, `update_endpoint_compute`, `get_connection_metadata`, `list_databases`, `create_database`, `list_roles`, `get_project_status`.
- **Provider-Specific Preservation**: Explicitly distinguishes `NeonAccessPlane.ManagementApi` from `NeonAccessPlane.DirectPostgresWire`. `get_connection_metadata` redacts embedded PostgreSQL passwords from the returned connection URI before returning `NeonConnectionMetadata`.

### Supabase (`kloks_blood.supabase`)
- **Operations**: `verify_account`, `check_health`, `list_organizations`, `list_projects`, `get_project`, `create_project`, `get_project_status`, `pause_project`, `restore_project`, `run_management_sql`, `list_migrations`, `get_postgres_config`, `list_edge_functions`, `deploy_edge_function`, `delete_edge_function`, `get_storage_config`, `list_storage_buckets`, `list_branches`, `create_branch`, `delete_branch`, `get_postgrest_config`, `update_postgrest_config`, `list_api_keys_metadata`.
- **Provider-Specific Preservation**: Explicitly distinguishes `SupabaseAccessPlane.ManagementApi` from `DirectDatabase`, `StorageObjectApi`, and `ApplicationDataApi`. `list_api_keys_metadata` returns redacted previews (`key_redacted`) rather than raw `anon` or `service_role` keys.

---

## 6. Usage Example: Hypothetical Karma Consumer

Higher-level services such as **Karma** can orchestrate across GitHub, GitLab, and Cloudflare using only the standardized provider services and a Pandora resolver—without writing any provider HTTP requests, headers, or JSON envelope parsing:

```blood
namespace example.karma_consumer

pub fn sync_release_and_deploy_edge<
    T: kloks_blood.provider_http.HttpTransport,
    P: kloks_blood.provider_contract.PandoraCredentialResolver,
>(
    mut gh: kloks_blood.github.GitHubService<T, P>,
    mut gl: kloks_blood.gitlab.GitLabService<T, P>,
    mut cf: kloks_blood.cloudflare.CloudflareService<T, P>,
    now_ms: u64,
) -> () fails { kloks_blood.provider_contract.ProviderError } {
    // 1. Inspect latest GitHub release under account alias "org-release-bot"
    let gh_releases = gh.list_releases("org-release-bot", "DINILMUSICK", "KloksBLOOD", .None, now_ms)?

    // 2. Trigger mirror pipeline in GitLab under account alias "gitlab-ci"
    if gh_releases.data.len() > 0u64 {
        let tag = gh_releases.data[0u64].tag_name.clone()
        let _ = gl.trigger_pipeline("gitlab-ci", "kloks/mirror", tag, now_ms)?
    }

    // 3. Discover Cloudflare edge resources and update Worker script under "cf-edge-prod"
    let accounts = cf.discover_accounts("cf-edge-prod", .None, now_ms)?
    if accounts.data.len() > 0u64 {
        let cf_acct_id = accounts.data[0u64].id.clone()
        let inventory = cf.discover_account_resources("cf-edge-prod", cf_acct_id, now_ms)?
        if inventory.workers.len() > 0u64 {
            let _ = cf.put_worker_script(
                "cf-edge-prod",
                cf_acct_id,
                inventory.workers[0u64].id,
                "export default { fetch() { return new Response('ok') } }",
                now_ms,
            )?
        }
    }
    ()
}
```

---

## 7. Adding Future Provider Services

To add a new provider (e.g., `vercel.blood`, `aws_s3.blood`, `fly.blood`):

1. **Create `<provider>.blood`** in `namespace kloks_blood.<provider>`.
2. **Compose `ProviderClient<T, P>`** from `kloks_blood.provider_http`—do not duplicate HTTP, retry, rate-limit, or secret-redaction logic.
3. **Implement `kloks_blood.provider_contract.ProviderService`**:
   - Return accurate `ProviderIdentity` (`provider_id`, `display_name`, `family`, `api_version`, `base_url`, `docs_url`).
   - Return `AuthRequirement` describing the expected Pandora `AuthScheme`, header, and scopes.
   - Populate `ProviderCapabilities` with namespaced `<provider>.<operation>` descriptors and `CapabilityCategory`.
   - Implement `supports_operation`, `list_configured_accounts`, `verify_account`, and `check_health`.
4. **Preserve Provider-Specific Semantics**: Expose provider-specific structs and operations directly (and use `execute_url` if the provider requires dynamic hosts or secondary session tokens).
5. **Enforce Secret Safety**: Never return raw tokens, database passwords, or API keys in diagnostic structs or error messages.
6. **Add Deterministic Tests**:
   - Register the new service in `provider_contract_tests.blood` (`verify_provider_contract`).
   - Add an independent deterministic test suite in `provider_services_tests.blood` using `MockHttpTransport` and `MockPandoraResolver`.
7. **Verify**:
   ```sh
   blood check
   blood lint
   blood test --engine vm
   ```
