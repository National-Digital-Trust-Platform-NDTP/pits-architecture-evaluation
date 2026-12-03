# Anchoring configurations: AC-01, AC-02, AC-03

Status: draft v0.1, 2026-12-03. Specification only. No AC-02 or AC-03 result exists yet.
Basis: Milestone 1 audit (`baseline-audit.md`), evidence E-001 to E-023, `docs/pits-requirements.md`.
Scope: defines the three anchoring configurations so they can be implemented and compared on the same functional footing.
It does not define the candidate platforms (A1 to A7), assign scores, or change the methodology.

## 1. Design intent

| Config | Idea | What changes relative to AC-01 |
|---|---|---|
| AC-01 | One self-transfer transaction per document, calldata `VALUE:<sha256>` (existing PITS) | Baseline |
| AC-02 | One call per document to a registry contract that stores the registration and emits an indexed event | Evidence becomes discoverable from the document hash and enforceable by the chain |
| AC-03 | Many documents per transaction: a Merkle root is anchored; each document gets an inclusion proof | Transactions per document drop; discovery and latency change |

AC-02 and AC-03 are isolated on purpose. AC-03 publishes its root with the AC-01 calldata pattern (`ROOT:<hex>`), so the effect of batching is not mixed with the effect of a contract.

## 2. Common functional contract (for comparability)

Every configuration implements the same four operations, and every result is reported against the same tests.

| Operation | Meaning |
|---|---|
| `register(documentHash, issuerRef) -> receipt` | Record the hash; return a submission receipt |
| `confirm(receipt) -> status` | pending / confirmed / failed (same states as the existing `anchor_status`) |
| `locate(documentHash, trustParams) -> evidenceReference or none` | Find the evidence without PITS, if the configuration allows it |
| `verify(documentBytes, evidenceReference, trustParams) -> result` | Recompute SHA-256, retrieve on-chain evidence, validate |

- `documentHash` = SHA-256 over the raw bytes (unchanged, E-002).
- `issuerRef` = a pseudonymous 32-byte reference to the publishing institution or account. It must contain no personal data. Its definition is an open decision (Section 9).
- **Evidence reference (bundle)**: a small JSON object that is the same shape for all configurations, so independent verification does not depend on the PITS API.

```json
{
  "config": "AC-01 | AC-02 | AC-03",
  "chain_id": 11155111,
  "tx_hash": "0x...",
  "contract": "0x... (AC-02 only)",
  "expected_signer": "0x...",
  "document_sha256": "...",
  "issuer_ref": "0x... (AC-02, AC-03)",
  "proof": [{"sibling": "hex", "side": "left|right"}],
  "leaf_index": 0
}
```

- **Trust parameters** (published outside PITS, not part of the bundle): chain ID, expected signer wallet (AC-01, AC-03) or contract address plus owner (AC-02), required confirmations.
- **Requirement mapping**: PITS-FR-05/10 (hash and comparison), FR-07 (anchor on a ledger), FR-08 (public verification), FR-09 (compare against registry and chain), FR-11 and NFR-04 (authorised registration), NFR-03 and NFR-05 (consistency and traceability), EC-04 (independent retrieval and validation).

### Common acceptance tests (run for every configuration)

| ID | Test | Passes when |
|---|---|---|
| CT-01 | Register then verify (PITS path) | valid, confirmed |
| CT-02 | Verify one-byte-changed document | rejected |
| CT-03 | Verify unknown hash | not found |
| CT-04 | Independent retrieval and validation from the evidence reference | passes without PITS |
| CT-05 | Discovery from the document hash plus trust parameters only | reported as: yes / yes with scan / no |
| CT-06 | Verification with PITS API and database unavailable | passes given the bundle |
| CT-07 | Register the same document twice | one record; behaviour reported |
| CT-08 | Evidence written by a non-authorised wallet | rejected by chain or by verifier; reported which |
| CT-09 | Pending state (tx broadcast, not confirmed) | verify returns pending, not valid |
| CT-10 | Concurrent registrations (N parallel) | all succeed, distinct nonces or batch membership |

