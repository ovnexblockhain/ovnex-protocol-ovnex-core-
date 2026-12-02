#!/usr/bin/env python3
"""
Fix libprotobuf.so.23 and start wallet-rpc with LD_LIBRARY_PATH
"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

def run(ssh, cmd, timeout=60):
    print(f"$ {cmd[:120]}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  OUT: {out[:500]}")
    if err and len(err) < 400: print(f"  ERR: {err[:300]}")
    return out, err

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Connected.")

# Check what libs we have
print("\n--- Mevcut lib durumu ---")
run(ssh, "ls -lh /home/azureuser/ovnex/lib/ 2>/dev/null || echo 'lib dir empty/missing'")
run(ssh, "find /home/azureuser/ovnex/lib -name 'libprotobuf*' 2>/dev/null || echo 'libprotobuf not in ovnex/lib'")

# Check system-wide
run(ssh, "find /usr/lib /usr/local/lib -name 'libprotobuf*' 2>/dev/null | head -10 || echo 'not found system-wide'")
run(ssh, "ldconfig -p | grep protobuf | head -10")

# Try to install system protobuf if missing
print("\n--- libprotobuf.so.23 kurma girişimi ---")
run(ssh, "sudo apt-get install -y libprotobuf23 2>&1 | tail -5", timeout=60)

# Check again after apt
run(ssh, "ldconfig -p | grep protobuf")
run(ssh, "find /usr/lib -name 'libprotobuf.so.23*' 2>/dev/null")

# If libprotobuf.so.23 not found, check if we have .32 and can symlink
out, _ = run(ssh, "ldconfig -p | grep 'libprotobuf.so'")
print(f"\nMevcut protobuf: {out}")

# Create symlink if needed
symlink_script = """
# Check if .so.23 exists
if ldconfig -p | grep -q 'libprotobuf.so.23'; then
    echo "libprotobuf.so.23 mevcut - sorun yok"
elif find /usr/lib* -name 'libprotobuf.so.*' 2>/dev/null | grep -q .; then
    # Find what version we have
    LIBFILE=$(find /usr/lib* -name 'libprotobuf.so.*' 2>/dev/null | grep -v 'lite' | head -1)
    echo "Mevcut: $LIBFILE"
    # Create symlink to .so.23
    sudo ln -sf $LIBFILE /usr/lib/x86_64-linux-gnu/libprotobuf.so.23 2>/dev/null || true
    sudo ldconfig
    echo "Symlink oluşturuldu"
elif [ -f /home/azureuser/ovnex/lib/libprotobuf.so.23 ]; then
    echo "ovnex/lib içinde mevcut"
else
    echo "YOKTUR - apt install gerekiyor"
fi
ldconfig -p | grep protobuf
"""
run(ssh, symlink_script, timeout=30)

# Fix: Ensure LD_LIBRARY_PATH is set when starting wallet-rpc
# Update /etc/ld.so.conf.d if needed
run(ssh, "echo '/home/azureuser/ovnex/lib' | sudo tee /etc/ld.so.conf.d/ovnex.conf && sudo ldconfig")
run(ssh, "sudo ldconfig -p | grep protobuf")

# Kill any existing wallet-rpc
run(ssh, "pkill -f 'ovnex-wallet-rpc' 2>/dev/null || true")
time.sleep(2)

# Start wallet-rpc with LD_LIBRARY_PATH
print("\n--- wallet-rpc LD_LIBRARY_PATH ile baslatiliyor ---")
wallet_start = """
export LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
mkdir -p /home/azureuser/ovnex/logs
nohup /home/azureuser/ovnex/bin/ovnex-wallet-rpc \
  --rpc-bind-port 28083 \
  --rpc-bind-ip 127.0.0.1 \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --daemon-address 127.0.0.1:28081 \
  --trusted-daemon \
  --disable-rpc-login \
  --log-level 1 \
  > /home/azureuser/ovnex/logs/wallet-rpc.log 2>&1 &
echo "PID: $!"
"""
run(ssh, wallet_start)
print("Waiting 20 seconds for wallet-rpc to load...")
time.sleep(20)

# Check if running
run(ssh, "pgrep -f 'ovnex-wallet-rpc' | head -3 || echo 'NOT RUNNING'")
run(ssh, "tail -30 /home/azureuser/ovnex/logs/wallet-rpc.log")

# Try get_balance
print("\n--- get_balance RPC call ---")
balance_script = """python3 -c "
import urllib.request, json

def rpc(method, params={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':method,'params':params}).encode()
    r = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=15) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {'error': str(e)}

r = rpc('refresh')
print('Refresh:', r.get('result', r.get('error')))
r = rpc('get_balance', {'account_index': 0, 'address_indices': []})
if 'result' in r:
    b = r['result']
    total = b.get('balance', 0)
    unlocked = b.get('unlocked_balance', 0)
    print(f'=== KURUCU CUZDAN BAKİYESİ ===')
    print(f'Total:    {total/1e8:.8f} OVNX')
    print(f'Unlocked: {unlocked/1e8:.8f} OVNX')
    print(f'Atomic total: {total}')
    print(f'Atomic unlocked: {unlocked}')
else:
    print('Error:', r)
"
"""
run(ssh, balance_script, timeout=60)

ssh.close()
print("\nDone.")
