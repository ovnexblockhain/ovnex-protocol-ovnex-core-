#!/usr/bin/env python3
"""
Decode the pending TX from mempool and show its structure
"""
import paramiko

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

script = r"""python3 << 'PYEOF'
import urllib.request, json

def http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request("http://127.0.0.1:28081" + path, data=d, headers={"Content-Type":"application/json"})
    else:
        req = urllib.request.Request("http://127.0.0.1:28081" + path)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())

# Get TX from mempool
pool = http("/get_transaction_pool")
txs = pool.get("transactions", [])
print(f"Mempool count: {len(txs)}")
for tx in txs:
    txid = tx.get("id_hash", "?")
    print(f"\nTX: {txid}")
    print(f"  fee: {tx.get('fee', 0)}")
    print(f"  weight: {tx.get('weight', 0)}")
    print(f"  kept_by_block: {tx.get('kept_by_block', False)}")
    print(f"  do_not_relay: {tx.get('do_not_relay', False)}")
    
    # Decode TX
    r = http("/get_transactions", {"txs_hashes": [txid], "decode_as_json": True})
    for t in r.get("txs", []):
        in_pool = t.get("in_pool", True)
        bh = t.get("block_height", 0)
        print(f"  in_pool: {in_pool}")
        print(f"  block_height: {bh}")
        # Try to get decoded TX JSON
        json_str = t.get("as_json", "")
        if json_str:
            try:
                tx_data = json.loads(json_str)
                print(f"  pricing_record_height: {tx_data.get('pricing_record_height', 'N/A')}")
                print(f"  amount_burnt: {tx_data.get('amount_burnt', 0)}")
                print(f"  amount_minted: {tx_data.get('amount_minted', 0)}")
                print(f"  version: {tx_data.get('version', 0)}")
                print(f"  unlock_time: {tx_data.get('unlock_time', 0)}")
                vin = tx_data.get("vin", [])
                vout = tx_data.get("vout", [])
                print(f"  vin count: {len(vin)}")
                print(f"  vout count: {len(vout)}")
                for i, out in enumerate(vout[:3]):
                    print(f"  vout[{i}]: amount={out.get('amount')} target_type={list(out.get('target',{}).keys())}")
            except Exception as e:
                print(f"  JSON parse error: {e}")
                print(f"  Raw json (first 200): {json_str[:200]}")
PYEOF
"""

stdin, stdout, stderr = ssh.exec_command(script, timeout=30)
print(stdout.read().decode("utf-8", errors="replace"))
ssh.close()
