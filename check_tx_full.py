#!/usr/bin/env python3
import paramiko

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

# DAEMON uses different RPC structure for some methods
def daemon_http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request("http://127.0.0.1:28081" + path, data=d, headers={"Content-Type":"application/json"})
    else:
        req = urllib.request.Request("http://127.0.0.1:28081" + path)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

def daemon_jsonrpc(m, p={}):
    d = json.dumps({"jsonrpc":"2.0","id":"0","method":m,"params":p}).encode()
    req = urllib.request.Request("http://127.0.0.1:28081/json_rpc", data=d, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

def wallet_rpc(m, p={}):
    d = json.dumps({"jsonrpc":"2.0","id":"0","method":m,"params":p}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=d, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())

# Height via HTTP
h = daemon_http("/get_height")
print("Chain height:", h.get("height", "?"))

# Check TX via daemon HTTP
print("\nChecking TX via daemon...")
try:
    r = daemon_http("/get_transactions", {"txs_hashes": [TX_HASH], "decode_as_json": False})
    res = r
    txs_found = res.get("txs", [])
    not_found = res.get("missed_tx", [])
    if txs_found:
        for tx in txs_found:
            in_pool = tx.get("in_pool", False)
            block_height = tx.get("block_height", 0)
            print("TX FOUND!")
            print("  In pool: " + str(in_pool))
            print("  Block height: " + str(block_height))
    elif TX_HASH in not_found:
        print("TX missed (not found anywhere)")
    else:
        print("TX status unclear:", res.keys())
except Exception as e:
    print("TX lookup error:", e)

# Mempool
print("\nMempool:")
try:
    r = daemon_http("/get_transaction_pool")
    txs = r.get("transactions", [])
    print("  Count:", len(txs))
    for tx in txs:
        txid = tx.get("id_hash", "")
        print("  " + txid[:40])
        if txid == TX_HASH:
            print("  *** OUR TX IS HERE ***")
except Exception as e:
    print("  Mempool error:", e)

# Wallet side
print("\nWallet refresh...")
wallet_rpc("refresh")
r = wallet_rpc("get_transfers", {"out": True, "in": False})
out_txs = r.get("result", {}).get("out", [])
print("Outgoing txs:", len(out_txs))
for tx in out_txs:
    if tx.get("txid") == TX_HASH:
        print("  Height: " + str(tx.get("height")))
        print("  Confirmations: " + str(tx.get("confirmations")))
        print("  Amount: " + str(tx.get("amount",0)/1e8) + " OVNX")
        print("  Destinations:")
        for dest in tx.get("destinations", []):
            print("    -> " + dest.get("address","")[:40] + " " + str(dest.get("amount",0)/1e8) + " OVNX")

PYEOF
"""

stdin, stdout, stderr = ssh.exec_command(script, timeout=60)
print(stdout.read().decode())
ssh.close()
