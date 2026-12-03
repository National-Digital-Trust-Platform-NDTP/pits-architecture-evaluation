# Baseline audit: PITS AC-01 (Milestone 1)

Audited: DELTA-PITS/backend-for-uat, branch feat/sepolia-public-chain, commit baa56c80fe3f986857f7ce52f357ca0d79a9402d (2026-10-04).
Frontend: DELTA-PITS/frontend-for-uat, feat/sepolia-public-verification, 34f93af (inspected only for FR-01/FR-02 existence).
Date: 2026-12-02. Method: source inspection (grade B); project reports (grade C). No backend tests were executed
(the sandbox has no web3, no network and no Docker). Requirements: docs/pits-requirements.md.

## Limitation on the audited version
The deployed rehearsal at pits-ui.pangkalandata.id/sepolia/ could not be inspected. The phase-2 report says it was built from
185a03d plus later fixes; the audited commit is baa56c8 (the nonce-floor fix is cedc85d). Treat findings as about baa56c8.

## What AC-01 is
- Anchor = plain EVM transaction: signer wallet -> same wallet, value 0, calldata b"VALUE:" + SHA-256 hex (anchor_type calldata-v1).
  No contract, no event/log. (blockchain_connector.py:17-18, 271-286, 289-316)
- Hash = SHA-256 over the raw uploaded bytes (hash_engine.py:16-17; documents.py:139,219). canonicalize_text exists but is not used
  by the register/verify path.
- Registry (PostgreSQL registry_records) stores content_hash, transaction_hash (both unique), issuer_id (Keycloak sub), filename,
  content type, chain_id, anchor_type, anchor_status, anchor_wallet, block data, gas data, timestamps (registry/models.py:20-38).
- On-chain: hash, signer wallet, block timestamp. Off-chain only: filename, content type, issuer_id. No personal data is written
  on-chain by the code; filename and issuer are in the DB (also stated in the project's own limitations section).
- Publisher identity: Keycloak role "publisher" gates /register (documents.py:134). The chain proves which wallet signed, not which
  institution. One shared PITS wallet signs all anchors (technical documentation, section 16).
- Lifecycle: no revoke / replace / delete / supersede code path exists (grep of src/, B). Re-register of a failed anchor rebroadcasts
  (documents.py:141-149).
- Duplicates: content_hash is UNIQUE; a second registration of the same bytes returns the first record (already_existed) without
  re-anchoring, whoever the publisher is (documents.py:141-145).
- Failure handling: broadcast failure -> 502; insufficient funds -> 503 and nothing stored; receipt timeout -> record stays pending and
  is re-checked only on re-register or verify (no background confirmer).

## Rehearsal claims (Task 2)
| # | Claim | Result | Where |
|---|---|---|---|
| 1 | Persist as pending before waiting for receipt | PRESENT | documents.py:100-117 (submit, set ANCHOR_PENDING, db.commit), :120 wait |
| 2 | Gas = RPC estimate + 20% | PRESENT | blockchain_connector.py:23, 280-281 |
| 3 | EIP-1559 fees with gasPrice fallback | PRESENT | :253-269 (maxFee = 2 x base fee + priority; fallback gasPrice when no baseFee; fee_history fallback for priority) |
| 4 | Balance check before signing | PRESENT | :284-286 |
| 5 | Pending nonce used | PRESENT | :297 (get_transaction_count(addr, "pending")) |
| 6 | PostgreSQL advisory lock | PRESENT | nonce_lock.py:39 (pg_advisory_xact_lock); used at blockchain_connector.py:~296 |
| 7 | Temporary nonce floor per chain+wallet | PRESENT | blockchain_connector.py:44, 299-301, 312; nonce_lock.py DbNonceStore; models.py:41 (TTL 120 s) |
| 8 | Chain/anchor columns; legacy -> 31337/legacy_local | PRESENT | models.py:29-38, :8, :13; migrations/001_anchor_chain_columns.sql |
| 9 | Verify outcomes pending, transaction_not_found, chain_not_available, hash_mismatch, wallet_mismatch, anchor_failed; valid:true only if confirmed+match | PRESENT (+1 extra: invalid_anchor_payload) | documents.py:179-211 |
| 10 | Explicit migrations, no silent startup change | PRESENT with exception | main.py:62-65: startup only checks unless SCHEMA_AUTO_APPLY=true; docker/.env.example sets it true (local/CI), compose files default false |
| 11 | Test with six concurrent registrations | DIFFERENT | tests/trustmark/infra/test_blockchain_anchor.py:479 runs 6 threads at connector level (not through /register); tests/postgres_integration/test_postgres_real.py:189 is concurrent at the Postgres lock; the "6 simultaneous registers -> 6x HTTP 200" run is a live manual run in phase2-report.md (grade C). The API-level concurrency test (tests/api DUP-4) uses 2 requests. |
The audited code is not older than the report; one report-level difference (the report says deployed from 185a03d).

## Eligibility-relevant observations
- O-1 No on-chain index: no event, no registry contract. Evidence cannot be discovered from the document hash alone by log query.
- O-2 The tx hash exists only in PITS (database / API response) unless published separately. The project's own recipe obtains it from
  GET /api/v1/verify/<sha256> (technical documentation, section 17).
- O-3 Anyone can write VALUE:<hash> from any wallet; trust requires checking the sender against the known PITS wallet (documentation, sec. 16).
- O-4 Anvil: single-operator in-memory local chain; ports bound to 127.0.0.1 (docker-compose.yml:49). A reboot reset it and the 57
  production records became unverifiable (phase2-report.md, addendum). Re-anchored records carry anchor_type calldata-v1-reanchored
  and the on-chain timestamp is the re-anchoring time.
- O-5 TEST_MODE authentication bypass remains in code (main.py:143-144); off only through environment.
- O-6 tests/api/conftest.py:21-29 hard-codes a production base URL and tester credentials in a public repository.
- O-7 No rate limiting on public verify endpoints; verification depends on an RPC provider; single VPS (documentation sec. 16).
- O-8 Finality = 1 confirmation by default (BLOCKCHAIN_CONFIRMATIONS); reorg risk not modelled.

## Executed in this pass (2026-12-03, grade A)
Against the existing Sepolia anchor (tx 0xeb912fd2...ed19, block 11839743) and the deployed rehearsal endpoint:
- PITS verification by upload and by hash works without authentication; a one-byte change and an unknown hash are rejected (T1).
- Independent retrieval and validation from the tx hash through a public RPC passed in 4 of 4 runs after adding receipt retries (T2, T3, T5). The tested provider returned the receipt in only 3 of 8 calls (E-017).
- Discovery from the document hash plus wallet works only by scanning a known block window; no event or index exists (T4).
Evidence: E-017 to E-023; raw files in results/.

## Not established
Anvil/local run, the existing backend test suites, registration and Keycloak behaviour, performance, failure and recovery (E3, E4), and the deployed commit.