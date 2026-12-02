#!/usr/bin/env python3
"""Wait for TX confirmation and report"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
TX_HASH    = "e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

script = r"""python3 << 'PYEOF'
import urllib.request, json, time

TX_HASH = "e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803"

def http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request("http://127.0.0.1:28081" + path, data=d, headers={"Content-Type":"application/json"})
    else:
        req = urllib.request.Request("http://127.0.0.1:28081" + path)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

for attempt in range(12):
    h = http("/get_height").get("height", 0)
    r = http("/get_transactions", {"txs_hashes": [TX_HASH]})
    txs = r.get("txs", [])
    in_pool = True
    block_height = 0
    for tx in txs:
        in_pool = tx.get("in_pool", True)
        block_height = tx.get("block_height", 0)
    
    pool_count = len(http("/get_transaction_pool").get("transactions", []))
    
    print(f"Attempt {attempt+1}: height={h} in_pool={in_pool} block_height={block_height} mempool={pool_count}")
    
    if not in_pool and block_height > 0:
        print(f"\n=== TX CONFIRMED! ===")
        print(f"TX Hash:      {TX_HASH}")
        print(f"Block Height: {block_height}")
        print(f"Chain Height: {h}")
        print(f"Confirmations: {h - block_height}")
        break
    
    time.sleep(30)
else:
    print(f"\nFinal state: height={h} in_pool={in_pool}")
    # Check mining
    ms = http("/mining_status")
    print(f"Mining: active={ms.get('active')} speed={ms.get('speed')}H/s")
PYEOF
"""

stdin, stdout, stderr = ssh.exec_command(script, timeout=400)
print(stdout.read().decode())
ssh.close()
