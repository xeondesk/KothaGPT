# Kotha GPT — Roadmap & Project TODO

Last reviewed: **2026-12-09** · commit: `7d47d34` · status: **early-to-mid-stage
research and prototyping monorepo**

Objective: build a production-capable, Bangla-first AI ecosystem with practical
impact, reproducibility, and fast iteration.

Guiding principles:

- Prioritize high-impact components first: dataset quality, tokenizer,
  inference/runtime, and developer UX.
- Keep scope incremental: ship a minimal working pipeline (tokenizer → small
  model → inference API → RAG) before scaling.
- Measure progress with objective success metrics (data coverage, eval scores,
  latency, cost).
- Do not claim a capability is "done" unless a reproducible command or test
  verifies it.

Status legend:

- ✅ **Verified** — implemented and covered by a passing test or reproducible command.
- 🟡 **Scaffolded / smoke-level** — code exists, but only fixtures, mocks, or tiny
  CPU smoke runs exercise it.
- ⛔ **Blocked** — needs external data, a trained checkpoint, GPU compute, or
  credentials that are not in the repository.
- `[x]` done · `[ ]` open

---

## Review snapshot (2026-12-09)

| Check | Command | Result |
| --- | --- | --- |
| Python test suite | `make test` | **690 passed, 2 skipped** (82 test modules; requires `torch`, `numpy`, and editable SDK/CLI installs) |
| Repository baseline | `make baseline` | **OK**, with 2 warnings: dataset version and tokenizer artifact not materialized |
| Developer doctor | `make doctor` | **OK**, same 2 warnings |
| Plan review | `make plans-check` | **19 plans, 0 problems, 0 warnings** |
| Critical-path coverage | `make coverage` | **81.92%** (gate: 80%) |
| Python baseline | `.python-version` / `pyproject.toml` | **3.12** in CI, `>=3.11` supported |
| Security checks | `make eval-security` | **13 passed** |
| SBOM inventory | `make sbom-check` | **OK** (dependency lock inventory, now a CI gate) |
| Artifact signing | `scripts/sign_artifacts.py --verify` | **OK** (sign/verify round trip; enforced for `engine`) |
| Release readiness | `make release-check` | **PASS** with 5 warnings (dataset, tokenizer, checkpoint, mock-only baselines, dirty tree) until A1–A4 |
| Tier configs | `make config-validate` | **OK** for nano/small/medium/large |
| Bangla evaluation | `make eval-bangla` | **OK**, writes dated JSON + Markdown reports |
| Eval suites | `ls evals/suites` | **28 suites** |
| Frozen eval baselines | `ls evals/results/baseline` | **6 files** (2026-11-01, mock target) |

What is genuinely working: data preprocessing, Bangla normalization and
transliteration, tokenizer experimentation and frozen vocab, benchmark fixtures,
evaluation runner/gates, model/trainer scaffolding, API/SDK/CLI scaffolding, RAG
and agent foundations, and security controls with tests.

What is not yet proven: real pretraining, real instruction tuning, real model
serving, real-data eval baselines, production dataset/tokenizer releases, and
release-grade supply-chain enforcement.

---

## Current status by milestone

