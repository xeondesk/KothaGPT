# Repository Inventory

> Refreshed: 2026-12-09 (original snapshot: November 2026, pre-KGPT-001…007).
> This document is now a current-state inventory; for verified/scaffolded/blocked
> status and open work see `TODO.md` (source of truth).

## Scope and method

This inventory is based on direct inspection of the repository, including the root manifests, the `data/` pipeline, the `ml/` stack, the `services/` API, the `evals/` suite, and the test suite under `tests/`. Status notes reflect the KGPT-001…007 work completed by 2026-12-09.

## 1. Project overview

KothaGPT is a monorepo for a Bangla-first conversational AI platform. The project aims to cover the full stack: corpus ingestion and cleaning, custom tokenization, model training, instruction tuning, evaluation, inference, RAG, agent tooling, and SDK/web exposure. The repository is best understood as an early-to-mid-stage engineering scaffold rather than a single production-ready product.

Evidence:
- Root `README.md` describes the stack as dataset → tokenizer → pretraining → instruction tuning → evaluation → inference → RAG → agents → SDKs → platform.
- `docs/foundation.md` records the Bangla-first, bilingual `bn+en` product direction and MVP scope.
- `Makefile` includes data/tokenizer/training/eval/release targets, indicating active development work rather than a static demo-only repo.
- `TODO.md` tracks verified vs scaffolded vs blocked status per milestone.

## 2. Architecture summary

The repository is organized into several functional layers:

- `data/`: raw corpus, pipeline logic, normalization, de-duplication, split logic, and versioned output.
- `ml/`: model configs, architecture, tokenizer experiments, training, inference, preference tuning, and SFT.
- `services/`: API layer, gateway, security, inference and RAG services.
- `evals/`: benchmark suites and metric code for Bangla evaluation.
- `apps/` and `packages/`: SDK and UI scaffolding.
- `configs/`: configuration files such as `configs/model.yaml`.
- `tests/`: dozens of focused unit tests for data, tokenizer, model config, API, security, and evaluation.

## 3. Technology stack

- Python: primary language for ML, dataset, evaluation, and service logic.
- PyTorch: model definition and training utilities.
- FastAPI: API service framework (`services/api/app.py`).
- pydantic + pydantic-settings: request models and configuration.
- PostgreSQL / Redis / Qdrant: declared in `README.md` and `.env.example` as intended runtime dependencies.
- TypeScript / Next.js: web app scaffolding under `apps/web`.
- Rust: `packages/rust-sdk` and runtime placeholders exist.
- Go: `packages/go-sdk` exists.

## 4. Core modules and inventory

### Data pipeline
- `data/README.md`: describes the raw → normalize → quality filter → deduplicate → split → version pipeline.
- `data/pipeline/cli.py`: CLI entry point for `run`, `normalize`, `check`, and `version` commands.
- `data/pipeline/normalize.py`: Unicode and HTML/text normalization logic.
- `data/pipeline/quality.py`: Bangla detection, PII detection, spam/toxicity filters.
- `data/pipeline/dedup.py`, `split.py`, `version.py`, `io.py`: deduplication, data splitting, versioning, and shard export.
- `data/manifest.py`: provenance/license registry (KGPT-003); the pipeline enforces registered licenses and records provenance.
- `scripts/prepare_bangla_corpus.py`: reproducible A1 corpus extraction (CC-BY-SA Bengali Wikipedia) feeding `make release-corpus`.
- `data/raw/.licenses.json`: per-source license metadata pattern.

### Model and tokenizer
- `ml/models/config.py`: `ModelConfig`, `TrainingConfig`, and `DataConfig` dataclasses.
- `ml/models/layers.py`: decoder-transformer implementation with RMSNorm, RoPE, SwiGLU, and attention blocks.
- `ml/tokenizer/README.md`: custom Bangla tokenizer training with BPE, Unigram, and WordPiece implementations.
- `ml/tokenizer/cli.py`: tokenizer freeze/release workflow (A2, `make release-tokenizer`).
- `ml/tokenize_shards.py`: pre-tokenization utility for block shards.
- `ml/inference/`: batching, engine, KV cache, loader, registry, router; the `engine` backend serves a real (toy) checkpoint when explicitly selected (A3), mock remains default.

