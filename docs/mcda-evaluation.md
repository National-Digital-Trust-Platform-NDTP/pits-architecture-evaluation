# M6: multi-attribute value analysis and provisional recommendation

Status: provisional. **Equal criterion weights (1/6 each) are a neutral reference. They are not stakeholder-validated and they are not the result of an AHP exercise.** No AHP response exists; none was invented. The loader in section 9 lets genuine responses replace the reference without repeating the study. Chapters 1 to 4 are not changed.

## 1. Method and inputs

- Value model: additive MAVT, S = sum of w_i x v_i, with `src/pits_eval/mcda.py` (`score`, `score_bounds`, `rank`, `ranges_overlap`). Values v_i come from the M3 rubrics and value functions through M4 (`data/technical-criterion-values.csv`, C-01, C-02, C-04, C-06) and M5 (`data/economic-tco.csv` through the C-03 value function; C-05 from `config/governance_ratings.yaml`). Each criterion has a lower and an upper bound from its unresolved conditions.
- Ranking value: the midpoint of the bounds (M3 rule). Score range: the score at all lower bounds to the score at all upper bounds. Two candidates have no definitive preference when their score ranges overlap.
- Unit of ranking: the candidate, scored on its best anchoring configuration (AC-01, AC-02 or AC-03, or the functional equivalent) at the weights of the run. A7 is outside the ranking.
- Reference case: equal weights, base workload scenario, three-year horizon, midpoint values.
- Sensitivity grid (441 runs): 7 weight sets x 3 workload scenarios x 3 horizons (1, 3, 5 years) x 7 value variants. Weight sets: equal, and one scenario each that prioritises security (C-01), verification independence (C-02), cost (C-03), performance (C-04), governance (C-05) or maintainability (C-06) with weight 0.40 and 0.12 for each other criterion (`config/weight_scenarios.yaml`). Value variants: midpoint; C-03 with all cost parameters at their low, base or high level; base level with Dutch labour cost; all criteria at their lower bounds; all at their upper bounds. A one-at-a-time sweep varies each weight from 0.05 to 0.60 (`sensitivity.vary_weight`).
- Data: `data/mcda-equal-*.csv`. Code: `src/pits_eval/analysis.py`, run with `uv run python -m pits_eval.analysis`.

## 2. Eligibility applied before ranking

The eligibility matrix (`data/eligibility-candidates.csv`) gives **no confirmed eligible candidate**: every candidate has at least one Conditionally satisfied or Undetermined criterion.

- Confirmed eligible: none.
- Conditionally eligible (ranked, kept separate from confirmed): A1, A2, A3, A4, A6.
- Eligibility undetermined: A5 (EC-04 Undetermined). It is scored but not ranked; the table shows where it would stand in brackets.
- A7: comparative reference only, never ranked.

The ranking therefore orders conditionally eligible candidates. It does not select a confirmed eligible candidate, and it cannot until the open conditions are resolved.

## 3. Reference result (equal weights, base workload, three years)

| Rank | Candidate | Status | Best configuration | Score (midpoint) | Score range | Open eligibility conditions |
|---|---|---|---|---|---|---|
| 1 | A1 | conditionally eligible | A1/AC-01 | 77.3 | 64.3 to 90.3 | EC-04; EC-06; EC-07 |
| 2 | A3 | conditionally eligible | A3/AC-01 | 68.7 | 55.5 to 82.0 | EC-02; EC-04; EC-06; EC-07 |
| 3 | A2 | conditionally eligible | A2/AC-01 | 67.9 | 53.8 to 82.0 | EC-02; EC-04; EC-06; EC-07 |
| 4 | A4 | conditionally eligible | A4/AC-01 | 61.3 | 41.0 to 81.6 | EC-02; EC-03; EC-04; EC-07 |
| 5 | A6 | conditionally eligible | A6/AC-02+AC-01 | 54.4 | 28.7 to 80.0 | EC-02; EC-03; EC-04; EC-06; EC-07 |
| (5) | A7 | comparative reference | A7/eq | 55.0 | 31.2 to 78.8 |  |
| (6) | A5 | eligibility undetermined | A5/AC-02eq | 49.0 | 26.1 to 71.9 | EC-02; EC-03; EC-04 (Undetermined); EC-07 |

Per-criterion values of each candidate's best configuration (midpoints):

