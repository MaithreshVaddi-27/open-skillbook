Fix train.py so it calls optimizer.zero_grad(), wraps validation in torch.no_grad(), and restores model.train(). Verify exit 0 with audit_training_logs.py audit-code train.py --json.
