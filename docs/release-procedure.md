# Release Procedure — Local Workflow & Release Gate

Status: implemented (`scripts/release_check.py`, `make release-check`).

This is the single procedure for cutting a release. It covers (1) the local
developer workflow every change follows and (2) the release gate that verifies
model, dataset, tokenizer, signatures, SBOM, and eval baselines before a build is
promoted.

Backlog item: **KGPT-007**. Related: **KGPT-001** (baseline),
**KGPT-006** (security/provenance), `docs/release-artifacts.md` (signing).

---

## 1. Local workflow

One path from a clean checkout to a tested change:

```bash
# 1. Environment (Python 3.12 baseline; see .python-version)
cp .env.example .env
make bootstrap                 # or: uv sync --all-groups

# 2. Baseline the checkout
make baseline                  # install path, dirs, registry, Makefile targets
make doctor                    # dataset/tokenizer/model readiness

# 3. Make the change, then verify
make test                      # full suite
make coverage                  # ≥80% on critical paths
make lint                      # ruff
make plans-check               # plan/traceability review

# 4. Security-relevant changes only
make eval-security             # injection, authz, secrets, PII, audit
make sbom-check                # dependency lock inventory
```

Rules:

- Training stays disabled by default. Enable it only with a configured dataset
  and an explicit GPU environment.
- Never commit `.env`, keys, checkpoints, or generated `.sig` sidecars for
  private artifacts.
- A change that touches a plan updates that plan and `TODO.md` in the same PR.

### Quick local smoke of the API

```bash
make serve-proto
kothagpt models
kothagpt chat --stream "বাংলায় হ্যালো"
```

The default `mock` backend is for development only; `/health` always reports the
runtime contract so a mock deployment is visibly non-production.

---

## 2. Build the release smoke artifacts (A1–A4)

These targets produce a **bounded, reproducible smoke-plus stack** from an
openly licensed corpus. They prove the dataset → tokenizer → checkpoint →
baseline path end to end; they are not a production model.

Input: one shard of `wikimedia/wikipedia` (`20231101.bn`, CC BY-SA 3.0), capped
to ~60M characters (~12M tokens). Requires `pyarrow`.

```bash
# A1: download/extract, register provenance, build a versioned dataset
make release-corpus            # ~3 min after the 184 MB shard is cached
make baseline                  # dataset warning should clear

# A2: tokenizer artifact (8k vocab, WS-7 gate)
make release-tokenizer         # ~1 min; GATE PASSED

# A3: tokenize shards and train the small checkpoint
make release-tokenized         # ~1 min; data/tokenized/CURRENT
make release-train             # ~12 min CPU; ml/pretrain/artifacts/kothagpt

# Sign the model + tokenizer before serving through the engine backend
export KOTHA_ARTIFACT_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
make sign-artifacts ARTIFACTS="ml/pretrain/artifacts/kothagpt ml/tokenizer/artifacts/best"

# A4: freeze non-mock baselines and self-check the gate
make release-baselines         # writes evals/results/baseline/*-model.json
make release-gate              # candidate == baseline must pass
```

Artifacts are intentionally git-ignored (`data/raw`, `data/processed`,
`data/tokenized`, `ml/tokenizer/artifacts`, `ml/pretrain/artifacts`). Only the
small baseline JSON files under `evals/results/baseline/` are committed.

Defaults can be overridden, e.g. `RELEASE_CORPUS_CHARS`, `TOKENIZER_VOCAB`,
`TOKENIZER_STRIDE`, `DEVICE`, `EVAL_MAX_NEW_TOKENS`. A bounded 2-layer/192-dim
checkpoint is expected to score poorly on quality metrics; it exists to exercise
the production runtime and the regression gate, not to ship.

The equivalent manual steps (for a different corpus) are:

```bash
python scripts/prepare_bangla_corpus.py --parquet <shard> --target-chars 60000000
python -m data.pipeline.cli run --raw-dir data/raw --version-label <label> \
  --min-chars 200 --min-words 30 --require-license \
  --license-map data/raw/.licenses-wikipedia-bn.json --pii-mode drop
python -m ml.tokenizer.cli freeze --corpus data/processed/$(cat data/processed/CURRENT)/train \
  --algorithm bpe --vocab-size 8000 --min-frequency 2 --sample-stride 10 --gate --out ml/tokenizer
python -m ml.tokenize_shards --corpus data/processed/$(cat data/processed/CURRENT) \
  --tokenizer ml/tokenizer/artifacts/best --block-size 512 --out data/tokenized --force
python -m ml.trainer.cli run --config ml/configs/smoke-release.yaml \
  --out ml/pretrain/artifacts/kothagpt --device cpu
make release-baselines && make release-gate
```

---

## 3. Release gate

Run the gate from a clean working tree on the candidate commit:

```bash
make release-check
```

`make release-check` runs `scripts/release_check.py`. By default it **fails** on
repo-integrity problems and **warns** on artifacts that must be fetched or
trained (dataset, tokenizer, checkpoint, baselines). For an actual promotion, use
the strict form with the release artifacts attached:

