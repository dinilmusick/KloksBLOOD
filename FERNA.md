# Ferna — Independent Coding and Development Service (`ferna.v1`)

**Ferna** is the independent, first-class software development and coding service for the Kloks ecosystem (`DINILMUSICK/KloksBLOOD`). It owns software development semantics and lifecycle while delegating generalized computation to **Karma**, provider-account credentials to **Pandora**, external source-control APIs to **Provider Services** (`github.blood`, `gitlab.blood`), artifact storage to **Hydra**, and persistent infrastructure deployment to **Terra**.

Ferna is completely independent of ATAX and can be embedded or invoked directly by any external application, CLI, CI orchestrator, or Techne workflow runtime.

---

## 1. Architectural Invariant & Service Boundaries

| Service | Responsibility | Module(s) |
|---|---|---|
| **Ferna** | Owns software development semantics & lifecycle (projects, repos, dev environments / Furnaces, coding changesets, builds, tests, lint, debugging, packaging, durable dev tasks). | `ferna_contract.blood`, `ferna_storage.blood`, `ferna_backends.blood`, `ferna_service.blood` |
| **Karma** | Executes computational workloads (handles Gravity routing, resource selection, provider dispatch, logs, artifacts). | `karma_engine.blood`, `karma_contract.blood`, `karma_adapters.blood`, `karma_storage.blood` |
| **Gravity** | Decides **WHERE** compute workloads run (invoked exclusively by Karma, never directly by Ferna). | `gravity.blood` |
| **Pandora** | Owns provider accounts and least-privilege, time-bounded scoped credential grants. | `pandora_service.blood`, `pandora_contract.blood`, `pandora_storage.blood` |
| **Provider Services** | Implement external GitHub and GitLab APIs. | `github.blood`, `gitlab.blood` |
| **Hydra** | Owns artifact storage and replication (`hydra://...` references). | `hydra_domain.blood`, `hydra_adapter.blood`, `hydra_engines.blood` |
| **Terra** | Owns persistent deployment & infrastructure lifecycle (clean boundary handoff via `TerraBoundaryRef`). | External / Terra boundary |

---

## 2. Public Service Contract (`ferna_contract.blood`)

All public operations use typed, provider-independent request and response structs with structured errors (`FernaError { code, message, retryable, source_service, detail }`).

### Development Task Lifecycle (`FernaTaskState`)

```
Created -> Accepted -> Preparing -> Running -> Validating -> Succeeded
   |          |           |            |            |           Failed
   +----------+-----------+------------+------------+---------> Cancelled
```

- Terminal states (`Succeeded`, `Failed`, `Cancelled`) cannot transition further (`FernaTaskState.can_transition_to` returns `false`).
- Safe retries (`retry_task`) are permitted only from `Failed` tasks within `max_retries`, creating a linked attempt (`prior_task_id`, incremented `attempt_count`).
- Active tasks (`Created`, `Accepted`, `Preparing`, `Running`, `Validating`) support `cancel_task`, which propagates cancellation directly to Karma.

---

## 3. Project Management

`FernaService` provides complete project lifecycle management:

- `create_project`: Initializes a project with normalized file digests, auto-detecting language (`Blood`, `TypeScript`, `Python`, `Rust`, `Go`, etc.), framework, and `stack_profile` when omitted.
- `get_project` / `discover_projects`: Owner-scoped retrieval and filtering by name substring, language, or stack profile.
- `read_project_config` / `update_project_config`: Secret-screened configuration and metadata management.
- `identify_project_stack`: Inspects project files for language/framework signals.
- `inspect_project_structure`: Returns file inventory, byte totals, and dependency counts.
- `manage_dependency`: Adds, updates, or removes `ProjectDependency` records.

---

## 4. Repository Integration (Pandora + GitHub & GitLab Provider Services)

Ferna never implements GitHub or GitLab HTTP clients and never stores permanent credentials:

