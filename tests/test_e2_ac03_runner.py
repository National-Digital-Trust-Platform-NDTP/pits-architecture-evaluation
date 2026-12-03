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
    proc = subprocess.run([sys.executable, str(ROOT / "experiments/e2_anchoring/run_e2_ac03.py"),
                           "--rpc-url", url, "--artifact", str(artifact), "--sizes", "1,2,10,33"],
                          capture_output=True, text=True, cwd=ROOT)
    server.shutdown()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = sorted((ROOT / "results").glob("e2_ac03_*.json"))[-1]
    report = json.loads(out.read_text())
    out.unlink()
    status = {r["check"]: r["status"] for r in report["results"]}
    assert not {k: v for k, v in status.items() if v in ("FAIL", "ERROR")}, status
    sweep = {s["batch_size"]: s for s in report["sweep"]}
    assert sweep[1]["anchor_gas"] == sweep[33]["anchor_gas"] == 23760      # 69-byte payload at the fake's floor pricing
    assert sweep[33]["tree_depth"] == 6 and sweep[33]["verified"].split("/")[0] == sweep[33]["verified"].split("/")[1]
