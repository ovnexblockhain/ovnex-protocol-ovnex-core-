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
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  {out[:500]}")
    if err and len(err) < 300: print(f"  ERR: {err[:200]}")
    return out

# Check the actual mining failure log
print("=== Log dosyasından mined block failed mesajı ===")
run(ssh, "grep -n 'mined block failed\\|FAILED\\|fail.*verif\\|verif.*fail' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | tail -20 || journalctl -u ovnex-node1 --no-pager -n 50 2>/dev/null | grep -i 'mined\\|fail\\|error' | tail -20")

# Check if it's a wallet lock issue
print("\n=== Wallet lock kontrolü ===")
run(ssh, "ls -la /home/azureuser/ovnex/wallet/founder.wallet* 2>/dev/null")

# Stop wallet-rpc temporarily (might be interfering)  
print("\n=== Wallet-rpc durduruluyor ===")
run(ssh, "pkill -f ovnex-wallet-rpc 2>/dev/null; sleep 2")

# Restart node1 service
print("\n=== Node1 restart ===")
run(ssh, "sudo systemctl restart ovnex-node1")
time.sleep(15)
run(ssh, "sudo systemctl is-active ovnex-node1")

# Check if it's mining now
time.sleep(10)
print("\n=== Height + Mining status ===")
run(ssh, """python3 -c "
import urllib.request, json, time
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
print('Height:', http('/get_height').get('height'))
print('Mining:', http('/mining_status').get('active'))
print('Speed:', http('/mining_status').get('speed'))
"
""")

# Wait 2 minutes for a block
print("\n2 dakika bekleniyor (blok için)...")
time.sleep(120)

# Check again
print("\n=== Final kontrol ===")
run(ssh, """python3 -c "
import urllib.request, json
TX = 'e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803'
def http(path, data=None):
    d = json.dumps(data).encode() if data else None
    req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'} if d else {})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height')
r = http('/get_transactions', {'txs_hashes': [TX]})
txs = r.get('txs', [])
in_pool = txs[0].get('in_pool', True) if txs else True
bh = txs[0].get('block_height', 0) if txs else 0
pool_n = len(http('/get_transaction_pool').get('transactions', []))
print(f'Height: {h}  TX in_pool: {in_pool}  Block: {bh}  Mempool: {pool_n}')
ms = http('/mining_status')
print(f'Mining: active={ms.get(\"active\")} speed={ms.get(\"speed\")}H/s')
if not in_pool and bh > 0:
    print('TX CONFIRMED at block', bh)
"
""")

ssh.close()
