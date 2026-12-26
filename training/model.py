"""
4-Player Splendor Policy + Value + Regret Residual Network.
Exact architecture parity with Rust `engine/src/solver/nn_bridge.rs`.
Supports Apple Silicon MPS, CUDA, and CPU seamlessly.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

FEATURE_DIM = 224
POLICY_SIZE = 256
NUM_PLAYERS = 4


def get_device() -> torch.device:
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


class ResBlock(nn.Module):
    def __init__(self, hidden_dim: int):
        super().__init__()
        self.fc1 = nn.Linear(hidden_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = F.relu(self.fc1(x))
        out = self.fc2(h)
        return F.relu(x + out)


class SplendorGTONet(nn.Module):
    """
    Shared residual trunk predicting:
      - policy_logits: [B, 256] GTO strategy distribution over compact action indices
      - value_logits:  [B, 4]   4-player win probabilities (seat-rotated: index 0 = active player)
      - regret_pred:   [B, 256] counterfactual advantage / positive regret estimates (Deep CFR head)
    """

    def __init__(
        self,
        feature_dim: int = FEATURE_DIM,
        hidden_dim: int = 256,
        num_blocks: int = 2,
        policy_size: int = POLICY_SIZE,
    ):
        super().__init__()
        self.feature_dim = feature_dim
        self.hidden_dim = hidden_dim
        self.num_blocks = num_blocks
        self.policy_size = policy_size

        self.input_layer = nn.Linear(feature_dim, hidden_dim)
        self.blocks = nn.ModuleList([ResBlock(hidden_dim) for _ in range(num_blocks)])
        self.policy_head = nn.Linear(hidden_dim, policy_size)
        self.value_head = nn.Linear(hidden_dim, NUM_PLAYERS)
        self.regret_head = nn.Linear(hidden_dim, policy_size)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        h = F.relu(self.input_layer(x))
        for block in self.blocks:
            h = block(h)
        policy_logits = self.policy_head(h)
        value_logits = self.value_head(h)
        regret_pred = self.regret_head(h)
        return policy_logits, value_logits, regret_pred
