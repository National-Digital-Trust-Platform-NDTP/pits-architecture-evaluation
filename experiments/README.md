# Experiments

Experiments are run only where existing evidence cannot resolve a material question. Each
experiment records its configuration, finality definition, measurement procedure and raw data.
Testnet runs inform latency and behaviour only; production fees come from public mainnet and
Layer 2 fee data with a stated date range.

## Planned experiments (research document, Section 4.3.2)

| ID | Experiment | Objective |
|---|---|---|
| E1 | Registration and verification | Registration success, integrity verification, modification detection |
| E2 | Independent verification | Evidence discovery and validation without exclusive reliance on PITS |
| E3 | Performance evaluation | Registration success, confirmation latency, workload handling |
| E4 | Failure and recovery | Behaviour during infrastructure or service disruptions |
| E5 | Anchoring comparison | Individual, registry-contract and batched anchoring: transactions, verification, cost |

## First priority: EC-04 test list (baseline configuration AC-01)

1. Verify a document using the existing PITS API.
2. Verify using the document and a known transaction hash only.
3. Discover the blockchain evidence from the document alone plus published trust parameters.
4. Verify when the PITS API and database are unavailable.
5. Verify the identity of the registering institution independently (attribution; decide where
   this counts: C-02 or a separate gate).

## Candidate x experiment x evidence type

To be completed: for each candidate, record whether each result is measured, documented or analytical.
