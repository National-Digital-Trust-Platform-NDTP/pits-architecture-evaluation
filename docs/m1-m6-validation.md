# Validation of M1 to M6 and consolidated results

Date: 2026-12-03. Scope: repository completeness, consistency of M4 to M6 with the M3 specification, reproducibility, evidence traceability, support for the recommendation. No new method, experiment or stakeholder input was added. Chapters 1 to 4 stay frozen; changes for the final revision are in `docs/known-fixes.md`.

## 1. Result

M1 to M6 are internally consistent and reproducible. Four issues affected the validity of the conclusions and were corrected; none changes the provisional leader. **A1 (Ethereum Mainnet) stays the provisional leader, conditional on legal clearance and open eligibility conditions. The anchoring configuration (AC-01 or AC-02) is not settled by the evidence.** The reference result is still not a definitive preference under the M3 overlap rule.

## 2. Issue register

### Critical (fixed)
| ID | Issue | Fix | Effect |
|---|---|---|---|
| V-1 | A1 and A3 G4 were rated L1 and L0 to L1, but M3 anchors an external body acting under a documented public process with notice at L2 (M5 had read G4 more narrowly). | `config/governance_ratings.yaml`: A1 G4 = 2; A3 G4 = 0 to 2 (R-04 keeps the lower bound). | A1 C-05 50.0 to 56.2; A3 31.2 to 34.4; A1 reference score +1.0. |
| V-2 | M5 used 3 validators for A4 and A6 (2 to 5); M3 section 5 fixes 4 at base and 4 to 7. | `config/economic_assumptions.yaml`: A4 and A6 nodes 4 / 4 / 7. | A4 TCO 23.5 to 27.1 kEUR (AC-01); A6 29.4 to 33.0; A4 61.3 (was 62.6). Break-even against Besu: about 20 gwei (AC-02) and 42 gwei (AC-01) at base workload. |
| V-3 | The recommendation named AC-01 without testing AC-01 against AC-02 and AC-03. | Section 4 below; `src/pits_eval/robustness.py`; recommendation item 3 in `docs/mcda-evaluation.md`. | AC-01 is the working configuration, not a finding. |
| V-4 | M3 sensitivities not run in M6: weakest-link aggregation for C-01 and C-02, and C-03 breakpoint shifts. | `src/pits_eval/robustness.py`, `data/mcda-robustness.csv`. | A1 leads in every setting (88% to 93% of runs). |

### Minor (documented, no change to results)
- The priority share 0.40 is not in M3 (M3 fixes only the 0.05 to 0.60 sweep). It is a labelled M6 assumption; the sweep covers the range.
- M6 enters C-03 as the midpoint of the low and high cost levels. M3 says the base-level TCO drives the ranking. Base-level values (variant `tco_base`): A1 79.1, A3 68.8, A2 67.9, A4 63.9, A6 57.3, A7 56.0 (A5 52.0). Same order and leader.
- The M4 combination rules (lower of platform and anchoring part; higher route for A6) are M4 choices that M3 does not state. A6 never leads, so the A6 rule does not matter for the conclusion.
- M3 sensitivities not run one at a time: growth, operating cost, batch size, verifications per document, validator count 4 to 7. The workload scenarios and cost levels bound them; A1/AC-01 is the cheapest per-document option at the base workload, and batch size affects only AC-03.
- `src/pits_eval/chain_reader.py` has a whitespace slip, `digest. update(chunk)`. It runs; optional cosmetic fix.
- Etherscan snapshot date (E-086) is ambiguous; it affects only the low gas level.

### Limitations (cannot be closed in this study)
- All M4 and M5 ratings are single-rater and rule-based; no second-rater or independent validation exists. C-04 values are not recomputed by code (availability is not established for any candidate, 0 to 100).
- Weights are equal and not stakeholder-validated; no AHP session was held. Workload, cost range and effort estimates are research assumptions pending BRIN (Q18 to Q21).
- Base, Polygon, Besu and Fabric were not executed; the canonical L2BEAT pages were not read in a browser (A2 and A3 C-01 ranges carry this, U-04, U-05); some regulatory items rest on secondary sources and GR 71/2019 article numbers are not verified.
- Legal decisions L-03, L-07, L-10 and L-11 could exclude public chains. No candidate is confirmed eligible.
- C-03 covers the evidence layer only.

## 3. Checks performed
| Check | Result |
|---|---|
| Repository completeness | `docs/evaluation-specification.md`, `config/workload_scenarios.yaml` and `config/value_functions.yaml` are in the repository with real values. |
| Workload scenarios | Identical to M3 section 4 (3x200 at 0%, 10x500 at 10%, 30x1,500 at 25%; peak 439.45 per hour). |
| C-03, C-04 value functions | C-03 5,000 to 150,000 EUR as in M3; C-04 60 to 3,600 s, 99.0 to 99.9%, headroom 1 to 10 as in M3. |
| C-05 anchors | G1 to G3 consistent with the anchors; G4 corrected (V-1). A2 and A3 G4 depend on unverified governance (R-04). |
| M4 reproducibility | C-01, C-02 and C-06 for all 17 configurations recompute from `config/technical_ratings.yaml` with no mismatch (`tests/test_robustness.py`). |
| M5 and M6 reproducibility | `economic` and `analysis` rerun on a clean clone reproduce the committed CSVs (one rounding difference, 55.57 vs 55.58, in two rows). |
| Evidence traceability | `data/evidence.csv` has 109 records E-001 to E-109, 15 fields, no gaps or duplicates; every E-ID cited in configs, data and docs exists, and every record is cited. |
| Eligibility | 17 Satisfied, 24 Conditionally satisfied, 1 Undetermined (A5 EC-04). A1: EC-04, EC-06, EC-07 conditional, same status for AC-01, AC-02 and AC-03. |

