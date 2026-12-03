# Candidate specifications (M2)

Status: preliminary, 2026-12-03. Chapters 1-4 stay frozen; items for the final revision are in `docs/known-fixes.md`.
Evidence IDs refer to `data/evidence.csv`: E-001 to E-042 are inspected or executed evidence (M1 and the AC experiments); E-043 to E-065 are documentary records added in M2. Eligibility results: `data/eligibility-candidates.csv`. Unresolved questions: `docs/m2-open-questions.md`.

## 0. Reading rules
- AC-01, AC-02 and AC-03 are defined in `docs/anchoring-configurations.md`. A5 and A7 have no gas or calldata, so a functional equivalent is given.
- Executed evidence (grade A) comes from a local Anvil node and the Ethereum Sepolia testnet only. For A2, A3, A4 and A6 it transfers by EVM compatibility (documented, grade C) and was not re-executed. Chapter 4 uses testnet runs for behaviour only; cost comes from dated public fee data.
- Evidence grades: A executed by this study; B inspected in source; C documented in an authoritative external source or project report, not re-run; D inferred or not verified. Alignment with Chapter 4 is pending.
- Every verifier on every candidate needs trust parameters that come from outside the evidence itself: network and chain id, the publisher identity (wallet, contract address or validator set) and an anchor reference (tx hash, evidence bundle or log checkpoint). Who publishes them is open (Q1).

## 1. Reusable mechanisms
Expected to work by EVM JSON-RPC compatibility; executed only on Anvil and Sepolia.

| Component | A1 | A2 | A3 | A4 | A5 | A6 | A7 |
|---|---|---|---|---|---|---|---|
| AC-01 calldata anchor and RPC reader (`chain_reader.py`) | yes | yes | yes | yes | no | yes (Ethereum side) | no |
| AC-02 `PitsRegistry.sol` and `registry_client.py` | yes | yes | yes | yes | equivalent to write (chaincode) | yes | no |
| AC-03 Merkle library, bundle format, bundle verifier (`merkle.py`, `merkle_anchor.py`) | yes | yes | yes | yes | library and bundle format only | yes | library and bundle format only |
| Foundry contract tests | yes | yes | yes | yes | no | yes | no |

## 2. A1 - Ethereum Mainnet
- **Network and trust.** Public layer 1, proof of stake (LMD GHOST with Casper FFG), no trusted operator. A block finalises in about 15 minutes; reverting a finalised block needs at least a third of staked ETH to be destroyed (E-043, E-044). Verifiers trust the validator majority (economic), their own node or RPC provider, and the published trust parameters.
- **Anchoring configurations.** AC-01, AC-02, AC-03.
- **Retrieval and verification.** AC-01: tx hash and expected wallet from outside PITS; executed on Sepolia 4/4 (E-020, E-023); discovery from the document hash needs a block scan or indexer (E-022). AC-02: contract address plus document hash give the record in 2 RPC requests (E-027, E-031). AC-03: evidence bundle plus expected wallet, 5 RPC requests per verification (E-036); no discovery from the document hash (E-038).
- **Infrastructure and integration.** PITS connector is chain-configurable and demonstrated on Sepolia (E-018, E-019). Funded publisher wallet and key custody; RPC provider or own node; AC-02 needs contract deployment and registrar management; AC-03 needs a batcher and bundle storage.
- **Limitations.** Fee exposure (gas in E-025, E-026, E-033; price from dated fee data in M5). About 15 minutes to finality means a pending state. Public data. Anyone can write AC-01 and AC-03 anchors, so attribution is a verifier rule (E-029, E-040).

## 3. A2 - Base
- **Network and trust.** Optimistic rollup on the OP Stack settling to Ethereum. A sequencer orders transactions; users can force inclusion through Ethereum; fault proofs exist; upgrades need the Base Coordinator Multisig and the Base Security Council (E-045). In 2026 Base decoupled from Superchain governance and activated a multiproof system (E-046). Trust: sequencer for ordering and liveness, the proof system, upgrade holders, and Ethereum for settlement.
- **Anchoring configurations.** AC-01, AC-02, AC-03 (EVM compatible, E-049).
- **Retrieval and verification.** Same as A1. Additional design choice: which confirmation level the verifier accepts (L2 block, or settled on Ethereum). Official public RPC is rate limited and not for production, so independent reads need a provider or own node (E-048).
- **Infrastructure and integration.** Funded wallet on Base, RPC provider, same contract and bundle components as A1.
- **Limitations.** Governance and proof assumptions are specific to one organisation and changed in 2026 (E-045 to E-047); not executed on Base; fees and confirmation levels untested.

## 4. A3 - Polygon PoS
- **Network and trust.** EVM-compatible proof-of-stake sidechain with its own validator set; checkpoints are settled on Ethereum when signed by at least two thirds plus one of validator stake, and Ethereum does not check state validity (E-050, E-051). L2BEAT classifies it as type Other. Upgrades: Heimdall v2 (2025-07-10) and Rio (2025-10-08) aim at seconds-level finality and no reorgs (E-052); a finality incident with 10-15 minute delays was reported (E-053). Trust: the Polygon validator set and its governance.
- **Anchoring configurations.** AC-01, AC-02, AC-03 by EVM compatibility.
- **Retrieval and verification.** Same as A1. Public RPC terms are not yet documented here (Q6).
- **Infrastructure and integration.** Funded wallet, RPC provider, same components as A1; define when a transaction counts as final.
- **Limitations.** Security does not derive from Ethereum validity proofs; finality incident history; not executed on Polygon.

