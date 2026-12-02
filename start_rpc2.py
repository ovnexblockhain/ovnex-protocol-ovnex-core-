import subprocess
import time
import urllib.request
import json

print("=== Wallet RPC başlatılıyor (founder_restored) ===")

# Kill old processes
subprocess.run(["pkill", "-f", "wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "wallet-cli"], capture_output=True)
time.sleep(2)

wallets_to_try = [
    ("/home/azureuser/ovnex/wallet/founder_restored.wallet", "ovnex2026"),
]

for wallet_path, pwd in wallets_to_try:
    print(f"Deneniyor: {wallet_path} / '{pwd}'")
    
    cmd = [
        "/home/azureuser/ovnex/bin/ovnex-wallet-rpc",
        "--wallet-file", wallet_path,
        "--password", pwd,
        "--rpc-bind-port", "28083",
        "--rpc-bind-ip", "127.0.0.1",
        "--daemon-address", "127.0.0.1:28081",
        "--trusted-daemon",
        "--disable-rpc-login",
        "--log-level", "0",
        "--log-file", "/home/azureuser/ovnex/logs/wallet_rpc.log"
    ]
    
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(8)
    
    if proc.poll() is not None:
        print(f"  Process died immediately")
        continue
    
    try:
        data = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}).encode()
        req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
        resp = urllib.request.urlopen(req, timeout=8)
        d = json.loads(resp.read())
        print("RESPONSE:", d)
        if "result" in d:
            bal = d["result"].get("balance", 0)
            unl = d["result"].get("unlocked_balance", 0)
            print(f"SUCCESS!")
            print(f"  Balance: {bal} atomic = {bal/1e8:.8f} OVNX")
            print(f"  Unlocked: {unl} atomic = {unl/1e8:.8f} OVNX")
            # Keep process running
            print(f"  wallet-rpc PID: {proc.pid} - kept running")
        break
    except Exception as e:
        print(f"  RPC Error: {e}")
        
    # wallet_rpc log
    r = subprocess.run(["tail", "-20", "/home/azureuser/ovnex/logs/wallet_rpc.log"], capture_output=True, text=True)
    print("LOG:", r.stdout[-1500:])
    proc.kill()