## 4. A1 + AC-01 against A1 + AC-02 and A1 + AC-03
Equal weights, base workload, three years (value per criterion, midpoint):

| | C-01 | C-02 | C-03 | C-04 | C-05 | C-06 | Score |
|---|---|---|---|---|---|---|---|
| AC-01 | 83.4 | 75.0 | 89.6 | 62.8 | 56.2 | 96.9 | 77.3 [64.3, 90.3] |
| AC-02 | 91.6 | 78.2 | 76.8 | 62.8 | 56.2 | 75.0 | 73.4 [57.3, 89.6] |
| AC-03 | 83.4 | 62.5 | 95.7 | 65.8 | 56.2 | 50.0 | 68.9 [54.8, 83.0] |

- AC-01 leads AC-02 by 3.9 points and AC-03 by 8.4, but the ranges overlap: no definitive preference in any of the 63 combinations of weight set, workload and horizon.
- AC-01 is best in 54 of 63. AC-02 is best under the security priority (6 cases); AC-03 under the cost priority at high workload (3 cases).
- AC-02 overtakes AC-01 when the C-01 weight reaches 0.44 or the C-02 weight reaches 0.63. AC-03 overtakes when the C-03 weight reaches 0.65 or the C-04 weight reaches 0.79.
- Under weakest-link aggregation of C-01 and C-02, AC-02 is marginally best (66.0 against 65.5).
- AC-01 wins on cost (C-03) and maintainability (C-06); AC-02 wins on security (C-01) and independence (C-02). Eligibility does not separate them: EC-06 (writer authorisation) is better served by AC-02, which rejects unauthorised registrars on chain, while AC-01 and AC-03 rely on the verifier's expected-wallet rule.

**Supported statement:** A1 is the provisional leader. AC-01 is the working configuration because it is the current PITS and the cheapest and simplest. AC-02 is the equally supported alternative when security and verification independence dominate or EC-06 is settled by on-chain registrar governance. AC-03 is for volume and fee pressure.

## 5. Consolidated results for Chapters 5 to 7

**Reference ranking** (equal weights, non-stakeholder-validated; base workload; 3 years; midpoint and range):
| Rank | Candidate | Best configuration | Score | Range |
|---|---|---|---|---|
| 1 | A1 Ethereum Mainnet | AC-01 | 77.3 | 64.3 to 90.3 |
| 2 | A3 Polygon PoS | AC-01 | 68.7 | 55.5 to 82.0 |
| 3 | A2 Base | AC-01 | 67.9 | 53.8 to 82.0 |
| 4 | A4 Besu consortium | AC-01 | 61.3 | 41.0 to 81.6 |
| 5 | A6 Hybrid | AC-02 + AC-01 | 54.4 | 28.7 to 80.0 |
| (6) | A5 Fabric (eligibility undetermined, not ranked) | AC-02 equivalent | 49.0 | 26.1 to 71.9 |
| ref. | A7 non-blockchain | equivalent | 55.0 | 31.2 to 78.8 |

**Robustness.**
- A1 leads 92% of the 441 runs (A3 4%, A4 2%, A2 1%, A6 0%), 88% under weakest link, 88% to 93% under breakpoint shifts of -50% to +50%.
- By the M3 definition A1 is not robust. Reversal points: C-03 weight 0.60 (A3 leads), C-05 weight 0.60 (A4 leads; 0.55 with base-level C-03), and the high cost level (A1 leads 81% of those runs; 84% of the high-workload runs).
- Definitive preference: only A1 over A6 under the maintainability priority at low and base workload (2 of 21 comparisons).
- If public chains are excluded: A4 leads A6 in every weight set (margin 0.7 to 16.4). If no consortium forms: A1 leads.

**Cost (TCO over three years, base level, base workload, kEUR).** A1 5.0 (AC-01), 9.7 (AC-02), 8.0 (AC-03); A2 and A3 3.3, 5.6, 8.4; A4 27.1 to 32.3; A5 43.6 to 46.4; A6 33.0 to 35.9; A7 16.1. A1/AC-02 rises to 52.7 at the high workload. Ethereum is cheaper than Besu below about 20 gwei (AC-02) and 42 gwei (AC-01) at base workload, and below 2.0 and 4.0 gwei at the high workload.

**Provisional recommendation (Chapter 6).** A1, conditional on: legal answers on L-03, L-07, L-10 and L-11; trust parameters published outside PITS (EC-04); key governance decided (EC-06); EC-07 closed. Anchoring: AC-01 working, AC-02 alternative (section 4). Fallback: A4 with at least four independent operators. Not recommended on the evidence: A6, A5. A7 stays the reference. The result would change with the legal answers, stakeholder weights, BRIN volumes and budget, and the consortium decision.

**Chapter mapping.**
| Chapter | Sources |
|---|---|
| 5 Results | `docs/technical-evaluation.md`, `docs/economic-governance-evaluation.md`, `docs/mcda-evaluation.md`, this file; `data/mcda-equal-*.csv`, `data/mcda-robustness.csv`, `data/mcda-a1-configurations.csv` |
| 6 Recommendation | section 5 above and `docs/mcda-evaluation.md` section 7 |
| 7 Conclusion and limitations | section 2 above; `docs/known-fixes.md`; AHP reuse in `docs/mcda-evaluation.md` section 9 |

## 6. Reproduce
```
PYTHONPATH=src uv run python -m pits_eval.economic
PYTHONPATH=src uv run python -m pits_eval.analysis
PYTHONPATH=src uv run python -m pits_eval.robustness
uv run pytest -q
```
