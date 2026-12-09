"""KGPT-007: release readiness check."""

from __future__ import annotations

import json

from scripts.release_check import main


def test_release_check_fails_without_procedure_doc(monkeypatch, tmp_path):
    monkeypatch.setattr("scripts.release_check.REPO_ROOT", tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "release-artifacts.md").write_text("x", encoding="utf-8")
    assert main([]) == 1


def test_release_check_passes_repo_checks(monkeypatch, tmp_path):
    monkeypatch.setattr("scripts.release_check.REPO_ROOT", tmp_path)
    docs = tmp_path / "docs"
    docs.mkdir()
    for name in ("release-artifacts.md", "release-procedure.md"):
        (docs / name).write_text("x", encoding="utf-8")

    # Minimal dataset pointer + manifest so the dataset check is OK.
    processed = tmp_path / "data" / "processed"
    (processed / "v1").mkdir(parents=True)
    (processed / "CURRENT").write_text("v1\n", encoding="utf-8")
    (processed / "v1" / "MANIFEST.json").write_text(
        json.dumps({"counts": {"records": 3}, "files": {"train": "sha"}}),
        encoding="utf-8",
    )
    # Tokenizer artifact.
    tokenizer = tmp_path / "ml" / "tokenizer" / "artifacts" / "best"
    tokenizer.mkdir(parents=True)
    (tokenizer / "tokenizer.json").write_text("{}", encoding="utf-8")

    # Patch the SBOM and baseline probes to avoid depending on the real tree.
    monkeypatch.setattr("scripts.release_check._check_sbom", lambda: ("OK", "stub"))
    monkeypatch.setattr("scripts.release_check._check_baselines", lambda: ("OK", "stub"))

    assert main([]) == 0


def test_release_check_strict_treats_warnings_as_failure(monkeypatch, tmp_path):
    monkeypatch.setattr("scripts.release_check.REPO_ROOT", tmp_path)
    docs = tmp_path / "docs"
    docs.mkdir()
    for name in ("release-artifacts.md", "release-procedure.md"):
        (docs / name).write_text("x", encoding="utf-8")
    monkeypatch.setattr("scripts.release_check._check_sbom", lambda: ("OK", "stub"))
    monkeypatch.setattr("scripts.release_check._check_baselines", lambda: ("OK", "stub"))

    # No dataset/tokenizer/model -> warnings; strict mode must fail.
    assert main([]) == 0
    assert main(["--strict"]) == 1


def test_release_check_detects_missing_lockfile(monkeypatch, tmp_path):
    from scripts import sbom

    monkeypatch.setattr("scripts.release_check.REPO_ROOT", tmp_path)
    monkeypatch.setattr(
        sbom, "generate_sbom", lambda: {"python": {"exists": True}, "node": {"exists": False}}
    )
    status, detail = __import__("scripts.release_check", fromlist=["_check_sbom"])._check_sbom()
    assert status == "FAIL"
    assert "node" in detail
