def run(model, opt, loss):
    loss.backward()
    opt.step()
    model.eval()
