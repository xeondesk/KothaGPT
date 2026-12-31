# Engineering Gap Analysis

> Refreshed: 2026-12-09 (original snapshot: November 2026, pre-KGPT-001…007).
> The table below keeps the original gap IDs for traceability and records their
> current disposition. For verified/scaffolded/blocked status see `TODO.md`.

## Summary

KothaGPT contains substantial implementation work across data, tokenization, training, evaluation, API/runtime, and security scaffolding. The end-to-end path (dataset → tokenizer → checkpoint → engine → eval gate) is now proven at smoke scale (A1–A4, B1 in progress), but the project is still not a production-grade Bangla model/platform: the default runtime is mock, released artifacts are gitignored/rebuilt, and there is no quality-proven base model or validated deployment.

## Current status (2026-12-09)

- **Addressed:** KG-001 (root `pyproject.toml` + baseline), KG-002 (runtime contract; `engine` serves a real toy checkpoint when explicitly selected, mock still default), KG-003 (backend states labeled in health/runtime), KG-004 (dataset manifest/registry + enforced provenance/license in pipeline), KG-005 (model registry/checkpoint metadata/signing path; real promoted model still pending), KG-006 (release gate + frozen baselines; strict promotion needs a real model), KG-007 partially (SBOM in CI, artifact signing/verification/key-rotation support; CVE scan added; operational secret rotation still external).
- **Still open:** production-grade model quality/pretraining (B1 smoke-scale only), default runtime remains mock, dataset/tokenizer release artifacts are reproducible but gitignored, and deployment/operational hardening remains unvalidated. See `TODO.md` for the source of truth.

## Gap disposition (2026-12-09)

| Gap ID | Disposition | Notes |
| --- | --- | --- |
| KG-001 | Addressed | Root `pyproject.toml`, console scripts, `make baseline`/CI install path. |
| KG-002 | Partially addressed | `engine` serves a verified toy checkpoint when explicitly selected; default backend remains `mock`. |
| KG-003 | Addressed | Runtime contract labels backends; `/health` reports state/capabilities. |
| KG-004 | Addressed | `data/manifest.py` registry + enforced provenance/license in pipeline; A1 release built locally. |
| KG-005 | Partially addressed | Checkpoint metadata/signing/registry path exists; no real promoted model artifact. |
| KG-006 | Partially addressed | `evals/gate.py` + frozen baselines wired into CI; strict promotion needs a real model. |
| KG-007 | Partially addressed | SBOM + CVE check + artifact signing/verification/key rotation in CI/docs; operational secret rotation external. |
| KG-008 | Partially addressed | TODO/roadmap/foundation now separate verified/scaffolded/blocked; historical docs carry banners/refresh notes. |
| KG-009 | Open | No centralized cross-service config schema enforcement beyond existing settings/model config. |
| KG-010 | Open (by policy) | Multi-language SDK/app scaffolds exist; core supported surface is intentionally narrow until runtime/model quality is proven. |

## Gap inventory

