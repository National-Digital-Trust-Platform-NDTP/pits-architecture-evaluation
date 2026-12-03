"""E2 (part 1): AC-02 registry prototype vs AC-01 calldata on the SAME local Anvil chain.

Requires a running local node with unlocked dev accounts:  anvil
Uses only throwaway Anvil dev accounts. Never point this at a real chain.
Records measured behaviour and receipt gas only. No scoring. Raw output: results/e2_ac02_<UTC>.json
"""
import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from pits_eval.anchoring import registry_client as rc  # noqa: E402
from pits_eval.chain_reader import (JsonRpc, RpcError, fetch_anchor, scan_for_anchor, sha256_bytes,  # noqa: E402
                                    validate_anchor)

ISSUER_REF = sha256_bytes(b"issuer:test-institution")   # 32-byte pseudonymous reference (test value)


def rec(check, status, detail="", **data):
    return {"check": check, "status": status, "detail": detail, **data}


def ok_if(condition):
    return "PASS" if condition else "FAIL"


def gas_stats(values):
    return {"count": len(values), "min": min(values), "mean": round(statistics.mean(values), 1), "max": max(values)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rpc-url", default="http://127.0.0.1:8545")
    parser.add_argument("--artifact", default=str(ROOT / "contracts/out/PitsRegistry.sol/PitsRegistry.json"))
    parser.add_argument("--n", type=int, default=5, help="documents registered per configuration")
    args = parser.parse_args()

    rpc = JsonRpc(args.rpc_url)
    chain_id = int(rpc.call("eth_chainId"), 16)
    accounts = [a.lower() for a in rpc.call("eth_accounts")]
    if len(accounts) < 3:
        raise SystemExit("need at least 3 unlocked accounts (start a local Anvil node)")
    owner, registrar, attacker = accounts[:3]
    bytecode = json.loads(Path(args.artifact).read_text())["bytecode"]["object"]

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    docs = [f"E2 test document {i} {stamp}".encode() for i in range(args.n)]
    results, gas = [], {}

    # ---- setup (one-off) ---------------------------------------------------------------------
    contract, deploy = rc.deploy_registry(rpc, owner, bytecode)
    auth = rc.set_registrar(rpc, owner, contract, registrar, True)
    gas["AC-02 deploy (one-off)"] = [deploy.gas_used]
    gas["AC-02 setRegistrar (one-off)"] = [auth.gas_used]
    results.append(rec("SETUP deployed PitsRegistry and authorised registrar", ok_if(deploy.ok and auth.ok),
                       f"contract={contract} chain_id={chain_id}"))

    # ---- registrations: AC-02 and AC-01 on the same chain, same documents ------------------------
    ac02_tx, ac01_tx = [], []
    for doc in docs:
        h = sha256_bytes(doc)
        r2 = rc.register(rpc, registrar, contract, h, ISSUER_REF)
        ac02_tx.append(r2)
        ac01_data = "0x" + (b"VALUE:" + h.encode()).hex()
        r1 = rc.send_transaction(rpc, {"from": registrar, "to": registrar, "value": "0x0", "data": ac01_data})
        ac01_tx.append(r1)
    all_ok = all(t.ok for t in ac02_tx + ac01_tx)
    results.append(rec("REG registered N documents with AC-02 and AC-01", ok_if(all_ok), f"N={len(docs)}"))
    if not all_ok:
        raise SystemExit("a registration failed; see node output")
    gas["AC-02 register"] = [t.gas_used for t in ac02_tx]
    gas["AC-01 calldata anchor"] = [t.gas_used for t in ac01_tx]
    sample02 = bytes.fromhex(rc.register_calldata(sha256_bytes(docs[0]), ISSUER_REF)[2:])
    sample01 = b"VALUE:" + sha256_bytes(docs[0]).encode()
    gas_context = {
        "AC-01 calldata anchor": {"calldata_bytes": len(sample01),
                                  "intrinsic_standard": rc.intrinsic_gas_standard(sample01),
                                  "intrinsic_floor_eip7623": rc.intrinsic_gas_floor_7623(sample01)},
        "AC-02 register": {"calldata_bytes": len(sample02),
                           "intrinsic_standard": rc.intrinsic_gas_standard(sample02),
                           "intrinsic_floor_eip7623": rc.intrinsic_gas_floor_7623(sample02)},
    }

    # ---- acceptance tests (independent reads use a FRESH JsonRpc: RPC + contract + document only) ----
    def fresh():
        return JsonRpc(args.rpc_url)

    v = rc.verify_registration(fresh(), contract, docs[0], {registrar}, chain_id)
    results.append(rec("CT-01 register then verify (AC-02)", ok_if(v["valid"]), checks=v["checks"],
                       rpc_requests=v["rpc_requests"]))
    v = rc.verify_registration(fresh(), contract, docs[0] + b"\n", {registrar}, chain_id)
    results.append(rec("CT-02 modified document rejected", ok_if(not v["valid"] and not v["found"]),
                       "one byte appended"))
    v = rc.verify_registration(fresh(), contract, b"never registered " + stamp.encode(), {registrar}, chain_id)
    results.append(rec("CT-03 unknown document not found", ok_if(not v["valid"] and not v["found"])))

    loc_rpc = fresh()
    found = rc.locate(loc_rpc, contract, sha256_bytes(docs[0]))
    same_tx = bool(found and len(found["logs"]) == 1
                   and found["logs"][0]["transactionHash"].lower() == ac02_tx[0].tx_hash.lower())
    results.append(rec("CT-04 independent retrieval (document hash + contract address only)", ok_if(same_tx),
                       f"rpc_requests={loc_rpc.requests}"))

    scan_rpc = fresh()
    latest = int(scan_rpc.call("eth_blockNumber"), 16)
    scan = scan_for_anchor(scan_rpc, registrar, sha256_bytes(docs[0]), 0, latest)
    results.append(rec("CT-05 discovery from the document hash",
                       "INFO",
                       f"AC-02: {loc_rpc.requests} RPC requests (eth_call + eth_getLogs). "
                       f"AC-01: block scan 0-{latest} found={bool(scan.found_tx_hash)} "
                       f"blocks={scan.blocks_scanned} rpc_requests={scan.rpc_requests}",
                       ac02_rpc_requests=loc_rpc.requests, ac01_scan=scan.__dict__))
    results.append(rec("CT-06 verification without PITS API or database", "INFO",
                       "The verifier used only: RPC URL, contract address, document bytes, expected registrar. "
                       "(Prototype has no PITS component.)", evidence_type="inspected"))

    dup = rc.register(rpc, registrar, contract, sha256_bytes(docs[0]), ISSUER_REF)
    first_block = rc.registered_at_block(fresh(), contract, sha256_bytes(docs[0]))
    results.append(rec("CT-07 duplicate registration rejected",
                       ok_if(not dup.ok and dup.reverted_with is not None),
                       f"reverted_with={dup.reverted_with}; first record block {first_block} unchanged",
                       reverted_with=dup.reverted_with))

    forged = b"forged by attacker " + stamp.encode()
    forged_hash = sha256_bytes(forged)
    bad = rc.register(rpc, attacker, contract, forged_hash, ISSUER_REF)
    stored = rc.registered_at_block(fresh(), contract, forged_hash)
    results.append(rec("CT-08a unauthorised registrar rejected by the contract",
                       ok_if(not bad.ok and bad.reverted_with is not None and stored == 0),
                       f"reverted_with={bad.reverted_with}; registeredAtBlock={stored}", reverted_with=bad.reverted_with))
    grab = rc.set_registrar(rpc, attacker, contract, attacker, True)
    results.append(rec("CT-08b non-owner cannot add a registrar", ok_if(not grab.ok and grab.reverted_with is not None),
                       f"reverted_with={grab.reverted_with}", reverted_with=grab.reverted_with))
    # The same attacker writes a forged AC-01 style anchor: the chain accepts it, only the verifier's wallet check rejects it.
    forged01 = rc.send_transaction(rpc, {"from": attacker, "to": attacker, "value": "0x0",
                                         "data": "0x" + (b"VALUE:" + forged_hash.encode()).hex()})
    ev = fetch_anchor(fresh(), forged01.tx_hash)
    with_wallet = validate_anchor(ev, forged_hash, chain_id, registrar)
    without_wallet = validate_anchor(ev, forged_hash, chain_id, None)
    rejected_with = any(c["check"] == "sender_is_expected_wallet" and c["status"] == "FAIL" for c in with_wallet)
    accepted_without = all(c["status"] in ("PASS", "SKIPPED") for c in without_wallet)
    ac02_view = rc.verify_registration(fresh(), contract, forged, {registrar}, chain_id)
    results.append(rec("CT-08c forged anchor from a non-authorised wallet",
                       ok_if(rejected_with and accepted_without and not ac02_view["found"]),
                       f"AC-01 chain accepted the forged write; verifier rejects it ONLY with the expected-wallet check "
                       f"(rejected_with_wallet={rejected_with}, accepted_without_wallet={accepted_without}); "
                       f"AC-02 registry contains it: {ac02_view['found']}"))
    results.append(rec("CT-09 pending-state handling", "SKIPPED", "needs a node with mining paused; not in this prototype run"))
    results.append(rec("CT-10 concurrent registrations", "SKIPPED", "needs the nonce-handling comparison; deferred"))

    # ---- AC-01 independent validation on the same chain ---------------------------------------------------
    ac01_checks = []
    for t, doc in zip(ac01_tx, docs):
        evid = fetch_anchor(fresh(), t.tx_hash)
        checks = validate_anchor(evid, sha256_bytes(doc), chain_id, registrar)
        ac01_checks.append(all(c["status"] in ("PASS", "SKIPPED") for c in checks))
    results.append(rec("CT-04 (AC-01) independent validation of the AC-01 anchors", ok_if(all(ac01_checks)),
                       f"{sum(ac01_checks)}/{len(ac01_checks)} valid"))

    report = {"run_utc": datetime.now(timezone.utc).isoformat(), "chain_id": chain_id, "rpc_host": args.rpc_url,
              "contract": contract, "n": len(docs), "gas_used_per_tx": gas, "gas_stats": {k: gas_stats(v) for k, v in gas.items()},
              "gas_context": gas_context, "results": results}
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"e2_ac02_{stamp}.json"
    out_path.write_text(json.dumps(report, indent=2, default=str))

    print(f"\n{'CHECK':<84} STATUS")
    for r in results:
        print(f"{r['check'][:83]:<84} {r['status']}")
    print("\nRECEIPT gasUsed per transaction")
    print(f"{'transaction':<34} {'n':>3} {'min':>9} {'mean':>10} {'max':>9}")
    for name, stats in report["gas_stats"].items():
        print(f"{name:<34} {stats['count']:>3} {stats['min']:>9} {stats['mean']:>10} {stats['max']:>9}")
    print("\nCalldata context (arithmetic, for reading the numbers above)")
    for name, ctx in gas_context.items():
        print(f"{name:<34} bytes={ctx['calldata_bytes']} standard_intrinsic={ctx['intrinsic_standard']} "
              f"eip7623_floor={ctx['intrinsic_floor_eip7623']}")
    print(f"\nraw results: {out_path}")


if __name__ == "__main__":
    main()