### Training and evaluation
- `Makefile`: commands for data/tokenizer release, smoke/scale training, SFT, benchmarking, security, and release gates.
- `ml/trainer/`: training loop, checkpoint/resume, scheduler, memmap dataset, distributed scaffolding.
- `ml/configs/smoke-release.yaml`, `ml/configs/scale-release.yaml`: A3 smoke and B1 scale-engagement configs.
- `evals/run.py`: evaluation runner for benchmark suites (mock and real `model` target).
- `evals/gate.py`: candidate-vs-baseline release gate (KGPT-006/A4, wired into CI).
- `evals/metrics.py`: metrics such as exact match, ROUGE, language detection, hallucination coverage proxies.
- `evals/suites/`: YAML suites for Bangla, robustness, safety, refusal, preference, SFT families, hallucination, etc.
- `evals/results/`: report artifacts in JSON and Markdown; frozen baselines under `evals/results/baseline/`.

### Services and API
- `services/api/app.py`: FastAPI app with `mock`, `canned`, `hf`, and `engine` backends.
- `services/api/core/runtime_contract.py`: runtime/backend contract and `/health`/`/v1/models/runtime` metadata (KGPT-002).
- `services/api/quickstart.md`: developer quickstart for the prototype API.
- `services/api/api/auth.py`: bearer-token auth enforcement via env variables.
- `services/security/`: injection sanitization, authz, secrets vault/redaction, audit, abuse/poisoning detection, artifact signing/verification.
- `services/gateway`, `services/inference`, `services/rag`, `services/agents`: service boundaries exist but are not yet unified into one production deployment model.

### SDKs and clients
- `packages/python-sdk/README.md`: Python client examples for chat, embeddings, rerank, tools, agents, and async usage.
- `packages/cli`: CLI package scaffolding.
- `packages/typescript-sdk`, `packages/go-sdk`, `packages/rust-sdk`: package placeholders with basic docs and manifests.

## 5. Existing capabilities

Verified implemented features include:

- Bangla text normalization utilities and punctuation handling.
- Mixed-script detection and spacing rules.
- Transliteration between Latin and Bangla script.
- Data pipeline validation for language, length, PII, spam, toxic content, deduplication, splitting, and versioned release builds.
- Dataset provenance/license registry and enforced pipeline registration (KGPT-003).
- A custom decoder-style model definition (RoPE/SwiGLU/RMSNorm) and training loop with checkpoint/resume.
- A tokenizer framework with BPE / Unigram / WordPiece experiments and a frozen release-artifact workflow (A2).
- A FastAPI prototype with mock/canned/HF/engine backends and an explicit runtime contract/health surface (KGPT-002).
- Evaluation harnesses and benchmark suites, frozen baselines, and a candidate-vs-baseline release gate (KGPT-004/A4).
- Security checks for injection, output leakage, authz/sandbox, PII, audit/abuse; SBOM/CVE checks and artifact signing/verification in CI (KGPT-006).

## 6. Development workflow

The repository uses a Makefile-driven workflow:

- `make bootstrap`
- `make dev`
- `make data`
- `make tokenizer`
- `make test`
- `make lint`
- `make eval-bangla`
- `make sft-train`

There is also a GitHub Actions pipeline in `.github/workflows/ci.yml` validating fixtures, tokenizer artifacts, evaluation suites, bootstrapping, and unit tests.

## 7. Known operational limitations (2026-12-09)

- The training stack is smoke-scale proven, not quality-proven. A3/B1 checkpoints run end to end, but there is no GPU-budgeted, quality-proven base model yet (B1 in progress).
- The default API backend is still `mock`. The `engine` backend serves a real (toy) checkpoint when explicitly selected and verified; mock must not be treated as production inference.
- Dataset/tokenizer release artifacts are reproducible (`make release-corpus` / `make release-tokenizer`) but gitignored; a fresh clone rebuilds them.
- Large model weights and private datasets are intentionally not committed, so reproducibility depends on rebuilding or supplying release artifacts.
- Production deployment/ops hardening (autoscaling, tracing, validated serving, secret rotation) remains unvalidated.

## 8. Bottom line

KothaGPT is a strong engineering scaffold with real dataset, tokenizer, training, evaluation, and runtime plumbing already in place. It is not yet a fully integrated, production-grade Bangla AI platform: the end-to-end path is proven at smoke scale, but model quality, default production serving, and operational hardening remain open. See `TODO.md` for the authoritative status and next actions.
