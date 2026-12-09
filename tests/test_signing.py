"""WS-13: Artifact signing — hash + HMAC sign/verify round trip."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from services.security.signing import (
    ArtifactVerificationError,
    SigningKeyError,
    require_verified_artifact,
    sign_artifact,
    verify_artifact,
)

KEY = b"unit-test-signing-key-0123456789"


@pytest.fixture(autouse=True)
def _signing_key(monkeypatch):
    monkeypatch.setenv("KOTHA_ARTIFACT_KEY", KEY.decode())


def test_sign_artifact_writes_sidecar_with_sha256_and_hmac(tmp_path):
    artifact = tmp_path / "model.bin"
    artifact.write_bytes(b"binary-payload-1234")
    sig = sign_artifact(artifact)
    sig_path = Path(str(artifact) + ".sig")
    assert sig_path.is_file()
    meta = json.loads(sig_path.read_text(encoding="utf-8"))
    assert "sha256" in meta and "hmac" in meta
    assert meta["sha256"] == __import__("hashlib").sha256(b"binary-payload-1234").hexdigest()
    assert sig == meta["hmac"]


def test_verify_artifact_round_trip(tmp_path):
    artifact = tmp_path / "ckpt.pt"
    artifact.write_bytes(b"checkpoint-bytes")
    sign_artifact(artifact)
    assert verify_artifact(artifact) is True


def test_verify_artifact_fails_without_sidecar(tmp_path):
    artifact = tmp_path / "unsigned.bin"
    artifact.write_bytes(b"no-signature")
    assert verify_artifact(artifact) is False


def test_verify_artifact_fails_on_tampered_data(tmp_path):
    artifact = tmp_path / "tampered.bin"
    artifact.write_bytes(b"original")
    sign_artifact(artifact)
    artifact.write_bytes(b"tampered!")
    assert verify_artifact(artifact) is False


def test_verify_artifact_fails_on_custom_key(tmp_path):
    artifact = tmp_path / "custom.bin"
    artifact.write_bytes(b"custom-key-payload")
    sign_artifact(artifact, key=b"alpha-signing-key-0123456789")
    assert verify_artifact(artifact, key=b"beta-signing-key-0123456789") is False


def test_sign_and_verify_use_default_key(tmp_path):
    artifact = tmp_path / "default.bin"
    artifact.write_bytes(b"default-key-payload")
    sign_artifact(artifact)
    assert verify_artifact(artifact) is True


def test_missing_env_key_raises(tmp_path, monkeypatch):
    artifact = tmp_path / "unsigned.bin"
    artifact.write_bytes(b"payload")
    monkeypatch.delenv("KOTHA_ARTIFACT_KEY", raising=False)
    with pytest.raises(SigningKeyError, match="KOTHA_ARTIFACT_KEY"):
        sign_artifact(artifact)


def test_weak_env_key_is_rejected(tmp_path, monkeypatch):
    artifact = tmp_path / "weak.bin"
    artifact.write_bytes(b"payload")
    monkeypatch.setenv("KOTHA_ARTIFACT_KEY", "test-key-test-key")
    with pytest.raises(SigningKeyError, match="placeholder"):
        sign_artifact(artifact)


def test_require_verified_artifact_rejects_unsigned(tmp_path):
    artifact = tmp_path / "unsigned.bin"
    artifact.write_bytes(b"payload")
    with pytest.raises(ArtifactVerificationError, match="verification failed"):
        require_verified_artifact(artifact)


def test_directory_manifest_round_trip(tmp_path):
    artifact = tmp_path / "model"
    (artifact / "checkpoints").mkdir(parents=True)
    (artifact / "checkpoints" / "best.pt").write_bytes(b"weights")
    (artifact / "config.json").write_text('{"vocab_size": 16}', encoding="utf-8")

    sign_artifact(artifact)
    assert verify_artifact(artifact) is True

    (artifact / "config.json").write_text('{"vocab_size": 32}', encoding="utf-8")
    assert verify_artifact(artifact) is False


def test_file_inside_signed_directory_verifies(tmp_path):
    artifact = tmp_path / "model"
    artifact.mkdir()
    weights = artifact / "tokenizer.json"
    weights.write_text("{}", encoding="utf-8")
    sign_artifact(artifact)

    assert verify_artifact(weights) is True
    weights.write_text('{"tampered": true}', encoding="utf-8")
    assert verify_artifact(weights) is False


def test_previous_key_verifies_during_rotation(tmp_path, monkeypatch):
    artifact = tmp_path / "model.bin"
    artifact.write_bytes(b"rotation-payload")
    sign_artifact(artifact)  # signed with the fixture primary key

    # Rotate: new primary, old key kept in the previous-keys list.
    monkeypatch.setenv("KOTHA_ARTIFACT_KEY", "rotated-primary-key-0123456789ab")
    monkeypatch.setenv("KOTHA_ARTIFACT_KEYS", KEY.decode())
    assert verify_artifact(artifact) is True
    require_verified_artifact(artifact)  # must not raise

    # Without the previous key listed, the old signature no longer verifies.
    monkeypatch.delenv("KOTHA_ARTIFACT_KEYS")
    assert verify_artifact(artifact) is False


def test_directory_manifest_detects_added_file(tmp_path):
    artifact = tmp_path / "model"
    artifact.mkdir()
    (artifact / "config.json").write_text("{}", encoding="utf-8")
    sign_artifact(artifact)

    (artifact / "extra.bin").write_bytes(b"unexpected")
    assert verify_artifact(artifact) is False


def test_hex_env_key_is_supported(tmp_path, monkeypatch):
    artifact = tmp_path / "hex.bin"
    artifact.write_bytes(b"payload")
    monkeypatch.setenv("KOTHA_ARTIFACT_KEY", "ab" * 32)
    sign_artifact(artifact)
    assert verify_artifact(artifact) is True
