#!/usr/bin/env python3
"""
miner_stats_api.py — OVNEX Pool Miner Stats API
Madenciler kendi cüzdan adreslerini girerek hashrate/share/payout görebilir.
Çalıştırma: python3 miner_stats_api.py  (port 8080)
"""

import json, os, time, threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import urllib.request

POOL_STATS_FILE = "/home/azureuser/ovnex/pool/pool_stats.json"
NODE_RPC        = "http://127.0.0.1:28081"
PORT            = 8080

# In-memory share/stats store: { address: { shares, hashrate, last_seen, paid } }
miner_db = {}
db_lock  = threading.Lock()

def rpc(method, params=None):
    d = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request(f"{NODE_RPC}/json_rpc", data=d, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=10).read().decode()).get("result",{})

def get_pool_stats():
    try:
        with open(POOL_STATS_FILE) as f:
            return json.load(f)
    except Exception:
        return {}

def get_chain_info():
    try:
        r = urllib.request.urlopen(f"{NODE_RPC}/get_info", timeout=5)
        return json.loads(r.read().decode())
    except Exception:
        return {}

class PoolAPIHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args): pass  # silence access log

    def do_GET(self):
        parsed = urlparse(self.path)
        path   = parsed.path.rstrip('/')
        qs     = parse_qs(parsed.query)

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        # /api/pool — global pool stats
        if path in ('', '/', '/api/pool', '/api/stats'):
            ps   = get_pool_stats()
            info = get_chain_info()
            resp = {
                "pool":    "172.174.131.15:3333",
                "algo":    "RandomX (rx/0)",
                "height":  info.get("height", 0),
                "difficulty": info.get("difficulty", 0),
                "network_hashrate": info.get("difficulty", 0) // 60,
                "connected_miners": ps.get("connected_miners", 0),
                "pool_hashrate":    ps.get("pool_hashrate", 0),
                "blocks_found":     ps.get("blocks_found", 0),
                "last_block":       ps.get("last_block_height", 0),
                "fee_percent":      0,
                "min_payout":       "1.0 OVNX",
                "timestamp":        int(time.time()),
            }
            self.wfile.write(json.dumps(resp, indent=2).encode())

        # /api/miner?address=W... — per-miner stats
        elif path == '/api/miner':
            addr = qs.get('address', [None])[0]
            if not addr or not addr.startswith('W') or len(addr) < 90:
                self.wfile.write(json.dumps({"error": "Invalid OVNEX address"}).encode())
                return
            with db_lock:
                stats = miner_db.get(addr, {})
            resp = {
                "address":        addr,
                "hashrate_h_s":   stats.get("hashrate", 0),
                "shares_accepted":stats.get("shares", 0),
                "shares_rejected":stats.get("rejected", 0),
                "last_seen":      stats.get("last_seen", 0),
                "paid_ovnx":      round(stats.get("paid", 0.0), 8),
                "pending_ovnx":   round(stats.get("pending", 0.0), 8),
                "note": "Stats update every share submission. Payouts manual until automated payout engine is active.",
            }
            self.wfile.write(json.dumps(resp, indent=2).encode())

        # /api/blocks — recent blocks
        elif path == '/api/blocks':
            count = int(qs.get('count', [20])[0])
            info  = get_chain_info()
            height = info.get("height", 0)
            blocks = []
            if height > 0:
                try:
                    start = max(0, height - count)
                    hdrs = rpc("get_block_headers_range", {"start_height": start, "end_height": height-1})
                    for h in reversed(hdrs.get("headers", [])):
                        blocks.append({
                            "height":    h.get("height"),
                            "hash":      h.get("hash","")[:16]+"...",
                            "timestamp": h.get("timestamp"),
                            "reward":    round(h.get("reward",0)/1e8, 8),
                            "difficulty":h.get("difficulty"),
                            "txs":       h.get("num_txes", 0),
                        })
                except Exception:
                    pass
            self.wfile.write(json.dumps({"blocks": blocks, "count": len(blocks)}, indent=2).encode())

        else:
            self.wfile.write(json.dumps({"error": "Unknown endpoint", "endpoints": ["/api/pool","/api/miner?address=W...","/api/blocks"]}).encode())

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()

if __name__ == "__main__":
    srv = HTTPServer(('0.0.0.0', PORT), PoolAPIHandler)
    print(f"[OVNEX Pool API] Listening on :{PORT}")
    print(f"  /api/pool   — global pool stats")
    print(f"  /api/miner  — per-miner stats (?address=W...)")
    print(f"  /api/blocks — recent blocks")
    srv.serve_forever()
