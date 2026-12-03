import hashlib

import pytest

from pits_eval.anchoring import merkle


def leaves(n):
    return [hashlib.sha256(bytes([i])).digest() for i in range(n)]


def test_two_leaves_root_is_one_domain_separated_node():
    a, b = leaves(2)
    levels = merkle.build_levels([a, b])
    assert merkle.root_of(levels) == hashlib.sha256(b"\x01" + a + b).digest()


def test_odd_node_is_promoted_not_duplicated():
    a, b, c = leaves(3)
    root = merkle.root_of(merkle.build_levels([a, b, c]))
    assert root == merkle.node_hash(merkle.node_hash(a, b), c)
    assert root != merkle.node_hash(merkle.node_hash(a, b), merkle.node_hash(c, c))


def test_single_leaf_root_is_the_leaf_and_proof_is_empty():
    (a,) = leaves(1)
    levels = merkle.build_levels([a])
    assert merkle.root_of(levels) == a and merkle.proof_for(levels, 0) == []


@pytest.mark.parametrize("n", list(range(1, 34)) + [64, 100])
def test_every_leaf_proves_and_a_wrong_leaf_does_not(n):
    ls = leaves(n)
    levels = merkle.build_levels(ls)
    root = merkle.root_of(levels)
    for i in range(n):
        steps = merkle.proof_for(levels, i)
        assert merkle.verify_proof(ls[i], steps, root)
        assert not merkle.verify_proof(hashlib.sha256(b"x").digest(), steps, root)


def test_swapped_sides_and_wrong_root_fail():
    ls = leaves(8)
    levels = merkle.build_levels(ls)
    root = merkle.root_of(levels)
    steps = merkle.proof_for(levels, 3)
    flipped = [("left" if p == "right" else "right", h) for p, h in steps]
    assert not merkle.verify_proof(ls[3], flipped, root)
    assert not merkle.verify_proof(ls[3], steps, hashlib.sha256(b"other").digest())
    assert not merkle.verify_proof(ls[3], [("up", steps[0][1])], root)


def test_leaf_and_node_hashes_are_domain_separated():
    d, i = "11" * 32, "22" * 32
    assert merkle.leaf_hash(d, i) != merkle.node_hash(bytes.fromhex(d), bytes.fromhex(i))


def test_leaf_depends_on_issuer_ref_and_input_lengths_are_checked():
    d = "11" * 32
    assert merkle.leaf_hash(d, "22" * 32) != merkle.leaf_hash(d, "33" * 32)
    with pytest.raises(ValueError):
        merkle.leaf_hash("11" * 31, "22" * 32)


def test_empty_batch_and_bad_index_are_rejected():
    with pytest.raises(ValueError):
        merkle.build_levels([])
    with pytest.raises(IndexError):
        merkle.proof_for(merkle.build_levels(leaves(2)), 2)
