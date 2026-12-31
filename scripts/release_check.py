"""KGPT-007 release readiness checks.

Reports whether the repository is ready to cut a release. Repo-integrity
problems (missing SBOM, malformed dataset manifest, invalid Python) fail the
check. External artifacts that are expected to be fetched or trained (dataset
build, tokenizer artifact, model checkpoint, real eval baselines) are warnings
unless ``--strict`` is set, which turns the check into a release gate.

Usage:
    python scripts/release_check.py
    python scripts/release_check.py --strict --model ml/pretrain/artifacts/kothagpt \
        --tokenizer ml/tokenizer/artifacts/best --require-signatures
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _report(label: str, status: str, detail: str) -> tuple[str, str]:
    print(f"[{status:<4}] {label}: {detail}")
    return status, detail


def _check_python() -> tuple[str, str]:
    version = sys.version_info
    status = "OK" if version >= (3, 11) else "FAIL"
    return _report("Python", status, f"{sys.version.split()[0]} (requires >=3.11)")


def _check_git_clean() -> tuple[str, str]:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return _report("Git state", "WARN", f"unable to inspect: {exc}")
    if out.returncode != 0:
        return _report("Git state", "WARN", "not a git checkout or git unavailable")
    dirty = [line for line in out.stdout.splitlines() if line.strip()]
    if dirty:
        return _report("Git state", "WARN", f"{len(dirty)} uncommitted path(s)")
    return _report("Git state", "OK", "clean")


def _check_dataset() -> tuple[str, str]:
    current = REPO_ROOT / "data" / "processed" / "CURRENT"
    if not current.is_file():
        return _report("Dataset", "WARN", "no CURRENT pointer; run the data pipeline")
    version_id = current.read_text(encoding="utf-8").strip()
    if not version_id:
        return _report("Dataset", "FAIL", "CURRENT is empty")
    manifest = REPO_ROOT / "data" / "processed" / version_id / "MANIFEST.json"
    if not manifest.is_file():
        return _report("Dataset", "FAIL", f"CURRENT={version_id} but MANIFEST.json is missing")
    try:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return _report("Dataset", "FAIL", f"cannot parse {manifest}: {exc}")
    counts = payload.get("counts", {})
    files = payload.get("files", {})
    detail = f"{version_id}"
    if isinstance(counts, dict) and counts:
        total = counts.get("tokens") or counts.get("total") or counts.get("records")
        if total is not None:
            detail += f", {total} records/tokens"
    if isinstance(files, dict) and files:
        detail += f", {len(files)} split(s)"
    return _report("Dataset", "OK", detail)


def _check_tokenizer(tokenizer: str | None) -> tuple[str, str]:
    if tokenizer:
        path = Path(tokenizer)
        if path.is_dir():
            path = path / "tokenizer.json"
        if not path.is_file():
            return _report("Tokenizer", "FAIL", f"missing {path}")
        return _report("Tokenizer", "OK", str(path))

    artifact = REPO_ROOT / "ml" / "tokenizer" / "artifacts" / "best" / "tokenizer.json"
    if not artifact.is_file():
        return _report(
            "Tokenizer",
            "WARN",
            "no built artifact; run 'make release-tokenizer' (A2) or 'make tokenizer-build'",
        )
    meta_path = REPO_ROOT / "ml" / "tokenizer" / "vocab" / "vocab-meta.json"
    version = ""
    if meta_path.is_file():
        try:
            version = str(json.loads(meta_path.read_text(encoding="utf-8")).get("version", ""))
        except Exception:  # noqa: BLE001
            version = ""
    detail = str(artifact) + (f" (vocab {version})" if version else "")
    return _report("Tokenizer", "OK", detail)


def _check_model(model: str | None, require_signatures: bool) -> tuple[str, str]:
    if not model:
        try:
            from ml.inference.registry import get_registry

            records = get_registry().list_models()
            with_digest = sum(1 for r in records if r.digest)
            return _report(
                "Model",
                "WARN",
                f"no release checkpoint provided; registry has {len(records)} records "
                f"({with_digest} with digests)",
            )
        except Exception as exc:  # noqa: BLE001
            return _report("Model", "FAIL", f"cannot read registry: {exc}")

    path = Path(model)
    if not path.exists():
        return _report("Model", "FAIL", f"missing {path}")

    if require_signatures:
        from services.security.signing import ArtifactVerificationError, require_verified_artifact

        try:
            require_verified_artifact(path)
        except ArtifactVerificationError as exc:
            return _report("Model", "FAIL", str(exc))
        return _report("Model", "OK", f"{path} (signature verified)")

    return _report("Model", "OK", f"{path} (signature not checked; pass --require-signatures)")


def _check_baselines() -> tuple[str, str]:
    baseline_dir = REPO_ROOT / "evals" / "results" / "baseline"
    files = sorted(baseline_dir.glob("*.json")) if baseline_dir.is_dir() else []
    if not files:
        return _report("Eval baselines", "WARN", "no frozen baselines")
    targets = set()
    for path in files:
        try:
            targets.add(str(json.loads(path.read_text(encoding="utf-8")).get("target", "unknown")))
        except Exception:  # noqa: BLE001
            targets.add("unreadable")
    if targets == {"mock"}:
        return _report("Eval baselines", "WARN", f"{len(files)} files, mock-only")
    return _report("Eval baselines", "OK", f"{len(files)} files, targets={sorted(targets)}")


def _check_sbom() -> tuple[str, str]:
    try:
        from scripts.sbom import generate_sbom

        sbom = generate_sbom()
    except Exception as exc:  # noqa: BLE001
        return _report("SBOM", "FAIL", f"cannot generate: {exc}")
    missing = [
        lang for lang in ("python", "node", "rust", "go") if not sbom.get(lang, {}).get("exists")
    ]
    if missing:
        return _report("SBOM", "FAIL", f"missing lockfiles: {', '.join(missing)}")
    return _report("SBOM", "OK", "all lockfiles present")


def _check_release_docs() -> tuple[str, str]:
    required = ["docs/release-artifacts.md", "docs/release-procedure.md"]
    missing = [name for name in required if not (REPO_ROOT / name).is_file()]
    if missing:
        return _report("Release docs", "FAIL", f"missing: {', '.join(missing)}")
    return _report("Release docs", "OK", ", ".join(required))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check release readiness (KGPT-007)")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    parser.add_argument("--model", help="Release checkpoint file or artifact directory")
    parser.add_argument("--tokenizer", help="Tokenizer file or artifact directory")
    parser.add_argument(
        "--require-signatures",
        action="store_true",
        help="Verify the model artifact signature (requires KOTHA_ARTIFACT_KEY)",
    )
    args = parser.parse_args(argv)

    print("KothaGPT release readiness")
    print(f"repo_root={REPO_ROOT}")
    checks = [
        _check_python(),
        _check_git_clean(),
        _check_dataset(),
        _check_tokenizer(args.tokenizer),
        _check_model(args.model, args.require_signatures),
        _check_baselines(),
        _check_sbom(),
        _check_release_docs(),
    ]

    failed = sum(1 for status, _ in checks if status == "FAIL")
    warned = sum(1 for status, _ in checks if status == "WARN")
    if failed or (args.strict and warned):
        print(
            f"\nRelease check: NOT READY ({failed} failure(s), {warned} warning(s)"
            f"{', strict' if args.strict else ''})"
        )
        return 1
    print(f"\nRelease check: PASS ({warned} warning(s){', strict' if args.strict else ''})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
