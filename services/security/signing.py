"""WS-13 Artifact signing — HMAC-SHA256 sidecars for files and directories.

A release artifact is either a single file (checkpoint, tokenizer, config) or a
directory containing several of them. Signing writes a ``<file>.sig`` sidecar;
for directories it writes a signed ``artifact-manifest.json`` that records the
SHA-256 of every file in the tree. Verification fails closed on a missing
sidecar, a tampered file, a missing file, or an extra file.

The signing key comes from ``KOTHA_ARTIFACT_KEY`` (hex, ``base64:...``, or a
raw passphrase) and must be at least 16 bytes. Explicit ``key=`` arguments are
still supported for tests and tooling, but weak/default test keys are rejected.

Key rotation: signing always uses the primary key. Verification additionally
accepts the comma-separated previous keys in ``KOTHA_ARTIFACT_KEYS``, so a key
can be rotated (set a new primary, keep the old key listed, re-sign artifacts,
then drop the old key) without a verification gap.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import string
from pathlib import Path

KEY_ENV = "KOTHA_ARTIFACT_KEY"
KEYS_ENV = "KOTHA_ARTIFACT_KEYS"
MIN_KEY_BYTES = 16
MANIFEST_NAME = "artifact-manifest.json"
SIGNATURE_SUFFIX = ".sig"
_HEX_CHARS = set(string.hexdigits)
_WEAK_KEYS = {
    b"test-key",
    b"test-key-test-key",
    b"testkey",
    b"changeme",
    b"change-me",
    b"secret",
    b"password",
    b"default",
    b"kotha",
}


class SigningKeyError(RuntimeError):
    """Raised when no usable signing key is configured."""


class ArtifactVerificationError(RuntimeError):
    """Raised when an artifact is unsigned, tampered with, or incomplete."""


def _decode_key(raw: str) -> bytes:
    value = raw.strip()
    if not value:
        raise SigningKeyError(f"{KEY_ENV} is empty")
    if value.startswith("base64:"):
        try:
            return base64.b64decode(value.removeprefix("base64:"), validate=True)
        except Exception as exc:
            raise SigningKeyError(f"{KEY_ENV} is not valid base64") from exc
    if len(value) == 64 and all(ch in _HEX_CHARS for ch in value):
        return bytes.fromhex(value)
    return value.encode("utf-8")


def resolve_signing_key(key: bytes | str | None = None) -> bytes:
    """Return a validated signing key.

    ``key=None`` reads ``KOTHA_ARTIFACT_KEY``. A key must be at least
    :data:`MIN_KEY_BYTES` bytes and must not be a known placeholder value.
    """
    if key is None:
        raw = os.getenv(KEY_ENV)
        if not raw:
            raise SigningKeyError(
                f"{KEY_ENV} is not set; configure a secret signing key before signing or "
                "verifying release artifacts"
            )
        key = _decode_key(raw)
    elif isinstance(key, str):
        key = _decode_key(key)

    if len(key) < MIN_KEY_BYTES:
        raise SigningKeyError(f"signing key must be at least {MIN_KEY_BYTES} bytes; got {len(key)}")
    if key.strip().lower() in _WEAK_KEYS:
        raise SigningKeyError("signing key is a known placeholder; use a managed secret")
    return key


def file_sha256(path: str | Path) -> str:
    """Return the hex SHA-256 of a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _artifact_files(root: Path) -> list[Path]:
    return sorted(
        p
        for p in root.rglob("*")
        if p.is_file() and p.name != MANIFEST_NAME and not p.name.endswith(SIGNATURE_SUFFIX)
    )


def _manifest_entries(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): file_sha256(p) for p in _artifact_files(root)}


def _manifest_bytes(entries: dict[str, str]) -> bytes:
    payload = {"algorithm": "sha256", "files": entries}
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _signature_path(path: Path) -> Path:
    return Path(str(path) + SIGNATURE_SUFFIX)


