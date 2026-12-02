#!/usr/bin/env python3
import paramiko

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

script = r"""python3 << 'PYEOF'
import urllib.request, json

def daemon_http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request("http://127.0.0.1:28081" + path, data=d, headers={"Content-Type":"application/json"})
    else:
        req = urllib.request.Request("http://127.0.0.1:28081" + path)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

# Mining status
print("=== Mining Status ===")
try:
    r = daemon_http("/mining_status")
    print("Active:", r.get("active"))
    print("Speed:", r.get("speed"), "H/s")
    print("Threads:", r.get("threads_count"))
    print("Address:", str(r.get("address", "?"))[:60])
    print("Height:", r.get("height"))
except Exception as e:
    print("Error:", e)

# Service status
print("\n=== Services ===")
PYEOF
sudo systemctl is-active ovnex-node1 ovnex-node2 ovnex-stratum-pool ovnex-telemetry 2>/dev/null
journalctl -u ovnex-node1 --no-pager -n 5 --since "5 minutes ago" 2>/dev/null | tail -10
"""

stdin, stdout, stderr = ssh.exec_command(script, timeout=30)
print(stdout.read().decode())

# Also check height
stdin, stdout, stderr = ssh.exec_command("curl -s http://127.0.0.1:28081/get_height", timeout=10)
print("Height:", stdout.read().decode())

ssh.close()
