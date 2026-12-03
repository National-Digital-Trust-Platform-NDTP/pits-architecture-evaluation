"""In-process fake JSON-RPC node and fake PITS API for offline tests (no network)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

WALLET = "0x3eb7d8332a8405a81dbae7bc2da2fafae3603eb5"
TX = "0x" + "ab" * 32


def anchor_input(doc_hash: str) -> str:
    return "0x" + (b"VALUE:" + doc_hash.encode()).hex()


class FakeChain:
    def __init__(self, doc_hash: str, block=100, latest=105, chain_id=11155111, value=0, to=WALLET, status=1):
        self.tx = {"hash": TX, "from": WALLET, "to": to, "value": hex(value), "input": anchor_input(doc_hash),
                   "blockNumber": hex(block)}
        self.block, self.latest, self.chain_id, self.status = block, latest, chain_id, status

    def rpc(self, method, params):
        if method == "eth_chainId":
            return hex(self.chain_id)
        if method == "eth_blockNumber":
            return hex(self.latest)
        if method == "eth_getTransactionByHash":
            return self.tx if params[0] == TX else None
        if method == "eth_getTransactionReceipt":
            return {"status": hex(self.status)}
        if method == "eth_getBlockByNumber":
            number = int(params[0], 16)
            txs = [self.tx] if (params[1] and number == self.block) else []
            return {"number": params[0], "hash": "0x" + "cd" * 32, "timestamp": hex(1_760_000_000),
                    "transactions": txs}
        raise KeyError(method)


def serve(handler_factory):
    server = HTTPServer(("127.0.0.1", 0), handler_factory)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def rpc_server(chain: FakeChain):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            body = json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": chain.rpc(req["method"], req["params"])})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *a):
            pass

    return serve(Handler)


def pits_server(doc_hash: str):
    """Fake PITS: GET /verify/{hash} and POST /verify (multipart) for one registered hash."""
    import hashlib

    def answer(h):
        if h == doc_hash:
            return {"valid": True, "content_hash": h, "verification_status": "confirmed",
                    "anchor": {"transaction_hash": TX, "chain_id": 11155111}}
        return {"valid": False, "content_hash": h}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, obj):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(obj).encode())

        def do_GET(self):
            self._send(answer(self.path.rsplit("/", 1)[-1]))

        def do_POST(self):
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            payload = raw.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n--", 1)[0]
            self._send(answer(hashlib.sha256(payload).hexdigest()))

        def log_message(self, *a):
            pass

    return serve(Handler)