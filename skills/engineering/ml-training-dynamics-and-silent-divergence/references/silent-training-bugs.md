# Silent ML / PyTorch Training Bugs

## 1. Label Shift & Mask Bugs
- Causal LM loss must shift `logits[:, :-1]` against `labels[:, 1:]` (with padding masked to `ignore_index=-100`).
- Left-padding vs right-padding mismatch breaks RoPE/position IDs in batched generation and silently lowers eval quality.
- Inverted attention mask (`True` meaning attend vs mask depending on API: `nn.MultiheadAttention` uses `True` = ignore, custom masks vary!).

## 2. Mixed Precision (`bf16` / `fp16`)
- `fp16` needs dynamic `GradScaler` to prevent gradient underflow; `bf16` shares `fp32` exponent range (no scaler needed) **but** loses mantissa bits — small optimizer updates (`1e-5 * 0.01`) vanish if weights aren't kept in `fp32` master copies.

## 3. DDP Effective-Batch Scaling
- PyTorch `DistributedDataParallel` averages gradients across ranks automatically. Manually multiplying loss by `world_size` or summing unequal last batches across ranks skews effective LR silently.
- Remember `sampler.set_epoch(epoch)` on `DistributedSampler`, otherwise every epoch repeats identical sharding order!

## 4. `eval()` / `train()` / `no_grad()` Hygiene
- Always wrap validation inside `with torch.inference_mode():` (or `torch.no_grad()`).
- Always restore `model.train()` in a `try`/`finally` block before returning to training.
