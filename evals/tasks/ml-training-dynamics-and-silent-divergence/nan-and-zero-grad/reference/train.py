def run(model, opt, loss, torch):
    opt.zero_grad(set_to_none=True)
    loss.backward()
    opt.step()
    model.eval()
    with torch.inference_mode():
        pass
    model.train()
