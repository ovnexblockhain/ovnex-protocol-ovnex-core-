#!/usr/bin/env python3
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

script = r"""python3 << 'PYEOF'
import urllib.request, json

def http(path):
    req = urllib.request.Request("http://127.0.0.1:28081" + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

def jrpc(m, p={}):
    d = json.dumps({"jsonrpc":"2.0","id":"0","method":m,"params":p}).encode()
    req = urllib.request.Request("http://127.0.0.1:28081/json_rpc", data=d, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

h = http("/get_height").get("height", 0)
print(f"Chain height: {h}")

ms = http("/mining_status")
print(f"Mining: active={ms.get('active')} speed={ms.get('speed')}H/s threads={ms.get('threads_count')}")

info = http("/get_info")
diff = info.get("difficulty", 0)
top_hash = info.get("top_block_hash", "?")
print(f"Difficulty: {diff}")
print(f"Top block: {top_hash[:40]}...")

bt = jrpc("getblocktemplate", {
    "wallet_address": "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn",
    "reserve_size": 60
})
if "result" in bt:
    res = bt["result"]
    diff = res.get("difficulty", 0)
    expected_reward = res.get("expected_reward", 0)
    tx_count = len(res.get("tx_hashes", []))
    height = res.get("height", 0)
    print(f"\nBlock template:")
    print(f"  Height: {height}")
    print(f"  Difficulty: {diff}")
    print(f"  Expected reward: {expected_reward/1e8:.8f} OVNX")
    print(f"  TX count: {tx_count}")
    print(f"  Status: {res.get('status')}")
    
    # Expected time to find block
    speed = ms.get("speed", 400)
    if speed > 0 and diff > 0:
        expected_seconds = diff / speed
        print(f"\n  At {speed}H/s, expected time: {expected_seconds:.0f}s ({expected_seconds/60:.1f} min)")
else:
    print("Block template error:", bt.get("error"))

# Check last block time
pool = http("/get_transaction_pool")
txs = pool.get("transactions", [])
print(f"\nMempool: {len(txs)} txs")
for tx in txs:
    print(f"  {tx.get('id_hash','?')[:40]}  fee={tx.get('fee',0)/1e8:.8f} OVNX  weight={tx.get('weight',0)}")
PYEOF
"""

stdin, stdout, stderr = ssh.exec_command(script, timeout=20)
print(stdout.read().decode("utf-8", errors="replace"))
ssh.close()
