import subprocess
import time
import urllib.request
import json
import os

print("founder_restored.wallet kontrol:")
files = ["founder_restored.wallet", "founder_restored.wallet.keys"]
for f in files:
    path = f"/home/azureuser/ovnex/wallet/{f}"
    if os.path.exists(path):
        print(f"  {f}: {os.path.getsize(path)} bytes")
    else:
        print(f"  {f}: NOT FOUND")

# Kill existing
subprocess.run(["pkill", "-f", "wallet-rpc"], capture_output=True)
time.sleep(2)

# Try founder_restored with ovnex2026
cmd = [
    "/home/azureuser/ovnex/bin/ovnex-wallet-rpc",
    "--wallet-file", "/home/azureuser/ovnex/wallet/founder_restored.wallet",
    "--password", "ovnex2026",
    "--rpc-bind-port", "28083",
    "--rpc-bind-ip", "127.0.0.1",
    "--daemon-address", "127.0.0.1:28081",
    "--trusted-daemon",
    "--disable-rpc-login",
    "--log-level", "1",
    "--log-file", "/tmp/wallet_rpc_restored.log"
]
proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"wallet-rpc PID: {proc.pid}")
time.sleep(10)

if proc.poll() is not None:
    print("Process died!")
    r = subprocess.run(["tail", "-30", "/tmp/wallet_rpc_restored.log"], capture_output=True, text=True)
    print("LOG:", r.stdout)
else:
    print("Process running!")
    # Try RPC
    for i in range(3):
        try:
            data = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}).encode()
            req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
            resp = urllib.request.urlopen(req, timeout=8)
            d = json.loads(resp.read())
            print("RESPONSE:", d)
            if "result" in d:
                bal = d["result"].get("balance", 0)
                unl = d["result"].get("unlocked_balance", 0)
                print(f"Balance: {bal/1e8:.8f} OVNX, Unlocked: {unl/1e8:.8f} OVNX")
                print(f"wallet-rpc still running PID: {proc.pid}")
            break
        except Exception as e:
            print(f"RPC error attempt {i+1}: {e}")
            time.sleep(3)
    
    # Log check
    r = subprocess.run(["tail", "-20", "/tmp/wallet_rpc_restored.log"], capture_output=True, text=True)
    print("LOG:", r.stdout[-1000:])