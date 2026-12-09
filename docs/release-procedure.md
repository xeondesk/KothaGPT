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

## 2. Release gate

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

---

## 3. Promotion checklist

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

## 4. Failure modes

| Symptom | Meaning | Action |
| --- | --- | --- |
| `Release docs: FAIL` | Procedure doc removed/renamed | Restore the required docs |
| `SBOM: FAIL missing lockfiles` | A package manager lockfile is absent | Commit the lockfile |
| `Dataset: FAIL CURRENT ... MANIFEST.json` | Pointer without manifest | Rebuild/version the dataset |
| `Model: FAIL ... verification failed` | Unsigned/tampered/stale artifact | Re-sign the immutable release |
| `Tokenizer: FAIL missing ...` | No built tokenizer | `make tokenizer-build` |
| Strict mode fails on warnings | Release inputs incomplete | Finish A1–A4 or relax only for non-release builds |
