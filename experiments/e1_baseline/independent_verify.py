"""Standalone independent verifier: document + transaction hash + public RPC. No PITS API, no database.

Exit code: 0 valid, 1 invalid, 2 error.
Usage:
  python independent_verify.py --document FILE --tx-hash 0x... --rpc-url URL \
      [--chain-id N] [--expected-wallet 0x...] [--min-confirmations 1]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from pits_eval.chain_reader import (AnchorNotFound, JsonRpc, RpcError, fetch_anchor, is_valid,  # noqa: E402
                                    sha256_file, validate_anchor)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--document", required=True)
    parser.add_argument("--tx-hash", required=True)
    parser.add_argument("--rpc-url", required=True)
    parser.add_argument("--chain-id", type=int)
    parser.add_argument("--expected-wallet")
    parser.add_argument("--min-confirmations", type=int, default=1)
    args = parser.parse_args()
    try:
        document_hash = sha256_file(args.document)
        evidence = fetch_anchor(JsonRpc(args.rpc_url), args.tx_hash)
    except (AnchorNotFound, RpcError, ValueError, OSError) as exc:
        print(json.dumps({"valid": False, "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    checks = validate_anchor(evidence, document_hash, args.chain_id, args.expected_wallet, args.min_confirmations)
    valid = is_valid(checks)
    print(json.dumps({"valid": valid, "document_sha256": document_hash, "evidence": evidence.as_dict(),
                      "checks": checks}, indent=2))
    return 0 if valid else 1


if __name__ == "__main__":
    sys.exit(main())