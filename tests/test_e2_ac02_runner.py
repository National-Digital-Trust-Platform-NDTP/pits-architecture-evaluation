import json
import subprocess
import sys
from pathlib import Path

from fake_evm import FakeNode, serve

ROOT = Path(__file__).resolve().parents[1]


def test_runner_against_fake_node(tmp_path):
    node = FakeNode(floor_pricing=True)
    server, url = serve(node)
    artifact = tmp_path / "PitsRegistry.json"
    artifact.write_text(json.dumps({"bytecode": {"object": "0x6080"}}))
    proc = subprocess.run([sys.executable, str(ROOT / "experiments/e2_anchoring/run_e2_ac02.py"),
                           "--rpc-url", url, "--artifact", str(artifact), "--n", "3"],
                          capture_output=True, text=True, cwd=ROOT)
    server.shutdown()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = sorted((ROOT / "results").glob("e2_ac02_*.json"))[-1]
    report = json.loads(out.read_text())
    out.unlink()
    status = {r["check"]: r["status"] for r in report["results"]}
    assert not {k: v for k, v in status.items() if v in ("FAIL", "ERROR")}, status
    assert report["gas_stats"]["AC-01 calldata anchor"]["min"] == 23800   # floor pricing in the fake
    assert report["gas_stats"]["AC-02 register"]["count"] == 3
