# Evaluation specification (M3)

Status: provisional, 2026-12-03. Chapters 1-4 stay frozen; items for the final revision are in `docs/known-fixes.md`.
Everything here is fixed before candidate scoring and before the AHP session. Nothing here is stakeholder-validated.

## 0. Status labels
- **RA**: research assumption, set by the research team with the stated justification.
- **BRIN**: research assumption that needs BRIN confirmation. Until confirmed it stays RA.
- **SV**: stakeholder-validated. No parameter has this status yet.
Changing a value function range or a scenario after the AHP session invalidates the weights; the session is then repeated.

## 1. Rules for all criteria
- **Unit of evaluation.** A candidate is scored under each applicable anchoring configuration (candidate x AC, see `config/candidates.yaml`). Ratings that do not depend on the AC (for example C-05) are made once per candidate. A candidate's rank uses its best-scoring configuration. A7 is rated on the same rubrics as a reference point and is reported next to the ranking, not in it.
- **Qualitative scale.** Each indicator gets a level L0 to L4 with values 0, 25, 50, 75, 100. Anchors for L0, L2 and L4 are in section 2. L1 and L3 mean "meets the next anchor except for one named condition" and need that condition written down.
- **Ranges.** Every rating records its unresolved conditions. Lower value: all unresolved conditions fail. Upper value: all hold. No range is widened by a fixed percentage. A rating without unresolved conditions is a point value.
- **Eligibility conditions.** Conditions attached to "Conditionally satisfied" (`data/eligibility-candidates.csv`) are deployment conditions. The base case assumes they are met; the lower bound of the affected indicator assumes they are not. A condition is counted once.
- **Aggregation.** A criterion value is the unweighted mean of its indicator values. The weakest-link alternative (minimum) is a sensitivity case (section 5).
- **Ranking use of ranges.** The ranking uses the midpoint of the score range, and the range is always shown. A preference is called definitive only if the leader's lower bound exceeds the next candidate's upper bound (`ranges_overlap` in `mcda.py`); otherwise it is reported as "not established".
- **Evidence.** Each rating cites evidence IDs from `data/evidence.csv`. A rating with no evidence record is not made.

## 2. Qualitative rubrics (C-01, C-02, C-05, C-06)
Value levels: L0 = 0, L1 = 25, L2 = 50, L3 = 75, L4 = 100. Status of all anchors: RA.

### C-01 Security and integrity (mean of S1 to S3)
| Indicator | L4 (100) | L2 (50) | L0 (0) |
|---|---|---|---|
| S1 Resistance to evidence alteration | Altering or removing a recorded anchor needs an attack on a public, economically secured consensus with no single operator able to do it | Needs collusion of a bounded, named group (for example two thirds of a validator set) with no external witness | One operator or key can alter or delete evidence undetectably |
| S2 Compromise of trust mechanisms (keys, registrar, upgrade or admin authority) | No admin or upgrade authority can change recorded evidence; a stolen publisher key can only create new anchors that a verifier rule can reject | A governance body (multisig, council, consortium) can change protocol or contract rules that affect evidence validity, under a published process | One key or party can replace evidence or change validity rules without detection |
| S3 Architecture-specific threats (forged anchors, finality or reorg failure, sequencer, bridge or orderer faults, halts) | Each documented threat has a mitigation shown executed or documented | At least one documented threat has only a procedural mitigation or none demonstrated | A documented threat is unmitigated and exploitable |

### C-02 Verification independence (mean of V1 to V4)
| Indicator | L4 (100) | L2 (50) | L0 (0) |
|---|---|---|---|
| V1 Discovery | A third party finds the evidence from the document hash alone using public infrastructure | Needs an extra published artefact (tx hash, bundle, index) | Only through the PITS operator or a consortium member |
| V2 Retrieval | Anyone reads the evidence without credentials from at least two independent providers or an own node | Through endpoints published by the operator or consortium, or credentials needed | Only the operator can retrieve |
| V3 Validation | Cryptographic validation from public protocol data and the anchor reference, with no trust in PITS | Needs consortium-published trust material, or a consortium-run service for part of the check | Validation is an operator assertion |
| V4 Long-term accessibility | Evidence stays readable and verifiable without PITS or BRIN operating, through public archives or multiple independent parties | Depends on continued consortium operation or specific mirrors | Depends on a single operator |