| Milestone | Status | Evidence / gap |
| --- | --- | --- |
| Foundation & repo baseline | ✅ | `make baseline`, `make plans-check`, CI validate/test/lint jobs |
| Data pipeline | 🟡 | Pipeline, dedup, PII, provenance registry and tests pass; no materialized real corpus in the checkout |
| Bangla language foundation | ✅ | Normalization, punctuation, mixed-script, transliteration, frozen 16k vocab, benchmark fixtures |
| Tokenizer runtime artifact | 🟡 | `ml/tokenizer/vocab/` is checked in; `ml/tokenizer/artifacts/` is gitignored and currently missing |
| Base model & trainer | 🟡 | Decoder-only RoPE/SwiGLU/RMSNorm, checkpoint/resume, scheduler, long-context 16k smoke; no real pretrained checkpoint |
| Pretraining at scale | ⛔ | No corpus release + GPU run; only `make train-smoke` / `make scale-smoke` |
| SFT / preference alignment | 🟡 | All SFT families and DPO wire up and smoke-test; real training blocked on base checkpoint + curated corpus |
| Runtime & API | 🟡 | Engine, KV cache, batching, quantization, registry, auth, rate limit; default backend is **mock** |
| RAG / agents | 🟡 | Ingestion, vector store, citations, tool registry, agent loop/permissions; foundation-level, not grounded-quality-proven |
| Web app / SDKs / CLI | 🟡 | Next.js app + Python/TS/Go/Rust SDKs + CLI; test-covered scaffolds, not published releases |
| Evaluation | 🟡 | 28 suites, release gate, frozen baselines; baselines and gate currently exercise the **mock** target |
| Infrastructure | 🟡 | Docker Compose, Terraform/GPU docs, observability plan; not a validated deployment |
| Security | 🟡 | Injection, authz, sandbox, secrets, PII, audit, abuse, poisoning tests; SBOM + signing gates in CI, signing enforced for `engine` |
| Production model family | 🟡 | Tier configs validate, MoE/multimodal/routing scaffolding; no real per-tier model artifacts |
| Ecosystem | 🟡 | Hubs/marketplaces are scaffolds; no operating services |

---

## Critical findings & risks

### P0 — blocks any production claim

1. **The default API is not model-backed.** `services/api` defaults to the mock
   backend. A real checkpoint has not been connected and validated end to end.
2. **Evaluation does not prove model quality.** The 6 frozen baselines and the
   release gate run against the mock target or checked-in fixtures. They prove
   harness correctness, not Bangla model quality.
3. **Data and tokenizer release artifacts are absent.** `make baseline` and
   `make doctor` warn that the dataset version and tokenizer artifact are missing.
   The repo can rebuild them from fixtures, but that is a smoke artifact, not a
   training release.

### P1 — blocks a trustworthy release process

4. **Release gate needs real artifacts to be meaningful.** `make release-check`
   exists and is wired into CI, but until A1–A4 land it passes with warnings for a
   missing dataset/tokenizer/checkpoint and mock-only baselines. `--strict` is
   the actual promotion gate.

### P2 — maintenance and hygiene

5. KGPT-006 residual: the SBOM gate inventories lockfiles but does not scan for
   CVEs yet, and signing-key rotation is a manual procedure
   (`docs/release-artifacts.md`).
6. Historical docs (`docs/FINAL_ASSESSMENT.md`, `docs/audit/*`,
   `docs/roadmap/*`) now carry banners, but their underlying text still predates
   KGPT-001…007.
7. `docs/roadmap.md` marks phases `[x]` when they are implemented/scaffolded; the
   legend points here for verified vs smoke-level status. Keeping the two in
   sync is ongoing work.

---

## Immediate next actions (2 weeks)

Ordered by blocking impact. Each item should update this file and the relevant
plan when complete.

1. **A1 — Materialize a real dataset release (P0, owner: `data/`)**
   - Acquire/validate 10–50M Bangla tokens, register every source in the
     provenance registry, and build a versioned `data/processed/<version>/`.
   - Acceptance: `make baseline` no longer warns about the dataset; manifest has
     source/license/checksum; dedup rate reported.
2. **A2 — Produce the tokenizer release artifact (P0, owner: `ml/tokenizer`)**
   - Build or freeze the artifact from the A1 corpus; keep the checked-in 16k
     vocab as the versioned reference.
   - Acceptance: `make tokenizer-build` (or `make tokenizer-freeze`) writes
     `ml/tokenizer/artifacts/best/`; `make tokenizer-bench` passes the
     unk/decode-fidelity/tokens-per-char gate; baseline warning clears.
3. **A3 — Connect one real checkpoint to the runtime (P0, owner:
   `ml/inference` + `services/api`)**
   - Use a small external checkpoint or a locally trained smoke-plus model behind
     an explicit production backend; never make it the silent default.
   - Acceptance: `/health` reports the production runtime contract; chat and
     streaming work; p95 latency recorded; mock remains available only by
     explicit selection.
