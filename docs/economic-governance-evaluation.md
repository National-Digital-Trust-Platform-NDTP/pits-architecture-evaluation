# M5: economic, governance and regulatory evaluation

Status: provisional. Single analyst. Evidence E-084 to E-109. Chapters 1 to 4 are not changed. No weights and no ranking are applied here.

## 1. Rules and value classes

- C-03 is the three-year total cost of ownership (TCO) of the evidence layer, in EUR, nominal, undiscounted, mapped with the M3 value function (lower is better, best 5,000, worst 150,000, linear).
- C-05 is the mean of four indicators (G1 institutional accountability, G2 distribution of operational authority, G3 infrastructure control, G4 authority over protocol changes), each rated L0 to L4 (0, 25, 50, 75, 100) with a low and a high rating from unresolved conditions.
- Value classes: measured (executed here: gas units), sourced (dated external source: fees, prices, FX, salaries), estimated (derived or analyst judgement: effort, node counts), assumed (no source: working days, overhead factor, window W, plan choice). Each parameter in `config/economic_assumptions.yaml` carries its class and evidence id.
- Scope: the evidence layer only. The PITS application stack and key custody are identical for all candidates and are excluded; including them shifts every TCO by the same amount.
- Levels low, base and high set all parameters together. They bound the TCO; they are not probabilities. The separate level `base_eu_labour` uses base parameters with Dutch labour cost (E-094) and is a sensitivity, not part of the envelope.
- Workload scenarios are used as fixed in M3 (low 3 x 200, base 10 x 500 growth 0.10, high 30 x 1,500 growth 0.25).

## 2. Fee data (sourced)

| Item | Low | Base | High | Evidence |
|---|---|---|---|---|
| Ethereum gas price, gwei | 0.703 (Etherscan snapshot) | 3.8 (mean of 2025 Jan to Nov monthly means) | 21.6 (mean of 2024 monthly means) | E-085, E-086 |
| ETH in EUR | 1,490 | 1,490 | 3,565 | E-087 |
| Base, USD per 21,000-gas transaction | 0.0003 | 0.0011 | 0.0034 | E-088 |
| Polygon gas price, gwei | 30 | 42 | 1,451 | E-089 |
| POL in USD | 0.075 | 0.075 | 0.52 | E-090 |

Gas units are measured: AC-01 23,800; AC-02 register 48,620 and deployment 308,362; AC-03 root 23,760 per batch (E-024 to E-026, E-033, E-034). Consortium chains and A7 have no per-transaction fee (gas price 0 is assumed, U-14). Fees move by a factor of about 18 between two Etherscan snapshots (E-086), so the Ethereum fee level is the largest uncertainty in C-03 for A1.

## 3. Cost model and assumptions

TCO = implementation + one-off fees + 3 x (hosting + RPC + maintenance) + fees by year. Fees follow the anchoring pattern: AC-01 one transaction per document; AC-02 one registry call per document plus one-off deployment; AC-03 min(365 / W, documents) roots per year with W = 7, 1, 1 days (low, base, high; U-24); A6 anchors checkpoints on Ethereum (52 or 365 per year, Q10) independent of document volume. Hosting uses BRIN-operated nodes only (A4 4/4/7, A5 4/6/9, A6 4/4/7, A7 1/2/3; four validators at base and four to seven in the range, as fixed in M3 section 5), AWS Jakarta list prices (E-091) and an overhead factor of 1.0/1.25/1.5 (assumed). Labour uses Indonesian pay (E-093) at about 30, 57 and 80 EUR per person-day. Effort in person-days is estimated from the component counts behind the M4 C-06 ratings (E-095) and must be replaced by BRIN estimates.

## 4. Results

TCO in thousand EUR, base workload scenario:

