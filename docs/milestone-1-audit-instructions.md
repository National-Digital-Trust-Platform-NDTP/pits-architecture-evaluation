# Milestone 1: Technical Baseline and Eligibility Assessment (audit instructions)

## Context

PITS is a proof of concept developed with BRIN, supporting Domain 3 (Official Artifact Trust &
Verification) of the National Digital Trust Platform (NDTP). The research asks which blockchain
architecture, platform and anchoring configuration best meet PITS requirements for long-term
institutional deployment. Chapters 1-4 of the research document define the method. This milestone
starts execution.

## Objective

Establish a verified technical baseline of the existing PITS implementation and identify the
limitations relevant to blockchain selection.

## Setup and safety (read first)

- Audit the version that is deployed at https://pits-ui.pangkalandata.id/sepolia/. Identify its commit (deployment config, image tags, branch history) and record the commit hash. If the repository checked out is a different version, say so.
- The blockchain connector and registry code are in the backend repository; the frontend repository holds the interface. Audit both where relevant.
- Run tests only against a local chain (for example Anvil) with throwaway keys. Never use deployed credentials, production databases or funded wallets. If a test needs Sepolia, skip it and record why.
- Do not modify the PITS application. Write all outputs to a separate directory or repository (this one), not inside the application tree.
- Never print or store private keys, tokens or credentials.
- Read `docs/pits-requirements.md` for the exact requirement text. If it is still a placeholder, stop and report that, instead of guessing the requirements.

## Task 1: Repository audit

Inspect: blockchain connector and network configuration; registration and verification workflows; hash generation and validation; database models and evidence storage; authentication and publisher attribution; transaction signing and key management; nonce management and confirmation handling; existing tests, results and documentation.

For each finding record: file and line numbers; observed behaviour; evidence type (inspected or executed); evidence grade (A-D); architectural implication; limitations or open questions.

## Task 2: Verify the rehearsal claims

For each claim in the PITS Public Blockchain Rehearsal report, report PRESENT, ABSENT or DIFFERENT, with file and line:

1. Transactions are stored with status `pending` and committed to PostgreSQL before waiting for the receipt (persist-before-confirm).
2. Gas is estimated through the RPC with a 20% buffer.
3. EIP-1559 fees (maxFeePerGas, maxPriorityFeePerGas) are computed dynamically, with a gasPrice fallback.
4. The wallet balance is checked against the estimated maximum cost before signing.
5. The pending nonce is used, not the latest confirmed nonce.
6. Submission is serialised with a PostgreSQL advisory lock.
7. A temporary nonce floor is stored per chain and signing wallet.
8. Fields `chain_id`, `anchor_type`, `anchor_status`, `anchor_wallet`, `block_number`, `block_hash`, `gas_used`, `effective_gas_price`, `submitted_at`, `confirmed_at` exist, and legacy records map to chain 31337 with `legacy_local`.
9. Verification returns the outcomes pending, transaction_not_found, chain_not_available, hash_mismatch, wallet_mismatch, anchor_failed, and `valid: true` only for confirmed matching evidence.
10. Database migrations are explicit, not silent schema changes at startup.
11. A test with six concurrent registrations exists.

State clearly if the audited code is older than the report describes.

## Task 3: Establish the current anchoring baseline (AC-01)

Determine exactly how PITS currently: anchors document hashes; associates documents with transactions; retrieves registration evidence; validates integrity; establishes publisher identity; handles transaction failures and concurrent registrations.

Also determine:
- Whether registration evidence can be independently discovered and verified without the PITS API or PostgreSQL database. Do not assume that public transaction visibility establishes independent provenance.
- Whether the code supports correcting, revoking or replacing a registered document.
- Exactly what is written on-chain and what is stored only in the database, and whether any personal or sensitive data reaches the chain.

## Task 4: Eligibility assessment of the baseline configuration

Assess the baseline (AC-01 on Anvil and Sepolia, not any candidate platform) against EC-01 to EC-07 (see `config/eligibility.yaml`). Statuses: Satisfied, Conditionally satisfied, Not satisfied, Undetermined. Every assessment needs evidence and justification. Where evidence or requirement text is unavailable, record Undetermined.

## Deliverables (in this repository)

- `baseline-audit.md`: verified findings.
- `data/evidence.csv`: one row per finding, using the existing columns.
- `data/eligibility-baseline.csv`: fill in the existing rows.
- `research-gaps.md`: unresolved questions and proposed targeted experiments.
- Update `README.md` with the audited commit hash, environment details and reproduction steps.

## Constraints

- Do not implement alternative blockchain integrations.
- Do not assign MCDA scores or weights.
- Do not invent findings; distinguish verified findings, interpretations and proposed improvements.
- Execute existing tests where feasible and report actual outcomes.

Finish with a short summary: confirmed findings, unresolved issues, and the minimum further experiments needed to establish eligibility.