4. **A4 — Freeze real eval baselines and enforce the gate (P0, owner: `evals/`)**
   - Run the release suites against the A3 backend, archive the results under
     `evals/results/baseline/`, and compare future candidates with
     `make eval-gate`.
   - Acceptance: CI fails on a critical regression against the real backend; the
     baseline is reproducible from a documented command.
5. **A5 — Close KGPT-006 security/release gates (P1) — ✅ done**
   - `make sbom-check` and a sign/verify round trip now run in CI.
   - `services/security/signing.py` signs files and directories, requires
     `KOTHA_ARTIFACT_KEY`, and rejects placeholder/short keys.
   - The `engine` backend verifies model + tokenizer signatures by default and
     fails closed; the flow is documented in `docs/release-artifacts.md`.
6. **A6 — Documentation truth pass (P1, owner: docs owners) — ✅ done**
   - Historical banners added to `docs/FINAL_ASSESSMENT.md` and
     `docs/audit/ENGINEERING_GAP_ANALYSIS.md`; a status legend was added to
     `docs/roadmap.md`; the security plan's current-state table now matches
     `services/security/`.
7. **A7 — Hygiene pass (P2) — ✅ done**
   - `make plans-check` now reports **0 warnings** (traceability tables grouped
     by workstream).
   - `make coverage` enforces **80%** on critical paths; current result 81.92%.
   - Python 3.12 is pinned in `.python-version` and documented in `README.md`.

---

## Milestone roadmap

### 1. Foundation (0–6 weeks) — ✅ verified

- [x] Reason, language scope, product type, target users, MVP, license and repo
  identity decided in `docs/foundation.md`.
- [x] Model-size tiers and config system (`ml/configs/*.yaml`,
  `ml/models/config.py`, `ml/models/tier.py`).
- [x] Bootstrap scripts for Linux/macOS/Windows plus `make bootstrap`.
- [x] CI validation, plan review, bootstrap checks, unit tests and lint.
- [x] Repository baseline/doctor commands (`scripts/baseline.py`,
  `scripts/doctor.py`).
- [x] Python 3.12 CI baseline (`.python-version`, `README.md`) and critical-path
  coverage gate (`make coverage`, 80%).
- [ ] Materialize the dataset and tokenizer release artifacts (A1/A2).

Plans: `docs/foundation-plan.md`, `docs/foundation.md`,
`docs/bootstrap-migration-plan.md`.

### 2. Data (Weeks 1–3) — 🟡 pipeline verified, release not materialized

- [x] Collection → normalization → filters → dedup → split pipeline.
- [x] PII, spam, toxicity, copyright and quality checks.
- [x] Dataset provenance/license registry (`data/manifest.py`) enforced in the
  pipeline; `tests/test_dataset_manifest.py`.
- [x] Versioning (`data/pipeline/version.py`) and dataset docs.
- [ ] Real 10–50M-token validated corpus and manifest with checksums.
- [ ] Dataset card and release report for the first public build.

Plan: `docs/dataset-pipeline-plan.md`.

### 3. Bangla language foundation — ✅ verified

**Wave A — preprocessing (done)**

- [x] Unicode normalization, yaphala fix, NFKC-latin-only, digit policy
  (`data/pipeline/normalize.py`).
- [x] Punctuation normalization, danda/quotes/dashes/digits
  (`data/pipeline/punctuation.py`).
- [x] Bangla–English mixed text detection and spacing (`data/pipeline/mixed.py`).
- [x] bn↔la transliteration + golden fixtures + CLI
  (`ml/tokenizer/transliterate.py`).
- [x] Docs: `docs/bangla-normalization.md`, `docs/bangla-transliteration.md`.

**Wave B — tokenizer freeze (done)**

- [x] Tokenizer experiment matrix and selection report
  (`ml/tokenizer/artifacts/`, regenerated locally).
- [x] Frozen 16k BPE vocab on the Bangla Wikipedia corpus
  (`ml/tokenizer/vocab/`, version `1.0.0+7bf1a6e740e3.5d53c485`; 98.48%
  script-character coverage, 0% unk).
- [x] Token-efficiency stress sets and CI gate (`make tokenizer-bench`).
- [ ] Rebuild and archive the runtime tokenizer artifact from the A1 corpus (A2).

