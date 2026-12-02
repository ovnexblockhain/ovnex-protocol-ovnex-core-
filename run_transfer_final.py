import subprocess
import time

subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

proc = subprocess.Popen(
    ["expect", "/tmp/transfer_final.exp"],
    stdout=open("/tmp/transfer_final_out.txt", "w"),
    stderr=subprocess.STDOUT
)
print(f"PID: {proc.pid}")

try:
    proc.wait(timeout=300)
    print("COMPLETED")
except subprocess.TimeoutExpired:
    proc.kill()
    print("TIMEOUT")

with open("/tmp/transfer_final_out.txt", "r") as f:
    content = f.read()
print(content[-6000:])