import subprocess
import time

subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

proc = subprocess.Popen(
    ["expect", "/tmp/get_spendkey.exp"],
    stdout=open("/tmp/spendkey_out.txt", "w"),
    stderr=subprocess.STDOUT
)
print(f"PID: {proc.pid}")

try:
    proc.wait(timeout=120)
except subprocess.TimeoutExpired:
    proc.kill()

with open("/tmp/spendkey_out.txt", "r") as f:
    content = f.read()
    
print(content[-3000:])