### C-05 Governance and sovereignty (mean of G1 to G4)
| Indicator | L4 (100) | L2 (50) | L0 (0) |
|---|---|---|---|
| G1 Institutional accountability | An accountable party is identifiable for each layer, under an enforceable agreement | Accountable only for the application layer; the platform layer is governed externally without an agreement with BRIN | No identifiable accountable party |
| G2 Distribution of operational authority | No single party, including BRIN, can halt or censor the service | A small named group can | One operator can |
| G3 Infrastructure control (dependence on external parties) | No external party can exclude BRIN, and every external service has a drop-in replacement | An external party can suspend access under a process, or replacement needs migration | A single external party can cut the service and there is no replacement |
| G4 Authority over protocol changes | BRIN, or a consortium where BRIN has a vote or veto, decides changes | An external body decides under a documented public process with notice | An external body can change rules unilaterally without a documented process |

### C-06 Integration and maintainability (mean of M1 to M4)
| Indicator | L4 (100) | L2 (50) | L0 (0) |
|---|---|---|---|
| M1 Architectural compatibility | Existing web3.py connector and tested AC clients reused by configuration only | A new adapter inside the blockchain component, nothing changed elsewhere | Changes needed in other PITS components or the stack |
| M2 Component complexity | N <= 1 additional operated component | N = 3 to 4 | N >= 7 |
| M3 Modularity (PITS-NFR-08) | The blockchain sits behind one interface; swapping platforms changes only the connector | Platform-specific logic leaks into the registry schema or verification flow | Platform logic spread across components |
| M4 Technical maintainability (PITS-NFR-11) | Mature documentation, Python-compatible tooling, contract test tooling, stable upgrade path | Documented but needs specialist skills or a non-Python SDK | Little documentation or tooling, or frequent breaking changes |

M2 rule: N counts separately deployed and monitored items beyond the PITS baseline (validator node set, read or RPC node, contract, batcher, bundle store, key vault or HSM, certificate authority, ordering service, checkpoint scheduler, log or witness service). N = 2 is L3, N = 5 to 6 is L1.

## 3. Quantitative value functions
Functions are linear between the breakpoints and saturate outside them (`value_functions.py`). Status: RA; the cost range needs BRIN confirmation.

| Indicator | Direction | Best | Worst | Justification |
|---|---|---|---|---|
| C-03 three-year TCO (base scenario, EUR) | lower is better | 5,000 | 150,000 | Best: a cost that fits an ordinary project line (about EUR 140 a month); no extra value below it. Worst: cost of the evidence layer alone is out of proportion to a PoC-to-pilot budget. High-scenario Ethereum fees at elevated gas, or at least four independently run consortium nodes, can reach this order (to be recomputed from dated fee data in M5) |
| C-04 finalisation latency (s) | lower is better | 60 | 3,600 | Best: result inside one publisher interaction, no extra value for less. Worst: one hour, beyond which registration cannot be treated as complete within a working session and the public sees a pending state too long. Ethereum finality is about 900 s (E-043) |
| C-04 availability of the evidence path (%) | higher is better | 99.9 | 99.0 | 99.0 allows about 3.7 days a year of downtime, 99.9 about 8.8 hours; a public verification service with no 24x7 operations team |
| C-04 workload headroom (capacity / peak required rate, high scenario year 3) | higher is better | 10 | 1 | At 1 the configuration has no spare capacity; 10 is ample for bursts |
| C-04 failure recovery | anchored levels | L4 | L0 | L4: single-component failure handled by a documented procedure with no data loss and no consortium coordination. L2: manual recovery within one working day, documented. L0: recovery needs an external party with no commitment |

- **C-03 cost model.** TCO = I + sum over t = 1 to 3 of (F_t + O_t), undiscounted, in EUR. I = implementation and deployment (person-days x rate, contract deployment 260,551 + 47,811 gas for AC-02 per E-024, node provisioning, security review of the contract for AC-02). F_t = fees = gas per document (E-025, E-026, E-034) x V_t x gas price x ETH/EUR rate, with L2 data fees for A2. O_t = nodes or provider plans, key custody, monitoring, maintenance effort. Fee inputs come from dated public mainnet and L2 data (M5); testnet runs inform behaviour only. Base scenario TCO drives the ranking; low and high go to section 5.
- **C-04 aggregation.** Value = unweighted mean of the four indicator values. Latency is measured at each candidate's stated finality level; A2 is rated at both its L2 confirmation and its Ethereum settlement, which gives its range.
- **Why the ranges are fixed now.** AHP asks "worst to best" trade-offs, so the weights depend on these ranges.

