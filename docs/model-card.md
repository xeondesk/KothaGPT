# Model Card — KothaGPT scale smoke checkpoint (B1)

_TODO(B1): fill in final training metrics and eval deltas when the run completes
(see `docs/training-runs/b1-scale-2026-12-09.md`)._

## Model summary

A small decoder-only transformer trained from scratch on the A1 Bengali
Wikipedia corpus. This is a **scale-engagement checkpoint**: it exists to
prove the full pretraining path (dataset → tokenizer → training → signed
artifact → engine → eval gate) at a non-toy size, not as a production model.

| Field | Value |
| --- | --- |
| Architecture | decoder-only transformer (RoPE, SwiGLU, RMSNorm) |
| Parameters | ~13.7M |
| Layers / hidden / heads | 6 / 384 / 6 |
| Vocab | 8,000 (A2 BPE artifact, `1.0.0+e9c59564d6a9.72f7ace4`) |
| Context length | 512 tokens |
| Training tokens | ~12.3M (3,000 steps × 4,088) |
| Optimizer / schedule | AdamW, lr 3e-4 cosine (warmup 150, min 3e-5), batch 8, grad accum 1, fp32 CPU |
| Data | A1 `1b7488963fc3` (CC-BY-SA 3.0 Bengali Wikipedia), tokenized `1b7488963fc3-d5fd158bfc80-b512` |
| Tokenizer digest | `d5fd158bfc80...` (see `metadata.json`) |
| Run id | `0738b64ac0049c71` (scale-release config) |
| Checkpoint (local, gitignored) | `ml/pretrain/artifacts/kothagpt-scale` |
| Artifact signature | pending final sign/verify (`KOTHA_ARTIFACT_KEY`) |

## Intended use

- Pipeline and release-gate regression testing at realistic scale.
- A starting point for fine-tuning experiments (SFT) — weights will need
  substantial additional training before any user-facing use.

## Limitations

- Trained for roughly one epoch over 12.4M tokens on Wikipedia text only;
  output is expected to be fragmentary Bangla, not reliable prose.
- No instruction tuning, preference tuning, or safety training.
- Quality metrics on the release suites are expected to be near the A3 smoke
  checkpoint; the value of this run is the demonstrated training/eval path
  and the loss curve, not capability.
- Subject to the CC BY-SA 3.0 obligations of the training corpus
  (`docs/dataset-card.md`).

## Training data

A1 release `1b7488963fc3` (CC BY-SA 3.0 Bengali Wikipedia), tokenized with
the A2 8k BPE tokenizer. See `docs/dataset-card.md`.

## Evaluation

_TODO(B1): candidate vs A4 baseline deltas from `evals.gate`._
