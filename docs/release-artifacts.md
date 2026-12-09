# Release Artifacts — Signing & Verification

Status: implemented for files and directories (`services/security/signing.py`).

This document is the release procedure for model artifacts (KGPT-006 / WS-13).
The goal is fail-closed deployment: an unsigned, tampered, or incomplete model
artifact must never be served by the `engine` backend.

## What gets signed

- model checkpoint directory (`checkpoints/best.pt`, config, tokenizer mirror)
- standalone checkpoint files
- tokenizer artifacts
- any other file shipped with a model release

For a directory, signing writes `artifact-manifest.json` containing the SHA-256
of every file, then signs the manifest (`artifact-manifest.json.sig`). Adding,
removing, or modifying a file invalidates verification. For a single file,
signing writes `<file>.sig`.

Generated `.sig` files are safe to distribute with the artifact. The signing
key is **not** safe to distribute and must never be committed.

## Key management

Generate a key:

```bash
python -c 'import secrets; print(secrets.token_hex(32))'
```

Store it in the deployment secret manager as `KOTHA_ARTIFACT_KEY`. Accepted
formats:

- 64-character hex (recommended)
- `base64:<payload>`
- a raw passphrase of at least 16 bytes

The signer rejects missing keys, keys shorter than 16 bytes, and common
placeholders such as `test-key`. Use a different key per environment
(dev/staging/prod).

### Key rotation (`KOTHA_ARTIFACT_KEYS`)

Signing always uses the primary `KOTHA_ARTIFACT_KEY`. Verification also
accepts the comma-separated previous keys in `KOTHA_ARTIFACT_KEYS`, which
makes rotation gap-free:

1. Generate a new primary key and deploy it as `KOTHA_ARTIFACT_KEY` on the
   signer; put the outgoing key in `KOTHA_ARTIFACT_KEYS` on every verifier
   (CI, serving instances).
2. Re-sign the release artifacts with the new primary (`make sign-artifacts`).
3. Verify (`make verify-artifacts`) — during the window, artifacts signed
   with either key verify.
4. Remove the old key from `KOTHA_ARTIFACT_KEYS` once no artifact needs it.

Malformed previous keys fail closed (verification returns false) rather than
being silently ignored.

Never commit `.env`, key files, or real model weights. Use a CI/deployment
secret, not a repository variable.

## Sign a release

```bash
export KOTHA_ARTIFACT_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"

# Sign the model directory and the standalone tokenizer artifact.
make sign-artifacts \
  ARTIFACTS="ml/pretrain/artifacts/kothagpt ml/tokenizer/artifacts/best"

# Or call the script directly.
python scripts/sign_artifacts.py \
  ml/pretrain/artifacts/kothagpt ml/tokenizer/artifacts/best
```

For CI or a hardware-security module, pass a key file instead of an env var:

```bash
python scripts/sign_artifacts.py --key-file /run/secrets/kotha-artifact-key \
  ml/pretrain/artifacts/kothagpt
```

## Verify before deployment

```bash
make verify-artifacts \
  ARTIFACTS="ml/pretrain/artifacts/kothagpt ml/tokenizer/artifacts/best"
```

When the release is served through the API:

```bash
export KOTHAGPT_BACKEND=engine
export KOTHAGPT_MODEL_CHECKPOINT=ml/pretrain/artifacts/kothagpt
export KOTHAGPT_TOKENIZER_PATH=ml/tokenizer/artifacts/best/tokenizer.json
export KOTHAGPT_REQUIRE_ARTIFACT_SIGNATURE=true
export KOTHA_ARTIFACT_KEY=...   # from the secret manager
make serve-proto
```

`KOTHAGPT_REQUIRE_ARTIFACT_SIGNATURE` defaults to **true** for the `engine`
backend and **false** for mock/canned/HF backends. A failed verification leaves
the runtime `UNAVAILABLE` with a signature-verification note; it does not fall
back to mock output.

For a local smoke run only, you may set
`KOTHAGPT_REQUIRE_ARTIFACT_SIGNATURE=false`. Never do that in a deployed
environment.

## CI gate

`.github/workflows/ci.yml` runs:

- `make sbom-check` (WS-12) — all lockfiles must exist.
- the artifact signing round trip (WS-13) — sign a temporary artifact with a
  throwaway key, then verify it.
- `make eval-security` — injection, authorization, secrets, PII, audit tests.

## Failure modes

| Symptom | Meaning | Action |
| --- | --- | --- |
| `KOTHA_ARTIFACT_KEY is not set` | Deployment secret missing | Attach the secret to the runtime |
| `signature verification failed or is missing` | Unsigned or tampered artifact | Re-sign the immutable release artifact |
| `artifact-manifest.json` missing | Directory was not signed | Run `make sign-artifacts ARTIFACTS=...` |
| File count/hash mismatch | Added/removed/modified file | Rebuild the artifact from the release, then re-sign |
| `key is a known placeholder` | Test key used in deployment | Replace with a managed secret |
