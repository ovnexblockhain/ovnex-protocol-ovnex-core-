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
    if out: print(out[:800])
    return out

# Clear log
run(ssh, "echo '' > /home/azureuser/ovnex/logs/node1.log")
print("5 dakika bekleniyor (tam blok zamanı)...")
time.sleep(300)

# Check height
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

# Get complete relevant log
print("\n=== Tüm log - hata/warning ===")
run(ssh, r"""grep -E '(WARN|ERRO|error|fail|Fail|Invalid|verif|mined|ring|double|key image|output amount|fee|OVNEX)' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | grep -v 'disabled\|empty PR\|RPC\|pool.fill\|block.template\|update\|Oracle' | head -60 | cat""")

print("\n=== Mined block log entries ===")
run(ssh, r"""grep -E '(mined|MINED|block found|handle_block|add_new_block|Blockchain.*add|prevalidate|validate_miner)' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | head -30 | cat""")

print("\n=== check_tx_inputs log ===")
run(ssh, r"""grep -n 'check_tx\|tx_input\|ring signature\|ring_signature\|input key\|key_image\|double spend\|output.*pubkey' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | head -20 | cat""")

ssh.close()
