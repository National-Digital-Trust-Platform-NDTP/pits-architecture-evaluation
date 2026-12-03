# Known fixes to the research document (apply in one pass later)

Chapters 1-4 are frozen except for these items.

## Chapters 2-3
- Define the anchoring configurations (AC-01 individual calldata, AC-02 registry contract with events, AC-03 batched Merkle) in Chapter 3, with IDs.
- Give "evidence lifecycle" (correction, revocation, supersession) a home: eligibility criterion, comparative criterion or deployment condition. Add NDTP-FR-06 (a "Should") as its basis and justify any mandatory treatment.
- Add NDTP-NFR-13 (privacy) to the NDTP requirements table in 2.3, and NDTP-ORG-02, -06, -07 for C-05. Rename ORG-xx to NDTP-ORG-xx in the NDTP document.
- Prefix the IDs in the 3.4 eligibility table (PITS-FR-05, not FR-05).
- Reword A4 and A5 so they do not presuppose the EC-04 outcome; state the mechanism for independent verification.
- Cite the document that actually contains the D1-D5 domain table; add a citation for the Ecosystem Analysis in 2.3.
- Fix the table of contents (chapter 3 and 3.1 missing). Verify NDTP name expansion.
- Verify all PITS-FR/NFR IDs against the PITS System Architecture document.

## Chapter 4
- Define what the ranking uses when scores are ranges (for example the central assessed value, with the range shown).
- Define "plausible", "material" and "robust" before scoring: scenario set, size of changes, reversal rule.
- Name SMAA in 4.4.2 as the optional supplement, with sampling assumptions, or drop the Lahdelma citation.
- Add the candidate x experiment x evidence-type table to 4.3.2.
- State that cost uses dated public mainnet and L2 fee data; testnet runs inform latency and behaviour only.
- Check the equations in the document: Aw = lambda_max w and CI = (lambda_max - n)/(n - 1).
- Say the base scenario drives the main ranking; low and high go to the sensitivity analysis.
- Say value-function ranges are fixed before the AHP session.
- Say whether annual volume is constant or grows over the three years.
- Add a one-line justification of the three-year horizon (stated assumption, tested at 1 and 5 years).

## Found in M2 (apply in the final revision)
- EC-04 wording: `config/eligibility.yaml` and Section 3.4 say "independent discovery and verification". The working decision is "independent retrieval and cryptographic validation using an anchor reference"; discovery from the document alone is assessed under C-02. Update both together.
- State in 3.4 that eligibility is assessed per candidate for its best applicable anchoring configuration, naming the configuration in each justification.
- Add functional equivalents of AC-02 and AC-03 for A5 (chaincode) and A7 (signed checkpoint) in Chapter 3.
- Define the evidence grades (A to D) and say that grade C includes authoritative external documentation.
- Add to the final document that Base, Polygon PoS, Besu and the hybrid rest on EVM-compatibility transfer from Anvil and Sepolia evidence.

## Found in M3 (apply in the final revision)
- Chapter 4: state that candidates are scored per anchoring configuration and ranked by their best configuration; A7 is reported beside the ranking.
- Define the L0 to L4 value levels, the mean aggregation of indicators, the range rule (lower, upper, midpoint for ranking) and the overlap test for a definitive preference.
- List the four C-04 indicators and their aggregation (mean); the config previously held only latency and availability.
- Define plausible, material and robust as in `config/workload_scenarios.yaml`; state that SMAA is not used.
- Give the value-function breakpoints with their justification, and state that they and the scenarios are research assumptions fixed before the AHP session.
- PITS-NFR-03 asks for cross-checkable consistency, not independence; justify the mandatory EC-04 treatment on another basis (the working decision).

## Found in M5 (apply in the final revision)
- Chapter 4: state that C-03 covers the evidence layer only (application stack and key custody excluded), nominal and undiscounted, with low, base and high levels that bound the cost and are not probabilities.
- Chapter 4: state that C-05 ratings are provisional, single-rater and rule-based, and that regulatory readings are separated into confirmed, interpretation and unresolved decision (`data/regulatory-register.csv`).
- Report labour-rate sensitivity (Indonesian versus Dutch rates) beside C-03, because it reorders candidates.

## Found in M6 (apply in the final revision)
- State that the ranking set holds confirmed or conditionally eligible candidates only, reported separately; no candidate was confirmed eligible; A5 (EC-04 Undetermined) is scored but not ranked; A7 is reported beside the ranking.
- State that the reference weights are equal (1/6) and not stakeholder-validated, that the AHP exercise was not carried out within the study period, and that `src/pits_eval/ahp_loader.py` incorporates genuine responses later.
- Define the priority scenarios (named criterion 0.40, others 0.12; `config/weight_scenarios.yaml`); confirm against the M3 specification.
- Define the ranking value (midpoint of the bounds), the unit of ranking (best anchoring configuration) and the overlap test for a definitive preference.
- C-04 is evaluated against the high-scenario peak rate for all workloads, so workload sensitivity acts on C-03 only; the horizon test (1 and 5 years) applies the three-year C-03 breakpoints unchanged.
- The legal questions in `data/regulatory-register.csv` are outside the eligibility matrix and enter M6 only as contingencies (public chains excluded, consortium not formed).

## Found in the M1-M6 validation (apply in the final revision; details in `docs/m1-m6-validation.md`)
- Chapter 4: C-03 enters the ranking as the midpoint of the values at the low and high cost levels (M6 reference). M3 section 3 says the base-level TCO drives the ranking; those values are reported beside it (variant `tco_base`). The order and the leader are the same under both.
- Chapter 4: state the M4 combination rules (S3, V1, V3, V4 take the lower of platform and anchoring part; A6 takes the higher of its two routes) and that the priority share 0.40 is an M6 research assumption (M3 fixes only the 0.05 to 0.60 sweep).
- Chapter 4: G4 is applied with the M3 anchors as written (an external body under a documented public process with notice is L2). The M5 reading, which scored an open public process as L1, was withdrawn.
- Chapter 4: A4 and A6 use four validators at base and four to seven in the range, as M3 section 5 states.
- Chapter 5: by the M3 definition A1 is not robust. Reversal points: C-03 weight 0.60 (A3 leads), C-05 weight 0.60 (A4 leads), and the high cost level (A1 leads 81% of those runs). Report them with these values.
- Chapter 5: A1 + AC-01 is not separated from A1 + AC-02: the ranges overlap in every case tested; AC-02 is best under the security priority and overtakes at a C-01 weight of 0.44; under weakest-link aggregation of C-01 and C-02 AC-02 is marginally best. Report the anchoring configuration as an open decision tied to EC-06.
- Chapter 5: the M3 sensitivities that were run are weights, workload, horizon, cost levels, rating bounds, weakest link and C-03 breakpoints. Growth, operating cost, batch size, verifications per document and validator count were not run one at a time; the cost levels and workload scenarios bound them (limitation).
