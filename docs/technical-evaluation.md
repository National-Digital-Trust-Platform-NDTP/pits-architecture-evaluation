# Technical evaluation (M4)

Status: provisional, 2026-12-03. Chapters 1-4 stay frozen. Applies `docs/evaluation-specification.md` (M3) without changing it. No MCDA, no weights, no ranking. C-03 and C-05 are M5.
Data: `config/technical_ratings.yaml` (ratings, conditions, evidence), `data/technical-criterion-values.csv` (criterion values), `data/evidence.csv` (E-066 to E-083), `data/eligibility-candidates.csv` (refined).

## 0. Rules applied
- Ratings are L0 to L4 (0, 25, 50, 75, 100) with a low and a high value. Low = unresolved conditions fail, high = they hold. Condition IDs U-01 to U-24 are listed in the YAML.
- Where a rating has a platform part and an AC part, the lower of the two counts (weakest link). A6 has two alternative routes (Besu registry, or bundle plus Ethereum checkpoint); the higher route counts. These two combination rules are the only additions to M3 and are listed in section 7.
- Criterion value = unweighted mean of indicator values. C-04 latency, availability and headroom use the M3 value functions (60 s to 3,600 s; 99.0% to 99.9%; capacity ratio 1 to 10).
- Evidence classes: **executed** = grade A (Anvil, Sepolia only); **documented** = grade C (authoritative documentation, project status pages, papers, press with a primary statement); **inferred** = grade D. Executed AC results are not re-run on Base, Polygon, Besu or Fabric; they transfer to EVM platforms by compatibility only.
- One rater. Ratings follow the M3 anchors; a second-rater check of at least 10% of ratings is recommended before M6.

## 1. Consolidated AC-01, AC-02 and AC-03 results
All on one local Anvil chain unless stated. AC-01 was also run on Sepolia.

| Item | AC-01 | AC-02 | AC-03 |
|---|---|---|---|
| Gas per anchor | 23,800 (E-026, E-042) | mean 48,620, range 48,609-48,621 (E-025) | 23,760 per batch; 23.8 per document at 1,000 (E-033, E-034) |
| One-off cost | none | 260,551 deploy + 47,811 setRegistrar (E-024) | none |
| Evidence artefact | tx hash | contract address + document hash | bundle, 483-1,475 bytes (E-035) |
| Independent verification | 4/4 on Sepolia (E-020, E-023); 20/20 on Anvil (E-030) | 2 RPC requests (E-027, E-031) | 5 RPC requests (E-036) |
| Discovery from document hash | block scan, 81-block window (E-022) | 2 requests (E-031) | not possible (E-038) |
| Unauthorised or forged anchor | accepted by chain, rejected by expected-wallet check (E-029) | rejected by contract (E-028) | accepted, rejected by wallet check (E-040) |
| Duplicates | accepted by chain | rejected (E-028) | cross-batch duplicates accepted (E-039) |
| Not executed | CT-09, CT-10 | CT-09, CT-10 (E-032) | CT-09, CT-10 (E-041) |

Analytical additions (E-082, E-083). At the M3 year-3 scenario volumes a 100-document batch takes 1,460 h (low), 145 h (base) and 12.5 h (high) to fill. AC-03 therefore needs a time window W, and its latency is W plus platform finality (U-24). At the base volume, a daily window gives about 17 documents per batch, roughly 1,430 gas per document (M5 input).

## 2. Evidence base per candidate
| Candidate | Executed | Documented in M2 and M4 | Main gaps |
|---|---|---|---|
| A1 Ethereum | AC-01 Sepolia; AC-02, AC-03 Anvil | finality, governance, incidents, capacity (E-043, E-044, E-066 to E-068) | mainnet fees (M5); connector concurrency |
| A2 Base | none (EVM transfer) | finality tiers, outages, proof and upgrade governance (E-045 to E-049, E-069 to E-072) | canonical L2BEAT page not retrievable (E-073); current council |
| A3 Polygon PoS | none (EVM transfer) | finality, incidents, block time (E-050 to E-053, E-074, E-075) | validator concentration; RPC terms |
| A4 Besu | none (EVM transfer) | QBFT, permissioning, headers (E-054 to E-057, E-076, E-077) | external seal verification; consortium design |
| A5 Fabric | none | ordering, ACLs, validation, Gateway (E-058 to E-061, E-078 to E-081) | non-member verification; Python client |
| A6 Hybrid | components only (AC-03 proofs, wallet check) | pinning pattern (E-062, E-063) | what is anchored and how often |
| A7 Reference | AC-03 Merkle library reusable | RFC 9162, witness cosigning (E-064, E-065) | witnesses, mirrors, key custody |

## 3. Platform-level indicator ratings (levels low-high; CSV has the AC-dependent parts)
| Indicator | A1 | A2 | A3 | A4 | A5 | A6 | A7 |
|---|---|---|---|---|---|---|---|
| S1 alteration resistance | 4-4 | 2-3 | 2-3 | 0-2 | 0-2 | 0-3 | 0-2 |
| S2 trust mechanisms | 3-4 | 1-2 | 1-2 | 1-2 | 1-2 | 1-3 | 0-3 |
| S3 threats, platform part | 3-4 | 2-3 | 2-3 | 2-3 | 1-3 | 2-3 | 1-3 |
| V2 retrieval | 4-4 | 3-4 | 3-4 | 0-2 | 0-2 | 2-4 | 0-2 |
| V4 long-term access, platform part | 3-4 | 3-4 | 2-3 | 1-3 | 1-2 | route | 0-3 |
| Failure recovery | 2-4 | 1-3 | 1-3 | 1-2 | 1-2 | 1-2 | 2-3 |
| M4 maintainability | 3-4 | 2-4 | 2-4 | 2-3 | 1-2 | 2-3 | 1-2 |
| Latency value (AC-01/02) | 76 | 68-100 | 76-100 | 100 | 100 | 0-100 | 0-100 |
| Headroom value (AC-01/02) | 0-100 | 34-100 | 41-100 | 7-100 | 34-100 | 7-100 | 0-100 |
| Availability value | 0-100 | 0-100 | 0-100 | 0-100 | 0-100 | 0-100 | 0-100 |

