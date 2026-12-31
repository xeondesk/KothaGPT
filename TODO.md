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
| Python test suite | `make test` | **693 passed, 1 skipped** (84 test modules; requires `torch`, `numpy`, and editable SDK/CLI installs) |
| Repository baseline | `make baseline` | **OK** in this workspace after A1/A2; a fresh clone warns until `make release-corpus` |
| Developer doctor | `make doctor` | **OK**, same behavior |
| Dataset release (A1) | `make release-corpus` | **15,636 docs / 12.7M tokens**, provenance + CC-BY-SA license enforced |
| Tokenizer artifact (A2) | `make release-tokenizer` | **8k BPE, GATE PASSED** (unk 0%, fidelity 100%, tpc 0.357) |
| Checkpoint (A3) | `make release-train` | **2-layer/192 smoke checkpoint**, loads behind `engine` |
| Engine runtime (A3) | `/health` + chat/stream | **ready**, p95 **112 ms** for 16 tokens on CPU |
| Plan review | `make plans-check` | **19 plans, 0 problems, 0 warnings** |
| Critical-path coverage | `make coverage` | **81.95%** (gate: 80%) |
| Python baseline | `.python-version` / `pyproject.toml` | **3.12** in CI, `>=3.11` supported |
| Security checks | `make eval-security` | **13 passed** |
| SBOM inventory | `make sbom-check` | **OK** (dependency lock inventory, now a CI gate) |
| Artifact signing | `scripts/sign_artifacts.py --verify` | **OK** (sign/verify round trip; enforced for `engine`) |
| Release readiness | `make release-check` | **PASS** (dataset/tokenizer/baselines OK; pass `MODEL=` + key for signature verification) |
| Real eval baselines (A4) | `make release-baselines` | **11 model-target JSONs** archived; `make release-gate` passes self-check |
| Frozen eval baselines | `ls evals/results/baseline` | **17 files** (6 mock + 11 model) |
| Tier configs | `make config-validate` | **OK** for nano/small/medium/large |
| Bangla evaluation | `make eval-bangla` | **OK**, writes dated JSON + Markdown reports |
| Eval suites | `ls evals/suites` | **28 suites** |


What is genuinely working: data preprocessing, Bangla normalization and
transliteration, tokenizer experimentation and frozen vocab, benchmark fixtures,
evaluation runner/gates, model/trainer scaffolding, API/SDK/CLI scaffolding, RAG
and agent foundations, and security controls with tests.

What is not yet proven: real pretraining at scale, real instruction tuning, model
quality (the A3 checkpoint is a deliberately tiny smoke model), a validated
deployment, and release-grade supply-chain enforcement beyond lockfile inventory
and signing.

---

## Current status by milestone

| Milestone | Status | Evidence / gap |
| --- | --- | --- |
| Foundation & repo baseline | ✅ | `make baseline`, `make plans-check`, CI validate/test/lint jobs |
| Data pipeline | 🟡 | Pipeline, dedup, PII, provenance registry and tests pass; A1 built a 15,636-doc / 12.7M-token CC-BY-SA release locally (not committed) |
| Bangla language foundation | ✅ | Normalization, punctuation, mixed-script, transliteration, frozen 16k vocab, benchmark fixtures |
| Tokenizer runtime artifact | 🟡 | `ml/tokenizer/vocab/` checked in; A2 froze an 8k artifact under gitignored `ml/tokenizer/artifacts/` |
| Base model & trainer | 🟡 | Decoder-only RoPE/SwiGLU/RMSNorm, checkpoint/resume, scheduler, long-context 16k smoke; A3 trained a 2-layer smoke checkpoint, no scale pretrained checkpoint |
| Pretraining at scale | ⛔ | No GPU-scale corpus run; only `make train-smoke` / `make scale-smoke` / `make release-train` |
| SFT / preference alignment | 🟡 | All SFT families and DPO wire up and smoke-test; real training blocked on a real base checkpoint + curated corpus |
| Runtime & API | 🟡 | Engine, KV cache, batching, quantization, registry, auth, rate limit; A3 proved `engine` end to end, default backend is still **mock** |
| RAG / agents | 🟡 | Ingestion, vector store, citations, tool registry, agent loop/permissions; foundation-level, not grounded-quality-proven |
| Web app / SDKs / CLI | 🟡 | Next.js app + Python/TS/Go/Rust SDKs + CLI; test-covered scaffolds, not published releases |
| Evaluation | 🟡 | 28 suites, release gate, 17 frozen baselines (6 mock + 11 model); model target is a tiny smoke checkpoint, so metrics prove harness + plumbing, not quality |
| Infrastructure | 🟡 | Docker Compose, Terraform/GPU docs, observability plan; not a validated deployment |
| Security | 🟡 | Injection, authz, sandbox, secrets, PII, audit, abuse, poisoning tests; SBOM + signing gates in CI, signing enforced for `engine` |
| Production model family | 🟡 | Tier configs validate, MoE/multimodal/routing scaffolding; no real per-tier model artifacts |
| Ecosystem | 🟡 | Hubs/marketplaces are scaffolds; no operating services |

