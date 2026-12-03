import hashlib

import pytest
from fakes import TX, WALLET, FakeChain, rpc_server

from pits_eval.chain_reader import (AnchorNotFound, JsonRpc, decode_anchor_payload, fetch_anchor, is_valid,
                                    normalize_tx_hash, scan_for_anchor, sha256_bytes, validate_anchor)

DOC = b"hello pits"
H = hashlib.sha256(DOC).hexdigest()


def statuses(checks):
    return {c["check"]: c["status"] for c in checks}


def test_decode_payload():
    assert decode_anchor_payload("0x" + (b"VALUE:" + H.encode()).hex()) == H
    assert decode_anchor_payload("0x1234") is None
    assert decode_anchor_payload("0xzz") is None


def test_normalize_tx_hash_rejects_garbage():
    assert normalize_tx_hash("AB" * 32) == "0x" + "ab" * 32
    with pytest.raises(ValueError):
        normalize_tx_hash("0x1234")


def test_valid_anchor_roundtrip():
    server, url = rpc_server(FakeChain(H))
    ev = fetch_anchor(JsonRpc(url), TX)
    checks = validate_anchor(ev, sha256_bytes(DOC), 11155111, WALLET)
    assert is_valid(checks), checks
    assert ev.confirmations == 6 and ev.timestamp_utc.startswith("2025")
    server.shutdown()


def test_tampered_document_is_rejected():
    server, url = rpc_server(FakeChain(H))
    ev = fetch_anchor(JsonRpc(url), TX)
    checks = validate_anchor(ev, sha256_bytes(DOC + b"x"), 11155111, WALLET)
    assert not is_valid(checks) and statuses(checks)["payload_equals_document_hash"] == "FAIL"
    server.shutdown()


@pytest.mark.parametrize("kwargs,failing", [
    ({"chain_id": 1}, "chain_id_matches"),
    ({"value": 5}, "zero_value"),
    ({"to": "0x" + "11" * 20}, "self_transfer"),
    ({"status": 0}, "receipt_success"),
])
def test_each_structural_failure_is_detected(kwargs, failing):
    server, url = rpc_server(FakeChain(H, **kwargs))
    ev = fetch_anchor(JsonRpc(url), TX)
    checks = validate_anchor(ev, H, 11155111, WALLET)
    assert statuses(checks)[failing] == "FAIL" and not is_valid(checks)
    server.shutdown()


def test_wrong_wallet_fails_and_missing_wallet_is_skipped():
    server, url = rpc_server(FakeChain(H))
    ev = fetch_anchor(JsonRpc(url), TX)
    assert statuses(validate_anchor(ev, H, 11155111, "0x" + "22" * 20))["sender_is_expected_wallet"] == "FAIL"
    assert statuses(validate_anchor(ev, H, 11155111, None))["sender_is_expected_wallet"] == "SKIPPED"
    server.shutdown()


def test_unknown_transaction():
    server, url = rpc_server(FakeChain(H))
    with pytest.raises(AnchorNotFound):
        fetch_anchor(JsonRpc(url), "0x" + "00" * 32)
    server.shutdown()


def test_scan_finds_anchor_inside_window_only():
    server, url = rpc_server(FakeChain(H, block=100))
    hit = scan_for_anchor(JsonRpc(url), WALLET, H, 95, 105)
    assert hit.found_tx_hash == TX and hit.blocks_scanned == 6
    miss = scan_for_anchor(JsonRpc(url), WALLET, H, 101, 110)
    assert miss.found_tx_hash is None and miss.blocks_scanned == 10
    server.shutdown()