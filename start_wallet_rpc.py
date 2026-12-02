#!/usr/bin/env python3
"""
Start ovnex-wallet-rpc with founder.wallet on Azure
Then query get_balance via RPC
"""
import paramiko, time, json, subprocess

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
WALLET_PASS = "ovnex_secure_2026"

def run(ssh, cmd, timeout=30):
    print(f"$ {cmd[:120]}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  OUT: {out[:400]}")
    if err and "warning" not in err.lower() and len(err) < 300: print(f"  ERR: {err[:200]}")
    return out, err

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Connected.")

# Check if founder.wallet exists
print("\n--- Checking wallet file ---")
out, _ = run(ssh, "ls -lh /home/azureuser/ovnex/wallet/founder.wallet 2>/dev/null || echo 'NOT FOUND'")

# Kill any existing wallet-rpc
run(ssh, "pkill -f ovnex-wallet-rpc 2>/dev/null || true")
time.sleep(2)

# Check if wallet file exists, create if not
if "NOT FOUND" in out or not out:
    print("\nWallet dosyasi yok - seed'den restore edilmeli!")
    print("Seed dosyasi kontrol ediliyor...")
    # We'll need the seed - for now just try to open with existing file
    run(ssh, "ls -la /home/azureuser/ovnex/wallet/ 2>/dev/null")
else:
    print("Wallet dosyasi mevcut.")

# Start wallet-rpc as background service
print("\n--- wallet-rpc baslatiliyor ---")
wallet_rpc_cmd = (
    "nohup /home/azureuser/ovnex/bin/ovnex-wallet-rpc "
    "--rpc-bind-port 28083 "
    "--rpc-bind-ip 127.0.0.1 "
    "--wallet-file /home/azureuser/ovnex/wallet/founder.wallet "
    "--password ovnex_secure_2026 "
    "--daemon-address 127.0.0.1:28081 "
    "--trusted-daemon "
    "--disable-rpc-login "
    "--log-level 1 "
    "> /home/azureuser/ovnex/logs/wallet-rpc.log 2>&1 &"
)
run(ssh, wallet_rpc_cmd)
print("Wallet-rpc başlatıldı, 15 saniye bekleniyor...")
time.sleep(15)

# Check if it started
run(ssh, "pgrep -la ovnex-wallet-rpc || echo 'NOT RUNNING'")

# Check log for errors
print("\n--- wallet-rpc log (son 20 satir) ---")
out, _ = run(ssh, "tail -20 /home/azureuser/ovnex/logs/wallet-rpc.log 2>/dev/null || echo 'No log yet'")

# Try get_balance RPC
print("\n--- get_balance RPC ---")
get_balance_script = """
python3 -c "
import urllib.request, json

req_data = json.dumps({
    'jsonrpc': '2.0',
    'id': '0',
    'method': 'get_balance',
    'params': {'account_index': 0, 'address_indices': []}
}).encode()

req = urllib.request.Request(
    'http://127.0.0.1:28083/json_rpc',
    data=req_data,
    headers={'Content-Type': 'application/json'}
)
try:
    with urllib.request.urlopen(req, timeout=10) as r:
        resp = json.loads(r.read())
        bal = resp.get('result', {})
        total = bal.get('balance', 0)
        unlocked = bal.get('unlocked_balance', 0)
        print(f'Total balance: {total/1e8:.8f} OVNX')
        print(f'Unlocked balance: {unlocked/1e8:.8f} OVNX')
        print(f'Raw atomic total: {total}')
        print(f'Raw atomic unlocked: {unlocked}')
except Exception as e:
    print(f'RPC Error: {e}')
"
"""
run(ssh, get_balance_script, timeout=30)

# Also try refresh first
print("\n--- Trying refresh + balance ---")
refresh_script = """
python3 -c "
import urllib.request, json, time

def rpc(method, params={}):
    req_data = json.dumps({
        'jsonrpc': '2.0', 'id': '0',
        'method': method, 'params': params
    }).encode()
    req = urllib.request.Request(
        'http://127.0.0.1:28083/json_rpc',
        data=req_data,
        headers={'Content-Type': 'application/json'}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())
    except Exception as e:
        return {'error': str(e)}

# Refresh wallet
print('Refreshing wallet...')
r = rpc('refresh')
print(f'Refresh: {r}')

# Get balance
r = rpc('get_balance', {'account_index': 0, 'address_indices': []})
if 'result' in r:
    bal = r['result']
    total = bal.get('balance', 0)
    unlocked = bal.get('unlocked_balance', 0)
    print(f'=== KURUCU CUZDAN BAKİYESİ ===')
    print(f'Total:    {total/1e8:.8f} OVNX ({total} atomic)')
    print(f'Unlocked: {unlocked/1e8:.8f} OVNX ({unlocked} atomic)')
    print(f'Per block dev fee (est): {2109 * 9250640869 * 0.05 / 1e8:.4f} OVNX from {2109} blocks')
else:
    print(f'Balance error: {r}')
"
"""
run(ssh, refresh_script, timeout=60)

ssh.close()
print("\nDone.")
