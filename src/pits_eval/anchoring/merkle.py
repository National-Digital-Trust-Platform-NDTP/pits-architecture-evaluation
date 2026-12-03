"""AC-03 Merkle tree: SHA-256, domain-separated leaves and nodes, odd node promoted (never duplicated).

leaf = SHA-256(0x00 || documentHash(32) || issuerRef(32))
node = SHA-256(0x01 || left(32) || right(32))
A proof is a list of (position, sibling) steps; position is where the SIBLING sits ("left" or "right").
"""
from __future__ import annotations

import hashlib

LEAF_PREFIX = b"\x00"
NODE_PREFIX = b"\x01"


def _h32(value: str, name: str) -> bytes:
    raw = bytes.fromhex(value)
    if len(raw) != 32:
        raise ValueError(f"{name} must be 32 bytes (64 hex characters)")
    return raw


def leaf_hash(document_hash_hex: str, issuer_ref_hex: str) -> bytes:
    return hashlib.sha256(LEAF_PREFIX + _h32(document_hash_hex, "document hash") + _h32(issuer_ref_hex, "issuer ref")).digest()


def node_hash(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(NODE_PREFIX + left + right).digest()


def build_levels(leaves: list[bytes]) -> list[list[bytes]]:
    """levels[0] are the leaves, levels[-1] is [root]. An unpaired last node is promoted unchanged."""
    if not leaves:
        raise ValueError("cannot build a tree without leaves")
    levels = [list(leaves)]
    while len(levels[-1]) > 1:
        level = levels[-1]
        levels.append([node_hash(level[i], level[i + 1]) if i + 1 < len(level) else level[i]
                       for i in range(0, len(level), 2)])
    return levels


def root_of(levels: list[list[bytes]]) -> bytes:
    return levels[-1][0]


def proof_for(levels: list[list[bytes]], index: int) -> list[tuple[str, bytes]]:
    if not 0 <= index < len(levels[0]):
        raise IndexError("leaf index out of range")
    steps: list[tuple[str, bytes]] = []
    for level in levels[:-1]:
        if index % 2 == 0:
            if index + 1 < len(level):
                steps.append(("right", level[index + 1]))
            # else: promoted, no sibling at this level
        else:
            steps.append(("left", level[index - 1]))
        index //= 2
    return steps


def root_from_proof(leaf: bytes, steps: list[tuple[str, bytes]]) -> bytes:
    current = leaf
    for position, sibling in steps:
        if position == "left":
            current = node_hash(sibling, current)
        elif position == "right":
            current = node_hash(current, sibling)
        else:
            raise ValueError(f"invalid proof position {position!r}")
    return current


def verify_proof(leaf: bytes, steps: list[tuple[str, bytes]], root: bytes) -> bool:
    try:
        return root_from_proof(leaf, steps) == root
    except ValueError:
        return False
