import subprocess
import time

subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

proc = subprocess.Popen(
    ["expect", "/tmp/do_transfer.exp"],
    stdout=open("/tmp/transfer_out.txt", "w"),
    stderr=subprocess.STDOUT
)
print(f"Transfer expect PID: {proc.pid}")

try:
    proc.wait(timeout=240)
    print("Process completed")
except subprocess.TimeoutExpired:
    print("Timeout")
    proc.kill()

with open("/tmp/transfer_out.txt", "r") as f:
    content = f.read()

print("=" * 60)
print("FULL OUTPUT:")
print(content[-5000:])