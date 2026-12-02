import subprocess
import time
import os

subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

for f in ["/home/azureuser/ovnex/wallet/founder_v5.wallet", 
          "/home/azureuser/ovnex/wallet/founder_v5.wallet.keys"]:
    try: os.remove(f)
    except: pass

proc = subprocess.Popen(
    ["expect", "/tmp/fresh_restore2.exp"],
    stdout=open("/tmp/fresh_restore2_out.txt", "w"),
    stderr=subprocess.STDOUT
)
print(f"PID: {proc.pid}")

try:
    proc.wait(timeout=360)
    print("COMPLETED")
except subprocess.TimeoutExpired:
    proc.kill()
    print("TIMEOUT")

with open("/tmp/fresh_restore2_out.txt", "r") as f:
    content = f.read()
print(content[-5000:])