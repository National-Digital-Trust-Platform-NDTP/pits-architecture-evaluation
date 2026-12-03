"""E1/E2 baseline experiment for AC-01 (existing PITS calldata anchoring).

T1 existing PITS verification | T2 independent retrieval by tx hash | T3 independent SHA-256 check
T4 discovery from the document alone | T5 verification without PITS API/database.
Records measured behaviour only. No scoring. Raw output: results/e1_<target>_<UTC>.json
"""
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from pits_eval import pits_client  # noqa: E402
from pits_eval.chain_reader import (AnchorNotFound, JsonRpc, RpcError, fetch_anchor, is_valid,  # noqa: E402
                                    scan_for_anchor, sha256_bytes, validate_anchor)

HERE = Path(__file__).resolve().parent


def rec(check, status, detail="", **data):
    return {"check": check, "status": status, "detail": detail, **data}


def t1_existing_verification(cfg, content, filename, doc_hash):
    base, out = cfg.get("pits_api_base"), []
    if not base:
        return [rec("T1", "SKIPPED", "pits_api_base not configured")]
    r = pits_client.verify_by_file(base, filename, content)
    out.append(_api_check("T1.1 verify by upload (original file)", r, expect_valid=True))
    r2 = pits_client.verify_by_hash(base, doc_hash)
    out.append(_api_check("T1.2 verify by SHA-256", r2, expect_valid=True))
    r3 = pits_client.verify_by_file(base, filename, content + b"\n")
    out.append(_api_check("T1.3 tampered file (one byte appended)", r3, expect_valid=False))
    r4 = pits_client.verify_by_hash(base, sha256_bytes(b"unregistered-" + str(time.time()).encode()))
    out.append(_api_check("T1.4 unknown hash", r4, expect_valid=False))
    reported = ((r["json"] or {}).get("anchor") or {}).get("transaction_hash")
    out.append(rec("T1.5 PITS-reported tx hash equals configured tx hash",
                   "PASS" if reported and reported.lower() == cfg["tx_hash"].lower() else "FAIL",
                   f"pits={reported} configured={cfg['tx_hash']}"))
    return out


def _api_check(name, r, expect_valid):
    if r["error"] or r["http_status"] != 200 or not isinstance(r["json"], dict):
        return rec(name, "ERROR", f"HTTP {r['http_status']} {r['error']}", latency_s=r["latency_s"],
                   response=r["json"])
    body = r["json"]
    ok = body.get("valid") is expect_valid and (not expect_valid or body.get("verification_status") in
                                                (None, "confirmed"))
    return rec(name, "PASS" if ok else "FAIL",
               f"valid={body.get('valid')} verification_status={body.get('verification_status')}",
               latency_s=r["latency_s"], response=body)


def t2_t3_independent(cfg, doc_hash):
    rpc = JsonRpc(cfg["rpc_url"])
    try:
        ev = fetch_anchor(rpc, cfg["tx_hash"])
    except AnchorNotFound:
        return [rec("T2.1 transaction retrievable from RPC", "FAIL", "transaction not found")], None
    except (RpcError, ValueError) as exc:
        return [rec("T2.1 transaction retrievable from RPC", "ERROR", str(exc))], None
    out = [rec("T2.1 transaction retrievable from RPC", "PASS", f"{ev.rpc_requests} RPC calls without PITS",
               evidence=ev.as_dict())]
    checks = validate_anchor(ev, doc_hash, cfg.get("chain_id"), cfg.get("expected_wallet"),
                             cfg.get("min_confirmations", 1))
    out.append(rec("T3.1 independent validation (document hash vs on-chain payload)",
                   "PASS" if is_valid(checks) else "FAIL", checks=checks))
    tampered = validate_anchor(ev, sha256_bytes(b"tampered"), cfg.get("chain_id"), cfg.get("expected_wallet"))
    mismatch = [c for c in tampered if c["check"] == "payload_equals_document_hash"][0]
    out.append(rec("T3.2 negative control: wrong document hash must be rejected",
                   "PASS" if mismatch["status"] == "FAIL" else "FAIL", mismatch["detail"]))
    return out, ev


def t4_discovery(cfg, doc_hash, expected_tx):
    out = [rec("T4.0 discovery by log query (eth_getLogs)", "INFO",
               "Not possible by design: the anchor is a plain self-transfer and emits no event "
               "(src/trustmark/infra/blockchain_connector.py build_transaction; docs/blockchain-environments.md).",
               evidence_type="inspected")]
    base = cfg.get("pits_api_base")
    if base:
        r = pits_client.verify_by_hash(base, doc_hash)
        tx = ((r["json"] or {}).get("anchor") or {}).get("transaction_hash")
        out.append(rec("T4.A discovery via PITS API (NOT independent)", "INFO",
                       f"PITS returned tx hash: {tx}" if tx else f"no tx hash returned (HTTP {r['http_status']})",
                       depends_on="PITS API + PostgreSQL", found_tx_hash=tx))
    disc = cfg.get("discovery") or {}
    if not cfg.get("expected_wallet"):
        out.append(rec("T4.B discovery by block scan", "SKIPPED", "expected_wallet (trust parameter) not set"))
        return out
    rpc = JsonRpc(cfg["rpc_url"])
    try:
        first = disc.get("first_block", 0)
        last = disc.get("last_block")
        if last is None:
            last = int(rpc.call("eth_blockNumber"), 16)
        res = scan_for_anchor(rpc, cfg["expected_wallet"], doc_hash, first, last,
                              disc.get("request_delay_seconds", 0.0))
    except RpcError as exc:
        out.append(rec("T4.B discovery by block scan", "ERROR", str(exc)))
        return out
    found = res.found_tx_hash
    status = "PASS" if found and found.lower() == cfg["tx_hash"].lower() else ("FAIL" if found else "NOT_FOUND")
    out.append(rec("T4.B discovery by block scan (document hash + wallet + block window)", status,
                   f"found={found} blocks={res.blocks_scanned} rpc_requests={res.rpc_requests} "
                   f"elapsed={res.elapsed_seconds}s window={res.first_block}-{res.last_block}",
                   scan=res.__dict__,
                   precondition="wallet address and approximate registration time must be known in advance"))
    key = disc.get("explorer_api_key")
    out.append(rec("T4.C discovery via block-explorer account history", "SKIPPED" if not key else "INFO",
                   "Not implemented in this baseline run (requires an explorer API key and a documented API; "
                   "record as a candidate follow-up)."))
    return out