## 3. AC-01: individual calldata anchoring (existing)

**Registration workflow** (as audited, E-001, E-016): hash the upload, check the registry for the hash, build a self-transfer with `VALUE:<sha256>` calldata (gas = estimate + 20%, EIP-1559 fees), sign under a per-signer lock using the pending nonce and a 120 s nonce floor, broadcast, store the record as `pending`, wait for the receipt, mark `confirmed`.

**Data**
- On-chain: the transaction (sender = recipient = PITS wallet, value 0, calldata with the hash), block timestamp.
- Off-chain: `registry_records` (hash, tx hash, issuer ID, filename, content type, chain, block, wallet, gas, timestamps).

**Discovery and verification**
- Verification: recompute hash, fetch the transaction by hash, compare calldata, check sender, status, chain ID, confirmations (T2 to T5, E-020, E-023).
- Discovery: no event or index exists. Only possible by scanning blocks given the wallet and an approximate time (E-022), or by asking PITS.

**Trust and attribution**
- Anyone can write `VALUE:<hash>` from any wallet; trust = sender equals the known PITS wallet (E-009).
- One shared PITS wallet; no on-chain link to a publisher or institution.

**PITS modification**: none. (To make it independently verifiable the API must return the evidence reference; see Section 7.)

**Known limitations**: no discovery from the hash alone; no on-chain authorisation; one transaction per document; no revoke or replace (E-014); RPC receipt availability was intermittent on one public endpoint (E-017).

## 4. AC-02: registry contract with indexed events

**Contract interface** (minimal; designed for EVM chains)

```solidity
contract PitsRegistry {
    address public owner;
    mapping(address => bool) public registrars;
    mapping(bytes32 => uint256) public registeredAtBlock;  // 0 = not registered
    event Registered(bytes32 indexed documentHash, address indexed registrar, bytes32 issuerRef);
    function register(bytes32 documentHash, bytes32 issuerRef) external;   // onlyRegistrar; reverts if already registered
    function setRegistrar(address account, bool allowed) external;          // onlyOwner
}
```

Design choice to measure: the `registeredAtBlock` mapping gives on-chain duplicate prevention and a direct `eth_call` lookup, at the cost of one storage write. Dropping it leaves an event-only variant. Decide after measuring; do not create a fourth configuration.

**Registration workflow**: same as AC-01 up to signing; the transaction calls `register(documentHash, issuerRef)` on the contract. Persist-before-confirm, nonce lock and receipt handling are reused unchanged. A repeat registration reverts on-chain and is mapped to the existing `already_existed` response.

**Data**
- On-chain: contract state (`registeredAtBlock`), `Registered` event (hash and registrar indexed, issuerRef), block timestamp.
- Off-chain: the AC-01 record plus `contract_address`, `log_index`, `anchor_type = registry-v1`.

**Discovery and verification**
1. `locate`: `eth_call registeredAtBlock(hash)` returns the block number. Then `eth_getLogs(address=contract, topics=[Registered, hash], fromBlock=toBlock=block)` returns the tx hash, registrar and issuerRef. This needs only the contract address and the document hash.
2. Alternative without the mapping: `eth_getLogs` over a block range, filtered by the indexed hash topic.
3. `verify`: recompute the hash, run `locate`, validate that the log comes from the trusted contract, the registrar is in the authorised set (or equals the expected signer), the receipt succeeded and confirmations are sufficient.

**Trust and attribution**
- The contract address and its owner become the trust anchor; only authorised registrars can write (CT-08 is enforced on-chain).
- Attribution is by registrar address plus `issuerRef`. The binding from address or `issuerRef` to a real institution is still published off-chain (see Section 9).

