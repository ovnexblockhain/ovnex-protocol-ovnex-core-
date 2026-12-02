import subprocess
import time

subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

proc = subprocess.Popen(
    ["expect", "/tmp/balance_check.exp"],
    stdout=open("/tmp/balance_check_out.txt", "w"),
    stderr=subprocess.STDOUT
)
print(f"PID: {proc.pid}")

# Wait for expect to finish
try:
    proc.wait(timeout=120)
except subprocess.TimeoutExpired:
    print("Timeout - killing")
    proc.kill()

with open("/tmp/balance_check_out.txt", "r") as f:
    content = f.read()
    
# Parse balance info
lines = content.split("\n")
for l in lines:
    if any(kw in l.lower() for kw in ["balance", "total", "account", "zeph", "ovnx", "refresh", "starting", "done"]):
        print(l.rstrip())