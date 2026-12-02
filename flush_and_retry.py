#!/usr/bin/env python3
"""
Drop the stuck TX from mempool and retry with higher fee
OR try mining with just 1 block via getblocktemplate + submitblock
"""
import paramiko, time, json, hashlib, struct, binascii

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
TX_HASH    = "e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

def run(ssh, cmd, timeout=30):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:800])
    if err and len(err) < 300: print("ERR:", err[:200])
    return out

# Check if there's a "flush_txpool" method
print("=== flush_txpool denemesi ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def jrpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28081/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

TX = 'e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803'
r = jrpc('flush_txpool', {'txids': [TX]})
print('flush_txpool:', r)
"
""")

print("\n=== Mempool durumu ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
pool = http('/get_transaction_pool').get('transactions', [])
print('Mempool:', len(pool), 'txs')
for tx in pool:
    print(' ', tx.get('id_hash','?')[:40])
"
""")

# If flush worked, we can resend
print("\n=== Height kontrolü ===")
run(ssh, r"""python3 -c "
import urllib.request, json
req = urllib.request.Request('http://127.0.0.1:28081/get_height')
with urllib.request.urlopen(req, timeout=10) as r:
    print(json.loads(r.read()))
"
""")

# Check if mining is now working (mempool empty)
time.sleep(60)

print("\n=== 60 saniye sonra height ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
print('Height:', http('/get_height').get('height'))
print('Mempool:', len(http('/get_transaction_pool').get('transactions', [])))
print('Mining:', http('/mining_status').get('active'))
"
""")

ssh.close()
