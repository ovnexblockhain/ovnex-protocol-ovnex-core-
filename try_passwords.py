import subprocess
import time
import urllib.request
import json
import os

passwords_to_try = [
    "ovnex_secure_2026",
    "senaryo123",
    "ovnex2026",
    "",
    "password",
    "ovnex",
    "ovnex123",
    "1234",
    "12345678",
    "OVNEX",
    "ovnex_secure",
    "secure2026",
    "founder",
    "founder2026"
]

wallets = [
    "/home/azureuser/ovnex/wallet/founder.wallet",
    "/home/azureuser/ovnex/wallet/test_recv.wallet"
]

for wallet_path in wallets:
    if not os.path.exists(wallet_path):
        print(f"{wallet_path}: not found")
        continue
    print(f"\n=== Testing {wallet_path} ===")
    
    for pwd in passwords_to_try:
        # Kill any running wallet-rpc
        subprocess.run(["pkill", "-f", "wallet-rpc"], capture_output=True)
        time.sleep(1)
        
        cmd = [
            "/home/azureuser/ovnex/bin/ovnex-wallet-rpc",
            "--wallet-file", wallet_path,
            "--password", pwd,
            "--rpc-bind-port", "28083",
            "--rpc-bind-ip", "127.0.0.1",
            "--daemon-address", "127.0.0.1:28081",
            "--trusted-daemon",
            "--disable-rpc-login",
            "--log-level", "0"
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(4)
        
        if proc.poll() is not None:
            # Process died - wrong password
            continue
        
        try:
            data = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}).encode()
            req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
            resp = urllib.request.urlopen(req, timeout=3)
            d = json.loads(resp.read())
            if "result" in d:
                bal = d["result"].get("balance", 0)
                unl = d["result"].get("unlocked_balance", 0)
                print(f"SUCCESS! Wallet: {os.path.basename(wallet_path)}, Password: '{pwd}'")
                print(f"  Balance: {bal} atomic ({bal/1e8:.8f} OVNX)")
                print(f"  Unlocked: {unl} atomic ({unl/1e8:.8f} OVNX)")
                proc.kill()
                break
        except:
            pass
        proc.kill()
    else:
        print(f"  All passwords failed for {os.path.basename(wallet_path)}")