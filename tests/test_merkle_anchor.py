import copy

import pytest
from fake_evm import ACCOUNTS, FakeNode, serve

from pits_eval.anchoring import merkle_anchor as ma
from pits_eval.chain_reader import JsonRpc, sha256_bytes

PUBLISHER, ATTACKER = ACCOUNTS[1], ACCOUNTS[2]
ISSUER = sha256_bytes(b"issuer")
DOCS = [f"document {i}".encode() for i in range(7)]


@pytest.fixture()
def chain():
    node = FakeNode()
    server, url = serve(node)
    rpc = JsonRpc(url)
    batch = ma.build_batch([(sha256_bytes(d), ISSUER) for d in DOCS])
    tx = ma.anchor_root(rpc, PUBLISHER, batch["root"])
    assert tx.ok
    bundles = ma.make_bundles(batch, tx, PUBLISHER, 31337)
    yield rpc, url, batch, tx, bundles
    server.shutdown()


def test_every_document_in_the_batch_verifies(chain):
    _, url, _, _, bundles = chain
    for doc, bundle in zip(DOCS, bundles):
        result = ma.verify_bundle(JsonRpc(url), doc, bundle, PUBLISHER, 31337)
        assert result["valid"], result["checks"]
        assert result["evidence"]["wallet"] == PUBLISHER


def test_modified_document_fails_before_any_chain_access(chain):
    _, url, _, _, bundles = chain
    rpc = JsonRpc(url)
    result = ma.verify_bundle(rpc, DOCS[2] + b"\n", bundles[2], PUBLISHER, 31337)
    assert not result["valid"] and result["rpc_requests"] == 0


def test_borrowed_bundle_for_a_different_document_fails(chain):
    _, url, _, _, bundles = chain
    assert not ma.verify_bundle(JsonRpc(url), b"never batched", bundles[2], PUBLISHER, 31337)["valid"]


def test_tampered_proof_fails(chain):
    _, url, _, _, bundles = chain
    bad = copy.deepcopy(bundles[3])
    bad["proof"][0]["hash"] = "00" * 32
    assert not ma.verify_bundle(JsonRpc(url), DOCS[3], bad, PUBLISHER, 31337)["valid"]


def test_attacker_tree_pointing_at_the_genuine_transaction_fails_on_payload(chain):
    _, url, _, tx, _ = chain
    forged_doc = b"forged"
    forged = ma.build_batch([(sha256_bytes(forged_doc), ISSUER)])
    bundle = ma.make_bundles(forged, tx, PUBLISHER, 31337)[0]
    result = ma.verify_bundle(JsonRpc(url), forged_doc, bundle, PUBLISHER, 31337)
    status = {c["check"]: c["status"] for c in result["checks"]}
    assert not result["valid"] and status["payload_is_root_anchor_for_this_root"] == "FAIL"


def test_forged_anchor_from_another_wallet_needs_the_expected_wallet_check(chain):
    rpc, url, _, _, _ = chain
    forged_doc = b"forged by attacker"
    forged = ma.build_batch([(sha256_bytes(forged_doc), ISSUER)])
    tx = ma.anchor_root(rpc, ATTACKER, forged["root"])
    bundle = ma.make_bundles(forged, tx, ATTACKER, 31337)[0]
    assert not ma.verify_bundle(JsonRpc(url), forged_doc, bundle, PUBLISHER, 31337)["valid"]
    assert ma.verify_bundle(JsonRpc(url), forged_doc, bundle, None, 31337)["valid"]


def test_wrong_chain_id_and_missing_transaction_fail(chain):
    _, url, _, _, bundles = chain
    assert not ma.verify_bundle(JsonRpc(url), DOCS[0], bundles[0], PUBLISHER, 1)["valid"]
    gone = {**bundles[0], "tx_hash": "0x" + "ab" * 32}
    assert not ma.verify_bundle(JsonRpc(url), DOCS[0], gone, PUBLISHER, 31337)["valid"]


def test_malformed_bundle_is_rejected_without_exception(chain):
    _, url, _, _, _ = chain
    assert not ma.verify_bundle(JsonRpc(url), DOCS[0], {"root": "zz"}, PUBLISHER)["valid"]
    assert not ma.verify_bundle(JsonRpc(url), DOCS[0], None, PUBLISHER)["valid"]


def test_duplicate_document_in_one_batch_is_refused():
    with pytest.raises(ValueError):
        ma.build_batch([(sha256_bytes(b"a"), ISSUER), (sha256_bytes(b"a"), ISSUER)])


def test_scan_for_root_finds_the_anchor(chain):
    rpc, url, batch, tx, _ = chain
    fresh = JsonRpc(url)
    found = ma.scan_for_root(fresh, PUBLISHER, batch["root"], 0, int(rpc.call("eth_blockNumber"), 16))
    assert found["tx_hash"] == tx.tx_hash.lower() and found["blocks_scanned"] >= 1
