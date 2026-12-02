import urllib.request
import json

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp = urllib.request.urlopen(req, timeout=30)
    return json.loads(resp.read())

# Unlocked outputs
r = rpc_call("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
balances = r.get("result", {}).get("balances", [])
if balances:
    bal = balances[0]
    print(f"Balance: {bal['balance']/1e8:.8f} OVNX")
    print(f"Unlocked: {bal['unlocked_balance']/1e8:.8f} OVNX")
    print(f"Blocks to unlock: {bal['blocks_to_unlock']}")
    print(f"Num unspent outputs: {bal['per_subaddress'][0].get('num_unspent_outputs', '?')}")

# incoming_transfers - spendable outputs
r2 = rpc_call("incoming_transfers", {
    "transfer_type": "available",
    "account_index": 0
})
transfers = r2.get("result", {}).get("transfers", [])
print(f"\nAvailable outputs: {len(transfers)}")
total = sum(t["amount"] for t in transfers)
print(f"Total available: {total/1e8:.8f} OVNX")
if transfers:
    print(f"Largest output: {max(t['amount'] for t in transfers)/1e8:.8f} OVNX")
    print(f"Smallest output: {min(t['amount'] for t in transfers)/1e8:.8f} OVNX")
    # First few
    for t in transfers[:3]:
        print(f"  amount={t['amount']/1e8:.8f} frozen={t.get('frozen',False)} spent={t.get('spent',False)}")