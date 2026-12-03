"""AC-02 client for PitsRegistry (standard library only).

Writes use node-managed accounts (eth_sendTransaction), which works on a local Anvil node only.
Reads (eth_call, eth_getLogs, ...) are plain JSON-RPC and work on any chain: they are the independent path.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

from pits_eval.anchoring.keccak import keccak256
from pits_eval.chain_reader import JsonRpc, RpcError, sha256_bytes


def selector(signature: str) -> str:
    return keccak256(signature.encode()).hex()[:8]


SEL_REGISTER = selector("register(bytes32,bytes32)")
SEL_SET_REGISTRAR = selector("setRegistrar(address,bool)")
SEL_REGISTERED_AT = selector("registeredAtBlock(bytes32)")
SEL_REGISTRARS = selector("registrars(address)")
TOPIC_REGISTERED = "0x" + keccak256(b"Registered(bytes32,address,bytes32)").hex()
CUSTOM_ERRORS = {name: selector(f"{name}()") for name in ("NotOwner", "NotRegistrar", "AlreadyRegistered", "EmptyHash")}


def _hex_word(value: str) -> str:
    value = value.lower().removeprefix("0x")
    if len(value) > 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("not a hex word")
    return value.rjust(64, "0")


def register_calldata(document_hash_hex: str, issuer_ref_hex: str) -> str:
    if len(document_hash_hex) != 64 or len(issuer_ref_hex) != 64:
        raise ValueError("document hash and issuer reference must be 32 bytes (64 hex characters)")
    return "0x" + SEL_REGISTER + _hex_word(document_hash_hex) + _hex_word(issuer_ref_hex)


def intrinsic_gas_standard(data: bytes) -> int:
    """21,000 + 4 per zero byte + 16 per non-zero byte (pre-EIP-7623 calldata pricing)."""
    return 21000 + sum(4 if b == 0 else 16 for b in data)


def intrinsic_gas_floor_7623(data: bytes) -> int:
    """EIP-7623 calldata floor: 21,000 + 10 per token (zero byte = 1 token, non-zero byte = 4 tokens)."""
    return 21000 + 10 * sum(1 if b == 0 else 4 for b in data)


@dataclass
class TxResult:
    ok: bool
    tx_hash: str | None
    receipt: dict | None
    error: str | None = None
    reverted_with: str | None = None   # custom error name, "revert (reason not decoded)" or None

    @property
    def gas_used(self) -> int | None:
        return int(self.receipt["gasUsed"], 16) if self.receipt else None


def _decode_revert(text: str) -> str | None:
    lowered = text.lower()
    for name, sel in CUSTOM_ERRORS.items():
        if sel in lowered:
            return name
    return "revert (reason not decoded)" if "revert" in lowered else None


def wait_for_receipt(rpc: JsonRpc, tx_hash: str, seconds: float = 30.0) -> dict | None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
        if receipt:
            return receipt
        time.sleep(0.1)
    return None


def send_transaction(rpc: JsonRpc, tx: dict) -> TxResult:
    try:
        tx_hash = rpc.call("eth_sendTransaction", [tx])
    except RpcError as exc:
        return TxResult(False, None, None, str(exc), _decode_revert(str(exc)))
    receipt = wait_for_receipt(rpc, tx_hash)
    if receipt is None:
        raise RpcError(f"no receipt for {tx_hash}")
    ok = int(receipt["status"], 16) == 1
    return TxResult(ok, tx_hash, receipt, None if ok else "status 0", None if ok else "revert (reason not decoded)")


def deploy_registry(rpc: JsonRpc, deployer: str, creation_bytecode: str) -> tuple[str, TxResult]:
    result = send_transaction(rpc, {"from": deployer, "data": creation_bytecode})
    if not result.ok:
        raise RpcError(f"deployment failed: {result.error}")
    return result.receipt["contractAddress"].lower(), result


def set_registrar(rpc: JsonRpc, owner: str, contract: str, account: str, allowed: bool) -> TxResult:
    data = "0x" + SEL_SET_REGISTRAR + _hex_word(account) + _hex_word("1" if allowed else "0")
    return send_transaction(rpc, {"from": owner, "to": contract, "data": data})


def register(rpc: JsonRpc, registrar: str, contract: str, document_hash_hex: str, issuer_ref_hex: str) -> TxResult:
    return send_transaction(rpc, {"from": registrar, "to": contract,
                                  "data": register_calldata(document_hash_hex, issuer_ref_hex)})


def registered_at_block(rpc: JsonRpc, contract: str, document_hash_hex: str) -> int:
    result = rpc.call("eth_call", [{"to": contract, "data": "0x" + SEL_REGISTERED_AT + _hex_word(document_hash_hex)},
                                   "latest"])
    if result in (None, "0x"):
        raise RpcError("empty eth_call result (is there a contract at this address?)")
    return int(result, 16)


def is_registrar(rpc: JsonRpc, contract: str, account: str) -> bool:
    result = rpc.call("eth_call", [{"to": contract, "data": "0x" + SEL_REGISTRARS + _hex_word(account)}, "latest"])
    return result not in (None, "0x") and int(result, 16) == 1


def locate(rpc: JsonRpc, contract: str, document_hash_hex: str) -> dict | None:
    """Discovery from document hash + contract address only: eth_call for the block, eth_getLogs at that block."""
    block = registered_at_block(rpc, contract, document_hash_hex)
    if block == 0:
        return None
    logs = rpc.call("eth_getLogs", [{"address": contract, "fromBlock": hex(block), "toBlock": hex(block),
                                     "topics": [TOPIC_REGISTERED, "0x" + _hex_word(document_hash_hex)]}])
    return {"block_number": block, "logs": logs or []}


def verify_registration(rpc: JsonRpc, contract: str, document: bytes, expected_registrars: set[str] | None = None,
                        expected_chain_id: int | None = None, min_confirmations: int = 1) -> dict:
    """Independent verification: inputs are RPC, trusted contract address, document bytes (+ optional trust parameters)."""
    contract = contract.lower()
    start = rpc.requests
    document_hash = sha256_bytes(document)
    checks: list[dict] = []

    def add(name: str, ok: bool | None, detail: str = "", info: bool = False) -> None:
        status = "INFO" if info else ("SKIPPED" if ok is None else ("PASS" if ok else "FAIL"))
        checks.append({"check": name, "status": status, "detail": detail})

    def finish(found: bool, evidence: dict | None = None) -> dict:
        valid = all(c["status"] in ("PASS", "SKIPPED", "INFO") for c in checks)
        return {"valid": valid and found, "found": found, "document_sha256": document_hash, "evidence": evidence,
                "checks": checks, "rpc_requests": rpc.requests - start}

    chain_id = int(rpc.call("eth_chainId"), 16)
    add("chain_id_matches", None if expected_chain_id is None else chain_id == expected_chain_id,
        f"rpc={chain_id} expected={expected_chain_id}")
    code = rpc.call("eth_getCode", [contract, "latest"])
    has_code = code not in (None, "0x")
    add("trusted_contract_has_code", has_code)
    if not has_code:
        return finish(False)

    block = registered_at_block(rpc, contract, document_hash)
    add("registered_on_chain", block > 0, f"registeredAtBlock={block}")
    if block == 0:
        return finish(False)

    logs = rpc.call("eth_getLogs", [{"address": contract, "fromBlock": hex(block), "toBlock": hex(block),
                                     "topics": [TOPIC_REGISTERED, "0x" + document_hash]}]) or []
    add("exactly_one_registration_event", len(logs) == 1, f"events={len(logs)}")
    if len(logs) != 1:
        return finish(True)
    log = logs[0]
    registrar = "0x" + log["topics"][2][-40:].lower()
    issuer_ref = log["data"].lower()
    tx_hash = log["transactionHash"]

    tx = rpc.call("eth_getTransactionByHash", [tx_hash])
    receipt = None
    for _ in range(10):
        receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
        if receipt:
            break
        time.sleep(1.0)
    header = rpc.call("eth_getBlockByNumber", [hex(block), False])
    latest = int(rpc.call("eth_blockNumber"), 16)
    confirmations = max(latest - block + 1, 0)

    add("event_block_matches_registered_block", int(log["blockNumber"], 16) == block)
    add("receipt_success", bool(receipt) and int(receipt["status"], 16) == 1,
        "receipt unavailable from this RPC" if not receipt else "")
    add("confirmations", confirmations >= min_confirmations, f"{confirmations} >= {min_confirmations}")
    add("tx_targets_trusted_contract", (tx or {}).get("to", "").lower() == contract)
    add("calldata_matches_event", (tx or {}).get("input", "").lower() ==
        "0x" + SEL_REGISTER + document_hash + issuer_ref[2:], "transaction input equals register(hash, issuerRef)")
    add("registrar_in_expected_set",
        None if not expected_registrars else registrar in {r.lower() for r in expected_registrars},
        f"registrar={registrar}")
    add("registrar_currently_authorised", None, f"current on-chain state: {is_registrar(rpc, contract, registrar)}",
        info=True)
    evidence = {"tx_hash": tx_hash, "block_number": block, "registrar": registrar, "issuer_ref": issuer_ref,
                "timestamp": int(header["timestamp"], 16) if header else None, "confirmations": confirmations,
                "contract": contract, "chain_id": chain_id}
    return finish(True, evidence)
