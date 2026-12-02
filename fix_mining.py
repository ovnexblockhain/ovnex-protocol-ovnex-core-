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
    if out: print(f"  {out[:400]}")
    if err and len(err) < 200: print(f"  ERR: {err[:150]}")
    return out

# Check detailed node1 log
print("=== Node1 son log (mined block failed) ===")
run(ssh, "sudo journalctl -u ovnex-node1 --no-pager -n 20 --since '10 minutes ago' 2>/dev/null | grep -E 'mined|FAILED|fail|error|ERROR' | tail -20")

# Check the actual node1 service file to see mining address
print("\n=== Node1 servis dosyası ===")
run(ssh, "cat /etc/systemd/system/ovnex-node1.service")

# Check blockchain consistency
print("\n=== Blockchain durumu ===")
run(ssh, "curl -s http://127.0.0.1:28081/get_info 2>/dev/null")

# Try stop mining and restart
print("\n=== Mining stop/start ===")
run(ssh, """python3 -c "
import urllib.request, json
def http(path, data=None):
    d = json.dumps(data).encode() if data else None
    req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'} if d else {})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())
print('stop mining:', http('/stop_mining'))
import time; time.sleep(2)
print('start mining:', http('/start_mining', {'miner_address': 'WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn', 'threads_count': 1}))
"
""")

# Wait for block
print("\nBlok için 90 saniye bekleniyor...")
time.sleep(90)

# Check height
print("\n=== Yükseklik kontrolü ===")
run(ssh, "curl -s http://127.0.0.1:28081/get_height")

# Check TX
print("\n=== TX durumu ===")
run(ssh, f"""python3 -c "
import urllib.request, json
def http(path, data=None):
    d = json.dumps(data).encode() if data else None
    req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={{'Content-Type':'application/json'}} if d else {{}})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())
TX = 'e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803'
r = http('/get_transactions', {{'txs_hashes': [TX]}})
for tx in r.get('txs', []):
    print('In pool:', tx.get('in_pool'))
    print('Block height:', tx.get('block_height'))
pool = http('/get_transaction_pool')
print('Mempool count:', len(pool.get('transactions', [])))
"
""")

ssh.close()
