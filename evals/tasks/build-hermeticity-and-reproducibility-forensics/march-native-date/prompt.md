Replace -march=native and __DATE__ in Makefile with a pinned baseline ISA and explicit version string. Confirm exit 0 with diff_build_artifacts.py scan-config Makefile --json.
