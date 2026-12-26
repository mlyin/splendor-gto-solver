"""Export trained PyTorch SplendorGTONet checkpoints to Rust nn_bridge JSON format."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import torch

from model import SplendorGTONet


def linear_to_dict(layer: torch.nn.Linear) -> dict:
    w = layer.weight.detach().cpu().float().contiguous().view(-1).tolist()
    b = layer.bias.detach().cpu().float().contiguous().tolist()
    return {
        "in_dim": int(layer.in_features),
        "out_dim": int(layer.out_features),
        "weight": [round(v, 6) for v in w],
        "bias": [round(v, 6) for v in b],
    }


def export_model_to_json(model: SplendorGTONet, out_path: Path, name: str = "splendor-gto-net") -> None:
    model.eval()
    payload = {
        "name": name,
        "feature_dim": model.feature_dim,
        "hidden_dim": model.hidden_dim,
        "policy_size": model.policy_size,
        "input_layer": linear_to_dict(model.input_layer),
        "blocks": [
            {
                "fc1": linear_to_dict(block.fc1),
                "fc2": linear_to_dict(block.fc2),
            }
            for block in model.blocks
        ],
        "policy_head": linear_to_dict(model.policy_head),
        "value_head": linear_to_dict(model.value_head),
        "regret_head": linear_to_dict(model.regret_head),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, separators=(",", ":")))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ckpt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--name", type=str, default="splendor-gto-net")
    args = parser.parse_args()

    ckpt = torch.load(args.ckpt, map_location="cpu", weights_only=False)
    model = SplendorGTONet(
        hidden_dim=ckpt.get("hidden_dim", 256),
        num_blocks=ckpt.get("num_blocks", 2),
    )
    model.load_state_dict(ckpt["state_dict"])
    export_model_to_json(model, args.out, name=args.name)
    print(f"Exported {args.ckpt} -> {args.out} ({args.out.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
