from pits_eval.anchoring.keccak import keccak256
from pits_eval.anchoring.registry_client import intrinsic_gas_floor_7623, intrinsic_gas_standard, selector


def test_keccak_known_vectors():
    assert keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
    assert keccak256(b"abc").hex() == "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45"


def test_known_selector():
    assert selector("transfer(address,uint256)") == "a9059cbb"


def test_intrinsic_gas_for_a_70_byte_non_zero_payload():
    payload = b"VALUE:" + b"a" * 64
    assert intrinsic_gas_standard(payload) == 21000 + 70 * 16
    assert intrinsic_gas_floor_7623(payload) == 21000 + 70 * 4 * 10
