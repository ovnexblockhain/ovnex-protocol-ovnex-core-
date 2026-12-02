import urllib.request, json

def rpc(method, params=None):
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

# incoming_transfers - subaddr_index değerleri
r = rpc("incoming_transfers", {"transfer_type": "available", "account_index": 0})
transfers = r.get("result", {}).get("transfers", [])
print(f"Total: {len(transfers)}")

# subaddr_index distribution
indices = {}
for t in transfers:
    si = t.get("subaddr_index", {})
    major = si.get("major", "?")
    minor = si.get("minor", "?")
    key = f"{major}/{minor}"
    indices[key] = indices.get(key, 0) + 1

print("Subaddr index distribution:", indices)

# First transfer details
if transfers:
    t = transfers[0]
    print(f"Sample: amount={t['amount']/1e8:.8f} asset_type={t['asset_type']} subaddr_index={t['subaddr_index']} unlocked={t.get('unlocked')}")