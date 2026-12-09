# Dataset Card — Bengali Wikipedia release (A1)

First materialized training corpus for KothaGPT (task A1). This card describes
the exact build that produced `data/processed/1b7488963fc3` and the tokenized
shards used by the A3/B1 checkpoints. The build is reproducible from public
sources; the artifacts themselves are gitignored.

## Source

| Field | Value |
| --- | --- |
| Upstream | `wikimedia/wikipedia` on Hugging Face, shard `20231101.bn/train-00000-of-00002.parquet` |
| Producer | Wikimedia Foundation (Bengali Wikipedia dump, 2023-11-01) |
| License | **CC BY-SA 3.0** (`cc-by-sa-3.0`) — share-alike applies to derivative works |
| Registered source name | `wikipedia-bn/wikipedia-bn-20231101.jsonl` (`data/processed/registry.json`) |
| Extraction cap | ~60M characters (`RELEASE_CORPUS_CHARS`, first articles in shard order) |

## Pipeline

`make release-corpus` (see `docs/release-procedure.md`):

1. `scripts/prepare_bangla_corpus.py` extracts a bounded JSONL subset to
   `data/raw/wikipedia-bn/wikipedia-bn-20231101.jsonl`, writes the license map
   `data/raw/.licenses-wikipedia-bn.json`, and registers the source (license +
   provenance) in the dataset registry.
2. `python -m data.pipeline.cli run` with provenance and license enforcement
   (`--require-license`), PII dropping (`--pii-mode drop`), Bangla-ratio and
   length filters (`--min-chars 200 --min-words 30`), spam/toxicity checks,
   exact dedup, and a 97/2/1 train/validation/test split.

## Contents (version `1b7488963fc3`)

| Split | Documents | Tokens (8k BPE, block 512) |
| --- | --- | --- |
| train | 15,167 | 12,443,385 (24,303 blocks) |
| validation | 313 | 273,869 (534 blocks) |
| test | 156 | — (not tokenized for training) |
| **total** | **15,636** | **12,717,254** |

Corpus statistics: 50,786,945 characters, 7,308,408 words; mean 3,248
chars/doc (median 1,347). Language detection: `bn` 14,852 docs, `mixed` 784
docs. All 15,636 documents carry license `cc-by-sa-3.0`. Dedup removed 0
documents (exact rate 0.00% after upstream filtering).

Filter funnel: 18,432 raw → 18,432 normalized → 18,432 provenance/license →
15,676 quality → 15,675 spam → 15,636 toxicity → 15,636 dedup.

## Tokenizer pairing

The corpus is consumed through the A2 tokenizer artifact
(`ml/tokenizer/artifacts/best/`, 8k BPE, version
`1.0.0+e9c59564d6a9.72f7ace4`, tokenizer digest `d5fd158bfc80`). Tokenized
shards live under `data/tokenized/1b7488963fc3-d5fd158bfc80-b512/` with a
sha256 per shard in its `MANIFEST.json`. The checked-in 16k reference vocab
(`ml/tokenizer/vocab/`) is unchanged.

## Intended use and limitations

- **Intended**: pretraining smoke/scale experiments and pipeline/eval
  regression testing for Bangla-first models.
- **Not intended**: as a general-purpose production corpus. It is a bounded,
  order-truncated subset of one Wikipedia shard — topic coverage follows
  shard order, not a representative sample.
- Wikipedia text skews formal/encyclopedic; it does not cover spoken,
  dialectal, or code-switched Bangla well (784 `mixed` docs excepted).
- CC BY-SA 3.0: models trained on this data and any redistributed dataset
  must satisfy attribution/share-alike obligations; GFDL is the upstream
  dual-license alternative for the source dump.
- PII handling is heuristic (`--pii-mode drop`); the corpus has not had a
  human privacy review.

## Rebuild

```bash
make release-corpus      # 60M-char cap; override RELEASE_CORPUS_CHARS
make release-tokenizer   # A2 artifact from CURRENT train split
make release-tokenized   # uint32 shards -> data/tokenized/CURRENT
```

Requires `pyarrow` for the parquet shard. The version id is a digest of the
build manifest (config + counts + shard digests + timestamp,
`data/pipeline/version.py`), so a rebuild produces an equivalent release
under a new version id and updates `data/processed/CURRENT`.