**Wave C — evaluation (done)**

- [x] Benchmark datasets under `data/benchmarks/bangla/v1/`:
  QA 576, translation 1120, summarization 108, generation 26, robustness 24.
- [x] Evaluation runner, metrics and dated reports (`evals/run.py`,
  `evals/results/2026-08-20-bangla.*`).
- [ ] Add dialect/code-switching coverage growth beyond the current fixture set.

Plans: `docs/bangla-foundation-plan.md`, `docs/bangla-normalization.md`,
`docs/bangla-transliteration.md`.

### 4. Base model & pretraining (Weeks 2–8) — 🟡 smoke-level, ⛔ real run blocked

- [x] Decoder-only architecture (RoPE, SwiGLU, RMSNorm) and config system.
- [x] Trainer loop, memmap dataset, checkpoint/resume, LR scheduler, gradient
  accumulation/checkpointing, mixed precision.
- [x] Distributed-training scaffolding and long-context 16k RoPE scaling.
- [x] CPU smoke training (`make train-smoke`) and long-context smoke
  (`make scale-smoke`).
- [ ] Real pretraining run with a documented corpus, GPU budget and loss curve.
- [ ] Released base checkpoint with a model card and tokenizer digest.

Plans: `docs/base-model-plan.md`, `docs/pretraining-plan.md`.

### 5. Instruction tuning & alignment (Weeks 4–12) — 🟡 fixtures only

- [x] SFT schema, completion-only masking, chat templates, trainer and CLI
  (`ml/instruction/`, `ml/sft/`).
- [x] Bangla/English/multilingual/code/reasoning/conversation/function-call/
  tool-use families wired to configs and eval suites.
- [x] Preference dataset, reward model, DPO pipeline and smoke run
  (`ml/preference/`, `make preference-smoke`).
- [x] Alignment evaluation: preference, hallucination, safety, helpfulness,
  Bangla quality and refusal suites (`make eval-alignment`).
- [ ] Real instruction corpus and base checkpoint (`make sft-real`).
- [ ] Real-model win rates replacing the rule-based judge.
- [ ] Linguistic review of Bangla grammar, register and transliteration.

Plans: `docs/sft-plan.md`, `docs/preference-plan.md`.

### 6. Runtime & API (Weeks 4–12) — 🟡 mock default

- [x] Inference engine, streaming, KV cache, batching, INT8/INT4 quantization.
- [x] Model registry/versioning, runtime contract and backend metadata.
- [x] FastAPI app, `/v1/*` routes, SSE/WebSocket, auth and rate limiting.
- [x] Router with tier selection and `X-Kotha-Routing` response header.
- [ ] A verified production backend + checkpoint (A3).
- [ ] Load/latency/soak testing against a real model.

Plan: `docs/runtime-plan.md`.

### 7. RAG, agents & context (Weeks 4–12) — 🟡 foundation

- [x] RAG ingestion, chunking, retrieval, citations, Qdrant fallback and
  snapshot/restore.
- [x] Tool registry, function calling, agent loop, memory, permissions and
  sandbox hooks.
- [x] Context assembly, packing, history compression and injection-safe
  formatting.
- [ ] Grounded-QA quality evaluation on real documents and a real model.
- [ ] Agent safety/permission drills beyond unit tests.

Plans: `docs/rag-plan.md`, `docs/agent-plan.md`,
`docs/context-engineering-plan.md`.

### 8. Platform, SDK & ecosystem — 🟡 scaffolds, test-covered

- [x] Next.js web app routes (chat, playground, keys, dashboard).
- [x] Python, TypeScript, Go and Rust SDKs plus `kothagpt` CLI.
- [x] REST, SSE, WebSocket, tools, agents, embeddings, reranking and model APIs.
- [x] Examples and SDK reference (`docs/sdk.md`, `examples/`).
- [ ] Package publication and versioning for each SDK.
- [ ] Real hub/marketplace services (current hub/marketplace entries are stubs).

Plans: `docs/web-app-plan.md`, `docs/sdk-plan.md`, `docs/ecosystem-plan.md`.

