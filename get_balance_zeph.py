#!/usr/bin/env python3
"""Query wallet balance with ZEPH asset_type (Zephyr fork compatibility)"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Connected.")

balance_script = r"""python3 << 'PYEOF'
import urllib.request, json

def rpc(method, params={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':method,'params':params}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

print("=== Wallet address ===")
r = rpc('get_address', {'account_index': 0})
if 'result' in r:
    print("Address:", r['result'].get('address', 'N/A'))

print("\n=== Refresh ===")
r = rpc('refresh', {'start_height': 0})
print("Blocks fetched:", r.get('result', {}).get('blocks_fetched', 'err'), r.get('error', ''))

print("\n=== Balance (asset_type: ZEPH) ===")
r = rpc('get_balance', {'account_index': 0, 'address_indices': [], 'asset_type': 'ZEPH'})
if 'result' in r:
    b = r['result']
    total = b.get('balance', 0)
    unlocked = b.get('unlocked_balance', 0)
    print(f"ZEPH total:    {total/1e8:.8f}")
    print(f"ZEPH unlocked: {unlocked/1e8:.8f}")
    print(f"Atomic total: {total}")
else:
    print("Error:", r.get('error'))

print("\n=== Balance (no asset_type - default) ===")
r = rpc('get_balance', {'account_index': 0})
if 'result' in r:
    b = r['result']
    total = b.get('balance', 0)
    unlocked = b.get('unlocked_balance', 0)
    print(f"Default total:    {total/1e8:.8f}")
    print(f"Default unlocked: {unlocked/1e8:.8f}")
    print(f"Atomic: {total} / {unlocked}")
else:
    print("Error:", r.get('error'))
PYEOF
"""
stdin, stdout, stderr = ssh.exec_command(balance_script, timeout=60)
print(stdout.read().decode())
err = stderr.read().decode()
if err: print("STDERR:", err[:300])

# Also get the full log line
print("\n--- Wallet log balance lines ---")
stdin, stdout, stderr = ssh.exec_command("grep -E 'ZEPH|OVNX|balance|Balance' /home/azureuser/ovnex/logs/wallet-rpc.log | tail -20", timeout=10)
print(stdout.read().decode())

ssh.close()