| Configuration | Low | Base | High | Base, EU labour | C-03 value (low to high, base) | C-05 value |
|---|---|---|---|---|---|---|
| A1/AC-01 | 0.8 | 5.0 | 35.1 | 11.5 | 79 to 100, 100 | 44 to 69 |
| A1/AC-02 | 1.9 | 9.7 | 72.3 | 29.2 | 54 to 100, 97 | 44 to 69 |
| A1/AC-03 | 1.8 | 8.0 | 17.3 | 39.3 | 92 to 100, 98 | 44 to 69 |
| A2/AC-01 | 0.5 | 3.3 | 5.7 | 12.7 | 100 to 100, 100 | 6 to 44 |
| A2/AC-02 | 1.2 | 5.6 | 11.4 | 28.1 | 96 to 100, 100 | 6 to 44 |
| A2/AC-03 | 2.0 | 8.4 | 16.2 | 42.6 | 92 to 100, 98 | 6 to 44 |
| A3/AC-01 | 0.5 | 3.3 | 6.0 | 12.7 | 99 to 100, 100 | 19 to 50 |
| A3/AC-02 | 1.2 | 5.6 | 11.8 | 28.1 | 95 to 100, 100 | 19 to 50 |
| A3/AC-03 | 2.0 | 8.4 | 16.2 | 42.6 | 92 to 100, 98 | 19 to 50 |
| A4/AC-01 | 13.8 | 27.1 | 85.7 | 98.8 | 44 to 94, 85 | 50 to 100 |
| A4/AC-02 | 14.5 | 29.4 | 91.3 | 114.1 | 40 to 93, 83 | 50 to 100 |
| A4/AC-03 | 15.3 | 32.3 | 96.3 | 128.7 | 37 to 93, 81 | 50 to 100 |
| A5/AC-02eq | 16.9 | 43.6 | 122.4 | 167.4 | 19 to 92, 73 | 50 to 94 |
| A5/AC-03eq | 17.7 | 46.4 | 127.3 | 182.0 | 16 to 91, 71 | 50 to 94 |
| A6/AC-02+AC-01 | 15.7 | 33.0 | 102.2 | 137.3 | 33 to 93, 81 | 44 to 94 |
| A6/AC-02+AC-03 | 16.5 | 35.9 | 107.1 | 151.9 | 30 to 92, 79 | 44 to 94 |
| A7/eq | 5.2 | 16.1 | 44.5 | 66.7 | 73 to 100, 92 | 62 to 94 |

Base fee and cost level across the three workload scenarios (thousand EUR):

| Configuration | Low workload | Base workload | High workload |
|---|---|---|---|
| A1/AC-01 | 1.4 | 5.0 | 26.1 |
| A1/AC-02 | 3.9 | 9.7 | 52.7 |
| A1/AC-03 | 6.4 | 8.0 | 8.0 |
| A2/AC-01 | 1.7 | 3.3 | 3.5 |
| A2/AC-02 | 4.0 | 5.6 | 6.0 |
| A2/AC-03 | 6.8 | 8.4 | 8.4 |
| A3/AC-01 | 1.7 | 3.3 | 3.3 |
| A3/AC-02 | 4.0 | 5.6 | 5.6 |
| A3/AC-03 | 6.8 | 8.4 | 8.4 |
| A4/AC-01 | 27.1 | 27.1 | 27.1 |
| A4/AC-02 | 29.4 | 29.4 | 29.4 |
| A4/AC-03 | 32.3 | 32.3 | 32.3 |
| A5/AC-02eq | 43.6 | 43.6 | 43.6 |
| A5/AC-03eq | 46.4 | 46.4 | 46.4 |
| A6/AC-02+AC-01 | 33.0 | 33.0 | 33.0 |
| A6/AC-02+AC-03 | 35.9 | 35.9 | 35.9 |
| A7/eq | 16.1 | 16.1 | 16.1 |