## 5. A4 - Hyperledger Besu consortium
- **Network and trust.** Permissioned proof-of-authority network with QBFT: immediate finality, no forks, at least four validators, blocks need signatures from at least two thirds of validators (E-054). Node and account permissioning restrict who joins and transacts (E-055). Trust: at least two thirds of validator organisations are honest; colluding validators can rewrite history with no external witness (analytical). Consortium members are not defined yet (Q12).
- **Anchoring configurations.** AC-01, AC-02, AC-03 (EVM JSON-RPC; AC-02 is the natural fit).
- **Retrieval and verification mechanism (specified).**
  1. The consortium publishes at least two independent read-only RPC endpoints (ETH, NET and QBFT API groups; authentication and host allowlist configurable, E-057), the genesis file and the validator set history.
  2. The verifier reads the record with AC-02 (contract address plus document hash) or AC-03 (bundle plus publisher), as on A1.
  3. Optional cryptographic check: block headers carry the validator list and validator seals (E-056), so a verifier holding the validator set can check signatures. Not demonstrated for external verification.
  4. Public verification for citizens remains the PITS API.
  Independence is limited to infrastructure the consortium chooses to expose, unless outside parties may run non-validating nodes (node permissioning decides).
- **Infrastructure and integration.** At least four validator nodes operated by distinct organisations, key management, monitoring, permission lists, contract deployment; the web3.py connector is expected to be reused.
- **Limitations.** Small trust group; liveness needs two thirds of validators online; long-term history availability depends on consortium continuity; not executed on Besu.

## 6. A5 - Hyperledger Fabric consortium
- **Network and trust.** Permissioned, channel-based network. Identities come from Membership Service Providers; endorsement policies and access control lists govern writes; only channel members can access the ledger (E-061). Blocks are hash-chained and signed by ordering nodes (E-060). Ordering is Raft (crash fault tolerant) or, from v3.0, SmartBFT (E-058). Trust: member organisations and orderers; no external anchor.
- **Functional equivalents.** AC-01: none (no calldata or gas). AC-02: chaincode `Register(documentHash, issuerRef)` with key = document hash, duplicates rejected, caller restricted by MSP and endorsement policy, a chaincode event on commit; lookup by key. AC-03: batch Merkle root stored by chaincode plus the same bundle format (library reused).
- **Retrieval and verification mechanism (specified, not demonstrated).** The verifier receives an evidence package (transaction envelope or block, block header, orderer signatures) from a consortium-run read service, and checks hash chain and signatures offline against the published channel configuration (orderer organisation roots, consenter set). No source documents this as a supported path for a non-member (E-060); reading through the Fabric Gateway needs a client identity (E-059). EC-04 stays Undetermined (Q9).
- **Infrastructure and integration.** Peers, ordering nodes, certificate authorities, chaincode lifecycle, a gateway. The Gateway client API exists for Go, Node.js and Java only (E-059): the Python PITS backend needs a sidecar service or a connector rewrite. EVM contracts, Foundry tests and web3.py code are not reusable.
- **Limitations.** No anonymous public read path; heavier operations; closed membership; BFT ordering is new in v3.0 (maturity not assessed).

## 7. A6 - Hybrid Besu-Ethereum
- **Network and trust.** A4 plus periodic anchoring of a checkpoint to Ethereum Mainnet. Documented pattern: pin consortium state to Ethereum so rewrites by colluding members become detectable (E-062, E-063). Within the anchoring interval trust is the consortium's; after each checkpoint it is bounded by Ethereum.
- **What is anchored (open design choice, Q10).** (a) Besu block hash or state root every N blocks or T minutes; (b) the AC-03 Merkle root of a registry batch (23,760 gas per root on Anvil, E-033); (c) both.
- **Anchoring configurations.** AC-02 on Besu for registration; AC-01 style or AC-03 style payload on Ethereum for checkpoints.
- **Retrieval and verification.** Level 1: document evidence from Besu (as A4) or from an AC-03 bundle. Level 2: the checkpoint on Ethereum validated as in A1 (tx hash, expected wallet, 4/4 on Sepolia, E-020). AC-03 proof checking is executed on Anvil (E-036); the combined flow is not executed.
- **Infrastructure and integration.** A4 infrastructure, an Ethereum RPC and funded checkpoint wallet, a scheduler, a second connector in PITS.
- **Limitations.** Two systems to operate; the interval is a window of consortium-only trust; a forged checkpoint from another wallet is accepted by the chain, so the expected-wallet rule is required (E-029, E-040).

## 8. A7 - Non-blockchain reference (comparative only)
- **Network and trust.** Institutionally signed registry plus an append-only Merkle transparency log with signed tree heads, inclusion proofs and consistency proofs (RFC 9162 structure, E-064). Independent witnesses cosign checkpoints so a log cannot show different histories to different parties (E-065). Trust: the signing-key holder, the log operator and the witness quorum; no economic security.
- **Functional equivalents.** Registration: signature over document hash and issuer reference, appended to the log. Evidence: inclusion proof plus a cosigned checkpoint. The AC-03 Merkle library and bundle format are reusable.
- **Retrieval and verification.** Verifier needs the published public key, the log checkpoints (mirrored or tile-published), and witness keys; checks signature, inclusion proof, witness quorum, and consistency over time. No blockchain, no gas.
- **Infrastructure and integration.** Log service, key custody (HSM), at least several independent witnesses and mirrors.
- **Limitations.** Security is organisational; long-term accessibility depends on witnesses and mirrors; legal recognition of the signatures is a desk-research question (Q11). Outside the blockchain eligibility screening and ranking.