- Repository operations route through `FernaRepoGateway`.
- `list_github_branches_via_pandora` and `list_gitlab_branches_via_pandora` (and `KloksProviderRepoGateway`) request a scoped, purpose-bound, short-TTL `ScopedAccessGrant` from `PandoraService`, obtain a narrow `PandoraSingleGrantResolver`, call `kloks_blood.github.GitHubService` or `kloks_blood.gitlab.GitLabService`, and immediately revoke the grant on completion or failure.
- Supported operations: `discover_repositories`, `create_remote_repository` (policy-gated), `attach_repository`, `list_branches`, `create_branch`, `checkout_branch`, `inspect_commits`, `read_repo_file`, `write_repo_file` (secret-screened), `create_pull_request`, and `sync_repository`.
- `RepoProviderKind.External` reserves a future-compatible provider abstraction without forcing unimplemented providers into the initial release.

---

## 5. Development Environments (Furnace) & Terra Boundary

Ferna exposes a normalized `DevelopmentEnvironment` contract decoupled from execution backends via `EnvironmentBackend`:

- Supported backend kinds: `AtaxRemote`, `Daytona`, `E2B`, `PersistentTerra`, `Custom`.
- Supported lifecycle operations: `create_environment`, `discover_environments`, `configure_environment`, `initialize_environment`, `attach_repo_to_environment`, `get_environment_status`, `reset_environment`, and `terminate_environment` (policy-gated).
- **Terra Boundary**: When `backend == .PersistentTerra` or `persistence_mode == .Persistent`, Ferna emits a `TerraBoundaryRef { requires_terra_lifecycle: true, burrow_id, deployment_profile, handoff_reason }` rather than implementing Terra deployment infrastructure inside Ferna.

---

## 6. Coding Operations & Conflict-Safe Changesets

- `propose_changeset`: Supports `GenerateCode`, `ModifyCode`, `CreateFile`, `DeleteFile`, `Refactor`, `AnalyzeCode`, `UpdateDependencies`, `UpdateConfig`, `GenerateScript`, and `ProjectWideModify`. Validates relative paths, file size limits, and zero embedded secrets, capturing each target file's `base_sha256`.
- `inspect_changeset`: Allows callers to review file-level changes before acceptance.
- `apply_changeset`: Performs optimistic SHA-256 conflict detection across every file in the changeset before mutating project state. If any file was modified externally since proposal (or a create/delete target mismatches), the changeset transitions to `Conflict` and returns `FernaErrorCode.ChangesetConflict`—never silently overwriting unrelated changes.
- `reject_changeset`: Explicitly rejects a proposed changeset.
- `analyze_code`: Scans project files for hardcoded secrets, `TODO`/`FIXME` markers, and empty modules.

---

## 7. Build, Validation, Scripts & Karma Integration

All computational workloads (`Compile`, `Build`, `Test`, `Lint`, `Format`, `TypeCheck`, `StaticAnalysis`, `DependencyValidate`, `Package`, `RunScript`, `ComposedPipeline`) are delegated through `FernaComputeGateway` to **Karma**:

- `KloksKarmaGateway` wraps `kloks_blood.karma_engine.KarmaEngine` directly.
- Ferna constructs a normalized `WorkloadSubmission` and submits it to Karma.
- Karma invokes Gravity for resource placement, acquires Pandora grants, dispatches to the selected provider adapter, collects secret-redacted logs, and verifies artifacts.
- Ferna consumes the `FernaComputeResult`, updates the durable `FernaTaskRecord`, and records diagnostics or verified artifacts.
- `run_composed_pipeline` executes ordered multi-step development sequences (e.g., `Lint -> Build -> Test`), halting cleanly on the first failed step.

---

## 8. Debugging & Structured Diagnostics

When a Karma-delegated development task fails:

- Ferna classifies errors into structured `ErrorClassification` categories (`CompileError`, `TypeError`, `TestFailure`, `LintViolation`, `DependencyError`, `TimeoutError`, `AuthorizationError`, `EnvironmentError`, `UnknownError`).
- Every `DiagnosticRecord` preserves its exact `task_id` and `karma_execution_id` linkage along with a `proposed_fix`.
- `inspect_diagnostics` returns a `DebugReport` containing error/warning counts, primary classification, structured diagnostics, secret-redacted log excerpts, and suggested actions.
- `reexecute_after_modification` links a follow-up execution directly to `prior_task_id` and an `Applied` `changeset_id`.

---

## 9. Packaging & Hydra Artifact References

