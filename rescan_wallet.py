#!/usr/bin/env python3
"""
Rescan the blockchain from height 0 to sync founder wallet balance
"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

def run(ssh, cmd, timeout=30):
    print(f"$ {cmd[:120]}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  OUT: {out[:600]}")
    if err and len(err) < 400: print(f"  ERR: {err[:300]}")
    return out, err

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Connected.")

# Check wallet-rpc is running
out, _ = run(ssh, "pgrep -f 'ovnex-wallet-rpc' | head -1")
if not out:
    print("wallet-rpc ÇALIŞMIYOR - yeniden başlatılıyor...")
    run(ssh, """export LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
nohup /home/azureuser/ovnex/bin/ovnex-wallet-rpc --rpc-bind-port 28083 --rpc-bind-ip 127.0.0.1 --wallet-file /home/azureuser/ovnex/wallet/founder.wallet --password ovnex_secure_2026 --daemon-address 127.0.0.1:28081 --trusted-daemon --disable-rpc-login --log-level 1 > /home/azureuser/ovnex/logs/wallet-rpc.log 2>&1 &""")
    time.sleep(15)
else:
    print(f"wallet-rpc çalışıyor (PID: {out})")

# Check wallet log for sync info
print("\n--- Wallet log ---")
run(ssh, "tail -20 /home/azureuser/ovnex/logs/wallet-rpc.log")

# Try rescan_bc via RPC (triggers full rescan from height 0)
rescan_script = """python3 << 'PYEOF'
import urllib.request, json, time

def rpc(method, params={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':method,'params':params}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {'error': str(e)}

# First check wallet address
print("=== Checking wallet address ===")
r = rpc('get_address', {'account_index': 0})
if 'result' in r:
    addr = r['result'].get('address', 'N/A')
    print(f"Wallet address: {addr}")
else:
    print(f"Address error: {r}")

# Try refresh with start height 0
print("\n=== Refresh from height 0 ===")
r = rpc('refresh', {'start_height': 0})
print(f"Refresh result: {r}")

# Check balance
print("\n=== Balance check ===")
r = rpc('get_balance', {'account_index': 0, 'address_indices': []})
if 'result' in r:
    b = r['result']
    total = b.get('balance', 0)
    unlocked = b.get('unlocked_balance', 0)
    per_subaddr = b.get('per_subaddress', [])
    print(f"Total:    {total/1e8:.8f} OVNX ({total} atomic)")
    print(f"Unlocked: {unlocked/1e8:.8f} OVNX ({unlocked} atomic)")
    print(f"Sub-addrs: {len(per_subaddr)}")
    for sa in per_subaddr:
        print(f"  [{sa.get('account_index')}/{sa.get('address_index')}]: {sa.get('balance',0)/1e8:.8f} OVNX")
else:
    print(f"Balance error: {r}")

PYEOF
"""
print("\n--- Wallet RPC calls ---")
run(ssh, rescan_script, timeout=60)

# If balance is still 0, try rescan_blockchain
print("\n--- Trying rescan_blockchain (may take a while) ---")
rescan2 = """python3 << 'PYEOF'
import urllib.request, json, time

def rpc(method, params={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':method,'params':params}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {'error': str(e)}

print("Starting rescan_bc from height 0...")
r = rpc('rescan_bc', {'hard': False})
print(f"rescan_bc: {r}")

time.sleep(10)

print("Checking balance after rescan...")
r = rpc('get_balance', {'account_index': 0, 'address_indices': []})
if 'result' in r:
    b = r['result']
    total = b.get('balance', 0)
    unlocked = b.get('unlocked_balance', 0)
    print(f"=== KURUCU CÜZDAN BAKİYESİ (v1.2.2) ===")
    print(f"Total:    {total/1e8:.8f} OVNX")
    print(f"Unlocked: {unlocked/1e8:.8f} OVNX")
    if total == 0:
        print("UYARI: Hala 0 - wallet sync edilmemiş olabilir")
        print("Önce rescan tamamlanmasi beklenebilir, tekrar deneyin")
else:
    print(f"Error: {r}")
PYEOF
"""
run(ssh, rescan2, timeout=180)

# Check log again
print("\n--- Son wallet log ---")
run(ssh, "tail -40 /home/azureuser/ovnex/logs/wallet-rpc.log | grep -v 'SSL peer'")

ssh.close()
print("Done.")
