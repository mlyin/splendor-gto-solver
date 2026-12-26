"""
Iterative Self-Play RL + Deep CFR Training Loop for 4-Player Splendor (+ all 4 expansions).

Each generation:
  1. Invokes the compiled Rust `splendor-cli selfplay` engine to generate 4-player trajectories
     with Hybrid IS-MCTS + 4p RM+ CFR targets across all expansion modes.
  2. Trains `SplendorGTONet` on Apple Silicon MPS / CUDA / CPU using:
     - Policy soft cross-entropy (KL toward GTO mixed strategy)
     - 4-Player Value KL divergence (toward blended terminal win + solver equity)
     - Deep CFR Regret Smooth-L1 loss (for regret prediction head)
  3. Exports updated weights directly to JSON for zero-overhead Rust solver hot-loading.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

from export_weights import export_model_to_json
from model import FEATURE_DIM, POLICY_SIZE, SplendorGTONet, get_device


class SplendorTrajectoryDataset(Dataset):
    def __init__(self, jsonl_paths: list[Path], max_samples: int = 100_000):
        features_list = []
        policy_list = []
        regret_list = []
        value_list = []
        weight_list = []

        for gen_idx, path in enumerate(jsonl_paths):
            if not path.exists():
                continue
            # Linear DCFR iteration weighting: newer self-play generations carry higher weight
            gen_weight = float(gen_idx + 1)
            with path.open("r") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    row = json.loads(line)
                    feats = np.asarray(row["features"], dtype=np.float32)
                    pol = np.zeros(POLICY_SIZE, dtype=np.float32)
                    for idx, prob in row["policy"]:
                        pol[int(idx)] = float(prob)
                    if pol.sum() > 0:
                        pol /= pol.sum()

                    reg = np.zeros(POLICY_SIZE, dtype=np.float32)
                    for idx, rval in row.get("regrets", []):
                        reg[int(idx)] = float(rval)

                    val = np.asarray(row["value"], dtype=np.float32)
                    val_sum = val.sum()
                    if val_sum > 0:
                        val /= val_sum

                    features_list.append(feats)
                    policy_list.append(pol)
                    regret_list.append(reg)
                    value_list.append(val)
                    weight_list.append(gen_weight)

        if len(features_list) > max_samples:
            features_list = features_list[-max_samples:]
            policy_list = policy_list[-max_samples:]
            regret_list = regret_list[-max_samples:]
            value_list = value_list[-max_samples:]
            weight_list = weight_list[-max_samples:]

        self.features = torch.from_numpy(np.stack(features_list))
        self.policies = torch.from_numpy(np.stack(policy_list))
        self.regrets = torch.from_numpy(np.stack(regret_list))
        self.values = torch.from_numpy(np.stack(value_list))
        self.weights = torch.tensor(weight_list, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.features)

    def __getitem__(self, idx: int):
        return (
            self.features[idx],
            self.policies[idx],
            self.regrets[idx],
            self.values[idx],
            self.weights[idx],
        )


def train_epoch(
    model: SplendorGTONet,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
) -> dict[str, float]:
    model.train()
    tot_p, tot_v, tot_r, n = 0.0, 0.0, 0.0, 0
    for feats, pol, reg, val, w in loader:
        feats = feats.to(device)
        pol = pol.to(device)
        reg = reg.to(device)
        val = val.to(device)
        w = w.to(device)
        w = w / (w.mean() + 1e-8)

        p_logits, v_logits, r_pred = model(feats)

        # Soft cross-entropy against GTO mixed strategy
        log_p = F.log_softmax(p_logits, dim=-1)
        p_loss = (-(pol * log_p).sum(dim=-1) * w).mean()

        # Soft cross-entropy against 4-player win probability vector
        log_v = F.log_softmax(v_logits, dim=-1)
        v_loss = (-(val * log_v).sum(dim=-1) * w).mean()

        # Deep CFR regret prediction loss
        r_loss = (F.smooth_l1_loss(r_pred, reg, reduction="none").mean(dim=-1) * w).mean()

        loss = p_loss + 1.5 * v_loss + 0.5 * r_loss
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        optimizer.step()

        bs = feats.size(0)
        tot_p += p_loss.item() * bs
        tot_v += v_loss.item() * bs
        tot_r += r_loss.item() * bs
        n += bs

    return {
        "policy_loss": tot_p / max(n, 1),
        "value_loss": tot_v / max(n, 1),
        "regret_loss": tot_r / max(n, 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train 4p Splendor GTO Net via Rust self-play")
    parser.add_argument("--generations", type=int, default=3)
    parser.add_argument("--games-per-gen", type=int, default=8)
    parser.add_argument("--sims", type=int, default=160)
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1.5e-3)
    parser.add_argument("--hidden-dim", type=int, default=256)
    parser.add_argument("--num-blocks", type=int, default=2)
    parser.add_argument("--expansions", type=str, default="mixed")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "models")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    cli_bin = repo_root / "engine" / "target" / "release" / "splendor-cli"
    if not cli_bin.exists():
        raise FileNotFoundError(
            f"Rust CLI not found at {cli_bin}. Run `cargo build --release` inside engine/ first."
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = args.out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    device = get_device()
    print(f"Training 4p SplendorGTONet on device={device} (hidden={args.hidden_dim}, blocks={args.num_blocks})")

    model = SplendorGTONet(
        feature_dim=FEATURE_DIM,
        hidden_dim=args.hidden_dim,
        num_blocks=args.num_blocks,
        policy_size=POLICY_SIZE,
    ).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)

    latest_json = args.out_dir / "splendor_gto_latest.json"
    latest_pt = args.out_dir / "splendor_gto_latest.pt"
    dataset_files: list[Path] = []

    for gen in range(1, args.generations + 1):
        gen_jsonl = data_dir / f"gen_{gen:03d}.jsonl"
        cmd = [
            str(cli_bin),
            "selfplay",
            "--games",
            str(args.games_per_gen),
            "--sims",
            str(args.sims),
            "--expansions",
            args.expansions,
            "--seed",
            str(1000 * gen),
            "--out",
            str(gen_jsonl),
        ]
        if latest_json.exists():
            cmd.extend(["--weights", str(latest_json)])

        print(f"\n=== Generation {gen}/{args.generations}: Generating Rust Self-Play ===")
        subprocess.run(cmd, check=True)
        dataset_files.append(gen_jsonl)

        ds = SplendorTrajectoryDataset(dataset_files)
        loader = DataLoader(ds, batch_size=args.batch_size, shuffle=True)
        print(f"Loaded {len(ds)} trajectory positions across {len(dataset_files)} generation(s)")

        for ep in range(1, args.epochs + 1):
            metrics = train_epoch(model, loader, optimizer, device)
            if ep == 1 or ep == args.epochs:
                print(
                    f"  Epoch {ep:>2}/{args.epochs} | "
                    f"policy={metrics['policy_loss']:.4f} | "
                    f"value={metrics['value_loss']:.4f} | "
                    f"regret={metrics['regret_loss']:.4f}"
                )

        torch.save(
            {
                "generation": gen,
                "hidden_dim": args.hidden_dim,
                "num_blocks": args.num_blocks,
                "state_dict": model.state_dict(),
            },
            latest_pt,
        )
        export_model_to_json(model, latest_json, name=f"splendor-gto-gen{gen}")
        print(f"Saved checkpoint -> {latest_json} ({latest_json.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
