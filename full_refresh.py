import urllib.request
import json
import time

print("=== Full Wallet Sync ===")

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:28083/json_rpc",
        data=data,
        headers={"Content-Type":"application/json"}
    )
    resp = urllib.request.urlopen(req, timeout=60)
    return json.loads(resp.read())

# Full refresh from height 0
print("Full refresh from height 0...")
try:
    r = rpc_call("refresh", {"start_height": 0})
    print("Refresh:", r)
except Exception as e:
    print("Refresh error:", e)

time.sleep(5)

# ZEPH specific balance
print("\nZEPH balance:")
try:
    r = rpc_call("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
    result = r.get("result", {})
    print("ZEPH balance result:", result)
    bal = result.get("balance", 0)
    unl = result.get("unlocked_balance", 0)
    print(f"ZEPH: {bal/1e8:.8f} OVNX (unlocked: {unl/1e8:.8f})")
except Exception as e:
    print("ZEPH balance error:", e)

# All balances
print("\nAll balances:")
try:
    r = rpc_call("get_balance", {"account_index": 0, "all_accounts": True})
    print("ALL balance:", r)
except Exception as e:
    print("All balance error:", e)

# get_transfers - bakiyeye gelen transferler
print("\nIncoming transfers (last 10):")
try:
    r = rpc_call("get_transfers", {
        "in": True,
        "out": True,
        "pending": True,
        "failed": False,
        "pool": True,
        "account_index": 0
    })
    result = r.get("result", {})
    ins = result.get("in", [])
    outs = result.get("out", [])
    print(f"Incoming: {len(ins)}, Outgoing: {len(outs)}")
    for t in ins[-5:]:
        print(f"  IN height={t.get('height')} amount={t.get('amount',0)/1e8:.8f} OVNX hash={t.get('txid','?')[:20]}...")
    for t in outs[-5:]:
        print(f"  OUT height={t.get('height')} amount={t.get('amount',0)/1e8:.8f} OVNX hash={t.get('txid','?')[:20]}...")
except Exception as e:
    print("get_transfers error:", e)

# Özellikle blockchain sync'i kontrol et
print("\nWallet height vs chain height:")
try:
    r1 = rpc_call("get_height")
    print("Wallet/chain height:", r1)
except Exception as e:
    print("get_height error:", e)