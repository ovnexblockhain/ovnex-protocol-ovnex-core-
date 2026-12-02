import subprocess
import time

subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

proc = subprocess.Popen(
    ["expect", "/tmp/set_never.exp"],
    stdout=open("/tmp/set_never_out.txt", "w"),
    stderr=subprocess.STDOUT
)
print(f"PID: {proc.pid}")

try:
    proc.wait(timeout=360)
    print("COMPLETED")
except subprocess.TimeoutExpired:
    proc.kill()
    print("TIMEOUT")

with open("/tmp/set_never_out.txt", "r") as f:
    content = f.read()
# Last 80 lines
lines = content.split("\n")
for l in lines[-80:]:
    print(l.rstrip())