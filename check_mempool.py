#!/usr/bin/env python3
import paramiko, json

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
TX_HASH    = "e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

script = r"""python3 << 'PYEOF'
import urllib.request, json

TX_HASH = "e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803"

def rpc_daemon(m, p={}):
    d = json.dumps({"jsonrpc":"2.0","id":"0","method":m,"params":p}).encode()
    req = urllib.request.Request("http://127.0.0.1:28081/json_rpc", data=d, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

def rpc_wallet(m, p={}):
    d = json.dumps({"jsonrpc":"2.0","id":"0","method":m,"params":p}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=d, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

# Check height
h = rpc_daemon("get_height").get("result", {}).get("height", 0)
print("Chain height:", h)

# Check mempool - daemon level
try:
    r = rpc_daemon("get_transaction_pool")
    txs = r.get("result", {}).get("transactions", [])
    print("Mempool transactions:", len(txs))
    for tx in txs:
        txid = tx.get("id_hash", "")
        print("  " + txid[:40] + " " + str(tx.get("fee", 0)))
        if txid == TX_HASH:
            print("  *** OUR TX IS IN MEMPOOL ***")
except Exception as e:
    print("Mempool error:", e)

# Check via get_transactions
try:
    r = rpc_daemon("get_transactions", {"txs_hashes": [TX_HASH], "decode_as_json": False})
    res = r.get("result", {})
    txs_found = res.get("txs", [])
    not_found = res.get("missed_tx", [])
    print("\nTX lookup result:")
    if txs_found:
        for tx in txs_found:
            in_pool = tx.get("in_pool", False)
            block_height = tx.get("block_height", 0)
            block_timestamp = tx.get("block_timestamp", 0)
            print("  Found in blockchain!")
            print("  In pool: " + str(in_pool))
            print("  Block height: " + str(block_height))
            print("  Block timestamp: " + str(block_timestamp))
    if TX_HASH in not_found:
        print("  TX NOT FOUND (not in chain yet or dropped)")
except Exception as e:
    print("TX lookup error:", e)

# Wallet outgoing
rpc_wallet("refresh")
r = rpc_wallet("get_transfers", {"out": True, "in": False})
for tx in r.get("result", {}).get("out", []):
    if tx.get("txid") == TX_HASH:
        print("\nWallet outgoing TX:")
        print("  Height: " + str(tx.get("height")))
        print("  Confirmations: " + str(tx.get("confirmations")))
        print("  Amount: " + str(tx.get("amount",0)/1e8))
PYEOF
"""

stdin, stdout, stderr = ssh.exec_command(script, timeout=60)
print(stdout.read().decode())
ssh.close()
