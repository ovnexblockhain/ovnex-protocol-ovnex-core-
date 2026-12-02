#!/usr/bin/env python3
"""
Use ovnex-wallet-cli directly (not wallet-rpc) to send 100 OVNX
This bypasses the ZPH/ZEPH asset_type issue in wallet_rpc_server.cpp
"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
TEST_WALLET_ADDR = "WtTSMDkwj3fRr2XtMU1JPqHCZ9BnVYPLFJjwhrLaDNq1aKx8ozBRqy35rXkbgJhvQ1TFMxW4FUcXRaouDjf571tw4URRqz4c3G"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

def run(ssh, cmd, timeout=60):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:700])
    return out

# Step 1: Flush current TX
print("=== 1. Flush current TX ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def jrpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28081/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Flushing {len(pool)} TXs...')
for tx in pool:
    r = jrpc('flush_txpool', {'txids': [tx.get('id_hash','')]})
    print(f'  {tx.get(\"id_hash\",\"\")[:20]}: {r.get(\"result\",{}).get(\"status\")}')
print('Mempool:', len(http('/get_transaction_pool').get('transactions', [])))
"
""")

# Step 2: Kill wallet-rpc
print("\n=== 2. wallet-rpc durdur ===")
run(ssh, "pkill -f ovnex-wallet-rpc 2>/dev/null; sleep 2; echo 'done'")

# Step 3: Wait for a clean block
print("\n=== 3. 90s bekle (temiz blok) ===")
time.sleep(90)
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Height: {h}  Mempool: {len(pool)}')
"
""")

# Step 4: Use wallet-cli to send transfer
# We'll create an expect script
print("\n=== 4. wallet-cli ile transfer ===")
# Create a script file on Azure to do the CLI transfer
cli_script = f"""#!/usr/bin/expect -f
set timeout 120
spawn env LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu /home/azureuser/ovnex/bin/ovnex-wallet-cli --wallet-file /home/azureuser/ovnex/wallet/founder.wallet --password ovnex_secure_2026 --daemon-address 127.0.0.1:28081 --trusted-daemon --log-level 1
expect "\\[ovnex"
send "refresh\\r"
expect "\\[ovnex"
send "transfer {TEST_WALLET_ADDR} 100\\r"
expect {{
    "Transaction successfully sent" {{
        send "\\r"
        puts "TRANSFER SUCCESS"
    }}
    "Error" {{
        puts "TRANSFER ERROR"
    }}
    timeout {{
        puts "TIMEOUT"
    }}
}}
expect "\\[ovnex"
send "exit\\r"
expect eof
"""

# Check if expect is available
out = run(ssh, "which expect 2>/dev/null || echo 'NOT FOUND'")
if "NOT FOUND" in out:
    print("expect yok - Python pexpect deneyelim")
    # Alternative: use pexpect or manual approach
    # Let's try with a Python script that uses subprocess with stdin
    
    # Write a Python helper on Azure
    py_cli = f"""#!/usr/bin/env python3
import subprocess, time, threading

ADDR = '{TEST_WALLET_ADDR}'
WALLET = '/home/azureuser/ovnex/wallet/founder.wallet'
BINARY = '/home/azureuser/ovnex/bin/ovnex-wallet-cli'

import os
env = os.environ.copy()
env['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu'

proc = subprocess.Popen(
    [BINARY, '--wallet-file', WALLET, '--password', 'ovnex_secure_2026',
     '--daemon-address', '127.0.0.1:28081', '--trusted-daemon', '--log-level', '1'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    env=env, text=True, bufsize=1
)

def reader(p):
    for line in p.stdout:
        print('CLI:', line.rstrip())
        if 'Transaction successfully sent' in line or 'unsigned_zephyr' in line or 'Error' in line:
            break

t = threading.Thread(target=reader, args=(proc,))
t.start()

time.sleep(20)  # Wait for wallet to load
proc.stdin.write('refresh\\n')
proc.stdin.flush()
time.sleep(5)
proc.stdin.write(f'transfer {{ADDR}} 100\\n')
proc.stdin.flush()
time.sleep(30)  # Wait for transaction
proc.stdin.write('exit\\n')
proc.stdin.flush()
proc.wait(timeout=60)
"""
    run(ssh, f"cat > /tmp/cli_transfer.py << 'PYEOF'\n{py_cli}\nPYEOF")
    run(ssh, "python3 /tmp/cli_transfer.py 2>&1", timeout=120)
else:
    # Use expect
    run(ssh, f"cat > /tmp/transfer.exp << 'EXPEOF'\n{cli_script}\nEXPEOF")
    run(ssh, "expect /tmp/transfer.exp 2>&1", timeout=120)

# Step 5: Check result
print("\n=== 5. Sonuç ===")
time.sleep(10)
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Height: {h}  Mempool: {len(pool)}')
for tx in pool:
    print(f'  TX: {tx.get(\"id_hash\",\"?\")[:40]}  fee={tx.get(\"fee\",0)/1e8:.8f}')
"
""")

ssh.close()