---

## Critical findings & risks

### P0 — blocks any production claim

1. **Real serving is demonstrated, but only on a toy checkpoint.** A3 connects a
   real 2-layer/192-dim CPU checkpoint behind the explicit `engine` backend and
   `/health` reports `ready`. The default API backend is still the mock; the toy
   checkpoint emits degenerate text, so it proves plumbing, not quality.
2. **Evaluation harness is now real, but the model is tiny.** A4 froze 11
   model-target baselines and `make release-gate` self-checks them. Because the
   checkpoint is intentionally small, the numbers prove the dataset → tokenizer →
   checkpoint → eval path, not production Bangla quality. Real quality needs a
   real base model.
3. **Data and tokenizer releases are reproducible but not committed.** A1/A2
   build `data/processed/<version>/` and `ml/tokenizer/artifacts/best/` from an
   openly licensed CC-BY-SA 3.0 corpus via `make release-corpus` /
   `make release-tokenizer`. They are gitignored by design, so a fresh clone must
   rebuild them (and `make baseline` warns until it does).

### P1 — blocks a trustworthy release process

4. **Release gate is meaningful only with a real model.** `make release-check`
   and the eval gate are wired into CI and now see dataset/tokenizer/model-target
   baselines, but promotion (`--strict`) still needs a real checkpoint and a
   signed artifact set.
5. **No scale pretraining run.** The trainer, memmap dataset, and long-context
   path are exercised at smoke scale only; there is no GPU-budgeted run or
   released base checkpoint.

### P2 — maintenance and hygiene

6. KGPT-006 residual: the SBOM gate inventories lockfiles but does not scan for
   CVEs yet, and signing-key rotation is a manual procedure
   (`docs/release-artifacts.md`).
7. Historical docs (`docs/FINAL_ASSESSMENT.md`, `docs/audit/*`,
   `docs/roadmap/*`) now carry banners, but their underlying text still predates
   KGPT-001…007.
8. `docs/roadmap.md` marks phases `[x]` when they are implemented/scaffolded; the
   legend points here for verified vs smoke-level status. Keeping the two in
   sync is ongoing work.

---

## Immediate next actions (2 weeks)

Ordered by blocking impact. Each item should update this file and the relevant
plan when complete.

1. **A1 — Materialize a real dataset release (P0, owner: `data/`) — ✅ done**
   - `make release-corpus` extracts a bounded CC-BY-SA 3.0 Bengali Wikipedia
     subset (`wikimedia/wikipedia`), registers provenance, and builds a versioned
     release: **15,636 docs / 12.7M tokens**, train/val/test `15,167/313/156`.
   - Reproducible via `scripts/prepare_bangla_corpus.py`; artifacts are
     gitignored, so a fresh clone rebuilds them.
2. **A2 — Produce the tokenizer release artifact (P0, owner: `ml/tokenizer`) — ✅ done**
   - `make release-tokenizer` freezes an **8k BPE** artifact on the A1 train
     split: gate passed, unk 0%, decode fidelity 100%, ~0.357 tokens/char.
   - `ml/tokenizer/vocab/` remains the checked-in reference.
3. **A3 — Connect one real checkpoint to the runtime (P0, owner:
   `ml/inference` + `services/api`) — ✅ done**
   - `make release-tokenized` + `make release-train` produce a 2-layer/192-dim
     CPU checkpoint (`ml/configs/smoke-release.yaml`).
   - `engine` backend loads it (checkpoint config dataclasses are allowlisted on
     load), `/health` reports `ready`, chat + SSE streaming work, p95 **112 ms**
     for 16 tokens on CPU. The mock backend remains the default.
4. **A4 — Freeze real eval baselines and enforce the gate (P0, owner: `evals/`) — ✅ done**
   - `make release-baselines` wrote **11 model-target baseline JSONs**; the
     hallucination suite now runs against `data/benchmarks/hallucination/v1`.
   - `make release-gate` compares the frozen set against itself and passes; the
     metrics are harness/plumbing evidence, not quality evidence for the toy model.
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
   - `make coverage` enforces **80%** on critical paths; current result 81.95%.
   - Python 3.12 is pinned in `.python-version` and documented in `README.md`.
