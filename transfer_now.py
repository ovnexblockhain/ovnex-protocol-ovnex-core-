import urllib.request, json, time, subprocess

def rpc(method, params=None):
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())

# Mevcut balance
bal = rpc("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
balances = bal.get("result", {}).get("balances", [])
if balances:
    b = balances[0]
    print(f"Balance: {b['balance']/1e8:.8f} OVNX")
    print(f"Unlocked: {b['unlocked_balance']/1e8:.8f} OVNX")
    print(f"Num outputs: {b['per_subaddress'][0].get('num_unspent_outputs')}")

# incoming_transfers count
r2 = rpc("incoming_transfers", {"transfer_type": "available", "account_index": 0})
avail = r2.get("result", {}).get("transfers", [])
print(f"Available outputs: {len(avail)}")

# get_balance ile unlocked_balance_per_subaddress farkını simüle et
# create_transactions_2 içinde kullanılan balance_per_subaddress aynı mantık
# balance_per_subaddress = td.m_subaddr_index.major == 0 && td.asset_type == "ZEPH" && !is_spent && !frozen
total_manual = sum(t["amount"] for t in avail 
    if t.get("subaddr_index", {}).get("major") == 0 
    and t.get("asset_type") == "ZEPH"
    and not t.get("spent", True)
    and not t.get("frozen", True))
print(f"Manual calculated available: {total_manual/1e8:.8f} OVNX")
print(f"Unlocked manual: {sum(t['amount'] for t in avail if t.get('unlocked',False))/1e8:.8f}")

# Try transfer
print("\n=== TRANSFER ===")
recipient = "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"
r3 = rpc("transfer", {
    "destinations": [{"amount": 10000000000, "address": recipient}],
    "account_index": 0, "priority": 1, "ring_size": 7, "get_tx_key": True
})
result = r3.get("result", {})
err = r3.get("error", {})
if "tx_hash" in result:
    print(f"SUCCESS!")
    print(f"TX HASH: {result['tx_hash']}")
    print(f"Fee: {result.get('fee',0)/1e8:.8f} OVNX")
elif err:
    print(f"ERROR ({err.get('code')}): {err.get('message')}")

# Log
r4 = subprocess.run(["tail", "-10", "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
print("LOG:", r4.stdout[-2000:])