Fix v2.json so it remains ABI-compatible with v1.json under LP64 (keep field order/offsets/size and replace non-portable long with int64_t). Verify exit 0 with audit_abi_layout.py diff-struct.
