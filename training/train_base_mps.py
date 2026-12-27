"""
Wave 4 Apple Silicon MPS ResNet Trainer for Base 4-Player Splendor.
Implements all Astra-audited fixes (astra_wave4_nn_audit.md):
  - 128-wide x 2-block SplendorGTONet (4.77x faster value-only Rust inference!)
  - Exact legal-action masked policy soft cross-entropy (matches Rust nn_bridge.rs!)
  - 4-player value soft cross-entropy (60% terminal + 40% solver equity targets)
  - Legal-masked scaled regret Smooth-L1 loss
  - AdamW + 2-epoch linear warmup + cosine decay + early stopping on validation loss
  - Full-precision FP32 JSON weight export + 1,000-sample PyTorch reference logits for Rust parity check!
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

from export_weights import export_model_to_json
from model import FEATURE_DIM, POLICY_SIZE, NUM_PLAYERS, SplendorGTONet, get_device

RECORD_DTYPE = np.dtype(
    [
        ("features", "<f4", (FEATURE_DIM,)),
        ("policy", "<f4", (POLICY_SIZE,)),
        ("regrets", "<f4", (POLICY_SIZE,)),
        ("value", "<f4", (NUM_PLAYERS,)),
        ("legal_mask", "u1", (POLICY_SIZE,)),
    ]
)
assert RECORD_DTYPE.itemsize == 3216


class BinarySplendorDataset(Dataset):
    def __init__(self, path: Path):
        arr = np.fromfile(path, dtype=RECORD_DTYPE)
        assert len(arr) > 0, f"Empty binary dataset: {path}"
        self.features = torch.from_numpy(arr["features"].copy())
        self.policies = torch.from_numpy(arr["policy"].copy())
        self.regrets = torch.from_numpy(arr["regrets"].copy())
        self.values = torch.from_numpy(arr["value"].copy())
        self.legal = torch.from_numpy(arr["legal_mask"].copy().astype(np.bool_))
        # Validate non-empty legal masks & normalized targets
        assert bool((self.legal.sum(dim=-1) > 0).all()), "Found sample with empty legal mask"
        assert bool((self.policies.sum(dim=-1) > 0.99).all()), "Unnormalized policy target"
        assert bool((self.values.sum(dim=-1) > 0.99).all()), "Unnormalized value target"

    def __len__(self) -> int:
        return len(self.features)

    def __getitem__(self, idx: int):
        return (
            self.features[idx],
            self.policies[idx],
            self.regrets[idx],
            self.values[idx],
            self.legal[idx],
        )


def compute_losses(
    p_logits: torch.Tensor,
    v_logits: torch.Tensor,
    r_pred: torch.Tensor,
    pol: torch.Tensor,
    reg: torch.Tensor,
    val: torch.Tensor,
    legal: torch.Tensor,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    masked_p = p_logits.float().masked_fill(~legal, -1e9)
    log_p = F.log_softmax(masked_p, dim=-1)
    p_loss = -(pol * log_p).sum(dim=-1).mean()

    log_v = F.log_softmax(v_logits.float(), dim=-1)
    v_loss = -(val * log_v).sum(dim=-1).mean()

    r_target = (reg * 1000.0).clamp(max=5.0)
    r_err = F.smooth_l1_loss(r_pred.float(), r_target, reduction="none")
    legal_f = legal.float()
    r_loss = ((r_err * legal_f).sum(dim=-1) / legal_f.sum(dim=-1).clamp_min(1.0)).mean()

    total = p_loss + 1.5 * v_loss + 0.05 * r_loss
    return total, p_loss, v_loss, r_loss


@torch.no_grad()
def evaluate(model: SplendorGTONet, loader: DataLoader, device: torch.device) -> dict[str, float]:
    model.eval()
    sum_tot = torch.zeros((), device=device)
    sum_p = torch.zeros((), device=device)
    sum_v = torch.zeros((), device=device)
    sum_r = torch.zeros((), device=device)
    top1_hits = torch.zeros((), device=device)
    val_mse = torch.zeros((), device=device)
    n = 0
    for feats, pol, reg, val, legal in loader:
        feats = feats.to(device)
        pol = pol.to(device)
        reg = reg.to(device)
        val = val.to(device)
        legal = legal.to(device)
        p_logits, v_logits, r_pred = model(feats)
        tot, pl, vl, rl = compute_losses(p_logits, v_logits, r_pred, pol, reg, val, legal)
        bs = feats.size(0)
        sum_tot += tot.detach() * bs
        sum_p += pl.detach() * bs
        sum_v += vl.detach() * bs
        sum_r += rl.detach() * bs
        masked_p = p_logits.masked_fill(~legal, -1e9)
        top1_hits += (masked_p.argmax(dim=-1) == pol.argmax(dim=-1)).float().sum()
        v_probs = F.softmax(v_logits, dim=-1)
        val_mse += F.mse_loss(v_probs, val, reduction="sum") / NUM_PLAYERS
        n += bs
    return {
        "loss": (sum_tot / n).item(),
        "policy_loss": (sum_p / n).item(),
        "value_loss": (sum_v / n).item(),
        "regret_loss": (sum_r / n).item(),
        "top1_acc_pct": (100.0 * top1_hits / n).item(),
        "value_rmse": math.sqrt((val_mse / n).item()),
    }


def main() -> None:
    t0 = time.time()
    torch.manual_seed(2026)
    np.random.seed(2026)

    models_dir = Path(__file__).resolve().parent / "models"
    data_dir = models_dir / "base_v2_data"

    device = get_device()
    print(f"=== Wave 4 Base 4p Splendor ResNet Training on {device} ===")

    train_ds = BinarySplendorDataset(data_dir / "train.bin")
    val_ds = BinarySplendorDataset(data_dir / "val.bin")
    test_ds = BinarySplendorDataset(data_dir / "test.bin")
    print(f"Loaded datasets: train={len(train_ds)}, val={len(val_ds)}, test={len(test_ds)}")

    batch_size = 512
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, drop_last=False)
    val_loader = DataLoader(val_ds, batch_size=1024, shuffle=False)
    test_loader = DataLoader(test_ds, batch_size=1024, shuffle=False)

    hidden_dim = 128
    num_blocks = 2
    model = SplendorGTONet(
        feature_dim=FEATURE_DIM,
        hidden_dim=hidden_dim,
        num_blocks=num_blocks,
        policy_size=POLICY_SIZE,
    ).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"Architecture: ResNet {FEATURE_DIM} -> {hidden_dim} x {num_blocks} blocks ({n_params:,} params)")

    max_epochs = 28
    warmup_epochs = 2
    peak_lr = 1.5e-3
    min_lr = 3e-5
    optimizer = torch.optim.AdamW(model.parameters(), lr=peak_lr, weight_decay=1e-4)

    def lr_for_epoch(ep: int) -> float:
        if ep <= warmup_epochs:
            return peak_lr * (ep / warmup_epochs)
        prog = (ep - warmup_epochs) / max(1, max_epochs - warmup_epochs)
        return min_lr + 0.5 * (peak_lr - min_lr) * (1.0 + math.cos(math.pi * prog))

    best_val_loss = float("inf")
    best_state = None
    best_epoch = 0
    patience = 5
    stale = 0
    history = []

    for ep in range(1, max_epochs + 1):
        lr = lr_for_epoch(ep)
        for pg in optimizer.param_groups:
            pg["lr"] = lr

        model.train()
        tr_tot = torch.zeros((), device=device)
        tr_p = torch.zeros((), device=device)
        tr_v = torch.zeros((), device=device)
        n_tr = 0
        for feats, pol, reg, val, legal in train_loader:
            feats = feats.to(device)
            pol = pol.to(device)
            reg = reg.to(device)
            val = val.to(device)
            legal = legal.to(device)

            p_logits, v_logits, r_pred = model(feats)
            loss, pl, vl, _ = compute_losses(p_logits, v_logits, r_pred, pol, reg, val, legal)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

            bs = feats.size(0)
            tr_tot += loss.detach() * bs
            tr_p += pl.detach() * bs
            tr_v += vl.detach() * bs
            n_tr += bs

        val_m = evaluate(model, val_loader, device)
        tr_loss = (tr_tot / n_tr).item()
        history.append(
            {
                "epoch": ep,
                "lr": round(lr, 6),
                "train_loss": round(tr_loss, 5),
                "val_loss": round(val_m["loss"], 5),
                "val_policy_loss": round(val_m["policy_loss"], 5),
                "val_value_loss": round(val_m["value_loss"], 5),
                "val_top1_acc_pct": round(val_m["top1_acc_pct"], 2),
                "val_value_rmse": round(val_m["value_rmse"], 5),
            }
        )
        print(
            f"Epoch {ep:02d}/{max_epochs} | lr={lr:.5f} | tr={tr_loss:.4f} | "
            f"val={val_m['loss']:.4f} (p={val_m['policy_loss']:.4f}, v={val_m['value_loss']:.4f}, "
            f"top1={val_m['top1_acc_pct']:.2f}%, rmse={val_m['value_rmse']:.4f})"
        )

        if val_m["loss"] < best_val_loss - 1e-4:
            best_val_loss = val_m["loss"]
            best_epoch = ep
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            stale = 0
        else:
            stale += 1
            if stale >= patience:
                print(f"Early stopping at epoch {ep} (best epoch {best_epoch}, val_loss={best_val_loss:.4f})")
                break

    assert best_state is not None
    model.load_state_dict(best_state)
    model.to(device)
    test_m = evaluate(model, test_loader, device)
    print(
        f"\nHeld-Out Test ({len(test_ds)} positions): loss={test_m['loss']:.4f} | "
        f"policy={test_m['policy_loss']:.4f} | value={test_m['value_loss']:.4f} | "
        f"top1_acc={test_m['top1_acc_pct']:.2f}% | value_rmse={test_m['value_rmse']:.4f}"
    )

    # Save checkpoints (full FP32 JSON for exact Rust parity!)
    ckpt_pt = models_dir / "splendor_base_resnet_v2.pt"
    ckpt_json = models_dir / "splendor_base_resnet_v2.json"
    torch.save(
        {
            "version": "base-v2-mps-128x2",
            "feature_dim": FEATURE_DIM,
            "hidden_dim": hidden_dim,
            "num_blocks": num_blocks,
            "best_epoch": best_epoch,
            "test_metrics": test_m,
            "state_dict": best_state,
        },
        ckpt_pt,
    )
    model_cpu = model.cpu().eval()
    export_model_to_json(model_cpu, ckpt_json, name="splendor-base-resnet-v2-128x2")
    print(f"Exported FP32 weights -> {ckpt_json} ({ckpt_json.stat().st_size / 1024:.1f} KB)")

    # Generate 1,000 held-out CPU FP32 reference forward passes for exact Rust<->PyTorch parity test!
    n_parity = min(1000, len(test_ds))
    parity_feats = test_ds.features[:n_parity].float()
    with torch.no_grad():
        ref_p, ref_v, ref_r = model_cpu(parity_feats)
    parity_dtype = np.dtype(
        [
            ("features", "<f4", (FEATURE_DIM,)),
            ("p_logits", "<f4", (POLICY_SIZE,)),
            ("v_logits", "<f4", (NUM_PLAYERS,)),
            ("r_pred", "<f4", (POLICY_SIZE,)),
        ]
    )
    parity_arr = np.empty(n_parity, dtype=parity_dtype)
    parity_arr["features"] = parity_feats.numpy()
    parity_arr["p_logits"] = ref_p.numpy()
    parity_arr["v_logits"] = ref_v.numpy()
    parity_arr["r_pred"] = ref_r.numpy()
    parity_path = data_dir / "parity_ref_1000.bin"
    parity_arr.tofile(parity_path)
    print(f"Wrote {n_parity}-position PyTorch FP32 parity reference -> {parity_path}")

    summary = {
        "device": str(device),
        "torch_version": torch.__version__,
        "architecture": {
            "feature_dim": FEATURE_DIM,
            "hidden_dim": hidden_dim,
            "num_blocks": num_blocks,
            "policy_size": POLICY_SIZE,
            "params": n_params,
        },
        "dataset": {
            "train_samples": len(train_ds),
            "val_samples": len(val_ds),
            "test_samples": len(test_ds),
        },
        "best_epoch": best_epoch,
        "train_seconds": round(time.time() - t0, 2),
        "test_metrics": {k: round(v, 5) for k, v in test_m.items()},
        "checkpoint_json": str(ckpt_json),
        "checkpoint_pt": str(ckpt_pt),
        "checkpoint_json_kb": round(ckpt_json.stat().st_size / 1024.0, 1),
        "history": history,
    }
    metrics_path = Path(__file__).resolve().parent.parent / "overnight_pack" / "studies" / "wave4_nn_training.json"
    metrics_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Saved training summary -> {metrics_path} (total {time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
