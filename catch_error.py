#!/usr/bin/env python3
"""
Enable debug logging and catch the exact verification failure message
"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

def run(ssh, cmd, timeout=60):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:800])
    if err and len(err) < 200: print("ERR:", err[:150])
    return out

# Set log level to 4 (DEBUG) for all categories
print("=== Log level 4 (full debug) ayarlanıyor ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'})
    else:
        req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
# Set all log categories to DEBUG
r = http('/set_log_level', {'level': 4})
print('Log level set:', r)
"
""")

# Clear old log
print("\n=== Log temizleniyor ===")
run(ssh, "echo '' > /home/azureuser/ovnex/logs/node1.log")

# Wait for a mining attempt (mempool has TX)
print("\n60 saniye bekleniyor (mining log capture)...")
time.sleep(60)

# Grep for verification errors
print("\n=== Verification hataları ===")
run(ssh, "grep -n 'error\\|ERROR\\|fail\\|FAIL\\|Invalid\\|pricing\\|amount_burnt\\|minted\\|verif' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | grep -v 'stacktrace\\|stack_trace' | tail -40 | cat")

ssh.close()