| Gap ID | Component / File | Current behavior | Evidence | Expected behavior | Impact | Priority |
| --- | --- | --- | --- | --- | --- | --- |
| KG-001 | Repository packaging and installability | The repo exposes a monorepo but lacks a single root Python package and a unified install contract. | Root `README.md` describes a platform, but `pyproject.toml` is absent at the root. Python modules rely heavily on `import` paths such as `from data.pipeline ...` and `from services.api.app ...` rather than a single package entry. | A clear root package contract or explicit workspace layout with validated installation steps. | Developer onboarding is inconsistent; CI and local setups can diverge. | P1 |
| KG-002 | Model training / runtime production integration | The repo contains model definitions and training commands, but the actual runtime path for serving a real model is not connected to a stable production pipeline. | `ml/models/layers.py`, `ml/models/config.py`, and `Makefile` define training loops and model config, while `services/api/quickstart.md` still describes a mock or canned default backend. | Default production runtime should either use a verified model backend or explicitly document the mock-only status. | Users cannot trust that the API is model-backed by default. | P0 |
| KG-003 | API/backend maturity | The default backend is `mock`; HF backend is optional and degrades to canned output when dependencies are missing. | `services/api/app.py` registers `mock`, `canned`, and `hf`; `tests/test_api.py` asserts mock behavior by default. | Production-ready deployment should document backend selection, failure modes, and required model validation before using a real inference backend. | Product demos may look production-like while remaining non-production. | P0 |
| KG-004 | Dataset provenance and release discipline | The project encourages external corpora under `data/raw/` and uses license metadata patterns, but no central dataset registry or provenance ledger is enforced by code. | `data/README.md`, `data/scripts/corpora.manifest.json`, and `data/raw/.licenses.json` show manual human review is required. | A formal dataset manifest and registry with source, license, provenance, and checksum tracking. | Dataset quality and legal compliance remain brittle. | P1 |
| KG-005 | Model artifact and checkpoint governance | The repository uses `ml/tokenizer/artifacts`, `ml/pretrain/artifacts`, and `ml/sft/artifacts` but these are not wired into a canonical model registry. | `Makefile` references output directories; `ml/README.md` says never commit model weights or private datasets. | Versioned model registry with metadata, config digest, and release notes. | Reproducibility and experiment comparison are weak. | P1 |
| KG-006 | Benchmarking and release gates | Evaluation exists, but benchmark results are not clearly structured as release gates or acceptance criteria for model changes. | `evals/results/` contains dated JSON and Markdown reports; suites exist under `evals/suites/`. | Every release should compare baseline vs candidate across Bangla quality, safety, hallucination, and SFT tasks. | Quality regressions can go unnoticed. | P1 |
| KG-007 | Security verification and supply chain controls are present but incomplete | Security checks and tests exist, but the repo does not demonstrate a formal dependency and model provenance policy. | Security-related modules and tests exist (`services/security/`, `tests/test_security_injection.py`, `tests/test_sandbox_escapes.py`), but there is no clear SBOM / supply chain publication path. | A documented security and dependency policy with SBOM generation and vendor review. | Production risk is moderated but not eliminated. | P1 |
| KG-008 | Documentation drift | The project documentation is rich and ambitious, but some plan documents are more aspirational than actual code state. | `README.md`, `docs/foundation.md`, and `TODO.md` describe a broad product vision, while many modules remain scaffolded. | The docs should clearly distinguish implemented, partial, planned, and unverified capabilities on every major component. | Team velocity and user trust are reduced by ambiguity. | P2 |
| KG-009 | Configuration management and environment validation | `.env.example` outlines many runtime variables, but there is no centralized config validation layer or schema enforcement across services. | `configs/model.yaml` exists, but the root runtime config pattern is only partially enforced. | A validated config contract for model, training, API, storage, and security settings. | Configuration errors can be difficult to diagnose in production. | P2 |
| KG-010 | Multi-language platform scaffolding is broader than validated core | The repo is structured for Python, Rust, Go, TypeScript, and web app support, but the validated backend is still narrow. | `README.md` advertises SDKs and platform layers; language-specific packages exist, but evidence for complete integration remains limited. | Limit scope to the core stack that is proven and gradually add adapters after validation. | Platform breadth increases maintenance cost without verified return. | P2 |

## Root causes

1. The project is pursuing a broad full-stack research platform while the underlying model/data/runtime stack is still maturing.
2. Documentation and implementation status are not always aligned; there are “done” plan references mixed with placeholder code.
3. Strong component-level work exists, but the project still lacks a single canonical production baseline.
4. The repo is designed for experimentation, but not all release-grade boundaries and operational controls are enforced.

## Recommended next steps (current)

1. Finish B1 scale run and record honest loss/eval deltas (no quality claim without evidence).
2. Run a GPU-budgeted pretraining/SFT on a representative corpus; promote only via signed artifacts + release gate.
3. Make a real, verified backend the documented production default (or keep mock explicitly non-production).
4. Add centralized config validation across services and formalize operational secret rotation.
5. Keep docs status-labeled; treat historical audit text as traceability, not current claims.
