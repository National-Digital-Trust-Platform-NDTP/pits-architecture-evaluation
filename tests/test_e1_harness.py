import json
import subprocess
import sys
from pathlib import Path

import yaml
from fakes import FakeChain, pits_server, rpc_server

ROOT = Path(__file__).resolve().parents[1]


def test_runner_end_to_end_against_fakes(tmp_path):
    doc = tmp_path / "doc.pdf"
    doc.write_bytes(b"%PDF fake document")
    import hashlib
    h = hashlib.sha256(doc.read_bytes()).hexdigest()
    rpc, rpc_url = rpc_server(FakeChain(h, block=100))
    api, api_url = pits_server(h)
    from fakes import TX, WALLET
    cfg = {"targets": {"sepolia": {
        "pits_api_base": api_url, "rpc_url": rpc_url, "chain_id": 11155111, "document": str(doc),
        "expected_document_sha256": h, "tx_hash": TX, "expected_wallet": WALLET, "min_confirmations": 1,
        "discovery": {"first_block": 95, "last_block": 105, "request_delay_seconds": 0}}}}
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg))
    proc = subprocess.run([sys.executable, str(ROOT / "experiments/e1_baseline/run_e1.py"),
                           "--config", str(cfg_path)], capture_output=True, text=True, cwd=ROOT)
    assert proc.returncode == 0, proc.stderr
    out = sorted((ROOT / "results").glob("e1_sepolia_*.json"))[-1]
    report = json.loads(out.read_text())
    out.unlink()
    status = {r["check"]: r["status"] for r in report["results"]}
    failing = {k: v for k, v in status.items() if v in ("FAIL", "ERROR")}
    assert not failing, failing
    assert any(k.startswith("T4.B") and v == "PASS" for k, v in status.items())
    assert any(k.startswith("T5.2") and v == "PASS" for k, v in status.items())
    rpc.shutdown(); api.shutdown()