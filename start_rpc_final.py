import subprocess
import time
import urllib.request
import json

print("=== Wallet RPC başlatılıyor (ask_password=never) ===")

subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

cmd = [
    "/home/azureuser/ovnex/bin/ovnex-wallet-rpc",
    "--wallet-file", "/home/azureuser/ovnex/wallet/founder_v5.wallet",
    "--password", "simple",
    "--rpc-bind-port", "28083",
    "--rpc-bind-ip", "127.0.0.1",
    "--daemon-address", "127.0.0.1:28081",
    "--trusted-daemon",
    "--disable-rpc-login",
    "--log-level", "1",
    "--log-file", "/tmp/wallet_rpc_v5.log"
]
proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"wallet-rpc PID: {proc.pid}")
time.sleep(10)

if proc.poll() is not None:
    print("Process died!")
    r = subprocess.run(["tail", "-30", "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
    print("LOG:", r.stdout)
else:
    print("Process running!")
    
    # Test balance
    for attempt in range(5):
        try:
            data = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0,"asset_type":"ZEPH"}}).encode()
            req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
            resp = urllib.request.urlopen(req, timeout=10)
            d = json.loads(resp.read())
            print(f"RESPONSE: {d}")
            balances = d.get("result", {}).get("balances", [])
            if balances:
                bal = balances[0]["balance"]
                unl = balances[0]["unlocked_balance"]
                print(f"Balance: {bal/1e8:.8f} OVNX (unlocked: {unl/1e8:.8f})")
                print("wallet-rpc is WORKING!")
            break
        except Exception as e:
            print(f"Attempt {attempt+1}: {e}")
            time.sleep(5)
    
    # Log check
    r = subprocess.run(["tail", "-20", "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
    print("LOG:", r.stdout[-1500:])