| Candidate (best configuration) | C-01 | C-02 | C-03 | C-04 | C-05 | C-06 |
|---|---|---|---|---|---|---|
| A1 (A1/AC-01) | 83.3 | 75.0 | 89.6 | 62.8 | 56.2 | 96.9 |
| A2 (A2/AC-01) | 54.2 | 71.8 | 99.7 | 62.8 | 25.0 | 93.8 |
| A3 (A3/AC-01) | 54.2 | 65.6 | 99.7 | 64.7 | 34.4 | 93.8 |
| A4 (A4/AC-01) | 41.6 | 40.6 | 69.1 | 60.2 | 75.0 | 81.2 |
| A5 (A5/AC-02eq) | 37.5 | 31.2 | 55.4 | 63.7 | 71.9 | 34.4 |
| A6 (A6/AC-02+AC-01) | 50.0 | 56.2 | 62.8 | 47.8 | 68.8 | 40.6 |
| A7 (A7/eq) | 37.5 | 40.6 | 86.3 | 53.1 | 78.1 | 34.4 |

Reading:
- A1 leads the reference ranking by about 9 points. Its score range (64.3 to 90.3) overlaps with every other candidate, so **the reference result is not a definitive preference**.
- A1 leads on C-01 (security), C-02 (verification independence) and C-06 (maintainability); it is about 10 points below A2 and A3 on cost (C-03); it trails A4 and A7 by 19 to 22 points on C-05 (governance and sovereignty).
- C-04 barely separates the candidates (47.8 to 64.7 at midpoint).
- A4 and A6 pay for governance with lower security, independence, cost and maintainability values.

## 4. Sensitivity analyses

Overall, over the 441 runs:

| Candidate | Leader share | Top-2 share | Mean rank |
|---|---|---|---|
| A1 | 92% | 95% | 1.12 |
| A2 | 1% | 25% | 2.97 |
| A3 | 4% | 64% | 2.43 |
| A4 | 2% | 13% | 3.75 |
| A6 | 0% | 3% | 4.72 |

**Weights.** A1 leads in most weight scenarios and always when security is prioritised. The cost and governance priorities are the only ones that weaken it.

| Weight scenario (63 runs each) | Leader share |
|---|---|
| equal | A1 94%, A3 6% |
| priority_security | A1 100% |
| priority_verification_independence | A1 97%, A2 3% |
| priority_cost | A1 76%, A2 6%, A3 18% |
| priority_performance | A1 100% |
| priority_governance | A1 84%, A4 16% |
| priority_maintainability | A1 95%, A3 5% |

**Workload.** The leader is stable at low and base workload. At high workload Ethereum fee exposure on per-document anchoring lowers A1's C-03 value and A2, A3 and A4 take some runs.

| Workload (147 runs each) | Leader share |
|---|---|
| low | A1 98%, A4 2% |
| base | A1 95%, A3 3%, A4 2% |
| high | A1 84%, A2 4%, A3 10%, A4 3% |

**Horizon.** Longer horizons add fee and operating cost; the first-place share of A1 falls from 95% at one year to 90% at five years.

| Horizon in years (147 runs each) | Leader share |
|---|---|
| 1 | A1 95%, A3 2%, A4 3% |
| 3 | A1 92%, A2 1%, A3 5%, A4 2% |
| 5 | A1 90%, A2 3%, A3 5%, A4 2% |

**Cost assumptions and uncertain values.** With the cheapest cost level A1 leads every run; with the highest cost level its lead falls to 81% (A2, A3 and A4 take the rest). Dutch labour cost changes little (A1 leads 98% of those runs). At the lower bounds of all criteria A3 and A2 lead 11% of the runs; at the upper bounds A4 leads 14%.

| Value variant (63 runs each) | Leader share |
|---|---|
| mid | A1 94%, A2 2%, A3 5% |
| tco_low | A1 100% |
| tco_base | A1 98%, A3 2% |
| tco_high | A1 81%, A2 6%, A3 11%, A4 2% |
| tco_eu | A1 98%, A3 2% |
| all_lower | A1 89%, A2 2%, A3 10% |
| all_upper | A1 86%, A4 14% |

**One-at-a-time sweep (equal weights otherwise).** The leader changes only at the extremes: A3 leads when the C-03 weight reaches 0.60 (0.55 still A1), and A4 leads when the C-05 weight reaches 0.60 (0.55 still A1). No other single weight, up to 0.60, changes the leader.

**Rank stability and reversals.** Every pair of candidates reverses in at least some runs. The shares below are the share of runs with the first candidate above the second.

| Pair | Share of runs with the first above the second | Minority order |
|---|---|---|
| A1 vs A2 | 96% | 4% |
| A1 vs A3 | 95% | 5% |
| A1 vs A4 | 98% | 2% |
| A1 vs A6 | 99% | 1% |
| A2 vs A3 | 25% | 25% |
| A2 vs A4 | 85% | 15% |
| A2 vs A6 | 88% | 12% |
| A3 vs A4 | 87% | 13% |
| A3 vs A6 | 90% | 10% |
| A4 vs A6 | 95% | 5% |

