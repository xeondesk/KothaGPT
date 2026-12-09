# Security and Responsible AI Audit

> **Historical snapshot** (November 2026). Some findings are now addressed (SBOM
> gate in CI, artifact signing/verification enforced for the `engine` backend,
> key-rotation support, runtime contract labels). See `TODO.md` and
> `docs/release-artifacts.md` for the current state.

## Scope

This audit reviews the repository’s current security and responsible-AI posture based on the actual code, tests, and configuration. It does not claim a complete threat model for all operations, but it identifies the parts that are already implemented and the areas that still require formal controls.

## Strengths already present

- API bearer-token enforcement exists in `services/api/api/auth.py`.
- Security checks for injection and output leakage exist via `services/security/injection.py` and corresponding tests in `tests/test_security_injection.py`.
- The dataset pipeline includes PII detection and redaction logic in `data/pipeline/quality.py`.
- `.env.example` explicitly warns not to commit secrets and defines a separate configuration surface for runtime secrets.
- The repo includes tests for abuse detection, sandbox escape prevention, PII defense, and tool authorization.

## Immediate security findings (2026-11 snapshot; status noted)

### 1. Default runtime is not a production model path — **partially addressed**

The default API backend is still `mock`. Backends are now explicitly labeled by runtime contract (`mock`/`example`/`production`), `/health` reports runtime state, and the `engine` backend serves a real (toy) checkpoint when explicitly selected and verified. Mock must not be treated as production inference.

- Evidence: `services/api/app.py`, `services/api/core/runtime_contract.py`, `services/api/quickstart.md`, `tests/test_api.py`

### 2. Model loading must remain tightly controlled — **partially addressed**

Artifact signing/verification exists (`services/security/signing.py`, file + directory manifests, HMAC-SHA256, fail-closed). The `engine` backend verifies model/tokenizer signatures by default; keys support rotation via `KOTHA_ARTIFACT_KEYS`. Residual: CVE scanning/SBOM depth and full supply-chain provenance for external model sources.

- Evidence: `services/security/signing.py`, `docs/release-artifacts.md`, `.github/workflows/ci.yml`

### 3. Secret handling is configured, but not yet production-hardened — **open (operational)**

Environment variables are documented and signing rejects weak/placeholder keys, but secret storage/rotation remains an operational deployment concern (no in-repo secret manager integration).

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

## Practical mitigation plan

### Immediate actions
- Make all backend states explicit in docs and health endpoints.
- Validate model provenance and checksum before production deployment.
- Enforce secret rotation and environment-specific configuration rules.
- Continue the current abuse and injection tests as release gate checks.

### Medium-term actions
- Add documented private-data controls for any collected corpora.
- Publish a data license registry and retention policy.
- Add model-card style documentation for quality, risk, and limitations.
- Integrate SBOM and dependency review into CI.

## Conclusion

KothaGPT already has the right instincts for security and responsible AI: explicit API auth, PII handling, injection detection, abuse tests, and safer defaults for the API and environment. The remaining work is organizational and policy-level rather than purely technical. The repo is not yet in a state where it should be treated as a production-safe public inference platform without a model registry, provenance controls, and stricter release gates.
