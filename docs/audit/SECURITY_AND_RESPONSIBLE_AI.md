# Security and Responsible AI Audit

> Refreshed: 2026-12-09 (original snapshot: November 2026). This document records
> the current repo-observed security/responsible-AI posture. For verified status
> and open work see `TODO.md` and `docs/release-artifacts.md`.

## Scope

This audit reviews the repository’s current security and responsible-AI posture based on the actual code, tests, and configuration. It does not claim a complete threat model for deployed operations, but it identifies controls that are implemented in-repo and the operational gaps that remain.

## Strengths already present

- API bearer-token enforcement exists in `services/api/api/auth.py`.
- Security checks for injection and output leakage exist via `services/security/injection.py` and corresponding tests in `tests/test_security_injection.py`.
- The dataset pipeline includes PII detection and redaction logic in `data/pipeline/quality.py`.
- `.env.example` explicitly warns not to commit secrets and defines a separate configuration surface for runtime secrets.
- The repo includes tests for abuse detection, sandbox escape prevention, PII defense, and tool authorization.

## Current findings (2026-12-09)

### 1. Default runtime is not a production model path — **partially addressed**

The default API backend is still `mock`. Backends are explicitly labeled by runtime contract (`mock`/`example`/`production`), `/health` reports runtime state, and the `engine` backend serves a real (toy, smoke-scale) checkpoint when explicitly selected and signature-verified. Mock must not be treated as production inference.

- Evidence: `services/api/app.py`, `services/api/core/runtime_contract.py`, `services/api/quickstart.md`, `tests/test_api.py`

### 2. Model loading/provenance controls — **partially addressed**

Artifact signing/verification exists (`services/security/signing.py`, file + directory manifests, HMAC-SHA256, fail-closed). The `engine` backend verifies model/tokenizer signatures by default; keys support rotation via `KOTHA_ARTIFACT_KEYS`. `make sbom-check` and `make cve-check` (pip-audit) are wired into CI/local workflow. Residual: deeper supply-chain provenance for external model sources and operational key custody.

- Evidence: `services/security/signing.py`, `docs/release-artifacts.md`, `.github/workflows/ci.yml`, `Makefile`

### 3. Secret handling is configured, but not production-hardened — **open (operational)**

Environment variables are documented and signing rejects weak/placeholder keys, but secret storage/rotation/audit remains a deployment concern (no in-repo secret manager integration).

- Evidence: `.env.example`, `docs/release-artifacts.md`

## Longer-term responsible AI improvements

### 1. Data governance and privacy

The pipeline contains PII detection and masking, but the project still needs explicit redaction and retention policies for any real user conversation data.

- Recommendation: Define data retention windows, user opt-out controls, and privacy review before storing live conversation logs.

### 2. Harmful content policy

The repo includes injection, abuse, and safety test coverage, but there is no formal public policy for harmful content categories, refusal behavior, or human escalation flows.

- Recommendation: Maintain a published safety rubric with transparency around accepted and rejected prompts.

### 3. Model limitations and disclosure

The project has a broad Bangla-first AI vision, but the current model layers are not yet sufficiently benchmarked to claim robust public quality or safety for general use.

- Recommendation: Perform initial baseline evaluation and publish known limitations before broad external use.

## Practical mitigation plan (remaining)

### Immediate / next
- Keep mock explicitly non-production; only promote signed, gate-passing engine artifacts.
- Add deployment-side secret manager + rotation runbook ownership (outside repo code).
- Continue abuse/injection/sandbox/PII tests and release gate checks in CI.

### Medium-term
- Add documented private-data retention/opt-out controls for any real user data.
- Publish model/dataset cards with limitations for any promoted model (B2).
- Deepen supply-chain provenance (SBOM depth, external-model provenance).

## Conclusion

KothaGPT has meaningful in-repo security controls: explicit auth, PII handling, injection/sandbox/abuse defenses, runtime contract labeling, SBOM/CVE checks, and fail-closed artifact signature verification for the engine backend. The remaining risk is mostly operational and model-quality related: mock is still the default runtime, no quality-proven promoted model exists, and secret custody/rotation is an external deployment responsibility. It should not be treated as a production-safe public inference platform until a signed real-model release passes the gate and deployment controls are validated.
