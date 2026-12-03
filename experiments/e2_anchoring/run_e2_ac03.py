"""E2 (part 2): AC-03 Merkle batch anchoring vs AC-01 and AC-02 on the SAME local Anvil chain.

Requires a running local node with unlocked dev accounts:  anvil
Uses only throwaway Anvil dev accounts. Never point this at a real chain.
Records measured behaviour and receipt gas only. No scoring. Raw output: results/e2_ac03_<UTC>.json
"""
import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from pits_eval.anchoring import merkle_anchor as ma  # noqa: E402
from pits_eval.anchoring import registry_client as rc  # noqa: E402
from pits_eval.chain_reader import JsonRpc, sha256_bytes  # noqa: E402

ISSUER_REF = sha256_bytes(b"issuer:test-institution")   # same test value as the AC-02 run


def rec(check, status, detail="", **data):
    return {"check": check, "status": status, "detail": detail, **data}


def ok_if(condition):
    return "PASS" if condition else "FAIL"


def sample_indices(n):
    return sorted(set(range(0, n, max(1, n // 20))) | {n - 1})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rpc-url", default="http://127.0.0.1:8545")
    parser.add_argument("--artifact", default=str(ROOT / "contracts/out/PitsRegistry.sol/PitsRegistry.json"))
    parser.add_argument("--sizes", default="1,2,10,100,1000", help="batch sizes to anchor (one transaction each)")
    parser.add_argument("--skip-ac02", action="store_true", help="do not deploy the AC-02 contract for same-run gas")
    args = parser.parse_args()
    sizes = [int(s) for s in args.sizes.split(",")]
    primary = 10 if 10 in sizes else sizes[len(sizes) // 2]

    rpc = JsonRpc(args.rpc_url)
    chain_id = int(rpc.call("eth_chainId"), 16)
    accounts = [a.lower() for a in rpc.call("eth_accounts")]
    if len(accounts) < 3:
        raise SystemExit("need at least 3 unlocked accounts (start a local Anvil node)")
    owner, publisher, attacker = accounts[:3]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    results, fresh = [], (lambda: JsonRpc(args.rpc_url))

    # ---- same-run baselines: AC-01 and (optionally) AC-02 on this chain ------------------------------
    h0 = sha256_bytes(f"E2 AC-03 baseline {stamp}".encode())
    ac01 = rc.send_transaction(rpc, {"from": publisher, "to": publisher, "value": "0x0",
                                     "data": "0x" + (b"VALUE:" + h0.encode()).hex()})
    baselines = {"AC-01 calldata anchor (per document)": [ac01.gas_used]}
    if not args.skip_ac02:
        bytecode = json.loads(Path(args.artifact).read_text())["bytecode"]["object"]
        contract, deploy = rc.deploy_registry(rpc, owner, bytecode)
        rc.set_registrar(rpc, owner, contract, publisher, True)
        baselines["AC-02 register (per document)"] = [
            rc.register(rpc, publisher, contract, sha256_bytes(f"E2 AC-03 ac02 {i} {stamp}".encode()), ISSUER_REF).gas_used
            for i in range(5)]
        baselines["AC-02 deploy (one-off)"] = [deploy.gas_used]
    results.append(rec("BASE same-run AC-01 / AC-02 gas collected", ok_if(ac01.ok)))

    # ---- anchor one batch per size; verify a sample of documents per batch ---------------------------
    sweep, primary_ctx = [], None
    for size in sizes:
        docs = [f"E2 AC-03 doc {size}-{i} {stamp}".encode() for i in range(size)]
        batch = ma.build_batch([(sha256_bytes(d), ISSUER_REF) for d in docs])
        tx = ma.anchor_root(rpc, publisher, batch["root"])
        bundles = ma.make_bundles(batch, tx, publisher, chain_id)
        picked = sample_indices(size)
        verdicts, requests = [], []
        for i in picked:
            v = ma.verify_bundle(fresh(), docs[i], bundles[i], publisher, chain_id)
            verdicts.append(v["valid"])
            requests.append(v["rpc_requests"])
        sweep.append({"batch_size": size, "anchor_ok": tx.ok, "anchor_gas": tx.gas_used,
                      "gas_per_document": round(tx.gas_used / size, 1), "tree_depth": len(batch["levels"]) - 1,
                      "max_proof_steps": max(len(b["proof"]) for b in bundles),
                      "max_bundle_json_bytes": max(len(json.dumps(b)) for b in bundles),
                      "verified": f"{sum(verdicts)}/{len(verdicts)}", "mean_verify_rpc_requests": round(statistics.mean(requests), 1)})
        if size == primary:
            primary_ctx = (docs, batch, tx, bundles)
    results.append(rec("SWEEP anchored one batch per size and verified a sample of documents",
                       ok_if(all(s["anchor_ok"] and s["verified"].split("/")[0] == s["verified"].split("/")[1] for s in sweep)),
                       ", ".join(f"{s['batch_size']}:{s['verified']}" for s in sweep)))

    # ---- acceptance tests on the primary batch ---------------------------------------------------------
    docs, batch, tx, bundles = primary_ctx
    i = 3 if len(docs) > 3 else 0
    everything = [ma.verify_bundle(fresh(), d, b, publisher, chain_id) for d, b in zip(docs, bundles)]
    results.append(rec("CT-01 anchor batch then verify every document (AC-03)", ok_if(all(v["valid"] for v in everything)),
                       f"batch size {len(docs)}"))
    v = ma.verify_bundle(fresh(), docs[i] + b"\n", bundles[i], publisher, chain_id)
    results.append(rec("CT-02 modified document rejected", ok_if(not v["valid"]),
                       f"one byte appended; rpc_requests={v['rpc_requests']}"))
    bad = json.loads(json.dumps(bundles[i]))
    bad["proof"][0]["hash"] = "00" * 32
    v = ma.verify_bundle(fresh(), docs[i], bad, publisher, chain_id)
    results.append(rec("CT-02b tampered proof rejected", ok_if(not v["valid"])))
    forged_doc = b"forged by attacker " + stamp.encode()
    own_tree = ma.build_batch([(sha256_bytes(forged_doc), ISSUER_REF)])
    pointed = ma.make_bundles(own_tree, tx, publisher, chain_id)[0]       # attacker's tree, genuine transaction
    v = ma.verify_bundle(fresh(), forged_doc, pointed, publisher, chain_id)
    failed = [c["check"] for c in v["checks"] if c["status"] == "FAIL"]
    results.append(rec("CT-02c attacker's own tree with the genuine tx hash rejected", ok_if(not v["valid"]),
                       f"failed checks: {failed}"))
    v = ma.verify_bundle(fresh(), b"never batched " + stamp.encode(), bundles[i], publisher, chain_id)
    results.append(rec("CT-03 document not in the batch rejected (borrowed bundle)", ok_if(not v["valid"]),
                       "a document without any bundle cannot be checked at all (see CT-05)"))
    v = ma.verify_bundle(fresh(), docs[i], bundles[i], publisher, chain_id)
    results.append(rec("CT-04 independent retrieval and verification (bundle + RPC + expected wallet)", ok_if(v["valid"]),
                       f"rpc_requests={v['rpc_requests']}", rpc_requests=v["rpc_requests"]))
    scan_rpc = fresh()
    latest = int(scan_rpc.call("eth_blockNumber"), 16)
    scan = ma.scan_for_root(scan_rpc, publisher, batch["root"], 0, latest)
    results.append(rec("CT-05 discovery from the document hash", "INFO",
                       "from the document hash alone: not possible (only a root is on chain). With the bundle: 0 discovery "
                       "requests (tx hash is in the bundle). With only wallet + root: block scan 0-%d found=%s blocks=%d "
                       "rpc_requests=%d" % (latest, bool(scan["tx_hash"]), scan["blocks_scanned"], scan["rpc_requests"]),
                       root_scan=scan))
    results.append(rec("CT-06 verification without PITS API or database", "INFO",
                       "The verifier used only: RPC URL, evidence bundle, document bytes, expected wallet, expected chain id. "
                       "The bundle itself must be stored and delivered by someone (not part of this prototype).",
                       evidence_type="inspected"))
    try:
        ma.build_batch([(sha256_bytes(docs[0]), ISSUER_REF), (sha256_bytes(docs[0]), ISSUER_REF)])
        dup_refused = False
    except ValueError:
        dup_refused = True
    results.append(rec("CT-07a duplicate document inside one batch refused (off-chain control)", ok_if(dup_refused)))
    second = ma.build_batch([(sha256_bytes(docs[i]), ISSUER_REF), (sha256_bytes(b"other " + stamp.encode()), ISSUER_REF)])
    tx2 = ma.anchor_root(rpc, publisher, second["root"])
    b2 = ma.make_bundles(second, tx2, publisher, chain_id)[0]
    both = (ma.verify_bundle(fresh(), docs[i], bundles[i], publisher, chain_id)["valid"],
            ma.verify_bundle(fresh(), docs[i], b2, publisher, chain_id)["valid"])
    results.append(rec("CT-07b same document in a second batch (cross-batch duplicate)", "INFO",
                       f"chain accepted the second anchor (ok={tx2.ok}); both bundles verify: {both}. "
                       "AC-03 has no on-chain uniqueness check.", both_verify=list(both)))
    forged_batch = ma.build_batch([(sha256_bytes(forged_doc), ISSUER_REF)])
    forged_tx = ma.anchor_root(rpc, attacker, forged_batch["root"])
    forged_bundle = ma.make_bundles(forged_batch, forged_tx, attacker, chain_id)[0]
    with_wallet = ma.verify_bundle(fresh(), forged_doc, forged_bundle, publisher, chain_id)
    without_wallet = ma.verify_bundle(fresh(), forged_doc, forged_bundle, None, chain_id)
    results.append(rec("CT-08c forged anchor from a non-authorised wallet",
                       ok_if(forged_tx.ok and not with_wallet["valid"] and without_wallet["valid"]),
                       f"chain accepted the forged anchor (ok={forged_tx.ok}); verifier rejects it ONLY with the "
                       f"expected-wallet check (rejected_with_wallet={not with_wallet['valid']}, "
                       f"accepted_without_wallet={without_wallet['valid']})"))
    results.append(rec("CT-08a/b unauthorised registrar / non-owner", "INFO",
                       "Not applicable: AC-03 has no contract. Publisher authorisation exists only as the expected-wallet check."))
    results.append(rec("CT-09 pending-state handling", "SKIPPED", "deferred to the technical evaluation"))
    results.append(rec("CT-10 concurrent registrations", "SKIPPED", "deferred to the technical evaluation"))

    anchor_payload = (ma.ANCHOR_PREFIX + batch["root"].encode())
    context = {"AC-03 root anchor": {"calldata_bytes": len(anchor_payload),
                                     "intrinsic_standard": rc.intrinsic_gas_standard(anchor_payload),
                                     "intrinsic_floor_eip7623": rc.intrinsic_gas_floor_7623(anchor_payload)}}
    report = {"run_utc": datetime.now(timezone.utc).isoformat(), "chain_id": chain_id, "rpc_host": args.rpc_url,
              "baselines_gas": baselines, "sweep": sweep, "gas_context": context, "results": results}
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"e2_ac03_{stamp}.json"
    out_path.write_text(json.dumps(report, indent=2, default=str))

    print(f"\n{'CHECK':<84} STATUS")
    for r in results:
        print(f"{r['check'][:83]:<84} {r['status']}")
    print("\nSAME-RUN BASELINES, receipt gasUsed")
    for name, values in baselines.items():
        print(f"{name:<44} n={len(values)} mean={round(statistics.mean(values), 1)} min={min(values)} max={max(values)}")
    print("\nAC-03 ROOT ANCHOR: one transaction per batch")
    print(f"{'batch':>6} {'gasUsed':>9} {'gas/doc':>9} {'depth':>6} {'proof':>6} {'bundle B':>9} {'verified':>9} {'rpc/verify':>11}")
    for s in sweep:
        print(f"{s['batch_size']:>6} {s['anchor_gas']:>9} {s['gas_per_document']:>9} {s['tree_depth']:>6} "
              f"{s['max_proof_steps']:>6} {s['max_bundle_json_bytes']:>9} {s['verified']:>9} {s['mean_verify_rpc_requests']:>11}")
    c = context["AC-03 root anchor"]
    print(f"\nCalldata context: bytes={c['calldata_bytes']} standard_intrinsic={c['intrinsic_standard']} "
          f"eip7623_floor={c['intrinsic_floor_eip7623']}")
    print(f"\nraw results: {out_path}")


if __name__ == "__main__":
    main()
