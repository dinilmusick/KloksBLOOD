# Indra + Poseidon Combined Architecture

> **Poseidon supplies the water. Indra decides where and how the water should flow.**

## Dependency Direction (Strictly Acyclic)

```
Consumer App
   └── kloks_blood.indra_service
          ├── kloks_blood.indra_scoring ──> kloks_blood.gravity (MagniScorer + YangZRouter)
          ├── kloks_blood.indra_providers ─> kloks_blood.provider_contract (PandoraCredentialResolver)
          └── kloks_blood.poseidon_service (Public Snapshot & Cluster Contract)
                 ├── kloks_blood.poseidon_runtime
                 └── kloks_blood.poseidon_contract ──> kloks_blood.karma_contract (offline jobs only)
```

- **Poseidon has zero dependency on Indra** and can be deployed independently across Mac, Linux, GPU servers, ATAX Remote workers, and cloud VMs.
- **Indra consumes Poseidon exclusively through `PoseidonProviderSnapshot` and `PoseidonCluster`**, treating distributed Poseidon nodes alongside cloud AI providers (Google Gemini, OpenAI, Anthropic, Groq, OpenRouter).

## End-to-End Inference Flow

1. **Request Validation**: Consumer submits a provider-agnostic `IndraInferenceRequest` specifying operation class (`Decision` / `Generation`), `RankingProfile` (`Coding`, `ComplexReasoning`, `FastChat`, `Mathematical`, `LowCost`, `Multimodal`, `Balanced`), and `IntelligenceRequirement`.
2. **Unified Discovery**: `IndraService.discover_catalogue` merges registered cloud models with live `PoseidonProviderSnapshot` exports from all registered Poseidon instances.
3. **Eligibility & Explainable Scoring**: `indra_scoring` filters out unhealthy, cross-class-incompatible, or capability-deficient models and scores eligible candidates with explicit evidence provenance (`VerifiedBenchmark`, `Observed`, `ProviderReported`, `Estimated`, `Unverified`).
4. **Gravity Placement**: `route_candidates_with_gravity` passes scored candidates into `kloks_blood.gravity.MagniScorer` and `YangZRouter` to select the execution target.
5. **Execution & Auth**:
   - Cloud targets resolve scoped credentials via `PandoraCredentialResolver` (enforcing expiry, revocation, and scopes).
   - Local targets invoke `PoseidonCluster.infer_on_instance` with optional `PoseidonAuthPolicy` token verification.
6. **Policy-Permitted Fallback**: If the selected provider or Poseidon instance fails and `allow_fallback` is true, Indra excludes the failed candidate and re-routes via Gravity.
7. **Privacy-Safe Observability**: Records `IndraObservabilityRecord` without storing raw prompts or secrets.

## Verification Commands

```bash
python3 scripts/check_blood_architecture.py --report .blood-architecture-report.json
blood check
blood lint
blood test
blood test --engine vm
blood test --engine vm -k "property:" --seeds 0:16
```