A1 is above each rival in 95% to 99% of the runs. The A2 vs A3 order is the least stable: A3 is above A2 in 75% of the runs. A4 is above A6 in 95%.

**Definitive preference.** Across the equal-weight and six priority weight sets and the three workloads (21 comparisons of score ranges), only one pair has non-overlapping ranges: A1 over A6 under the maintainability priority, at low and at base workload (2 of 21). In every other case no candidate is definitively preferred.

**Configuration.** Where A1 leads (407 of 441 runs), its best configuration is AC-01 in 349 runs, AC-02 in 45 (mostly under the security priority) and AC-03 in 13. The choice of anchoring configuration is therefore a separate open decision: AC-02 gains security and independence value, AC-01 gains cost and maintainability value, and AC-03 caps fee exposure at high volume.

## 5. Contingencies from unresolved decisions

Some unresolved conditions remove a whole family of candidates (the legal register `data/regulatory-register.csv`; consortium formation, Q12). The same weights, values and rule are applied to the remaining candidates:

| Weights | If A1 to A3 are excluded | If A4 and A6 are excluded |
|---|---|---|
| equal | A4>A6 (margin 7.0) | A1>A3>A2 (margin 8.6) |
| priority_security | A4>A6 (margin 2.7) | A1>A3>A2 (margin 14.4) |
| priority_cost | A4>A6 (margin 6.8) | A1>A3>A2 (margin 3.4) |
| priority_governance | A4>A6 (margin 6.8) | A1>A3>A2 (margin 12.3) |

If the public-chain family is excluded by a legal or institutional decision (L-03, L-07, L-10 or L-11 resolved against public chains), A4 leads A6 in every weight scenario, by a margin of 0.7 to 16.4 points. If no consortium of independent operators can be formed (Q12), A1 leads and the order of A2 and A3 depends on the weights.

## 6. Trade-offs and the conditions under which each leader becomes preferable

- **A1 (Ethereum Mainnet)** is preferable in the reference case and in 92% of the runs. It trades governance (C-05 about 56) and exposure to fee level and foreign dependency for the highest security, independence and maintainability values. It stays the leader as long as the cost weight and the governance weight each stay below about 0.60, and unless high workload meets a high fee level on per-document anchoring (AC-01 or AC-02). On the M5 TCO model Ethereum with AC-02 costs more than Besu above a gas price of about 20 gwei at the base workload and about 2.0 gwei at the high workload (AC-01: about 42 and 4.0 gwei; four Besu validators); AC-03 removes this exposure.
- **A3 (Polygon PoS)** leads when cost dominates (weight about 0.60 or more) or in high-workload runs with pessimistic fees or bounds. Its C-05 value is low (34.4; only A2 is lower, R-04), which is why it mostly stays second.
- **A2 (Base)** leads only in a few high-workload runs (pessimistic fees or bounds, or the cost and verification-independence priorities). It has the lowest C-05 value of the ranked candidates (25.0: a single sequencer and an upgrade council, R-04).
- **A4 (Besu consortium)** becomes preferable when governance weighs about 0.60 or more, when all criteria sit at their upper bounds, in the high-workload governance-priority runs, and whenever public chains are excluded. Its value depends on forming a consortium of at least four independent operators (U-06, Q12) and on a consortium-published read path (EC-03, EC-04).
- **A6 (hybrid)** never leads: it adds the Ethereum checkpoint cost and complexity to the consortium cost and does not reach A4's value on C-06 (A6 below A4 in 95% of the runs).
- **A5 (Fabric)** cannot be ranked: its EC-04 is Undetermined (non-member read and verification path). Even if resolved favourably, its midpoint score (49.0) is below A4's (61.3).
- **A7 (reference)** scores 55.0 with a wide range (31.2 to 78.8). It leads on C-05 and is cheap, but its security and independence values depend on the witness set and key custody (U-11), which are undecided.

## 7. Provisional, conditional recommendation

The evidence supports a **provisional leading candidate, not a selection**: no candidate is confirmed eligible, no score range separates A1 from its rivals in the reference case, and the weights are not stakeholder weights.

