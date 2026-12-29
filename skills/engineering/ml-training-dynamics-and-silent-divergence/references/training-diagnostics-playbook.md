# Training Diagnostics Playbook

## 1. Supported Log Formats (`audit_training_logs.py logs`)
- **CSV:** header containing `step` (optional), `train_loss` or `loss`, optional `val_loss`, `grad_norm`, `lr`.
- **JSONL:** one object per line with the same numeric keys.

## 2. Triage Sequence
1. **NaN / Inf onset:** check exact first step where `loss` or `grad_norm` becomes non-finite.
2. **1-batch overfit probe:** freeze augmentation, turn off dropout, train on 1 fixed batch for ~50 steps. Loss must approach `0`.
3. **Gradient-norm check:** inspect per-layer norms and clipping saturation ratio.
4. **LR warmup check:** sudden spike within first 5–10% of steps points to missing/too-short linear warmup or bad init.
5. **Train/val split check:** monotonically falling `train_loss` with monotonically rising `val_loss` over >= 3 consecutive eval checkpoints indicates overfitting or distribution shift.
