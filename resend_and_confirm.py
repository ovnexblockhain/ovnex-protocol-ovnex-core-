#!/usr/bin/env python3
"""
Resend 100 OVNX transfer and wait for confirmation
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
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:600])
    if err and len(err) < 300: print("ERR:", err[:200])
    return out

# Restart wallet-rpc first
print("=== wallet-rpc yeniden başlatılıyor ===")
run(ssh, "pkill -f ovnex-wallet-rpc 2>/dev/null; sleep 2")
run(ssh, """export LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
nohup /home/azureuser/ovnex/bin/ovnex-wallet-rpc \
  --rpc-bind-port 28083 --rpc-bind-ip 127.0.0.1 \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --daemon-address 127.0.0.1:28081 \
  --trusted-daemon --disable-rpc-login \
  > /home/azureuser/ovnex/logs/wallet-rpc.log 2>&1 &
echo "PID: $!\"""")
print("15 saniye bekleniyor...")
time.sleep(15)

# Check height and balance
print("\n=== Mevcut durum ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())
h = http('/get_height').get('height', 0)
print(f'Chain height: {h}')
rpc('refresh')
r = rpc('get_balance', {'account_index': 0, 'all_assets': True})
for b in r.get('result', {}).get('balances', []):
    if b.get('balance', 0) > 0:
        print(f'Balance: {b[\"balance\"]/1e8:.4f} OVNX (unlocked: {b[\"unlocked_balance\"]/1e8:.4f})')
"
""")

# Send 100 OVNX
print(f"\n=== 100 OVNX gönderiliyor (2. deneme) ===")
print(f"Alıcı: {TEST_WALLET_ADDR}")
run(ssh, f"""python3 -c "
import urllib.request, json
def rpc(m, p={{}}):
    d = json.dumps({{'jsonrpc':'2.0','id':'0','method':m,'params':p}}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={{'Content-Type':'application/json'}})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())

r = rpc('transfer', {{
    'destinations': [{{'address': '{TEST_WALLET_ADDR}', 'amount': 10000000000}}],
    'source_asset': 'ZEPH',
    'destination_asset': 'ZEPH',
    'account_index': 0,
    'priority': 1,
    'get_tx_key': True,
    'do_not_relay': False,
}})
if 'result' in r:
    res = r['result']
    print(f'TX Hash: {{res.get(\"tx_hash\")}}')
    print(f'TX Key:  {{res.get(\"tx_key\")}}')
    print(f'Fee:     {{res.get(\"fee\", 0)/1e8:.8f}} OVNX')
    print(f'Amount:  {{res.get(\"amount\", 0)/1e8:.8f}} OVNX')
else:
    print(f'HATA: {{r.get(\"error\")}}')
"
""", timeout=120)

# Wait for confirmation
print("\n=== Blok onayı bekleniyor (120 saniye) ===")
time.sleep(120)

# Check confirmation
print("\n=== TX onay kontrolü ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'})
    else:
        req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())
def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())

h = http('/get_height').get('height', 0)
print(f'Chain height: {h}')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Mempool: {len(pool)} txs')

rpc('refresh')
r = rpc('get_transfers', {'out': True, 'in': False})
for tx in r.get('result', {}).get('out', []):
    bh = tx.get('height', 0)
    conf = tx.get('confirmations', 0)
    amt = tx.get('amount', 0)/1e8
    fee = tx.get('fee', 0)/1e8
    txid = tx.get('txid','?')
    if amt > 0:
        print(f'OUT TX: {txid[:32]}...')
        print(f'  Amount: {amt:.4f} OVNX  Fee: {fee:.8f} OVNX')
        print(f'  Block: {bh}  Confirmations: {conf}')
        if bh > 0:
            print(f'  === CONFIRMED at block {bh}! ===')
"
""")

ssh.close()
print("\nDone.")
