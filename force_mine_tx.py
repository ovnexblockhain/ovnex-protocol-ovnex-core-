#!/usr/bin/env python3
"""
Try to mine a block via node2 to confirm the pending TX
Or use a fresh mining approach
"""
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
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  {out[:500]}")
    if err and len(err) < 300: print(f"  ERR: {err[:200]}")
    return out

# Check detailed log 
print("=== Detaylı blockchain log ===")
run(ssh, "tail -50 /home/azureuser/ovnex/logs/node1.log 2>/dev/null | grep -E 'OVNEX|fail|error|mined|block|ERROR' | tail -30")

# Try running mining from scratch - stop node1, check state, restart with more threads
print("\n=== Node1 servis durumu ===")
run(ssh, "sudo systemctl status ovnex-node1 --no-pager -l 2>/dev/null | tail -20")

# Check if node2 can mine
print("\n=== Node2'de mining dene ===")
run(ssh, """python3 -c "
import urllib.request, json
def http(port, path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request(f'http://127.0.0.1:{port}' + path, data=d, headers={'Content-Type':'application/json'})
    else:
        req = urllib.request.Request(f'http://127.0.0.1:{port}' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

h1 = http(28081, '/get_height').get('height', 0)
h2 = http(38081, '/get_height').get('height', 0)
print('Node1 height:', h1)
print('Node2 height:', h2)

# Start mining on node2
r = http(38081, '/start_mining', {
    'miner_address': 'WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn',
    'threads_count': 2
})
print('Node2 mining start:', r)
"
""")

print("\n90 saniye bekleniyor (node2 mine denemesi)...")
time.sleep(90)

print("\n=== Final durum ===")
run(ssh, """python3 -c "
import urllib.request, json
TX = 'e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803'
def http(port, path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request(f'http://127.0.0.1:{port}' + path, data=d, headers={'Content-Type':'application/json'})
    else:
        req = urllib.request.Request(f'http://127.0.0.1:{port}' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

h1 = http(28081, '/get_height').get('height', 0)
h2 = http(38081, '/get_height').get('height', 0)
print(f'Node1: {h1}  Node2: {h2}')

r = http(28081, '/get_transactions', {'txs_hashes': [TX]})
txs = r.get('txs', [])
if txs:
    in_pool = txs[0].get('in_pool', True)
    bh = txs[0].get('block_height', 0)
    print(f'TX: in_pool={in_pool} block_height={bh}')
    if not in_pool:
        print('=== TX CONFIRMED! Block:', bh, '===')
pool = http(28081, '/get_transaction_pool').get('transactions', [])
print('Mempool:', len(pool))
"
""")

ssh.close()
