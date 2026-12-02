#!/usr/bin/env python3
"""
Rollback chain 10 blocks and let v1.2.2 re-mine them
This should fix any state corruption from v1.2.1 -> v1.2.2 upgrade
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
    if out: print(out[:700])
    if err and len(err) < 300: print("ERR:", err[:200])
    return out

# Check current state
print("=== Mevcut durum ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height', 0)
ms = http('/mining_status')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Height: {h}')
print(f'Mining: active={ms.get(\"active\")} speed={ms.get(\"speed\")}H/s')
print(f'Mempool: {len(pool)} txs')
"
""")

# Try using ovnexd's --pop-blocks to rollback
print("\n=== Pop 20 blok (chain rollback) ===")
run(ssh, "sudo systemctl stop ovnex-node1 ovnex-node2 ovnex-stratum-pool ovnex-telemetry; sleep 3")
run(ssh, "sudo systemctl is-active ovnex-node1 || echo 'stopped'")

# Pop blocks using ovnexd utility
print("20 blok siliniyor...")
run(ssh, """export LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
/home/azureuser/ovnex/bin/ovnexd \
  --data-dir /home/azureuser/ovnex/node1 \
  --pop-blocks 20 \
  --non-interactive 2>&1 | tail -20""", timeout=60)

print("Node1 yeniden başlatılıyor...")
run(ssh, "sudo systemctl start ovnex-node1")
time.sleep(15)
run(ssh, "sudo systemctl is-active ovnex-node1")

# Wait and check height
time.sleep(10)
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height', 0)
print(f'Height after rollback: {h}')
ms = http('/mining_status')
print(f'Mining: active={ms.get(\"active\")} speed={ms.get(\"speed\")}H/s')
"
""")

# Start node2
run(ssh, "sudo systemctl start ovnex-node2 ovnex-stratum-pool ovnex-telemetry; sleep 5")

# Wait for re-mining
print("\n3 dakika bekleniyor (blokların yeniden mine edilmesi)...")
time.sleep(180)

# Check if mining works now
print("\n=== Mining sonucu ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height', 0)
ms = http('/mining_status')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Height: {h}')
print(f'Mining: active={ms.get(\"active\")} speed={ms.get(\"speed\")}H/s')
print(f'Mempool: {len(pool)} txs')
"
""")

# Check journal for mining errors
print("\n=== Son log ===")
run(ssh, "sudo journalctl -u ovnex-node1 --no-pager -n 15 --since '5 minutes ago' 2>/dev/null | grep -v 'Closed\|Opened\|HTTP\|calling' | cat")

ssh.close()