- `package_project` delegates packaging to Karma, validates every produced artifact via `verify_package_artifact` (owner match, `hydra://...` storage URI, 64-hex SHA-256 integrity digest, size bounds), and persists `PackageArtifactRecord`.
- `verify_artifact` and `list_artifacts` allow consumers to audit artifact integrity on demand.
- Ferna manages artifact metadata and integrity verification only; Hydra owns underlying storage and replication.

---

## 10. Durable Persistence (`ferna_storage.blood`)

- `FernaStore` trait defines durable persistence for projects, repositories, environments, changesets, tasks, diagnostics, artifacts, and audit logs.
- `InMemoryFernaStore` supports fault injection (`fail_reads`, `fail_writes`) and full JSON snapshot export/restore (`export_snapshot_json` / `from_snapshot_json`).
- `FERNA_SUPABASE_SCHEMA_SQL` and `SupabaseFernaPersistenceClient` provide PostgreSQL/Supabase persistence with Row-Level Security (`owner_id = current_setting('app.owner_id', true)`).

---

## 11. Security & Integrity Model

- **Caller Authentication & Policy**: Callers authenticate via `FernaCallerAuth` verified against hashed tokens in `FernaCallerPolicy`, with explicit flags for `allow_repo_creation` and `allow_environment_termination`.
- **Owner Isolation**: Every project, repository, environment, changeset, task, and artifact enforces `owner_id` ownership checks (`OwnerAccessDenied` on mismatch).
- **Secret Hygiene**: Raw secrets in configuration, env vars, scripts, changesets, repo writes, and workflow inputs are rejected (`SecretDetected`). Logs, error messages, diagnostics, and audit entries pass through `redact_ferna_text`.
- **Path Safety**: Absolute paths and `..` parent traversal are rejected (`PolicyViolation`).

---

## 12. Techne Workflow Integration Boundary

Ferna exposes `validate_ferna_workflow_input` and `FernaService.execute_workflow_node` as a typed `ferna_furnace` capability (`FERNA_MODULE_CATEGORY = "ferna"`) for Techne workflows:

- Supports structured inputs (`FernaWorkflowNodeInput`), structured outputs (`FernaWorkflowNodeOutput` with `task_id`, `karma_execution_id`, `artifact_refs`, `repo_ref`), and strict credential rejection.
- Does not implement a competing workflow engine or bypass the canonical Techne workflow runtime when operating inside ATAX.

---

## 13. Standalone Usage Example (Without ATAX)

Any external Blood application can use Ferna directly by wiring `FernaStore`, `KloksKarmaGateway` (backed by `KarmaEngine`), a repository gateway (backed by `PandoraService` + `GitHubService`/`GitLabService`), and an `EnvironmentBackend`:

```blood
let mut ferna = kloks_blood.ferna_service.FernaService.new(
    kloks_blood.ferna_storage.InMemoryFernaStore.new(),
    move karma_gateway,   // KloksKarmaGateway wrapping KarmaEngine
    move repo_gateway,    // Pandora + GitHubService / GitLabService
    move env_backend,     // ATAX Remote / Daytona / E2B / Terra boundary
)

let owners: Vec<str> = Vec.new()
owners.push("team-alpha")
ferna.register_caller("my-cli", "caller-secret", move owners, true, true)?

let auth = kloks_blood.ferna_contract.FernaCallerAuth {
    service_id: "my-cli"
    owner_id: "team-alpha"
    auth_token: "caller-secret"
}

// 1. Initialize project
let proj = ferna.create_project(create_req, now_ms)?

// 2. Propose & apply conflict-safe changeset
let cs = ferna.propose_changeset(propose_req, now_ms + 10u64)?
let _applied = ferna.apply_changeset(auth, cs.changeset_id, now_ms + 20u64)?

// 3. Execute build + tests through Karma (no Gravity calls in consumer)
let steps: Vec<kloks_blood.ferna_contract.DevOperationKind> = Vec.new()
steps.push(.Lint)
steps.push(.Build)
steps.push(.Test)
let results = ferna.run_composed_pipeline(pipeline_req, now_ms + 30u64)?

// 4. Package and verify Hydra artifact reference
let artifact = ferna.package_project(pkg_req, now_ms + 1000u64)?
let _verified = ferna.verify_artifact(auth, artifact.artifact_id)?
```

---

## 14. Verification

```sh
blood check
blood lint
blood test
blood test --engine vm
blood test --engine vm -k "property:" --seeds 0:16
```
