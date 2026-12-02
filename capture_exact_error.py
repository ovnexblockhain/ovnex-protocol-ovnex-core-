#!/usr/bin/env python3
"""Set log level 4 and grep for EXACT verification failure"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

def run(ssh, cmd, timeout=30):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:1200])
    return out

# Set log level 4
print("=== Log level 4 ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path, data):
    d = json.dumps(data).encode()
    req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
r = http('/set_log_level', {'level': 4})
print('Log level:', r)
"
""")

# Clear log
run(ssh, "echo '' > /home/azureuser/ovnex/logs/node1.log")

# Check mempool
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Height: {h}  Mempool: {len(pool)}')
"
""")

# Wait for one mining attempt
print("\n90 saniye bekleniyor...")
time.sleep(90)

# Check new height
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Height: {h}  Mempool: {len(pool)}')
"
""")

# Get relevant log lines - expanded grep
print("\n=== Verification log (tüm hata/warning satırları) ===")
run(ssh, r"""grep -nE '(WARN|ERROR|error|fail|Fail|Invalid|check|verify|mined|OVNEX|fee|tx_input|ring|signature|double spend|key image|output|ring_size)' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | grep -v 'stacktrace\|disabled\|empty PR\|PULL\|connect\|Connecting\|listen\|Sending\|received\|PERF\|timer\|RPC\|P2P\|pool.fill\|block.template\|update\|load\|store\|flush\|cached\|Cach' | tail -60 | cat""")

ssh.close()
