import subprocess
import time
import urllib.request
import json

print("=== Wallet RPC başlatılıyor (ovnex_secure_2026) ===")

# Mevcut olanı durdur
r = subprocess.run(["pgrep", "-f", "ovnex-wallet-rpc"], capture_output=True, text=True)
if r.stdout.strip():
    for pid in r.stdout.strip().split("\n"):
        subprocess.run(["kill", pid.strip()])
    time.sleep(2)

# Farklı şifrelerle dene
passwords = ["ovnex_secure_2026", "senaryo123", "", "password", "ovnex", "ovnex123"]

for pwd in passwords:
    print(f"Sifre deneniyor: '{pwd}'")
    cmd = [
        "/home/azureuser/ovnex/bin/ovnex-wallet-rpc",
        "--wallet-file", "/home/azureuser/ovnex/wallet/founder.wallet",
        "--password", pwd,
        "--rpc-bind-port", "28083",
        "--rpc-bind-ip", "127.0.0.1",
        "--daemon-address", "127.0.0.1:28081",
        "--trusted-daemon",
        "--disable-rpc-login",
        "--log-level", "0"
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(6)
    
    try:
        data = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}).encode()
        req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
        resp = urllib.request.urlopen(req, timeout=5)
        d = json.loads(resp.read())
        print(f"SUCCESS with password '{pwd}'!")
        print("Balance:", d)
        break
    except:
        # Check if process still running
        if proc.poll() is not None:
            print(f"  Process terminated with '{pwd}'")
        else:
            proc.kill()
        pass