## 4. Workload scenarios (RA, BRIN to confirm)
V_t = institutions x documents per institution per year x (1 + growth)^(t-1). Volume grows annually at the stated rate, over a three-year horizon.

| | Institutions | Docs / institution / year | Growth / year | Year 1 | Year 2 | Year 3 | 3-year total |
|---|---|---|---|---|---|---|---|
| Low | 3 | 200 | 0% | 600 | 600 | 600 | 1,800 |
| Base | 10 | 500 | 10% | 5,000 | 5,500 | 6,050 | 16,550 |
| High | 30 | 1,500 | 25% | 45,000 | 56,250 | 70,313 | 171,563 |

- **Rationale.** Low is a pilot with a few institutions; base is a multi-institution pilot; high is wide adoption. The spread is about 10x between steps.
- **Derived loads.** Peak day = 5% of annual volume, over an 8-hour working day (RA). Peak hourly rate in year 3: low 3.75, base 37.8, high 439. Verifications per registered document: low 10, base 50, high 200 (RA, drives provider cost only).
- **Horizon.** Three years is a stated assumption, tested at 1 and 5 years.

## 5. Sensitivity parameters and ranges
Definitions (RA, fixed before scoring):
- **Plausible**: inside the ranges below.
- **Material**: changes the rank-1 candidate, or makes the leader's and runner-up's score ranges overlap.
- **Robust**: the leader is unchanged across every plausible one-at-a-time change. Reversal points are reported with the parameter value where they occur.

| Parameter | Base | Tested range |
|---|---|---|
| Criterion weight (one at a time, others rescaled) | AHP aggregate | 0.05 to 0.60 (`sensitivity.one_at_a_time`); equal weights; each respondent's own weights |
| Workload scenario | base | low, high |
| Horizon | 3 years | 1 and 5 years |
| Annual growth | per scenario | 0% to 25% |
| Gas price and ETH/EUR rate | median, trailing 12 months | 10th to 90th percentile, trailing 12 months (dated data, M5) |
| Consortium validator nodes (A4, A6) and orderers (A5) | 4 | 4 to 7 |
| Hosting, provider and maintenance cost | cost model value | -50% to +50% |
| Batch size (AC-03) | 100 | 10 to 1,000 (E-034) |
| Value-function breakpoints | section 3 | each moved by +25% and -25%, then +/-50% for cost |
| Qualitative ratings | midpoint | lower and upper bound of each range |
| Indicator aggregation | mean | minimum (weakest link) for C-01 and C-02 |
| Verifications per document | 50 | 10 to 200 |

SMAA is not used. The `one_at_a_time` function and the range overlap test are the only sensitivity tools.

## 6. AHP questionnaire
Method: Saaty 1 to 9 scale with reciprocals, six criteria, 15 pairwise comparisons per respondent; consistency ratio at most 0.10, otherwise the respondent revisits the inconsistent pairs; group weights by element-wise geometric mean (`ahp.py`). Responses go in `data/ahp_responses/` (template in `template.csv`). No responses have been collected.

**Question wording.** "Suppose each criterion could move from the worst to the best performance level in the table below. How many times more valuable is the improvement in criterion A than in criterion B? Use 1 for equal, 3 moderately, 5 strongly, 7 very strongly, 9 extremely; use 1/3, 1/5, 1/7, 1/9 if B is more valuable."

**Performance ranges shown to respondents**
| Criterion | Worst level | Best level |
|---|---|---|
| C-01 Security and integrity | One operator or key can alter or delete evidence undetectably | Altering evidence needs an attack on a public, economically secured consensus |
| C-02 Verification independence | Only the operator can find, retrieve or validate evidence | Anyone can find, retrieve and validate it from public data with no trust in PITS |
| C-03 Cost and sustainability | EUR 150,000 over three years (base workload) | EUR 5,000 over three years |
| C-04 Performance and reliability | Evidence final after 1 hour, 99.0% availability, no spare capacity, unplanned recovery | Final within 1 minute, 99.9% availability, 10x capacity, documented no-loss recovery |
| C-05 Governance and sovereignty | A single external party controls operation and rule changes | BRIN-governed, no single party can halt or censor, no external dependence |
| C-06 Integration and maintainability | Needs changes across PITS components and many new components | Existing connector reused, at most one new component, mature tooling |