**PITS modifications**
- Deploy the contract (once per chain); configuration for contract address and owner.
- Connector: ABI-encode the `register` call instead of calldata; read path via `eth_call` and logs.
- Schema: add `contract_address`, `log_index`; new `anchor_type`.
- Verification: new branch for `registry-v1`.

**Known limitations**: deployment and owner-key management; no upgrade or revoke in the minimal contract; higher per-registration gas than AC-01 is expected but not measured; `eth_getLogs` range limits vary by provider (not verified for any specific provider); the contract becomes a long-lived dependency.

## 5. AC-03: batched Merkle root with inclusion proofs

**Tree specification** (platform-independent)
- Leaf: `SHA-256(0x00 || documentHash || issuerRef)`.
- Node: `SHA-256(0x01 || left || right)`; domain-separation prefixes prevent leaf/node confusion.
- Odd node at a level: promoted unchanged (no duplication).
- Proof: ordered list of (sibling hash, side). Verification recomputes the root from the leaf and compares it with the anchored root.

**Registration workflow**
1. Hash the upload; store the record as `queued` (no transaction yet).
2. A batcher closes a batch when it reaches N documents or T seconds (values come from the workload scenarios; null until BRIN provides them).
3. Build the tree; store `batch_id`, `leaf_index` and the proof for each record.
4. Broadcast one root transaction (self-transfer, calldata `ROOT:<hex64>`) with persist-before-confirm and nonce handling reused from AC-01.
5. On confirmation, mark the batch and its records `confirmed`; expose the evidence reference.

**Data**
- On-chain: the root transaction only (root, signer, block timestamp).
- Off-chain: the AC-01 record plus `anchor_batches(batch_id, root, leaf_count, status, tx_hash)` and, per record, `batch_id`, `leaf_index`, `proof`.

**Discovery and verification**
- `verify`: recompute the document hash, recompute the leaf (needs `issuerRef`), fold the proof, fetch the root transaction, check the signer, status and confirmations, compare the root.
- `locate`: not possible from the document hash alone, because the chain holds only a root. The proof must travel with the document or be fetched from PITS or a published batch manifest. A scan cannot recover it either. This is the main structural difference from AC-02.

