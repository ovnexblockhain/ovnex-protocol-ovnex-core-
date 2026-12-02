import subprocess
import time

# Kill wallet processes
subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "ovnex-wallet-cli"], capture_output=True)
time.sleep(3)

# Start refresh in background
proc = subprocess.Popen(
    ["expect", "/tmp/simple_refresh.exp"],
    stdout=open("/tmp/simple_refresh_out.txt", "w"),
    stderr=subprocess.STDOUT
)
print(f"Refresh started, PID: {proc.pid}")
time.sleep(20)

# Check output
with open("/tmp/simple_refresh_out.txt", "r") as f:
    print(f.read()[:2000])