def _sign_file(path: Path, key: bytes) -> str:
    data = path.read_bytes()
    signature = hmac.new(key, data, hashlib.sha256).hexdigest()
    _signature_path(path).write_text(
        json.dumps({"sha256": hashlib.sha256(data).hexdigest(), "hmac": signature}) + "\n",
        encoding="utf-8",
    )
    return signature


def _verify_file(path: Path, key: bytes) -> bool:
    sig_path = _signature_path(path)
    if not sig_path.is_file() or not path.is_file():
        return False
    try:
        meta = json.loads(sig_path.read_text(encoding="utf-8"))
        data = path.read_bytes()
        expected = hmac.new(key, data, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, str(meta.get("hmac", "")))
    except Exception:  # noqa: BLE001
        return False


def sign_artifact(path: str | Path, key: bytes | str | None = None) -> str:
    """Sign a file or directory and return the HMAC.

    For a directory, every file is hashed into ``artifact-manifest.json`` and
    the manifest itself is signed. Existing ``.sig`` files and the manifest are
    excluded from the manifest.
    """
    resolved_key = resolve_signing_key(key)
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"artifact not found: {target}")
    if target.is_dir():
        manifest = target / MANIFEST_NAME
        manifest.write_bytes(_manifest_bytes(_manifest_entries(target)))
        return _sign_file(manifest, resolved_key)
    return _sign_file(target, resolved_key)


def _verification_keys(key: bytes | str | None = None) -> list[bytes]:
    """Keys accepted for verification: the explicit/primary key, plus any
    previous keys listed in ``KOTHA_ARTIFACT_KEYS`` (rotation window).

    An explicit ``key=`` argument bypasses the environment entirely (tests and
    tooling). Malformed previous keys fail closed via :class:`SigningKeyError`.
    """
    if key is not None:
        return [resolve_signing_key(key)]
    keys = [resolve_signing_key(None)]
    raw_previous = os.getenv(KEYS_ENV, "")
    for part in raw_previous.split(","):
        part = part.strip()
        if part:
            keys.append(resolve_signing_key(part))
    return keys


def verify_artifact(path: str | Path, key: bytes | str | None = None) -> bool:
    """Return ``True`` only when the artifact and its signature are intact."""
    try:
        keys = _verification_keys(key)
    except SigningKeyError:
        return False
    return any(_verify_with_key(Path(path), candidate) for candidate in keys)


def _verify_with_key(target: Path, resolved_key: bytes) -> bool:
    if not target.exists():
        return False
    if target.is_dir():
        manifest = target / MANIFEST_NAME
        if not _verify_file(manifest, resolved_key):
            return False
        try:
            payload = json.loads(manifest.read_text(encoding="utf-8"))
            expected = payload.get("files", {})
            actual = _manifest_entries(target)
        except Exception:  # noqa: BLE001
            return False
        return expected == actual
    if _verify_file(target, resolved_key):
        return True
    # A file may be shipped inside a signed directory artifact (for example a
    # tokenizer path that points at ``best/tokenizer.json``). Accept it when its
    # containing directory has a valid signed manifest.
    parent = target.parent
    if (parent / MANIFEST_NAME).is_file():
        return _verify_with_key(parent, resolved_key)
    return False


def require_verified_artifact(path: str | Path, key: bytes | str | None = None) -> None:
    """Raise :class:`ArtifactVerificationError` unless ``path`` verifies."""
    try:
        keys = _verification_keys(key)
    except SigningKeyError as exc:
        raise ArtifactVerificationError(str(exc)) from exc
    if not any(_verify_with_key(Path(path), candidate) for candidate in keys):
        raise ArtifactVerificationError(
            f"artifact signature verification failed or is missing: {Path(path)}"
        )


__all__ = [
    "KEYS_ENV",
    "KEY_ENV",
    "MANIFEST_NAME",
    "MIN_KEY_BYTES",
    "SIGNATURE_SUFFIX",
    "ArtifactVerificationError",
    "SigningKeyError",
    "file_sha256",
    "require_verified_artifact",
    "resolve_signing_key",
    "sign_artifact",
    "verify_artifact",
]
