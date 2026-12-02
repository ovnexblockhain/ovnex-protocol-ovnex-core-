#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import paramiko, time, sys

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
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:600])
    if err and len(err) < 300 and "warning" not in err.lower(): print("ERR:", err[:200])
    return out

# Get the specific error from log - around the "mined block failed verification" lines
print("=== Validation failure context ===")
run(ssh, "grep -n 'OVNEX.*mined\\|mined.*fail\\|miner_tx\\|Coinbase\\|Invalid\\|MERROR' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | tail -40 | cat")

# Start mining on node2 too
print("\n=== Node2 mining start ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(port, path, data=None):
    d = json.dumps(data).encode() if data else None
    req = urllib.request.Request(f'http://127.0.0.1:{port}' + path, data=d, headers={'Content-Type':'application/json'} if d else {})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h1 = http(28081, '/get_height').get('height', 0)
h2 = http(38081, '/get_height').get('height', 0)
print(f'Heights: node1={h1} node2={h2}')
r = http(38081, '/start_mining', {
    'miner_address': 'WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn',
    'threads_count': 2
})
print('Node2 mining:', r)
ms2 = http(38081, '/mining_status')
print(f'Node2: active={ms2.get(\"active\")} speed={ms2.get(\"speed\")}H/s')
"
""")

print("\n2 dakika bekleniyor...")
time.sleep(120)

print("\n=== Final status ===")
run(ssh, r"""python3 -c "
import urllib.request, json
TX = 'e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803'
def http(port, path, data=None):
    d = json.dumps(data).encode() if data else None
    req = urllib.request.Request(f'http://127.0.0.1:{port}' + path, data=d, headers={'Content-Type':'application/json'} if d else {})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

h1 = http(28081, '/get_height').get('height', 0)
h2 = http(38081, '/get_height').get('height', 0)
print(f'Heights: node1={h1} node2={h2}')

r = http(28081, '/get_transactions', {'txs_hashes': [TX]})
txs = r.get('txs', [])
if txs:
    in_pool = txs[0].get('in_pool', True)
    bh = txs[0].get('block_height', 0)
    print(f'TX: in_pool={in_pool} block_height={bh}')
    if not in_pool and bh > 0:
        print(f'=== TX CONFIRMED at block {bh}! ===')

pool = http(28081, '/get_transaction_pool').get('transactions', [])
print(f'Mempool: {len(pool)}')
ms1 = http(28081, '/mining_status')
ms2 = http(38081, '/mining_status')
print(f'Node1 mining: speed={ms1.get(\"speed\")}H/s')
print(f'Node2 mining: speed={ms2.get(\"speed\")}H/s')
"
""")

ssh.close()
