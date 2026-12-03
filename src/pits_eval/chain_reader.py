"""Independent reader and validator for PITS ``calldata-v1`` anchors.

Standard library only. Talks to a public JSON-RPC endpoint and never to PITS.
An anchor is a plain EVM transaction: wallet -> same wallet, value 0,
calldata = b"VALUE:" + sha256 hex digest (64 ASCII characters).
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

PREFIX = b"VALUE:"
HEX64 = re.compile(r"^[0-9a-f]{64}$")


class RpcError(RuntimeError):
    """Transport or JSON-RPC error."""


class AnchorNotFound(RuntimeError):
    """The node does not know the transaction."""


class JsonRpc:
    def __init__(self, url: str, timeout: float = 30.0):
        self.url = url
        self.timeout = timeout
        self.requests = 0

    def call(self, method: str, params: list | None = None):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}).encode()
        # Some providers reject urllib's default User-Agent.
        request = urllib.request.Request(
            self.url, data=body, headers={"Content-Type": "application/json", "User-Agent": "pits-eval/0.1"}
        )
        self.requests += 1
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RpcError(f"{method}: {exc}") from exc
        if payload.get("error"):
            raise RpcError(f"{method}: {payload['error']}")
        return payload.get("result")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest. update(chunk)
    return digest.hexdigest()


def normalize_tx_hash(tx_hash: str) -> str:
    value = tx_hash.strip().lower()
    value = value if value.startswith("0x") else "0x" + value
    if not re.fullmatch(r"0x[0-9a-f]{64}", value):
        raise ValueError("transaction hash must be 32 bytes of hex")
    return value


def decode_anchor_payload(input_hex: str) -> str | None:
    """Return the value after ``VALUE:`` or None if the calldata is not a PITS anchor."""
    try:
        raw = bytes.fromhex(input_hex[2:] if input_hex.startswith("0x") else input_hex)
    except ValueError:
        return None
    if not raw.startswith(PREFIX):
        return None
    try:
        return raw[len(PREFIX):].decode("utf-8")
    except UnicodeDecodeError:
        return None


@dataclass
class AnchorEvidence:
    tx_hash: str
    chain_id: int
    block_number: int | None
    block_hash: str | None
    timestamp_utc: str | None
    sender: str
    recipient: str | None
    value_wei: int
    payload_value: str | None
    receipt_status: int | None
    confirmations: int
    rpc_requests: int = 0

    def as_dict(self) -> dict:
        return asdict(self)


def _int(value) -> int | None:
    return int(value, 16) if isinstance(value, str) else value


def fetch_anchor(rpc: JsonRpc, tx_hash: str) -> AnchorEvidence:
    """Retrieve everything needed to validate an anchor from the chain alone."""
    tx_hash = normalize_tx_hash(tx_hash)
    start = rpc.requests
    chain_id = _int(rpc.call("eth_chainId"))
    tx = rpc.call("eth_getTransactionByHash", [tx_hash])
    if tx is None:
        raise AnchorNotFound(tx_hash)
    block_number = _int(tx.get("blockNumber"))
    receipt = block = None
    confirmations = 0
    if block_number is not None:
        for attempt in range(10):
            receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])

            if receipt is not None:
                break

            if attempt < 9:
                time.sleep(1.0)
        block = rpc.call("eth_getBlockByNumber", [hex(block_number), False])
        latest = _int(rpc.call("eth_blockNumber"))
        confirmations = max(latest - block_number + 1, 0)
    timestamp = None
    if block and block.get("timestamp") is not None:
        timestamp = datetime.fromtimestamp(_int(block["timestamp"]), tz=timezone.utc).isoformat()
    return AnchorEvidence(
        tx_hash=tx_hash,
        chain_id=chain_id,
        block_number=block_number,
        block_hash=(block or {}).get("hash"),
        timestamp_utc=timestamp,
        sender=(tx.get("from") or "").lower(),
        recipient=(tx.get("to") or "").lower() or None,
        value_wei=_int(tx.get("value")) or 0,
        payload_value=decode_anchor_payload(tx.get("input") or "0x"),
        receipt_status=_int(receipt.get("status")) if receipt else None,
        confirmations=confirmations,
        rpc_requests=rpc.requests - start,
    )


def validate_anchor(
    evidence: AnchorEvidence,
    document_sha256: str,
    expected_chain_id: int | None = None,
    expected_wallet: str | None = None,
    min_confirmations: int = 1,
) -> list[dict]:
    """Return named checks; each is PASS, FAIL or SKIPPED. ``valid`` = no FAIL and no SKIPPED required check."""

    def check(name: str, ok: bool | None, detail: str = "") -> dict:
        status = "SKIPPED" if ok is None else ("PASS" if ok else "FAIL")
        return {"check": name, "status": status, "detail": detail}

    return [
        check("chain_id_matches", None if expected_chain_id is None else evidence.chain_id == expected_chain_id,
              f"rpc={evidence.chain_id} expected={expected_chain_id}"),
        check("transaction_mined", evidence.block_number is not None, f"block={evidence.block_number}"),
        check("receipt_success", evidence.receipt_status == 1, f"status={evidence.receipt_status}"),
        check("confirmations", evidence.confirmations >= min_confirmations,
              f"{evidence.confirmations} >= {min_confirmations}"),
        check("calldata_has_value_prefix", evidence.payload_value is not None),
        check("payload_is_sha256", bool(evidence.payload_value and HEX64.match(evidence.payload_value))),
        check("payload_equals_document_hash", evidence.payload_value == document_sha256.lower(),
              f"onchain={evidence.payload_value} document={document_sha256.lower()}"),
        check("self_transfer", evidence.recipient == evidence.sender,
              f"from={evidence.sender} to={evidence.recipient}"),
        check("zero_value", evidence.value_wei == 0, f"value_wei={evidence.value_wei}"),
        check("sender_is_expected_wallet",
              None if not expected_wallet else evidence.sender == expected_wallet.lower(),
              f"sender={evidence.sender} expected={expected_wallet}"),
    ]


def is_valid(checks: list[dict], required_skips_allowed: set[str] = frozenset({"sender_is_expected_wallet", "chain_id_matches"})) -> bool:
    return all(c["status"] == "PASS" or (c["status"] == "SKIPPED" and c["check"] in required_skips_allowed) for c in checks)


@dataclass
class ScanResult:
    found_tx_hash: str | None
    blocks_scanned: int
    rpc_requests: int
    elapsed_seconds: float
    first_block: int
    last_block: int
    errors: list[str] = field(default_factory=list)


def scan_for_anchor(rpc: JsonRpc, wallet: str, document_sha256: str, first_block: int, last_block: int,
                    delay_seconds: float = 0.0) -> ScanResult:
    """Discover an anchor from document hash + wallet by scanning a block range (RPC only, no indexer)."""
    wanted = (PREFIX + document_sha256.lower().encode()).hex()
    wallet = wallet.lower()
    started, start_requests = time.perf_counter(), rpc.requests
    found, scanned, errors = None, 0, []
    for number in range(first_block, last_block + 1):
        try:
            block = rpc.call("eth_getBlockByNumber", [hex(number), True])
        except RpcError as exc:
            errors.append(f"block {number}: {exc}")
            continue
        scanned += 1
        for tx in (block or {}).get("transactions", []):
            data = (tx.get("input") or "")[2:].lower()
            if (tx.get("from") or "").lower() == wallet and data == wanted:
                found = tx["hash"].lower()
                break
        if found:
            break
        if delay_seconds:
            time.sleep(delay_seconds)
    return ScanResult(found, scanned, rpc.requests - start_requests, round(time.perf_counter() - started, 3),
                      first_block, last_block, errors)