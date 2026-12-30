# Indra — Unified AI Intelligence, Discovery, Scoring & Inference Orchestration

**Contract Version**: `indra.v1`  
**Modules**: `indra_contract.blood`, `indra_contract_p2.blood`, `indra_contract_p3.blood`, `indra_scoring.blood`, `indra_scoring_p2.blood`, `indra_providers.blood`, `indra_providers_p2.blood`, `indra_service.blood`, `indra_service_p2.blood`

## Purpose

Indra is KloksBLOOD's unified AI intelligence and inference-orchestration service. Consumers express *what* intelligence, capabilities, and constraints they need without manually selecting a cloud vendor or local server. Indra discovers cloud and local Poseidon models, scores them with explicit evidence provenance, delegates placement to **Gravity**, authenticates cloud providers through **Pandora**, and returns normalized responses with privacy-safe observability.

## Core Architecture

1. **Operation Classes & Provider Roles** (`indra_contract.blood`)
   - Preserves ATAX `indra.v1` operation classes (`Decision`, `Generation`) and provider roles (`DecisionOnly`, `GenerationOnly`, `Dual`).
   - `assert_provider_role_compatible` strictly forbids cross-class routing (`CrossClassRoutingForbidden`).

2. **Unified Model Provider Registry & Catalogue** (`indra_providers.blood`, `indra_contract_p2.blood`)
   - Ships with ATAX cloud provider defaults: **Google Gemini**, **OpenAI**, **Anthropic**, **Groq**, and **OpenRouter**.
   - Discovers distributed **Poseidon** local deployments via `PoseidonProviderSnapshot` (`translate_poseidon_snapshot`) without depending on Poseidon internals.
   - Normalized metadata includes categories (`GeneralLanguage`, `Reasoning`, `Coding`, `Embedding`, `ImageGeneration`, `Vision`, `Audio`, `Speech`, `Multimodal`), modalities, context/output limits, tool calling, structured output, reasoning, streaming, cost, latency, availability, and health.

3. **Explainable Intelligence Scoring & Ranking Profiles** (`indra_scoring.blood`)
   - Evaluates models across `reasoning`, `coding`, `mathematics`, `general_knowledge`, `instruction_following`, `context_handling`, `multimodal`, `tool_usage`, and `reliability`.
   - Distinguishes evidence provenance explicitly: `VerifiedBenchmark`, `Observed`, `ProviderReported`, `Estimated`, and `Unverified`, alongside 6-hour freshness (`ready`, `stale`, `untested`).
   - Supports configurable profiles: `Coding`, `ComplexReasoning`, `FastChat`, `Mathematical`, `LowCost`, `Multimodal`, and `Balanced`.

4. **Gravity Routing Integration** (`indra_scoring_p2.blood`)
   - **Indra decides WHAT** model is suitable; **Gravity decides WHERE** to route it.
   - Builds a `kloks_blood.gravity.MagniScorer` weighted by `RankingProfile` and delegates final selection to `kloks_blood.gravity.YangZRouter`.
   - Reports routing failures cleanly (`NoCompatibleModel`, `RoutingFailed`) without silently choosing an incompatible model.

5. **Pandora Credential Boundary** (`indra_providers_p2.blood`)
   - Cloud provider execution resolves scoped grants exclusively through `kloks_blood.provider_contract.PandoraCredentialResolver`.
   - Enforces grant expiry (`GrantExpired`), revocation (`InvalidCredentials`), and required scopes (`MissingScope`).
   - `redact_indra_secrets` scrubs Google (`AIza`), Anthropic (`sk-ant-`), OpenAI (`sk-`), GitHub (`ghp_`), Bearer, and Poseidon tokens from diagnostics.

6. **Privacy-Safe Observability** (`indra_contract_p3.blood`, `indra_service_p2.blood`)
   - Records `IndraObservabilityRecord` with request ID, selected model/provider/instance, rank position, rationale, Gravity routing summary, latency, token usage, and estimated cost — never raw prompt text or credentials.

7. **Structured Output Schema & Transport-Backed Cloud Inference** (`indra_contract_p4.blood`, `indra_contract_p5.blood`, `indra_providers_p4.blood`, `indra_providers_p5.blood`, `indra_service_p3.blood`)
   - Extends `IndraErrorCode` with `InvalidStructuredOutput`, `InferenceTimeout`, and `Cancelled`.
   - Adds concrete `StructuredOutputSchema` / `StructuredOutputFieldSpec` / `ValidatedStructuredOutput` contracts and a deterministic JSON object schema validator (`validate_structured_json_against_schema`) supporting strict mode, required fields, and typed field validation (`String`, `Integer`, `Number`, `Boolean`, `Object`, `Array`, `Any`).
   - Adds `IndraService.infer_structured_with_transport<R: PandoraCredentialResolver, T: HttpTransport>` which builds real provider HTTP payloads (embedding concrete JSON Schema parameters for Gemini, OpenAI/Groq/OpenRouter, and Anthropic) over an injectable `provider_http.HttpTransport` without adding host `needs {}` effects.
   - Note: `IndraService.infer` (the original non-transport method) and `PoseidonInstance.infer` remain synthetic/local-stub paths unless wired to a host `HttpTransport` runtime; live provider API calls are verified through `MockHttpTransport` in CI and require host-runtime sockets and live Pandora credentials at runtime.