**The 15 comparisons** (A vs B): C-01/C-02, C-01/C-03, C-01/C-04, C-01/C-05, C-01/C-06, C-02/C-03, C-02/C-04, C-02/C-05, C-02/C-06, C-03/C-04, C-03/C-05, C-03/C-06, C-04/C-05, C-04/C-06, C-05/C-06. Show A and B on randomised sides per respondent.

**Respondents and perspectives.** To be chosen with mas Cahyo, for example technical, governance and operations. The `perspective` field records each. Weights are not described as stakeholder-approved until respondents are named and their responses are on file.

## 7. Candidate-specific evidence collection plan
Routes: **X** existing evidence, **D** documentation or literature, **A** analytical model, **E** additional experiment (only if essential). Open question numbers refer to `docs/m2-open-questions.md`.

| Candidate | C-01 | C-02 | C-03 | C-04 | C-05 | C-06 |
|---|---|---|---|---|---|---|
| A1 Ethereum | X E-029, E-040; D E-043, E-044 | X E-022, E-031, E-038, E-020 | A gas E-025, E-026, E-034 + dated fee data | D finality E-043; A capacity | D Ethereum governance and upgrade process | X E-018, E-019, E-027, E-036 |
| A2 Base | D re-read canonical L2BEAT (Q7), E-045 to E-047 | D RPC terms E-048; confirmation levels | A as A1 + L1 data fee | D confirmation and settlement times, incidents | D Base governance after March 2026 | D E-049 |
| A3 Polygon PoS | D Q6, E-050, E-051 | D RPC terms (Q6) | A as A1 | D E-052, E-053 | D Polygon governance | D E-050 |
| A4 Besu | A collusion model (Q15), D E-054 to E-056; X E-028 | D seal and validator-set verification (Q8), E-056, E-057 | A at least four nodes (E-054), hosting (Q12) | D E-054; A availability from node count | A consortium design (Q12) | A component count, D tooling |
| A5 Fabric | D E-058, E-060, E-061 | D non-member validation (Q9) | A ordering and peer nodes, CA | D Raft and BFT docs | A consortium design (Q12) | D E-059 Gateway, A sidecar |
| A6 Hybrid | A what is anchored and interval (Q10) | D+A two-level check, E-062, E-063 | A Besu + checkpoint fees | A both layers | A consortium plus Ethereum dependence | A component count |
| A7 Reference | D RFC 9162, E-064 | D E-065 | A log, HSM, witnesses | A | D+A key custody, witnesses (Q11) | A component count |

Rules for the plan:
1. **E is last.** An experiment is run only if a rating would otherwise stay "not established" and the gap could change the ranking (Q17).
2. **Fee data is dated.** Record the date and source of every fee, price and rate. Use mainnet and L2 data for cost, not testnet.
3. **L2BEAT pages.** Re-read the canonical page for Base and Polygon PoS before any rating relies on them.
4. **Evidence IDs.** New records continue from E-066.

## 8. Assumption register
| ID | Parameter | Value | Status |
|---|---|---|---|
| AS-01 | Scenario volumes and growth | section 4 | BRIN |
| AS-02 | Peak-day share 5%, 8-hour day | section 4 | RA |
| AS-03 | Verifications per document | 10, 50, 200 | RA |
| AS-04 | Cost breakpoints EUR 5,000 and 150,000 | section 3 | BRIN |
| AS-05 | Latency 60 s and 3,600 s | section 3 | BRIN |
| AS-06 | Availability 99.0% and 99.9% | section 3 | BRIN |
| AS-07 | Headroom 1 and 10 | section 3 | RA |
| AS-08 | Qualitative anchors and mean aggregation | section 2 | RA |
| AS-09 | Component count thresholds (M2) | section 2 | RA |
| AS-10 | Scoring by candidate x AC, rank by best configuration | section 1 | RA |
| AS-11 | Midpoint for ranking, overlap rule for definitive preference | section 1 | RA |
| AS-12 | Sensitivity ranges and robustness definitions | section 5 | RA |
| AS-13 | Respondents and perspectives | section 6 | open |
