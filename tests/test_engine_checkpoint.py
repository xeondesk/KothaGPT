"""A3: loading real trainer checkpoints (config dataclasses embedded)."""

from __future__ import annotations

import pytest


def test_load_checkpoint_state_allowlists_config_dataclasses(tmp_path):
    torch = pytest.importorskip("torch")
    from ml.inference.engine import _load_checkpoint_state
    from ml.models.config import BaseModelConfig, ModelConfig, TrainingConfig

    config = BaseModelConfig(
        model=ModelConfig(
            vocab_size=64,
            hidden_size=16,
            num_layers=1,
            num_heads=2,
            max_position_embeddings=32,
        ),
        training=TrainingConfig(max_steps=1),
    )
    path = tmp_path / "best.pt"
    torch.save({"step": 7, "model_state": {}, "config": config}, path)

    state = _load_checkpoint_state(path)
    assert state["step"] == 7
    assert state["config"].model.vocab_size == 64
