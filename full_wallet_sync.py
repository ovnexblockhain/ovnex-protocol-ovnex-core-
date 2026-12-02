#!/usr/bin/env python3
"""
Full wallet rescan + balance check
Kills old wallet-rpc, restarts v1.2.2 with LD_LIBRARY_PATH, waits for full sync
"""
import paramiko, time, json

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

def run(ssh, cmd, timeout=30):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  {out[:500]}")
    if err and len(err) < 300 and "warning" not in err.lower(): print(f"  ERR: {err[:200]}")
    return out, err

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Connected to Azure.")

# Kill existing wallet-rpc
print("\n[1] Eski wallet-rpc durduruluyor...")
run(ssh, "pkill -f ovnex-wallet-rpc 2>/dev/null; sleep 2")

# Ensure ldconfig knows about our libs
run(ssh, "sudo ldconfig 2>/dev/null || true")

# Start wallet-rpc with LD_LIBRARY_PATH - fresh start
print("\n[2] wallet-rpc v1.2.2 başlatılıyor...")
start_cmd = """export LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
rm -f /home/azureuser/ovnex/logs/wallet-rpc.log
nohup /home/azureuser/ovnex/bin/ovnex-wallet-rpc \
  --rpc-bind-port 28083 \
  --rpc-bind-ip 127.0.0.1 \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --daemon-address 127.0.0.1:28081 \
  --trusted-daemon \
  --disable-rpc-login \
  --log-level 2 \
  > /home/azureuser/ovnex/logs/wallet-rpc.log 2>&1 &
echo "Started PID: $!"
sleep 1
pgrep -c -f ovnex-wallet-rpc || echo "0 processes"
"""
run(ssh, start_cmd)

print("Wallet yüklenmesi için 25 saniye bekleniyor...")
time.sleep(25)

# Check process
print("\n[3] Süreç kontrolü:")
run(ssh, "pgrep -f ovnex-wallet-rpc | head -3 || echo 'NOT RUNNING'")
run(ssh, "tail -15 /home/azureuser/ovnex/logs/wallet-rpc.log | grep -v 'SSL peer'")

# Try rescan_blockchain RPC
print("\n[4] rescan_blockchain çalıştırılıyor...")
rescan = r"""python3 -c "
import urllib.request, json, time

def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    r = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {'error': str(e)}

print('Calling rescan_blockchain...')
r = rpc('rescan_blockchain', {'hard': False})
print('Result:', r)
"
"""
run(ssh, rescan, timeout=150)

print("\nRescan bekleniyor (30 saniye)...")
time.sleep(30)

# Check log for balance after rescan
print("\n[5] Rescan sonrası log kontrolü:")
run(ssh, "grep -E 'ZEPH|balance|Refresh' /home/azureuser/ovnex/logs/wallet-rpc.log | tail -20")

# Get balance via RPC
print("\n[6] get_balance RPC sorgusu:")
balance_rpc = r"""python3 -c "
import urllib.request, json

def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    r = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(r, timeout=20) as resp:
        return json.loads(resp.read())

# Try all_assets
try:
    r = rpc('get_balance', {'account_index': 0, 'all_assets': True})
    if 'result' in r:
        print('=== ALL ASSETS BALANCE ===')
        bal_map = r['result'].get('balances', {})
        print(r['result'])
    else:
        print('all_assets error:', r)
except Exception as e:
    print('all_assets exception:', e)

# Try default ZEPH
try:
    r = rpc('get_balance', {'account_index': 0})
    if 'result' in r:
        total = r['result'].get('balance', 0)
        unlocked = r['result'].get('unlocked_balance', 0)
        print(f'=== ZEPH BALANCE ===')
        print(f'Total: {total/1e8:.8f} OVNX ({total} atomic)')
        print(f'Unlocked: {unlocked/1e8:.8f} OVNX ({unlocked} atomic)')
    else:
        print('default balance error:', r)
except Exception as e:
    print('default exception:', e)
"
"""
run(ssh, balance_rpc, timeout=30)

# Also check the wallet log for the actual balance
print("\n[7] Wallet log - bakiye satırları:")
run(ssh, "grep -E 'ZEPH.*[0-9]+\\..*unlocked|Refresh done' /home/azureuser/ovnex/logs/wallet-rpc.log | tail -5")

ssh.close()
print("\nDone.")
