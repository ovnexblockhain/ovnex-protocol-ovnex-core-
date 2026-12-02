import urllib.request, json, subprocess

def rpc(method, params=None):
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

# Wallet height vs chain height
h = rpc("get_height")
print("Wallet height:", h)

# Balance
bal = rpc("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
balances = bal.get("result", {}).get("balances", [])
if balances:
    b = balances[0]
    print(f"Balance: {b['balance']/1e8:.8f} unlocked: {b['unlocked_balance']/1e8:.8f} blocks_to_unlock: {b['blocks_to_unlock']}")

# Refresh
print("Refreshing...")
r = rpc("refresh", {"start_height": 0})
print("Refresh:", r)

# After refresh
h2 = rpc("get_height")
print("After refresh height:", h2)

bal2 = rpc("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
balances2 = bal2.get("result", {}).get("balances", [])
if balances2:
    b = balances2[0]
    print(f"After refresh - Balance: {b['balance']/1e8:.8f} unlocked: {b['unlocked_balance']/1e8:.8f}")

# Try transfer
print("\nTransfer attempt:")
r3 = rpc("transfer", {
    "destinations": [{"amount": 10000000000, "address": "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"}],
    "account_index": 0, "priority": 1, "ring_size": 7, "get_tx_key": True
})
print("Transfer:", r3)

# Log
r4 = subprocess.run(["tail", "-5", "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
print("Log:", r4.stdout)