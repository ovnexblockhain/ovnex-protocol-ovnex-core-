import urllib.request, json

def rpc(method, params=None):
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

# wallet-rpc çalışıyor mu?
try:
    r = rpc("get_height")
    print("wallet-rpc height:", r)
except Exception as e:
    print("wallet-rpc DEAD:", e)
    exit(1)

# incoming_transfers - asset_type alanı
r2 = rpc("incoming_transfers", {"transfer_type": "available", "account_index": 0})
transfers = r2.get("result", {}).get("transfers", [])
print(f"Available transfers: {len(transfers)}")
if transfers:
    t = transfers[0]
    print(f"Sample: amount={t.get('amount',0)/1e8:.8f} asset_type='{t.get('asset_type','MISSING')}' frozen={t.get('frozen')} spent={t.get('spent')}")
    # Count asset types
    types = {}
    for tx in transfers:
        at = tx.get('asset_type', 'NONE')
        types[at] = types.get(at, 0) + 1
    print("Asset type distribution:", types)

# unlocked balance per subaddress
r3 = rpc("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
balances = r3.get("result", {}).get("balances", [])
if balances:
    b = balances[0]
    print(f"ZEPH balance: {b['balance']/1e8:.8f} unlocked: {b['unlocked_balance']/1e8:.8f}")
    per_sub = b.get("per_subaddress", [])
    for s in per_sub:
        print(f"  subaddr {s.get('address_index')}: bal={s.get('balance',0)/1e8:.8f} unl={s.get('unlocked_balance',0)/1e8:.8f}")