Reading:
- At base values the public chains cost about 3 to 10 thousand EUR, A7 about 16, A4 27 to 32, A6 33 to 36 and A5 44 to 46.
- Workload matters only for per-transaction anchoring on Ethereum: A1/AC-02 rises from 3.9 to 52.7 thousand EUR between the low and high workload at base fees. AC-03 caps this (A1/AC-03 fees about 149 EUR over three years at base level).
- Base and Polygon fees are negligible next to labour (E-098).
- Consortium and A7 TCO does not depend on workload; it depends on node counts, labour rate and who operates the other nodes (Q12).
- With Dutch labour cost the consortium and A7 candidates rise by a factor of 3 to 5 and the public chains by 2 to 5, so labour assumptions can reorder candidates; this is flagged for M6 sensitivity.
- Break-even against A4 (same anchoring, base level, base workload): Ethereum AC-02 is cheaper than Besu below about 20 gwei and AC-01 below about 42 gwei; at the high workload the break-evens are about 2.0 gwei (AC-02) and 4.0 gwei (AC-01).
- C-03 values differ little among public chains at base values; the discrimination is in the ranges, not in the base values.

## 5. C-05 governance and sovereignty

Ratings are in `config/governance_ratings.yaml` with conditions R-01 to R-10. Platform-level; the anchoring configuration does not change them.

- A4, A5, A6 and A7 rate higher on institutional control (G1, G3, G4) because BRIN or its consortium holds operations and change authority. Their ranges are wide because the outcome depends on consortium composition and legal form (R-03, Q12) or A7 witnesses and signing (R-09).
- A1, A2 and A3 rate low on G1 and G3: no agreement with BRIN, and chain and RPC access are foreign. On G4 A1 and A3 follow a documented public process with notice (M3 anchor L2; A3 lower bound 0 until its governance is verified, R-04); A2 is lowest (single sequencer, upgrade council).
- A1 has the best G2 among public chains (no single party controls inclusion).
- Governance of Base and Polygon was not verified on canonical sources (R-04, E-073).

## 6. Regulatory register

Full register in `data/regulatory-register.csv` (L-01 to L-14), with status Confirmed, Interpretation or Unresolved decision. Sources are law-firm and government pages, not the regulation texts.

Confirmed: the PDP Law applies to public agencies (L-01); GR 33/2026 takes effect 2027-01-16 and the PDP Authority was not established in the source read (L-02); public operators must process and keep data in Indonesia (L-04) and register their systems (L-06); electronic documents are admissible evidence (L-05); no blockchain-specific law exists outside crypto-assets (L-14).

Unresolved decisions, not resolvable by desk research: whether localisation covers a hash on a foreign ledger (L-03); whether a document hash is personal data (L-10) and whether publishing it is a cross-border transfer (L-11); whether a state institution may hold ETH or POL (L-07); whether SPBE and PDN rules govern node hosting (L-08); whether source-code rules conflict with open-sourcing PITS (L-13). L-03, L-07, L-10 and L-11 could exclude or condition A1 to A3 and the A6 checkpoint; BRIN legal counsel must answer them.

## 7. Eligibility

No eligibility status changes. M5 adds no evidence that satisfies or violates an exclusion criterion. L-03, L-07, L-10 and L-11 are recorded as institutional decisions that could affect EC-05 and EC-06 for A1 to A3 and A6; they are carried as conditions, not as failures.

## 8. Limitations

- Sources are mostly secondary (E-084 to E-109 grades C and D). The Etherscan snapshot date is ambiguous (E-086). ECB rates are not from the snapshot day.
- Effort, node counts, overhead, plan choice and window W are estimates or assumptions and are not confirmed by BRIN.
- Labour assumptions drive the high level.
- The C-05 ratings are provisional and single-rater; a second-rater check is outstanding.
- Article numbers in GR 71/2019 are not verified. The legal reading needs BRIN legal counsel.
- Chapters 1 to 4 are frozen; corrections go to `docs/known-fixes.md`.

## 9. Dataset for M6

`data/economic-criterion-values.csv` (config_id, scenario, c03_low, c03_base, c03_high, c05_low, c05_high; 51 rows) joins with `data/technical-criterion-values.csv`. Full cost components are in `data/economic-tco.csv` (204 rows).
