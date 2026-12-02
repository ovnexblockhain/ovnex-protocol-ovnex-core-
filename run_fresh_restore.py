import subprocess
import time

subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

# Remove old wallet files
import os
for f in ["/home/azureuser/ovnex/wallet/founder_v4.wallet", 
          "/home/azureuser/ovnex/wallet/founder_v4.wallet.keys"]:
    try:
        os.remove(f)
    except:
        pass

proc = subprocess.Popen(
    ["expect", "/tmp/fresh_restore.exp"],
    stdout=open("/tmp/fresh_restore_out.txt", "w"),
    stderr=subprocess.STDOUT
)
print(f"PID: {proc.pid}")

try:
    proc.wait(timeout=360)
    print("COMPLETED")
except subprocess.TimeoutExpired:
    proc.kill()
    print("TIMEOUT")

with open("/tmp/fresh_restore_out.txt", "r") as f:
    content = f.read()

# Key lines
print("=" * 60)
lines = content.split("\n")
for l in lines:
    if any(kw in l for kw in ["Balance", "ZEPH", "Account", "Unlocked", 
                                "spend key", "secret", "ERROR", "wallet WtTSW",
                                "WALLET_OPENED", "REFRESH_DONE", "BALANCE_SHOWN",
                                "SPENDKEY_SHOWN", "Generated", "View key"]):
        print(l.rstrip())