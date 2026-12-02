#!/usr/bin/env python3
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
    if out: print(out[:1000])
    return out

# Check mempool and current state
print("=== Durum ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height')
ms = http('/mining_status')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Height: {h}  Mining: {ms.get(\"active\")}  Speed: {ms.get(\"speed\")}H/s  Mempool: {len(pool)}')
for tx in pool:
    print(f'  Mempool TX: {tx.get(\"id_hash\",\"?\")[:40]} fee={tx.get(\"fee\",0)}')
"
""")

print("\n=== Log temizle + 3 dakika bekle ===")
run(ssh, "echo '' > /home/azureuser/ovnex/logs/node1.log")
time.sleep(180)

print("\n=== Tüm log - hata mesajları ===")
run(ssh, r"""grep -nE '(error|ERROR|Error|Invalid|fail|FAIL|mined block|verification|verifivation|pricing|amount_burn|amount_mint|OVNEX.*[Ee]rr|Coinbase|mismatch)' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | grep -v 'stacktrace\|stack_trace\|disabled' | tail -50 | cat""")

print("\n=== Final height ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height')
ms = http('/mining_status')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Height: {h}  Speed: {ms.get(\"speed\")}H/s  Mempool: {len(pool)}')
"
""")

ssh.close()