**Trust and attribution**
- Trust = the root signer wallet (as in AC-01), and the operator's honesty in batch construction.
- The `issuerRef` inside the leaf binds the publisher claim to the document hash, but it is not independently authorised on-chain.
- The operator can omit a document from every batch; a verifier cannot prove non-registration or detect omission.
- The on-chain time is an upper bound for the registration time (the root's block time), not the registration moment.

**PITS modifications**: new `queued` state, batcher worker, `anchor_batches` table, new columns on `registry_records`, proof API, a new verification branch, and a retry policy for failed root broadcasts (idempotent: rebroadcast the same root).

**Known limitations**: registration latency equals the batch window; proof availability is an extra dependency; a failed root affects the whole batch; no discovery from the document alone; more moving parts (batcher, proof storage) than AC-01 or AC-02.

## 6. Facts side by side (no scores)

| Attribute | AC-01 | AC-02 | AC-03 |
|---|---|---|---|
| On-chain write | calldata self-transfer | contract call + event (+ storage) | one root self-transfer per batch |
| Transactions per N documents | N | N | 1 per batch |
| Authorised writers enforced on-chain | no | yes (registrar set) | no |
| Discovery from document hash and trust parameters | scan only | yes (`eth_call` and logs) | no |
| Needs proof or bundle outside the chain | tx hash | contract address only | proof and tx hash |
| New PITS components | none | contract and ABI path | batcher, proof store, `queued` state |
| Registration finality | per document | per document | per batch window |

## 7. Required PITS change common to all three

The API (and UI) must return the evidence reference (Section 2) with every registration, so a third party can verify without PITS. The tx hash is currently obtained only from PITS (E-008). This is a precondition for CT-04 and CT-06 in every configuration.

## 8. Reuse across candidate platforms (A1 to A6)

Analytical applicability, not tested.

| Component | A1 to A4 (EVM) | A5 (Fabric) | A6 (hybrid) |
|---|---|---|---|
| SHA-256 raw-byte hashing, evidence reference, registry DB changes | reusable | reusable | reusable |
| AC-01 calldata anchor and EVM connector (nonce, fees, receipts) | reusable as is | not applicable (no calldata); equivalent is a chaincode write keyed by hash | per EVM leg |
| AC-02 registry contract | same Solidity source; check EVM version per chain | needs a chaincode with the same interface | per EVM leg |
| AC-03 Merkle builder, proof and verifier | reusable (platform-independent) | reusable | reusable |
| AC-03 root publication | calldata, as AC-01 | chaincode write | per leg |
| Verifier chain reader (JSON-RPC) | reusable (`chain_reader.py`) | needs a Fabric query client | per leg |
| Confirmation depth, fees, finality | parameters, not code | different model | per leg |

The A6 rows depend on its definition in Chapter 3.

## 9. Minimum experimental implementation

All code lives in the research repo; the PITS backend is not modified. Local Anvil (chain 31337), throwaway dev key only.

| Item | Path | Purpose |
|---|---|---|
| Merkle library and tests | `src/pits_eval/anchoring/merkle.py`, `tests/test_merkle.py` | Tree, proof, verify; fixed vectors; odd-leaf and tamper tests; no chain needed |
| AC-02 contract | `contracts/src/PitsRegistry.sol` (build and deploy with Foundry `forge`; Anvil is already used by the PITS stack) | The only new chain-side artefact |
| EVM sender | `src/pits_eval/anchoring/evm.py` (adds `web3` and `eth-account` as dependencies) | `send_calldata`, `call_register`, returns tx hash, gas used, block, latency |
| Config adapters | `src/pits_eval/anchoring/ac01.py`, `ac02.py`, `ac03.py` | Implement the four common operations; AC-01 reuses the existing calldata format |
| Verifier extensions | extend `src/pits_eval/chain_reader.py` with `verify_ac02` and `verify_ac03` | Independent verification per configuration |
| Runner | `experiments/e2_anchoring/run_e2.py`, `config.example.yaml` | Runs CT-01 to CT-10 for N documents; writes `results/e2_*.json` |

**Test parameters** (labelled as test parameters, not workload assumptions): N in {1, 10, 100}; AC-03 batch sizes in {10, 100}; BRIN's workload numbers replace them later.

**Measured on Anvil**: transactions per N documents, gas per registration and per batch (from receipts), proof size in bytes, RPC calls per verification, submit-to-receipt latency (local, not representative), pass or fail of CT-01 to CT-10.
**Not measured here**: fees in currency (derived later from gas and public fee data), Sepolia or mainnet latency, security properties (analytical).

**Build order**: (1) Merkle library with tests; (2) AC-01 adapter and runner skeleton; (3) contract and Foundry build; (4) AC-02 adapter; (5) AC-03 adapter and batcher logic (in-process, no database); (6) run E2, record results as evidence E-024 onward.

**Not needed for the minimum comparison**: PITS backend changes, Keycloak, frontend, a funded wallet, or any platform other than local EVM. Platform-specific runs follow once the configurations are validated.

## 10. Open decisions

1. `issuerRef` definition: per institution, per publisher account, or a registry-managed alias (must avoid personal data).
2. How trust parameters (contract address, owner, signer wallet) are published and by whom.
3. Where proofs and batch manifests are published for AC-03 (document package, PITS, or a public static host).
4. Whether an explorer API or indexer counts as independent for CT-05.
5. Batch size N and window T (from BRIN workload data).
6. Revocation and correction: excluded from all three for comparability; to be added later if required.
7. Keep or drop the `registeredAtBlock` mapping in AC-02 (decide after measuring).

## 11. Evidence status

AC-01 facts cite E-001 to E-023 (inspected, documented, executed). AC-02 and AC-03 are design specifications: every statement about them is analytical until the E2 experiment produces measured evidence.