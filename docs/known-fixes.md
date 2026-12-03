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
