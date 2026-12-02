import subprocess
import time
import urllib.request
import json
import os
import signal

print("=== Wallet RPC başlatılıyor ===")

# Önce çalışan wallet-rpc var mı?
r = subprocess.run(["pgrep", "-f", "ovnex-wallet-rpc"], capture_output=True, text=True)
if r.stdout.strip():
    print("Mevcut wallet-rpc durduruluyor:", r.stdout.strip())
    for pid in r.stdout.strip().split("\n"):
        subprocess.run(["kill", pid.strip()])
    time.sleep(2)

# wallet-rpc başlat
cmd = [
    "/home/azureuser/ovnex/bin/ovnex-wallet-rpc",
    "--wallet-file", "/home/azureuser/ovnex/wallet/founder.wallet",
    "--password", "senaryo123",
    "--rpc-bind-port", "28083",
    "--rpc-bind-ip", "127.0.0.1",
    "--daemon-address", "127.0.0.1:28081",
    "--trusted-daemon",
    "--disable-rpc-login",
    "--log-level", "0",
    "--log-file", "/home/azureuser/ovnex/logs/wallet_rpc.log"
]

print("Komut:", " ".join(cmd))
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
print("PID:", proc.pid)
time.sleep(10)

# RPC çalışıyor mu?
for attempt in range(5):
    try:
        data = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:28083/json_rpc",
            data=data,
            headers={"Content-Type":"application/json"}
        )
        resp = urllib.request.urlopen(req, timeout=10)
        d = json.loads(resp.read())
        print("WALLET_RPC_OK! Balance result:", d)
        break
    except Exception as e:
        print(f"Attempt {attempt+1}: {e}")
        time.sleep(5)

# Log kontrol
time.sleep(2)
r2 = subprocess.run(["tail", "-20", "/home/azureuser/ovnex/logs/wallet_rpc.log"], capture_output=True, text=True)
print("WALLET_RPC_LOG:")
print(r2.stdout)