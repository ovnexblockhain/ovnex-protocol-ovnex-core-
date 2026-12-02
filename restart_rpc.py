import subprocess, time, urllib.request, json

def rpc(method, params=None):
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())

# Restart
subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(5)

cmd = ["/home/azureuser/ovnex/bin/ovnex-wallet-rpc",
    "--wallet-file", "/home/azureuser/ovnex/wallet/founder_v5.wallet",
    "--password", "simple",
    "--rpc-bind-port", "28083", "--rpc-bind-ip", "127.0.0.1",
    "--daemon-address", "127.0.0.1:28081",
    "--trusted-daemon", "--disable-rpc-login",
    "--log-level", "0", "--log-file", "/tmp/wallet_rpc_v5.log"]
proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"wallet-rpc PID: {proc.pid}")
time.sleep(8)

# Force refresh
print("Forcing refresh from height 0...")
r = rpc("refresh", {"start_height": 0})
print("Refresh:", r)
time.sleep(3)

# Balance
bal = rpc("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
balances = bal.get("result", {}).get("balances", [])
if balances:
    b = balances[0]
    print(f"Balance: {b['balance']/1e8:.8f} unlocked: {b['unlocked_balance']/1e8:.8f}")

# Transfer attempt
print("\n=== TRANSFER ATTEMPT ===")
r3 = rpc("transfer", {
    "destinations": [{"amount": 10000000000, "address": "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"}],
    "account_index": 0, "priority": 1, "ring_size": 7, "get_tx_key": True
})
print("Transfer result:", r3)

# Log last lines
r4 = subprocess.run(["tail", "-8", "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
print("LOG:", r4.stdout)