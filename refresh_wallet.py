import urllib.request
import json
import time

print("=== Wallet Refresh ve Bakiye Kontrolü ===")

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:28083/json_rpc",
        data=data,
        headers={"Content-Type":"application/json"}
    )
    resp = urllib.request.urlopen(req, timeout=30)
    return json.loads(resp.read())

# Önce get_height ile daemon durumunu al
try:
    r = rpc_call("get_height")
    print("Chain height:", r)
except Exception as e:
    print("get_height error:", e)

# Refresh
print("Refreshing wallet...")
try:
    r = rpc_call("refresh", {"start_height": 0})
    print("Refresh result:", r)
except Exception as e:
    print("Refresh error:", e)

# Bakiye kontrol
print("\nBalance check:")
try:
    r = rpc_call("get_balance", {"account_index": 0, "all_accounts": True})
    result = r.get("result", {})
    per_subaddress = result.get("per_subaddress", [])
    
    # ZEPH balance (which is OVNX)
    total_bal = result.get("balance", 0)
    total_unl = result.get("unlocked_balance", 0)
    
    print(f"Total Balance: {total_bal} atomic = {total_bal/1e8:.8f} OVNX")
    print(f"Total Unlocked: {total_unl} atomic = {total_unl/1e8:.8f} OVNX")
    print(f"Full result: {r}")
except Exception as e:
    print("Balance error:", e)

# Wait and retry
print("\nWaiting 15s and retrying...")
time.sleep(15)

try:
    r = rpc_call("get_balance", {"account_index": 0})
    result = r.get("result", {})
    total_bal = result.get("balance", 0)
    total_unl = result.get("unlocked_balance", 0)
    print(f"Balance after wait: {total_bal/1e8:.8f} OVNX (unlocked: {total_unl/1e8:.8f})")
except Exception as e:
    print("Balance error 2:", e)