# Poseidon — Distributed Local-Model Hosting & Inference-Serving Service

**Contract Version**: `poseidon.v1`  
**Modules**: `poseidon_contract.blood`, `poseidon_contract_p2.blood`, `poseidon_contract_p3.blood`, `poseidon_runtime.blood`, `poseidon_service.blood`, `poseidon_service_p2.blood`, `poseidon_service_p3.blood`

## Purpose

Poseidon is KloksBLOOD's independent local-model hosting and inference-serving service. It runs across Mac, Linux, dedicated GPU servers, remote ATAX workers, and private cloud VMs without depending on Indra or any central coordinator.

> *Poseidon supplies the water. Indra decides where and how the water should flow.*

## Core Architecture

1. **Multi-Instance Distributed Topology** (`poseidon_service_p3.blood`)
   - Every deployment identifies itself as an independent `PoseidonInstance` with its own `instance_id`, endpoint URL, deployment zone, hardware profile, health status, and model inventory.
   - `PoseidonCluster` discovers and routes across multiple independent deployments without assuming a single server.

2. **Honest Runtime Capability Matrix** (`poseidon_runtime.blood`)
   - Supports **Ollama**, **llama.cpp**, **vLLM**, **MLX**, and **LocalAI**.
   - Enforces hardware compatibility (e.g., MLX requires `AppleSiliconMetal`) and refuses registering or invoking capabilities a runtime does not genuinely support.

3. **Separated Model Lifecycle & Resource Guards** (`poseidon_service.blood`, `poseidon_service_p2.blood`)
   - Model registration, loading (`load_model`), unloading (`unload_model`), and removal (`remove_model`) are strictly separated from inference (`infer`).
   - Checks free RAM and VRAM (`validate_hardware_fit`) before loading a model and refuses removing a currently loaded model (`LifecycleBusy`).

4. **Instance Authentication & Access Control** (`poseidon_contract_p2.blood`, `poseidon_service.blood`)
   - Supports `PoseidonAuthPolicy.local_open()` for trusted loopback or `PoseidonAuthPolicy.token_protected(...)` with caller allowlists.
   - `sanitize_poseidon_text` redacts `poseidon_tok_` and header secrets from diagnostics.

5. **Hydra Storage & Karma Delegation Boundaries**
   - `PoseidonStorageRef` pairs a local cache path with an optional `hydra_artifact_uri` without hard-depending on Hydra.
   - `delegate_offline_job` accepts only heavy offline jobs (`convert_gguf`, `quantize_model`, `verify_shards`, `export_to_hydra`) via `karma.v2`, rejecting ordinary inference requests.

6. **Public Provider Contract** (`poseidon_contract_p3.blood`)
   - Exports `PoseidonProviderSnapshot` (`instance` summary + `models`) so Indra and other clients discover local models cleanly with zero circular dependency.
