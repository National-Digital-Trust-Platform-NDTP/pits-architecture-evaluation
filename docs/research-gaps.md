# Research gaps (Milestone 1)

1. Deployed commit: cannot confirm which commit runs at /sepolia/. Ask BRIN (mas Cahyo) for the deployed image tag or `git rev-parse HEAD` on the server.
2. Executed evidence: no backend test was run by this study. Run the existing suites on a local stack (not Pass 5 against production).
3. EC-04 on Sepolia: execute T2, T3, T5 (experiments/e1_baseline). Upgrades EC-02/EC-04 from documented to executed.
4. Discovery from the document alone: no on-chain index exists. T4 measures a block scan given wallet + approximate time. Open: is an explorer API or an indexer acceptable as "independent"? Needs a BRIN/research decision.
5. Trust parameters: how is the PITS wallet address published, so a third party can find it? Not defined in the code.
6. Tx-hash availability outside PITS: should the hash be printed on the document or in a QR code? Open design question for AC-02/AC-03.
7. Attribution: no binding from wallet to institution. Decide where it counts (C-02 or a separate gate).
8. Revocation and correction: no code path. Needs requirement owner confirmation.
9. Failure and concurrency: only unit/Postgres tests and one manual live run are available; E3 and E4 are needed.
10. Fees and latency on candidates: out of scope here; only the Sepolia gas figure (23,800 gas) is documented.
11. FR-03/FR-12/FR-13 and Keycloak behaviour: not run.
12. Credential hygiene: tests/api/conftest.py:28-29 has tester credentials; tell BRIN to rotate them if still valid.
13. The "6 concurrent registrations" claim is a manual run, not an API-level automated test.