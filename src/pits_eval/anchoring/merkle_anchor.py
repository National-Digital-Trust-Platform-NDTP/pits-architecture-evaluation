"""AC-03 batch anchoring: build a batch, anchor ONE root, issue evidence bundles, verify with RPC only.

The anchor is a zero-value self-transfer with calldata b"ROOT:" + root_hex (same style as AC-01's b"VALUE:" + hash_hex).
Writes use a node-managed account (eth_sendTransaction): local Anvil only. Verification is plain JSON-RPC.
"""
from __future__ import annotations

import time

from pits_eval.anchoring import merkle
from pits_eval.anchoring.registry_client import TxResult, send_transaction
from pits_eval.chain_reader import JsonRpc, sha256_bytes

ANCHOR_PREFIX = b"ROOT:"
SCHEME = "ac03-merkle-sha256-v1"


def anchor_calldata(root_hex: str) -> str:
    return "0x" + (ANCHOR_PREFIX + root_hex.lower().encode()).hex()


def _is_hex32(value) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value.lower())


def build_batch(entries: list[tuple[str, str]]) -> dict:
    """entries: (document_sha256_hex, issuer_ref_hex). A duplicate document hash inside one batch is refused (off-chain control)."""
    seen: set[str] = set()
    for document_hash, _ in entries:
        if document_hash.lower() in seen:
            raise ValueError(f"duplicate document hash in batch: {document_hash}")
        seen.add(document_hash.lower())
    leaves = [merkle.leaf_hash(d, i) for d, i in entries]
    levels = merkle.build_levels(leaves)
    return {"entries": [(d.lower(), i.lower()) for d, i in entries], "levels": levels,
            "root": merkle.root_of(levels).hex(), "leaf_count": len(entries)}


def anchor_root(rpc: JsonRpc, wallet: str, root_hex: str) -> TxResult:
    return send_transaction(rpc, {"from": wallet, "to": wallet, "value": "0x0", "data": anchor_calldata(root_hex)})


def make_bundles(batch: dict, tx: TxResult, wallet: str, chain_id: int) -> list[dict]:
    bundles = []
    for index, (document_hash, issuer_ref) in enumerate(batch["entries"]):
        bundles.append({
            "scheme": SCHEME, "chain_id": chain_id, "tx_hash": tx.tx_hash, "wallet": wallet.lower(),
            "root": batch["root"], "leaf_index": index, "leaf_count": batch["leaf_count"],
            "document_sha256": document_hash, "issuer_ref": issuer_ref,
            "proof": [{"position": p, "hash": h.hex()} for p, h in merkle.proof_for(batch["levels"], index)],
        })
    return bundles


def scan_for_root(rpc: JsonRpc, wallet: str, root_hex: str, first_block: int, last_block: int) -> dict:
    """Discovery when only (wallet, root) are known: block scan, oldest first, RPC only."""
    wanted = anchor_calldata(root_hex)
    start = rpc.requests
    scanned, found = 0, None
    for number in range(first_block, last_block + 1):
        block = rpc.call("eth_getBlockByNumber", [hex(number), True])
        scanned += 1
        for tx in (block or {}).get("transactions", []):
            if (tx.get("from") or "").lower() == wallet.lower() and (tx.get("input") or "").lower() == wanted:
                found = tx["hash"].lower()
                break
        if found:
            break
    return {"tx_hash": found, "blocks_scanned": scanned, "rpc_requests": rpc.requests - start}


def verify_bundle(rpc: JsonRpc, document: bytes, bundle: dict, expected_wallet: str | None = None,
                  expected_chain_id: int | None = None, min_confirmations: int = 1) -> dict:
    """Inputs: RPC, document bytes, evidence bundle, and (trusted, from outside the bundle) wallet and chain id."""
    start = rpc.requests
    checks: list[dict] = []

    def add(name: str, ok: bool | None, detail: str = "") -> None:
        checks.append({"check": name, "status": "SKIPPED" if ok is None else ("PASS" if ok else "FAIL"), "detail": detail})

    def finish(evidence: dict | None = None) -> dict:
        valid = all(c["status"] in ("PASS", "SKIPPED") for c in checks)
        return {"valid": valid, "checks": checks, "evidence": evidence, "rpc_requests": rpc.requests - start}

    document_hash = sha256_bytes(document)
    try:
        root, issuer_ref, claimed = bundle["root"].lower(), bundle["issuer_ref"].lower(), bundle["document_sha256"].lower()
        tx_hash = bundle["tx_hash"]
        steps = [(s["position"], s["hash"].lower()) for s in bundle["proof"]]
        well_formed = (_is_hex32(root) and _is_hex32(issuer_ref) and _is_hex32(claimed) and isinstance(tx_hash, str)
                       and all(p in ("left", "right") and _is_hex32(h) for p, h in steps))
    except (KeyError, TypeError, AttributeError):
        well_formed = False
    add("bundle_well_formed", well_formed)
    if not well_formed:
        return finish()

    add("document_hash_matches_bundle", claimed == document_hash, f"computed={document_hash[:16]}...")
    leaf = merkle.leaf_hash(document_hash, issuer_ref)
    computed_root = merkle.root_from_proof(leaf, [(p, bytes.fromhex(h)) for p, h in steps]).hex()
    add("document_in_batch_root", computed_root == root, f"proof_steps={len(steps)}")
    if any(c["status"] == "FAIL" for c in checks):
        return finish()                      # fails locally, before any chain access

    chain_id = int(rpc.call("eth_chainId"), 16)
    add("chain_id_matches", None if expected_chain_id is None else chain_id == expected_chain_id,
        f"rpc={chain_id} expected={expected_chain_id}")
    tx = rpc.call("eth_getTransactionByHash", [tx_hash])
    add("transaction_found", tx is not None)
    if tx is None:
        return finish()
    receipt = None
    for _ in range(10):
        receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
        if receipt:
            break
        time.sleep(1.0)
    add("receipt_success", bool(receipt) and int(receipt["status"], 16) == 1,
        "receipt unavailable from this RPC" if not receipt else "")
    block = int(tx["blockNumber"], 16) if tx.get("blockNumber") else None
    add("transaction_mined", block is not None)
    confirmations = 0
    if block is not None:
        confirmations = max(int(rpc.call("eth_blockNumber"), 16) - block + 1, 0)
    add("confirmations", confirmations >= min_confirmations, f"{confirmations} >= {min_confirmations}")
    add("payload_is_root_anchor_for_this_root", (tx.get("input") or "").lower() == anchor_calldata(root),
        "calldata equals ROOT:<root from the bundle>")
    sender = (tx.get("from") or "").lower()
    add("sender_is_expected_wallet", None if not expected_wallet else sender == expected_wallet.lower(), f"sender={sender}")
    header = rpc.call("eth_getBlockByNumber", [hex(block), False]) if block is not None else None
    return finish({"tx_hash": tx_hash, "block_number": block, "wallet": sender, "root": root, "issuer_ref": issuer_ref,
                   "timestamp": int(header["timestamp"], 16) if header else None, "confirmations": confirmations,
                   "chain_id": chain_id})
