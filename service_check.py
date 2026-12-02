import subprocess
import json
import urllib.request

# Systemd service status
r = subprocess.run(["systemctl", "is-active", "ovnex-node1"], capture_output=True, text=True)
print("ovnex-node1:", r.stdout.strip())

r2 = subprocess.run(["systemctl", "is-active", "ovnex-node2"], capture_output=True, text=True)
print("ovnex-node2:", r2.stdout.strip())

# Mining status
try:
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":"mining_status","params":{}}).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:28081/json_rpc",
        data=data,
        headers={"Content-Type":"application/json"}
    )
    resp = urllib.request.urlopen(req, timeout=5)
    d = json.loads(resp.read())
    print("Mining status:", d.get("result", {}).get("active"), "speed:", d.get("result", {}).get("speed"))
except Exception as e:
    # Try alternate endpoint
    try:
        resp2 = urllib.request.urlopen("http://127.0.0.1:28081/mining_status", timeout=5)
        print("Mining status raw:", resp2.read().decode()[:200])
    except Exception as e2:
        print("Mining error:", e, e2)

# Last log lines
r3 = subprocess.run(["tail", "-30", "/home/azureuser/ovnex/logs/node1.log"], capture_output=True, text=True)
print("LAST 30 LOG LINES:")
print(r3.stdout[-3000:])