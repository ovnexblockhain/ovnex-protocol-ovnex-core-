import subprocess
import urllib.request
import json
import time

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp = urllib.request.urlopen(req, timeout=30)
    return json.loads(resp.read())

# incoming_transfers available
r = rpc_call("incoming_transfers", {"transfer_type": "available", "account_index": 0})
transfers = r.get("result", {}).get("transfers", [])
print(f"Available transfers: {len(transfers)}")

r2 = rpc_call("incoming_transfers", {"transfer_type": "unavailable", "account_index": 0})
unavail = r2.get("result", {}).get("transfers", [])
print(f"Unavailable transfers: {len(unavail)}")

# Check key images
r3 = rpc_call("incoming_transfers", {"transfer_type": "all", "account_index": 0})
all_txs = r3.get("result", {}).get("transfers", [])
print(f"All transfers: {len(all_txs)}")

# Check if key images exist
if all_txs:
    t = all_txs[0]
    print(f"Sample transfer: amount={t['amount']/1e8:.8f} frozen={t.get('frozen')} spent={t.get('spent')}")
    has_ki = t.get('key_image', '') != ''
    print(f"Has key image: {has_ki}")
    if has_ki:
        print(f"Key image: {t.get('key_image', '')[:20]}...")