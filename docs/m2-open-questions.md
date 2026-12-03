# M2 open questions

Grouped by the route that can resolve them. "Could change the recommendation" means it could change an eligibility status or the ranking; otherwise it stays a stated limitation or a condition of the recommendation.

## Existing experimental evidence (already available, only needs to be cited)
- Gas per registration and per batch for AC-01, AC-02 and AC-03, same chain: E-025, E-026, E-033, E-034, E-042.
- Independent retrieval and validation (AC-01 on Sepolia; AC-02 and AC-03 on Anvil): E-020, E-023, E-027, E-036.
- Attribution: forged anchors accepted by the chain for AC-01 and AC-03, rejected by the AC-02 contract: E-029, E-040.
- Discovery from the document hash: E-022, E-031, E-038.

## Authoritative documentation and scientific literature
| # | Question | Affects | Could change the recommendation |
|---|---|---|---|
| Q6 | Polygon PoS: public RPC terms, finality in practice, current governance; re-read the canonical L2BEAT page (E-051 came from a preview page) | A3 EC-03, EC-04, C-01, C-04 | possibly |
| Q7 | Base: current L2BEAT stage and risk summary after March 2026; confirmation levels and time until settlement on Ethereum | A2 EC-02, C-01, C-04, C-05 | possibly |
| Q8 | Besu: can an external party verify QBFT header seals and transaction inclusion from published data; how is the validator set history published | A4 and A6 EC-04, C-02 | possibly |
| Q9 | Fabric: can a non-member validate orderer signatures with only block data and channel configuration; is a read path without a Fabric identity documented; maturity of v3.0 BFT; Python access path | A5 EC-04 (Undetermined), EC-07, C-06 | yes (decides A5 eligibility) |
| Q14 | PITS requirement text (FR/NFR) is not in the repo (`docs/pits-requirements.md` is empty); EC basis IDs are unverified against the PITS System Architecture document | all EC statuses | possibly |

## Analytical modelling
| # | Question | Affects | Could change the recommendation |
|---|---|---|---|
| Q2 | AC-03 batch window and latency, bundle storage and delivery model | C-02, C-04, C-06 | possibly |
| Q5 | Three-year cost: dated mainnet and L2 fee data for A1 to A3, gas units from E-025, E-026, E-033; consortium and A7 operating costs; BRIN volumes (`config/workload_scenarios.yaml` is empty) | C-03 | yes |
| Q10 | A6: what is anchored (block hash, state root or AC-03 root), interval, and the cost and trust window it implies | A6 EC-02, EC-04, C-03 | possibly |
| Q15 | A4 collusion threshold and consortium size versus trust claims | A4, A6 EC-02, C-01, C-05 | no (limitation) |

## Institutional decisions (not resolvable by research alone)
| # | Question | Affects |
|---|---|---|
| Q1 | Who publishes the trust parameters (publisher wallet, contract address, chain id, validator set) and where; how a third party obtains wallet and tx hash | EC-04, C-02 on every candidate |
| Q3 | Registrar key governance: owner key, rotation, revocation | EC-06, C-05 |
| Q4 | Evidence lifecycle (correction, revocation, supersession) is not specified in the AC definitions; see `docs/known-fixes.md` | Chapter 3 |
| Q12 | Consortium composition for A4 to A6: which institutions run validators (at least four for BFT), hosting, legal entity | EC-07, C-03, C-05 |
| Q16 | Deployed commit behind `/sepolia/`; rotation of the tester credentials in the backend's `tests/api/conftest.py` | baseline EC-06, EC-07 |

## Desk research for M5 (governance and regulation)
- Q11: A7 signing-key custody, witness operators and quorum; legal recognition of the signatures in Indonesia.
- Q13: Rules on data residency and on government use of public chains versus consortium chains in Indonesia.

## Additional experiments (only where essential to the selection decision)
- None are needed to complete the screening.
- Q17: executed behaviour on Base, Polygon PoS or Besu (for example AC-02 on a testnet) is optional. Run it only if Chapter 4 requires executed behaviour per platform or if Q8 stays inconclusive after analysis.

## M3 inputs to confirm with BRIN (research assumptions until confirmed)
- Q18: Expected institutions, documents per institution per year and growth (`config/workload_scenarios.yaml`).
- Q19: Acceptable three-year budget range for the evidence layer (EUR 5,000 and 150,000 assumed).
- Q20: Acceptable registration finality delay and availability target (60 s to 1 hour; 99.0% to 99.9% assumed).
- Q21: AHP respondents and perspectives; none chosen yet.
- Q14 update: the requirement IDs exist in `docs/pits-requirements.md`; the version and the check against the PITS System Architecture document remain open.

## Status after M5
- Q5: cost modelled in `docs/economic-governance-evaluation.md` from dated fees (E-085 to E-092), measured gas and estimated effort; BRIN volumes (Q18), effort and node estimates still to be confirmed.
- Q10: A6 checkpoints modelled at 52 and 365 per year on Ethereum; the choice of what is anchored remains a decision.
- Q11: A7 witnesses, signing keys and PSrE use remain open (L-05).
- Q13: desk research done (E-099 to E-108); the answers below are institutional decisions for BRIN legal counsel.
- Q22: Does the GR 71/2019 localisation rule cover a hash or transaction on a foreign public ledger? (L-03)
- Q23: Is a SHA-256 hash of a document containing personal data personal data, and is publishing it on a public chain a cross-border transfer? (L-10, L-11)
- Q24: May BRIN buy and hold ETH or POL for gas fees? (L-07)
- Q25: Do SPBE and Pusat Data Nasional rules apply to hosting PITS nodes? (L-08)
- Q26: Does the source-code confidentiality rule for public operators conflict with publishing PITS code? (L-13)
- Q21 after M6: no AHP responses within the study period; M6 uses equal weights as a labelled reference. Genuine responses go in `data/ahp_responses/` and `uv run python -m pits_eval.ahp_loader` then `uv run python -m pits_eval.analysis --ahp`.