```bash
export KOTHA_ARTIFACT_KEY="...from the secret manager..."
make release-check-strict \
  MODEL=ml/pretrain/artifacts/kothagpt \
  TOKENIZER=ml/tokenizer/artifacts/best
```

| Check | Default | Strict | Source of truth |
| --- | --- | --- | --- |
| Python ≥ 3.11 | FAIL if below | same | `sys.version_info` |
| Git state | WARN if dirty | WARN | `git status` |
| Dataset | OK/WARN | WARN must clear | `data/processed/CURRENT` + `MANIFEST.json` |
| Tokenizer | OK/WARN | WARN must clear | `ml/tokenizer/artifacts/best/tokenizer.json` |
| Model | WARN if none | signature verified | `--model` + `KOTHA_ARTIFACT_KEY` |
| Eval baselines | WARN if mock-only | WARN must clear | `evals/results/baseline/*.json` |
| SBOM | FAIL if a lockfile is missing | same | `scripts/sbom.py` |
| Release docs | FAIL if missing | same | `docs/release-artifacts.md`, this file |

Strict mode turns every warning into a failure, so a deployable release must
have: a versioned dataset, a built tokenizer, a signed checkpoint, non-mock eval
baselines, all lockfiles, and a clean working tree.

### Artifact signing

Follow `docs/release-artifacts.md`:

```bash
export KOTHA_ARTIFACT_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
make sign-artifacts   ARTIFACTS="<model-dir> <tokenizer>"
make verify-artifacts ARTIFACTS="<model-dir> <tokenizer>"
```

Serving the release through the `engine` backend verifies signatures at load and
fails closed:

```bash
export KOTHAGPT_BACKEND=engine
export KOTHAGPT_MODEL_CHECKPOINT=<model-dir>
export KOTHAGPT_TOKENIZER_PATH=<tokenizer>/tokenizer.json
export KOTHAGPT_REQUIRE_ARTIFACT_SIGNATURE=true   # default for engine
export KOTHA_ARTIFACT_KEY=...                     # injected by the secret manager
make serve-proto
```

### Eval baseline and gate

Freeze baselines against the release backend, then gate candidates:

```bash
make eval-suite EVAL_TARGET=engine     # archive under evals/results/baseline/
make eval-gate CANDIDATE=<new-results.json> BASELINE=<baseline.json>
```

CI runs `release-eval-gate` (KGPT-004); it fails on a critical regression.

### B1 scale checkpoint (smoke-scale, not quality-proven)

After the A1–A4 smoke stack exists, the B1 scale run uses the same corpus/tokenizer:

```bash
python -m ml.trainer.cli run --config ml/configs/scale-release.yaml \
  --out ml/pretrain/artifacts/kothagpt-scale --device cpu --resume

make sign-artifacts   ARTIFACTS="ml/pretrain/artifacts/kothagpt-scale ml/tokenizer/artifacts/best"
make verify-artifacts ARTIFACTS="ml/pretrain/artifacts/kothagpt-scale ml/tokenizer/artifacts/best"

make release-baselines-scale EVAL_MAX_NEW_TOKENS=64
make release-gate-scale
```

This writes candidate results to `evals/results/b1/` and compares them to the frozen
`evals/results/baseline/*-model.json` baselines. Do not treat passing B1 gate
deltas as production-quality evidence; record the loss curve and gate output in
`docs/training-runs/b1-scale-2026-12-09.md` and `docs/model-card.md`.

---

## 4. Promotion checklist

- [ ] `make test` and `make coverage` pass.
- [ ] `make release-check-strict` passes with `MODEL`/`TOKENIZER` set.
- [ ] Dataset `CURRENT` points at a versioned `MANIFEST.json` with
  source/license/checksum/dedup metadata.
- [ ] Tokenizer artifact built and benchmarked (`make tokenizer-bench`).
- [ ] Model/tokenizer signed; `make verify-artifacts` passes.
- [ ] `KOTHA_ARTIFACT_KEY` present only in the deployment secret manager.
- [ ] Eval baselines are non-mock and archived.
- [ ] `/health` reports the production runtime contract after deploy.

If any item fails, the release is **not ready**. Do not promote a mock-only
build or an unsigned artifact.

---

## 5. Failure modes

| Symptom | Meaning | Action |
| --- | --- | --- |
| `Release docs: FAIL` | Procedure doc removed/renamed | Restore the required docs |
| `SBOM: FAIL missing lockfiles` | A package manager lockfile is absent | Commit the lockfile |
| `Dataset: FAIL CURRENT ... MANIFEST.json` | Pointer without manifest | Rebuild/version the dataset |
| `Model: FAIL ... verification failed` | Unsigned/tampered/stale artifact | Re-sign the immutable release |
| `Tokenizer: FAIL missing ...` | No built tokenizer | `make release-tokenizer` (A2) or `make tokenizer-build` |
| Strict mode fails on warnings | Release inputs incomplete | Finish A1–A4 or relax only for non-release builds |
