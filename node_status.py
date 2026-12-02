import urllib.request, json

# Chain status
try:
    resp = urllib.request.urlopen("http://127.0.0.1:28081/get_info", timeout=5)
    d = json.loads(resp.read())
    print("HEIGHT:", d.get("height","?"))
    print("TX_POOL:", d.get("tx_pool_size","?"))
    print("STATUS:", d.get("status","?"))
    print("TOP_HASH:", d.get("top_block_hash","?"))
except Exception as e:
    print("ERROR:", e)

# TX pool
try:
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_transaction_pool","params":{}}).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:28081/json_rpc",
        data=data,
        headers={"Content-Type":"application/json"}
    )
    resp2 = urllib.request.urlopen(req, timeout=5)
    d2 = json.loads(resp2.read())
    txs = d2.get("result",{}).get("transactions",[])
    print("POOL_TX_COUNT:", len(txs))
    for tx in txs:
        print("  POOL_TX:", tx.get("id_hash","?"), "fee:", tx.get("fee","?"))
except Exception as e:
    print("POOL_ERROR:", e)

# Recent log errors
import subprocess
try:
    r = subprocess.run(
        ["journalctl", "-u", "ovnex-node1", "-n", "50", "--no-pager", "-o", "short"],
        capture_output=True, text=True, timeout=10
    )
    lines = r.stdout.split("\n")
    errors = [l for l in lines if "ERROR" in l or "FAIL" in l or "invalid" in l.lower() or "miner" in l.lower()]
    print("RECENT_ERRORS:")
    for e in errors[-20:]:
        print(" ", e)
except Exception as e:
    print("LOG_ERROR:", e)