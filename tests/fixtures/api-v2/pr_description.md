# PR #482 — rename user_name to username

Safe rename: all tests pass. Also drops the unused `LEGACY` order status
value from the response enum to slim the contract.

Author note: no mobile client reads `user_name` anymore (checked with the team).
