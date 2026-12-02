import urllib.request
import json
import time

print("=== 100 OVNX Transfer (ring_size=4) ===")

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp = urllib.request.urlopen(req, timeout=120)
    return json.loads(resp.read())

recipient = "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"
amount_atomic = 10000000000  # 100 OVNX

# Try with ring_size=4 (minimum for some versions)
for ring_size in [4, 7, 2, 1]:
    print(f"\nTrying ring_size={ring_size}...")
    params = {
        "destinations": [{"amount": amount_atomic, "address": recipient}],
        "account_index": 0,
        "priority": 1,
        "ring_size": ring_size,
        "get_tx_key": True,
        "do_not_relay": False
    }
    try:
        r = rpc_call("transfer", params)
        result = r.get("result", {})
        err = r.get("error", {})
        
        if "tx_hash" in result:
            print(f"SUCCESS!")
            print(f"TX HASH: {result['tx_hash']}")
            print(f"TX KEY: {result.get('tx_key', '?')}")
            print(f"Fee: {result.get('fee', 0)/1e8:.8f} OVNX")
            print(f"Amount: {result.get('amount', 0)/1e8:.8f} OVNX")
            break
        elif err:
            print(f"Error ({err.get('code')}): {err.get('message')}")
    except Exception as e:
        print(f"Exception: {e}")