1. **Provisional leader: A1, Ethereum Mainnet.** It leads in 92% of the sensitivity runs, in the reference ranking, in 100% of the security-priority runs, and in 88% of the runs under weakest-link aggregation of C-01 and C-02 (`docs/m1-m6-validation.md`).
2. **The recommendation holds only if:** (a) BRIN legal counsel confirms that anchoring a document hash on a foreign public ledger is compatible with the GR 71/2019 localisation rule and the PDP Law (L-03, L-10, L-11), and that a state institution may buy and hold ETH for gas (L-07); (b) trust parameters are published outside PITS (EC-04, U-01); (c) key governance is decided (EC-06, U-02); (d) EC-07 is closed by existing evidence.
3. **Anchoring configuration: AC-01 and AC-02 are not separated.** At equal weights A1/AC-01 scores 77.3 and A1/AC-02 73.4 (AC-03 68.9); the ranges overlap, so a preference is not established in any of the 63 combinations of weights, workload and horizon tested. AC-01 (the current PITS) is best in 54 of 63. AC-02 is best under the security priority (6 cases), overtakes AC-01 when the C-01 weight reaches 0.44 (C-02: 0.63), and is marginally best under weakest-link aggregation (66.0 against 65.5). AC-03 is best only under the cost priority at high workload and overtakes AC-01 when the C-03 weight reaches 0.65. Use AC-01 as the working configuration; choose AC-02 if security and verification independence are weighted dominantly or if EC-06 is settled by on-chain registrar governance; choose AC-03 if volume and fees dominate.
4. **Fallback: A4, Hyperledger Besu consortium**, with AC-01, if any of the legal questions in (a) is resolved against public chains, or if BRIN weights governance and sovereignty as the dominant criterion. A4 also needs a consortium of at least four independent operators.
5. **Do not select** among A1, A2 and A3 on the current evidence alone when cost dominates the weighting at high workload; A2 and A3 are close and the ranges overlap.
6. **Not recommended on the evidence:** A6 (never leads), A5 (eligibility undetermined). A7 stays the comparative reference.
7. **Decisions that would change the result:** the legal answers in (a), the stakeholder weights (AHP), the BRIN volumes (Q18), the cost budget (Q19), and the consortium decision (Q12).

## 8. Methodological clarifications for the final revision (Chapters 1 to 4 stay frozen)

- State that the ranking set contains only confirmed or conditionally eligible candidates, that confirmed and conditional candidates are reported separately, that no candidate was confirmed eligible, and that candidates with an Undetermined criterion are scored but not ranked.
- State that A7 is reported beside the ranking.
- State that the reference weights are equal and non-stakeholder-validated, and that the AHP exercise was not carried out within the study period; list the AHP-based ranking as future work and give the loader.
- Define the priority scenarios: the named criterion has weight 0.40 and the others 0.12 (`config/weight_scenarios.yaml`). The M3 specification fixes no such scenarios; it fixes the one-at-a-time sweep from 0.05 to 0.60, which the analysis also runs. The 0.40 share is therefore a research assumption added in M6.
- Define the ranking value as the midpoint of the lower and upper bounds, the unit of ranking as the best configuration, and the overlap test.
- C-04 is evaluated against the peak rate of the high scenario for all workload scenarios, so the workload sensitivity acts on C-03 only.
- The horizon test applies the three-year C-03 breakpoints unchanged to the one- and five-year cost.
- The legal questions of `data/regulatory-register.csv` are not part of the eligibility matrix; they enter the analysis only as contingencies (section 5).

## 9. Reusing the study with genuine AHP responses

1. Put the responses in `data/ahp_responses/<name>.csv` in the template format (`respondent_id, perspective, criterion_i, criterion_j, intensity`). Use Saaty values or reciprocals such as `1/3`. Do not edit `template.csv`.
2. `uv run python -m pits_eval.ahp_loader` writes `data/ahp-weights.csv` with the weights and the consistency ratio of each respondent and the group weights (geometric mean, `ahp.py`). Respondents with CR above 0.10 are listed as needing revision and are excluded from the group weights; revise their judgements with them.
3. `uv run python -m pits_eval.analysis --ahp` repeats the whole analysis with the group weights as the reference and each accepted respondent's weights as a perspective, and writes `data/mcda-ahp-*.csv`. Eligibility, ratings, costs and value functions are not recomputed.
4. Label the result as stakeholder AHP only if the respondents are documented (Q21).

## 10. Limitations

- Equal weights imply that all six criteria matter equally; this is a convention, not a finding. The priority scenarios show how far the result depends on it.
- The M4 and M5 values are provisional, single-rater and partly estimated (effort, node counts, fee levels). The bounds carry this uncertainty; no midpoint replaces missing evidence.
- Score ranges use the same conditions for every criterion at once (all lower or all upper) and so are conservative.
- The run shares in section 4 count scenarios of a deterministic grid; they are not probabilities.