def t5_without_pits(cfg, doc_path):
    script = HERE / "independent_verify.py"
    source = script.read_text()
    out = [rec("T5.1 verifier code has no PITS client/database dependency",
               "PASS" if all(w not in source for w in ("pits_client", "sqlalchemy", "psycopg")) else "FAIL",
               "static scan of independent_verify.py imports")]
    cmd = [sys.executable, "-I", str(script), "--document", str(doc_path), "--tx-hash", cfg["tx_hash"],
           "--rpc-url", cfg["rpc_url"], "--min-confirmations", str(cfg.get("min_confirmations", 1))]
    if cfg.get("chain_id"):
        cmd += ["--chain-id", str(cfg["chain_id"])]
    if cfg.get("expected_wallet"):
        cmd += ["--expected-wallet", cfg["expected_wallet"]]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    try:
        verdict = json.loads(proc.stdout)
    except json.JSONDecodeError:
        verdict = {"raw_stdout": proc.stdout[-500:], "stderr": proc.stderr[-500:]}
    out.append(rec("T5.2 verification with inputs {document, tx hash, RPC URL, wallet} only",
                   "PASS" if proc.returncode == 0 else "FAIL", f"exit_code={proc.returncode}", verdict=verdict))
    out.append(rec("T5.3 precondition: transaction hash must be available outside PITS", "INFO",
                   "The tx hash was supplied from configuration. In the existing design the document does not carry "
                   "it and the chain cannot be searched by document hash (see T4); outside PITS it must be published "
                   "separately.", evidence_type="analytical"))
    out.append(rec("T5.4 institutional attribution (wallet -> institution)", "INFO",
                   "The chain proves which wallet sent the anchor, not which institution controls it. "
                   "No on-chain or registry binding is implemented (not tested here).", evidence_type="inspected"))
    return out


def local_register(cfg, results_dir):
    reg = cfg["register"]
    token = pits_client.keycloak_token(reg["token_url"], reg["client_id"], reg["client_secret"],
                                       reg["username"], reg["password"])
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = results_dir / f"local-doc-{stamp}.txt"
    path.write_text(f"PITS baseline experiment document {stamp}\n")
    r = pits_client.register(cfg["pits_api_base"], token, path.name, path.read_bytes())
    body = r["json"] or {}
    if r["http_status"] != 200 or not (body.get("anchor") or {}).get("transaction_hash"):
        raise SystemExit(f"registration failed: HTTP {r['http_status']} {r['error']} {body}")
    cfg["tx_hash"] = body["anchor"]["transaction_hash"]
    cfg["document"] = str(path)
    print(f"registered {path.name}: status={body.get('anchor_status')} tx={cfg['tx_hash']}")
    return r


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(HERE / "config.yaml"))
    parser.add_argument("--target", choices=["sepolia", "local"], default="sepolia")
    parser.add_argument("--only", default="T1,T2,T3,T4,T5", help="comma-separated subset")
    args = parser.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text())["targets"][args.target]
    wanted = set(args.only.split(","))
    results_dir = ROOT / "results"
    results_dir.mkdir(exist_ok=True)

    registration = None
    if args.target == "local":
        registration = local_register(cfg, results_dir)
    doc_path = Path(cfg["document"])
    if not doc_path.is_absolute():
        doc_path = ROOT / doc_path
    content = doc_path.read_bytes()
    doc_hash = sha256_bytes(content)
    report = {"target": args.target, "run_utc": datetime.now(timezone.utc).isoformat(),
              "document": doc_path.name, "document_sha256": doc_hash, "tx_hash": cfg["tx_hash"],
              "rpc_host": cfg["rpc_url"].split("//")[-1].split("/")[0], "results": []}
    expected = cfg.get("expected_document_sha256")
    report["results"].append(rec("T0 fixture hash equals expected hash",
                                 "SKIPPED" if not expected else ("PASS" if expected == doc_hash else "FAIL"),
                                 f"computed={doc_hash}"))
    if "T1" in wanted:
        report["results"] += t1_existing_verification(cfg, content, doc_path.name, doc_hash)
    if "T2" in wanted or "T3" in wanted:
        independent, _ = t2_t3_independent(cfg, doc_hash)
        report["results"] += [r for r in independent if r["check"][:2] in wanted]
    if "T4" in wanted:
        report["results"] += t4_discovery(cfg, doc_hash, cfg["tx_hash"])
    if "T5" in wanted:
        report["results"] += t5_without_pits(cfg, doc_path)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = results_dir / f"e1_{args.target}_{stamp}.json"
    out_path.write_text(json.dumps(report, indent=2, default=str))
    print(f"\n{'CHECK':<78} STATUS")
    for r in report["results"]:
        print(f"{r['check'][:77]:<78} {r['status']}")
    print(f"\nraw results: {out_path}")


if __name__ == "__main__":
    main()