import pytest
from fake_evm import ACCOUNTS, FakeNode, serve

from pits_eval.anchoring import registry_client as rc
from pits_eval.chain_reader import JsonRpc, sha256_bytes

OWNER, REGISTRAR, ATTACKER = ACCOUNTS[:3]
ISSUER = sha256_bytes(b"issuer")
DOC = b"official document"


@pytest.fixture()
def chain():
    node = FakeNode()
    server, url = serve(node)
    rpc = JsonRpc(url)
    contract, _ = rc.deploy_registry(rpc, OWNER, "0x6080")
    rc.set_registrar(rpc, OWNER, contract, REGISTRAR, True)
    yield rpc, contract, url
    server.shutdown()


def test_register_and_verify(chain):
    rpc, contract, url = chain
    assert rc.register(rpc, REGISTRAR, contract, sha256_bytes(DOC), ISSUER).ok
    result = rc.verify_registration(JsonRpc(url), contract, DOC, {REGISTRAR}, 31337)
    assert result["valid"], result["checks"]
    assert result["evidence"]["registrar"] == REGISTRAR


def test_modified_and_unknown_documents_are_not_found(chain):
    rpc, contract, url = chain
    rc.register(rpc, REGISTRAR, contract, sha256_bytes(DOC), ISSUER)
    assert not rc.verify_registration(JsonRpc(url), contract, DOC + b"\n")["found"]
    assert not rc.verify_registration(JsonRpc(url), contract, b"other")["valid"]


def test_unauthorised_and_duplicate_registrations_revert_with_decoded_errors(chain):
    rpc, contract, _ = chain
    assert rc.register(rpc, ATTACKER, contract, sha256_bytes(DOC), ISSUER).reverted_with == "NotRegistrar"
    assert rc.register(rpc, REGISTRAR, contract, sha256_bytes(DOC), ISSUER).ok
    assert rc.register(rpc, REGISTRAR, contract, sha256_bytes(DOC), ISSUER).reverted_with == "AlreadyRegistered"
    assert rc.set_registrar(rpc, ATTACKER, contract, ATTACKER, True).reverted_with == "NotOwner"


def test_wrong_expected_registrar_fails(chain):
    rpc, contract, url = chain
    rc.register(rpc, REGISTRAR, contract, sha256_bytes(DOC), ISSUER)
    result = rc.verify_registration(JsonRpc(url), contract, DOC, {ATTACKER})
    assert not result["valid"]
    assert {c["check"]: c["status"] for c in result["checks"]}["registrar_in_expected_set"] == "FAIL"


def test_untrusted_address_without_code_is_rejected(chain):
    _, _, url = chain
    result = rc.verify_registration(JsonRpc(url), "0x" + "99" * 20, DOC)
    assert not result["valid"] and not result["found"]


def test_locate_uses_two_requests(chain):
    rpc, contract, url = chain
    rc.register(rpc, REGISTRAR, contract, sha256_bytes(DOC), ISSUER)
    fresh = JsonRpc(url)
    found = rc.locate(fresh, contract, sha256_bytes(DOC))
    assert found and len(found["logs"]) == 1 and fresh.requests == 2
