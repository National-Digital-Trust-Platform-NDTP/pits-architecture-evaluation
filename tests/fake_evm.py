"""Fake JSON-RPC node that behaves like a local Anvil node with a PitsRegistry deployed (offline tests)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from pits_eval.anchoring import registry_client as rc
from pits_eval.anchoring.keccak import keccak256

ACCOUNTS = ["0x" + f"{i:040x}" for i in range(0xA0, 0xAA)]


class Revert(Exception):
    def __init__(self, name):
        self.selector = rc.CUSTOM_ERRORS[name]


class FakeNode:
    def __init__(self, chain_id=31337, floor_pricing=False):
        self.chain_id, self.floor = chain_id, floor_pricing
        self.block = 0
        self.blocks, self.txs, self.receipts, self.logs = {0: []}, {}, {}, []
        self.contract = None
        self.owner = None
        self.registrars, self.registered = set(), {}
        self.counter = 0

    # -- mining ---------------------------------------------------------------------------------
    def _mine(self, tx, gas_used, contract_address=None, logs=()):
        self.block += 1
        self.counter += 1
        tx_hash = "0x" + keccak256(f"tx{self.counter}".encode()).hex()
        tx = {**tx, "hash": tx_hash, "blockNumber": hex(self.block), "value": tx.get("value", "0x0"),
              "input": tx.get("data", "0x")}
        self.blocks[self.block] = [tx]
        self.txs[tx_hash] = tx
        self.receipts[tx_hash] = {"status": "0x1", "gasUsed": hex(gas_used), "contractAddress": contract_address,
                                  "blockNumber": hex(self.block)}
        for log in logs:
            self.logs.append({**log, "blockNumber": hex(self.block), "transactionHash": tx_hash})
        return tx_hash

    @staticmethod
    def _gas(data: bytes, base_exec: int, floor: bool) -> int:
        standard = rc.intrinsic_gas_standard(data) + base_exec
        return max(standard, rc.intrinsic_gas_floor_7623(data)) if floor else standard

    # -- JSON-RPC ---------------------------------------------------------------------------------
    def handle(self, method, params):
        if method == "eth_chainId":
            return hex(self.chain_id)
        if method == "eth_accounts":
            return ACCOUNTS
        if method == "eth_blockNumber":
            return hex(self.block)
        if method == "eth_getCode":
            return "0x6080" if params[0].lower() == self.contract else "0x"
        if method == "eth_sendTransaction":
            return self._send(params[0])
        if method == "eth_getTransactionReceipt":
            return self.receipts.get(params[0])
        if method == "eth_getTransactionByHash":
            return self.txs.get(params[0])
        if method == "eth_getBlockByNumber":
            number = int(params[0], 16)
            if number not in self.blocks:
                return None
            txs = self.blocks[number]
            return {"number": params[0], "hash": "0x" + "cd" * 32, "timestamp": hex(1_760_000_000 + number),
                    "transactions": txs if params[1] else [t["hash"] for t in txs]}
        if method == "eth_call":
            return self._call(params[0])
        if method == "eth_getLogs":
            f = params[0]
            lo, hi = int(f["fromBlock"], 16), int(f["toBlock"], 16)
            return [l for l in self.logs if l["address"] == f["address"].lower() and lo <= int(l["blockNumber"], 16) <= hi
                    and l["topics"][: len(f["topics"])] == f["topics"]]
        raise KeyError(method)

    def _send(self, tx):
        sender, data = tx["from"].lower(), bytes.fromhex(tx.get("data", "0x")[2:])
        tx = {**tx, "from": sender}
        if "to" not in tx:                                    # contract creation
            self.contract, self.owner = "0x" + "c0" * 20, sender
            return self._mine(tx, 300_000, contract_address=self.contract)
        tx["to"] = tx["to"].lower()
        if tx["to"] != self.contract:                         # plain transaction (AC-01 anchor)
            return self._mine(tx, self._gas(data, 0, self.floor))
        sel, body = data[:4].hex(), data[4:]
        if sel == rc.SEL_SET_REGISTRAR:
            if sender != self.owner:
                raise Revert("NotOwner")
            account = "0x" + body[12:32].hex()
            (self.registrars.add if body[63] else self.registrars.discard)(account)
            return self._mine(tx, self._gas(data, 25_000, False))
        if sel == rc.SEL_REGISTER:
            doc = body[:32].hex()
            if sender not in self.registrars:
                raise Revert("NotRegistrar")
            if doc in self.registered:
                raise Revert("AlreadyRegistered")
            self.registered[doc] = self.block + 1
            log = {"address": self.contract, "data": "0x" + body[32:64].hex(),
                   "topics": [rc.TOPIC_REGISTERED, "0x" + doc, "0x" + sender[2:].rjust(64, "0")]}
            return self._mine(tx, self._gas(data, 31_000, False), logs=[log])
        raise KeyError(sel)

    def _call(self, call):
        data = bytes.fromhex(call["data"][2:])
        sel, body = data[:4].hex(), data[4:]
        if sel == rc.SEL_REGISTERED_AT:
            return hex(self.registered.get(body.hex(), 0))
        if sel == rc.SEL_REGISTRARS:
            return hex(1 if "0x" + body[12:].hex() in self.registrars else 0)
        raise KeyError(sel)


def serve(node: FakeNode):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            try:
                body = {"jsonrpc": "2.0", "id": req["id"], "result": node.handle(req["method"], req["params"])}
            except Revert as exc:
                body = {"jsonrpc": "2.0", "id": req["id"],
                        "error": {"code": 3, "message": f"execution reverted: custom error 0x{exc.selector}",
                                  "data": "0x" + exc.selector}}
            payload = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"