## 4. What the ratings show (no ordering implied)
- **C-01.** Ethereum is highest and narrowest (A1/AC-02 83-100). Base and Polygon sit at 42-67 because proof-system, council and validator-set assumptions apply (E-045, E-051, E-071). The consortium candidates are wide (A4 25-58) because the collusion bound depends on whether at least four independent organisations operate validators (U-06).
- **C-02.** Public-chain ranges are 50-94. They are capped at the low end by discovery (U-01, U-22). The consortium candidates are wider and lower because read access is a consortium decision (U-08, U-23).
- **C-04.** Latency is unremarkable for every candidate except Ethereum (about 15 min, E-043) and Base's settled level (about 20 min, E-069). Availability is not established for any candidate (U-15). Headroom is not binding on any public chain; its lower bound reflects unexecuted connector concurrency (U-13).
- **C-06.** AC-01 on EVM chains scores 88-100 except Besu. Each step to AC-02 and AC-03 costs points (contract, then batcher and bundle store; E-035). Fabric and the hybrid score lowest (component counts, Go/Node/Java clients, E-080).
- **AC-03.** It is cheaper per document at scale (E-034) but loses on discovery, long-term access, integration and latency. Its value depends on W (Q2).
- **Incident records.** Base had about 2 h and about 38 min halts in June 2026 (E-070). Polygon had finalisation halts of about 1 h in 2025 and 2026 (E-074). Ethereum had finality delays of 20 and 51 min in 2023 (E-066). None altered recorded evidence in the sources read; they affect availability and the pending state.

## 5. Eligibility updates
No status changes: 17 Satisfied, 24 Conditionally satisfied, 1 Undetermined remain. Justifications and evidence IDs were refined for A1 EC-02, A2 EC-02 and EC-04, A3 EC-02 and EC-04, A4 EC-04, A5 EC-02, EC-03, EC-04 and EC-07. Reasons:
- **A5 EC-04 stays Undetermined.** Blocks are orderer-signed and Fabric's code has a block-signature verifier that takes a channel configuration (E-079), but no source documents a non-member path, and block events default to channel Readers (E-078). The question is narrowed to one: can the consortium publish block exports plus channel configuration for offline checking?
- **A4 EC-04 stays Conditionally satisfied.** Seals and validator lists are documented (E-076, E-077); outside verification is still inference.
- **A2 and A3** stay Conditionally satisfied: incidents affect availability, not recorded evidence, and governance details are unverified (E-073).

## 6. Conditions that matter most (decisive and resolvable)
| Condition | Route | Could change selection |
|---|---|---|
| U-08 Fabric non-member verification (Q9) | documentation: Fabric channel-config and block-verification sources | yes (A5 eligibility) |
| U-06, U-23 consortium composition and read access (Q12, Q8) | institutional decision + documentation | yes (A4, A5, A6 C-01, C-02) |
| U-10 and U-24 A6 anchoring design and AC-03 window (Q10, Q2) | analytical model in M5 | yes (cost, latency) |
| U-01, U-02, U-22 published trust parameters, key governance, bundle storage (Q1, Q3, Q2) | institutional decision | yes (C-02 on every candidate) |
| U-04, U-05 Base and Polygon governance (Q7, Q6) | manual read of canonical L2BEAT pages | possibly (C-01) |
| U-13 connector concurrency (CT-09, CT-10) | existing evidence gap | only if C-04 ranges decide the ranking |
| U-15 availability | not obtainable without operator data | no (equal across candidates at M4) |

## 7. Further experiments and additions to M3
- **No experiment is essential to complete M4.**
- **Optional (not essential): CT-10** (concurrent registrations) on the existing AC-01 and AC-02 runner, only if C-04 turns out to decide the M6 ranking. It would narrow U-13 for A1 to A4 and A6.
- **No Fabric or Besu deployment is proposed.** U-08 and U-09 are documentation questions.
- **Additions to M3.** (1) Weakest-link combination of platform part and AC part within an indicator. (2) Highest route for A6. Both follow the anchor wording; neither changes an anchor, breakpoint or aggregation rule. Confirm both.

## 8. Limitations
- Single rater; second-rater check recommended.
- Base and Polygon facts come from docs, status pages and press. Canonical L2BEAT pages could not be retrieved (E-073); E-045, E-046, E-050 and E-051 remain search-snippet level.
- Several sources are press or vendor pages (E-066, E-070, E-072, E-075); grade C reflects a primary statement behind them, not independent verification.
- No measurement on Base, Polygon, Besu or Fabric; latency and headroom for A4 and A5 are design-parameter readings (U-14).
- Availability is carried as 0-100 for every candidate (U-15). A6 and A7 latency is 0-100 because the checkpoint interval and the log cadence are undecided.