### 9. Evaluation & release gates — 🟡 harness verified, mock baselines

- [x] 28 suites: Bangla, robustness, SFT families, safety, refusal, preference,
  hallucination, helpfulness, quality, coding, reasoning, routing, tier,
  adversarial, red-team, long-context, multimodal, security.
- [x] Candidate-vs-baseline release gate (`evals/gate.py`, `make eval-gate`) wired
  into CI.
- [x] Archived 6 baseline JSONs (`evals/results/baseline/`, 2026-11-01).
- [ ] Real-backend baselines and gate (A4).
- [ ] Human review loop and model-card publication.

Plan: `docs/eval-plan.md`.

### 10. Infrastructure — 🟡 scaffold

- [x] Docker Compose for API, Postgres, Redis and Qdrant; GPU/trainer notes.
- [x] Health/metrics endpoints, logs, eval artifacts and DR snapshots.
- [x] Terraform/cost-monitoring scaffolding under `infra/`.
- [ ] Validated deployment with autoscaling, tracing and cost alarms.

Plan: `docs/infra-plan.md`.

### 11. Security — 🟡 controls tested, release gates wired

- [x] Prompt-injection detection/sanitization, tool authorization, sandbox.
- [x] Secrets vault/redaction, API auth, rate limiting, encryption inventory.
- [x] PII guard, audit log, abuse detection, poisoning detection.
- [x] SBOM gate in CI and artifact signing/verification.
- [x] `make eval-security` (13 tests).
- [x] SBOM required in CI; signing uses a managed key and is enforced for
  `engine` (A5).
- [ ] CVE scanning and automated key rotation.
- [ ] Red-team cadence and public model-card limitations.

Plan: `docs/security-plan.md`. Release flow: `docs/release-artifacts.md`.
Backlog item: **KGPT-006 (done)**.

### 12. Production model family — 🟡 scaffolding

- [x] Nano/small/medium/large tier configs validate (`make config-validate`).
- [x] MoE research track + smoke training/inference.
- [x] Reasoning/coding specialist SFT and token extensions.
- [x] Multimodal dataset/config scaffolding.
- [x] Model routing wired into the API.
- [x] Tier and adversarial suites wired.
- [ ] Real per-tier artifacts and all-tier validation.
- [ ] MoE quality/compute comparison at a fixed parameter budget.
- [ ] Trained multimodal backbones and production integration.

Plan: `docs/production-model-plan.md`.

### 13. Ecosystem — 🟡 scaffold only

- [ ] Model hub, dataset hub, agent/tool marketplaces.
- [ ] Prompt library, evaluation hub, developer portal.
- [ ] Fine-tuning platform and hosted inference.
- [ ] Enterprise API, local/offline distribution, community launch.

Plan: `docs/ecosystem-plan.md`.

---

## Open backlog items

Source: `docs/roadmap/IMPLEMENTATION_BACKLOG.md`.

- [x] **KGPT-001** — Repository baseline (`scripts/baseline.py`, `make baseline`).
- [x] **KGPT-002** — Runtime contract (`services/api/core/runtime_contract.py`,
  `/v1/models/runtime`, `/v1/models/capability/*`).
- [x] **KGPT-003** — Dataset provenance and license registry
  (`data/manifest.py`, `make dataset-registry*`).
- [x] **KGPT-004** — Release benchmark gate (`evals/gate.py`, CI
  `release-eval-gate`).
- [x] **KGPT-005** — Bangla robustness expansion
  (`evals/suites/bangla-robustness.yaml`, 24 fixtures).
- [x] **KGPT-006** — Security policy and model provenance: SBOM in CI, enforced
  artifact signatures, documented secret handling (`docs/release-artifacts.md`).
  Residual: CVE scanning and automated key rotation.
- [ ] **KGPT-007** — Developer workflow and release training: one documented
  local workflow, release procedure with model/dataset version checks.
  ✅ workflow + gate implemented (`docs/release-procedure.md`,
  `make release-check`); pending real artifacts to clear strict warnings.

---

## Implementation plan index