8. **B1 — Scale pretraining (P0) — 🔄 in progress**
   - 6L/384 checkpoint, 3,000 steps on the A1 corpus (CPU,
     `ml/configs/scale-release.yaml`, `make release-train-scale`), resumed from
     `step-0002000.pt` after an interrupted earlier attempt and currently
     running to completion. Loss curve and A4-baseline gate deltas will be
     published in `docs/training-runs/b1-scale-2026-12-09.md` on completion. A
     GPU-budgeted run remains future work.
9. **B2 — Dataset and model cards (P1) — 🟡 in progress**
   - Dataset card done (`docs/dataset-card.md`). Model card drafted
     (`docs/model-card.md`); metrics fill in when B1 completes.
10. **B3 — KGPT-006 residuals (P2) — ✅ done**
    - `make cve-check` (pip-audit) added and wired into CI after the SBOM
      gate; local venv cleaned (filelock/setuptools advisories fixed).
    - Signing-key rotation support: verification accepts previous keys via
      `KOTHA_ARTIFACT_KEYS` (`services/security/signing.py`); procedure in
      `docs/release-artifacts.md`.
11. **B4 — Historical docs refresh (P2) — ✅ done (2026-12-09)**
    - `docs/FINAL_ASSESSMENT.md` banner extended with dated superseded-claims
      pointers (kept as a snapshot + pointer).
    - `docs/audit/REPOSITORY_INVENTORY.md`, `docs/audit/ENGINEERING_GAP_ANALYSIS.md`,
      and `docs/audit/SECURITY_AND_RESPONSIBLE_AI.md` refreshed to reflect current
      repo state (KGPT-001…007, A1–A4, B1 in progress) while retaining traceable
      gap IDs/snapshot context.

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
- [x] Materialize the dataset and tokenizer release artifacts (A1/A2; gitignored, rebuilt by `make release-corpus` / `make release-tokenizer`).

Plans: `docs/foundation-plan.md`, `docs/foundation.md`,
`docs/bootstrap-migration-plan.md`.

### 2. Data (Weeks 1–3) — 🟡 pipeline verified, A1 release built locally

- [x] Collection → normalization → filters → dedup → split pipeline.
- [x] PII, spam, toxicity, copyright and quality checks.
- [x] Dataset provenance/license registry (`data/manifest.py`) enforced in the
  pipeline; `tests/test_dataset_manifest.py`.
- [x] Versioning (`data/pipeline/version.py`) and dataset docs.
- [x] Real corpus release (A1): 15,636 docs / 12.7M tokens from CC-BY-SA 3.0 Bengali Wikipedia, provenance-registered with a checksummed manifest (`make release-corpus`).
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
- [x] Rebuild and archive the runtime tokenizer artifact from the A1 corpus (A2: 8k BPE under `ml/tokenizer/artifacts/best/`, gate passed; checked-in 16k vocab kept as the reference).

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
- [x] Release smoke checkpoint (A3): 2-layer/192-dim, 1,200 steps on the A1
  corpus behind the `engine` backend (`make release-train`).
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

### 6. Runtime & API (Weeks 4–12) — 🟡 engine proven on smoke checkpoint, mock default

- [x] Inference engine, streaming, KV cache, batching, INT8/INT4 quantization.
- [x] Model registry/versioning, runtime contract and backend metadata.
- [x] FastAPI app, `/v1/*` routes, SSE/WebSocket, auth and rate limiting.
- [x] Router with tier selection and `X-Kotha-Routing` response header.
- [x] A verified production backend + checkpoint (A3: `engine` backend with signed artifacts; `/health` ready; chat + SSE streaming; p95 112 ms / 16 tokens @ CPU). Mock remains the default backend.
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

### 9. Evaluation & release gates — 🟡 harness verified, model baselines frozen (toy model)

- [x] 28 suites: Bangla, robustness, SFT families, safety, refusal, preference,
  hallucination, helpfulness, quality, coding, reasoning, routing, tier,
  adversarial, red-team, long-context, multimodal, security.
- [x] Candidate-vs-baseline release gate (`evals/gate.py`, `make eval-gate`) wired
  into CI.
- [x] Archived 6 baseline JSONs (`evals/results/baseline/`, 2026-11-01).
- [x] Real-backend baselines and gate (A4): 11 model-target JSONs (2026-12-09) via `make release-baselines`; `make release-gate` self-check passes. Metrics reflect the tiny A3 checkpoint, not production quality.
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
- [x] **KGPT-007** — Developer workflow and release training: one documented
  local workflow, release procedure with model/dataset version checks.
  ✅ workflow + gate implemented (`docs/release-procedure.md`,
  `make release-check`); A1–A4 artifacts now clear the dataset/tokenizer/
  baseline warnings locally. Residual: strict promotion still needs a real
  (non-smoke) checkpoint.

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
make test                       # 693 passed, 1 skipped at review time
make coverage                   # 81.95% on critical paths (gate: 80%)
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
