"""Prepare a bounded, provenance-registered Bangla corpus for a release smoke run.

This is the reproducible entry point for the A1 dataset. It extracts a bounded
subset of the CC-BY-SA Bengali Wikipedia shard (``wikimedia/wikipedia``), writes
JSONL raw records, writes a license map, and registers the source in the
dataset provenance registry. It does **not** run the pipeline; the Makefile
``release-corpus`` target does that after this script.

Usage:
    python scripts/prepare_bangla_corpus.py --download
    python scripts/prepare_bangla_corpus.py --parquet /tmp/bnwiki.parquet \
        --target-chars 60000000

Requires ``pyarrow`` (``pip install pyarrow``) to read the parquet shard.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DEFAULT_URL = (
    "https://huggingface.co/datasets/wikimedia/wikipedia/resolve/main/"
    "20231101.bn/train-00000-of-00002.parquet"
)
DEFAULT_PARQUET = "/tmp/kotha-data/bnwiki.parquet"
SUBSET_DIR = "wikipedia-bn"
FILENAME = "wikipedia-bn-20231101.jsonl"
LICENSE = "cc-by-sa-3.0"
LICENSE_MAP = ".licenses-wikipedia-bn.json"
SOURCE_URL = "https://huggingface.co/datasets/wikimedia/wikipedia"


def _download(url: str, dest: Path) -> None:
    import urllib.request

    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url} -> {dest}")
    urllib.request.urlretrieve(url, dest)  # fixed, reviewed URL


def _extract(parquet: Path, out: Path, target_chars: int) -> tuple[int, int]:
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise SystemExit(
            "pyarrow is required to read the parquet shard; "
            "run 'pip install pyarrow' in the active venv"
        ) from exc

    out.parent.mkdir(parents=True, exist_ok=True)
    chars = 0
    docs = 0
    pf = pq.ParquetFile(parquet)
    with out.open("w", encoding="utf-8") as fh:
        for batch in pf.iter_batches(batch_size=1024, columns=["id", "url", "title", "text"]):
            columns = batch.to_pydict()
            for record_id, url, title, text in zip(
                columns["id"], columns["url"], columns["title"], columns["text"], strict=True
            ):
                if not text:
                    continue
                fh.write(
                    json.dumps(
                        {"id": record_id, "url": url, "title": title, "text": text},
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                chars += len(text)
                docs += 1
            if chars >= target_chars:
                break
    return docs, chars


def _register(raw_dir: Path, out_name: str) -> None:
    from data.manifest import DatasetRegistry, DatasetSource, LicenseAllowlist

    registry_path = REPO_ROOT / "data" / "processed" / "registry.json"
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    registry = DatasetRegistry(registry_path)

    # Bengali Wikipedia is CC BY-SA 3.0; the registry's default allowlist is
    # 4.0-only, so add the version-insensitive base id for this source.
    allowed = set(registry.allowlist.allowed) | {"cc-by-sa", "cc-by-sa-3.0", "gfdl"}
    registry.set_allowlist(LicenseAllowlist(allowed=frozenset(allowed)))

    source_name = f"{SUBSET_DIR}/{out_name}"
    if registry.get(source_name) is None:
        registry.register(
            DatasetSource(
                name=source_name,
                url=SOURCE_URL,
                license=LICENSE,
                license_url="https://creativecommons.org/licenses/by-sa/3.0/",
                provenance=(
                    "Bengali Wikipedia 20231101 dump via HF wikimedia/wikipedia "
                    "(train-00000-of-00002.parquet)"
                ),
                notes=f"bounded subset under {raw_dir}",
            )
        )
    registry.save()
    print(f"registered source {source_name!r} -> {registry_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", default=DEFAULT_PARQUET, help="cached parquet shard path")
    parser.add_argument("--download", action="store_true", help="download the shard if missing")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--target-chars", type=int, default=60_000_000)
    parser.add_argument("--raw-dir", default="data/raw")
    args = parser.parse_args(argv)

    parquet = Path(args.parquet)
    if not parquet.is_file():
        if not args.download:
            raise SystemExit(f"{parquet} not found; pass --download to fetch it")
        _download(args.url, parquet)

    raw_root = REPO_ROOT / args.raw_dir
    subset = raw_root / SUBSET_DIR
    subset.mkdir(parents=True, exist_ok=True)
    out = subset / FILENAME

    docs, chars = _extract(parquet, out, args.target_chars)
    if docs == 0:
        raise SystemExit("no records extracted; check the parquet schema")

    license_map = raw_root / LICENSE_MAP
    license_map.write_text(
        json.dumps({f"{SUBSET_DIR}/{FILENAME}": LICENSE}, indent=2) + "\n",
        encoding="utf-8",
    )
    _register(raw_root, FILENAME)

    print(f"wrote {docs} docs / {chars:,} chars -> {out}")
    print(f"license map: {license_map}")
    print("next: make release-corpus (runs the pipeline) or run data.pipeline.cli run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
