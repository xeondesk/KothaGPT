"""Sign or verify release artifacts (WS-13).

Usage:
    export KOTHA_ARTIFACT_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
    python scripts/sign_artifacts.py ml/pretrain/artifacts/kothagpt \
        ml/tokenizer/artifacts/best

    python scripts/sign_artifacts.py --verify ml/pretrain/artifacts/kothagpt

The key is read from ``KOTHA_ARTIFACT_KEY`` or ``--key-file`` (a file containing
the raw/hex/base64 key). Never commit the key or generated ``.sig`` sidecars for
private artifacts.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from services.security.signing import (
    ArtifactVerificationError,
    SigningKeyError,
    require_verified_artifact,
    sign_artifact,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sign or verify release artifacts")
    parser.add_argument("artifacts", nargs="+", help="Files or directories to sign/verify")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify existing signatures instead of signing",
    )
    parser.add_argument(
        "--key-file",
        help="Read the signing key from this file instead of KOTHA_ARTIFACT_KEY",
    )
    args = parser.parse_args(argv)

    key: bytes | None = None
    if args.key_file:
        try:
            key = Path(args.key_file).read_bytes().strip()
        except OSError as exc:
            print(f"error: cannot read key file: {exc}", file=sys.stderr)
            return 2

    failures = 0
    for value in args.artifacts:
        path = Path(value)
        try:
            if args.verify:
                require_verified_artifact(path, key=key)
                print(f"OK   verified {path}")
            else:
                sign_artifact(path, key=key)
                print(f"OK   signed {path}")
        except (ArtifactVerificationError, SigningKeyError, FileNotFoundError) as exc:
            failures += 1
            print(f"FAIL {path}: {exc}", file=sys.stderr)

    if failures:
        print(f"{failures} artifact(s) failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
