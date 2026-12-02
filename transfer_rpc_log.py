import subprocess
import urllib.request
import json
import time

# Log level arttır
subprocess.run(["kill", "-USR1"], capture_output=True)  # Monero debug signal

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp = urllib.request.urlopen(req, timeout=120)
    return json.loads(resp.read())

recipient = "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"
amount_atomic = 10000000000  # 100 OVNX

# Try with ring_size=16 (Zephyr minimum)
print("Trying with ring_size=16 (Zephyr v2 minimum)...")
params = {
    "destinations": [{"amount": amount_atomic, "address": recipient}],
    "account_index": 0,
    "priority": 1,
    "ring_size": 16,
    "get_tx_key": True
}
r = rpc_call("transfer", params)
print("ring_size=16:", r.get("error", r.get("result", {})))

# Try sweep_all to self (different subaddress)
print("\nTrying sweep to subaddress...")
r2 = rpc_call("get_address", {"account_index": 0})
addresses = r2.get("result", {}).get("addresses", [])
print(f"Addresses: {len(addresses)}")
for a in addresses[:3]:
    print(f"  idx={a['address_index']} addr={a['address'][:30]}...")

# Try sweep_all with do_not_relay=True first
print("\nTrying sweep_all (do_not_relay=True)...")
r3 = rpc_call("sweep_all", {
    "address": recipient,
    "account_index": 0,
    "do_not_relay": True,
    "below_amount": 0
})
print("sweep_all:", r3.get("error", r3.get("result", {})).__str__()[:500])

# Check wallet log
import time
time.sleep(2)
r4 = subprocess.run(["grep", "not enough\|ERROR\|balance\|available\|wallet2", 
                      "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
lines = r4.stdout.split("\n")
for l in lines[-20:]:
    print(l)