Master checklist: `docs/checklist.md` — every item is auto-verified as covered
by its mapped plan via `make plans-check` (`scripts/check_plans.py`).

- Phase 0 — Foundation: `docs/foundation-plan.md`
- Phase 1 — Data: `docs/dataset-pipeline-plan.md`
- Phase 2 — Language: `docs/bangla-foundation-plan.md`
- Phase 3 — Model: `docs/base-model-plan.md`, `docs/pretraining-plan.md`
- Phase 4 — Alignment: `docs/sft-plan.md`, `docs/preference-plan.md`
- Phase 5 — Runtime: `docs/runtime-plan.md`
- Phase 6 — Intelligence: `docs/rag-plan.md`, `docs/agent-plan.md`
- Phase 6b — Context: `docs/context-engineering-plan.md`
- Phase 7 — Platform: `docs/web-app-plan.md`, `docs/sdk-plan.md`, `docs/sdk.md`
- Phase 7b — Ecosystem: `docs/ecosystem-plan.md`
- Phase 8 — Evaluation: `docs/eval-plan.md`
- Phase 9 — Infrastructure: `docs/infra-plan.md`
- Phase 10 — Security: `docs/security-plan.md`, `docs/release-artifacts.md`
- Phase 10.5 — Production model family: `docs/production-model-plan.md`
- Cross-cutting: `docs/bootstrap-migration-plan.md`,
  `docs/eval-plan.md`, `docs/infra-plan.md`, `docs/security-plan.md`,
  `docs/context-engineering-plan.md`, `docs/production-model-plan.md`
- Product decisions: `docs/foundation.md` (living decision record; TENTATIVE
  until confirmed via `docs/foundation-plan.md`)
- Historical assessments: `docs/FINAL_ASSESSMENT.md`, `docs/audit/*`,
  `docs/roadmap/*` — treat as pre-KGPT-001…007 context, not current status.

Owner map (suggested):

- Data: collection, normalization, filters, provenance — `data/` team
- Tokenizer: `ml/tokenizer`
- Training: `ml/pretrain`, `ml/sft`, `ml/preference`
- Inference & API: `ml/inference`, `services/api`, `services/inference`
- RAG & agents: `services/rag`, `services/agents`
- Platform & SDKs: `apps/*`, `packages/*`
- Evaluation: `evals/`
- Infra & security: `infra/`, `services/security`

---

## Success metrics (project-wide)

- Data: token volume, dedup rate, PII detection rate, provenance coverage.
- Tokenizer: unk rate, decode fidelity, tokens per character/word.
- Model: Bangla benchmark scores, hallucination rate, safety/refusal pass rate.
- System: p95 latency, memory footprint, cost per 1k requests.
- UX: time-to-first-successful-query for an external developer.
- Release: no critical eval regression; signed artifacts; SBOM present.

## Verification commands

```bash
# Environment (CI uses Python 3.12; local also verified on 3.13)
uv sync --all-groups            # or make bootstrap
make test                       # 690 passed, 2 skipped at review time
make coverage                   # 81.92% on critical paths (gate: 80%)
make baseline && make doctor    # expect 2 warnings until A1/A2 land
make release-check              # PASS with warnings until A1–A4; strict is the gate
make plans-check                # 19 plans, 0 problems, 0 warnings
make config-validate            # tier configs load
make eval-security              # 13 tests
make sbom-check                 # dependency inventory
make verify-artifacts ARTIFACTS="<model-dir> <tokenizer>"  # signed release artifacts
make eval-bangla                # writes dated reports
```

## Suggested short-term timeline

- **Weeks 0–2:** A1 dataset release, A2 tokenizer artifact, A3 real checkpoint,
  A4 real baselines (the four P0 items).
- **Weeks 2–4:** First real SFT run; KGPT-007 release procedure; CVE scanning.
- **Weeks 4–8:** RAG/agent grounded evaluation on the real model; tier artifacts.
- **Weeks 8–12:** Scale & production: long-context, multi-GPU, deployment,
  monitoring, release candidate.

Training remains intentionally disabled by default. Configure a dataset and GPU
environment, and complete A1–A4, before running real training commands.
