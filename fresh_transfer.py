#!/usr/bin/env python3
"""
Fresh transfer attempt:
1. Flush all pending TXs
2. Stop wallet-rpc
3. Rescan wallet from scratch
4. Restart wallet-rpc
5. Send fresh transfer
6. Monitor confirmation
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

# Step 1: Flush all mempool TXs
print("=== 1. Mempool temizle ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'})
    else:
        req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
def jrpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28081/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

pool = http('/get_transaction_pool').get('transactions', [])
print(f'Mempool: {len(pool)} txs')
for tx in pool:
    txid = tx.get('id_hash', '')
    r = jrpc('flush_txpool', {'txids': [txid]})
    print(f'Flushed {txid[:20]}: {r.get(\"result\",{}).get(\"status\")}')

# Verify empty
pool2 = http('/get_transaction_pool').get('transactions', [])
print(f'After flush: {len(pool2)} txs')
"
""")

# Step 2: Wait for clean block to mine
print("\n=== 2. Temiz blok için 90s bekleniyor ===")
time.sleep(90)

run(ssh, r"""python3 -c "
import urllib.request, json
req = urllib.request.Request('http://127.0.0.1:28081/get_height')
with urllib.request.urlopen(req, timeout=10) as r:
    h = json.loads(r.read()).get('height', 0)
print(f'Height: {h}')
"
""")

# Step 3: Kill wallet-rpc, delete wallet cache files (keep .keys)
print("\n=== 3. Wallet cache temizle ===")
run(ssh, "pkill -f ovnex-wallet-rpc 2>/dev/null; sleep 2")
run(ssh, "ls -la /home/azureuser/ovnex/wallet/")
# Remove wallet cache (not keys!) to force fresh state
run(ssh, "rm -f /home/azureuser/ovnex/wallet/founder.wallet /home/azureuser/ovnex/wallet/founder.wallet.address.txt 2>/dev/null; echo 'Cache removed (keys intact)'")
run(ssh, "ls -la /home/azureuser/ovnex/wallet/")

# Step 4: Read seed from secrets
print("\n=== 4. Seed dosyasını kontrol et ===")
run(ssh, "ls -la /home/azureuser/ovnex/wallet/*.keys 2>/dev/null || echo 'No .keys file'")

# Since we removed the .wallet file but kept .keys, wallet-rpc should regenerate it
# Start wallet-rpc -- it will create a new .wallet file from .keys
print("\n=== 5. wallet-rpc yeniden başlat ===")
run(ssh, """export LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
nohup /home/azureuser/ovnex/bin/ovnex-wallet-rpc \
  --rpc-bind-port 28083 --rpc-bind-ip 127.0.0.1 \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --daemon-address 127.0.0.1:28081 \
  --trusted-daemon --disable-rpc-login \
  > /home/azureuser/ovnex/logs/wallet-rpc.log 2>&1 &
echo "PID: $!\"""")
print("30 saniye bekleniyor (wallet reload + sync)...")
time.sleep(30)

# Check log
run(ssh, "tail -15 /home/azureuser/ovnex/logs/wallet-rpc.log | grep -v 'SSL'")

# Step 5: Send fresh transfer
print("\n=== 6. Yeni transfer ===")
run(ssh, f"""python3 -c "
import urllib.request, json
def rpc(m, p={{}}):
    d = json.dumps({{'jsonrpc':'2.0','id':'0','method':m,'params':p}}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={{'Content-Type':'application/json'}})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())

rpc('refresh')
r = rpc('transfer', {{
    'destinations': [{{'address': '{TEST_WALLET_ADDR}', 'amount': 10000000000}}],
    'source_asset': 'ZEPH', 'destination_asset': 'ZEPH',
    'account_index': 0, 'priority': 1,
    'get_tx_key': True, 'do_not_relay': False,
}})
if 'result' in r:
    res = r['result']
    print('TX Hash:', res.get('tx_hash'))
    print('TX Key:', res.get('tx_key'))
    print(f'Amount: {{res.get(\"amount\",0)/1e8:.8f}} OVNX')
    print(f'Fee: {{res.get(\"fee\",0)/1e8:.8f}} OVNX')
else:
    print('HATA:', r.get('error'))
"
""", timeout=120)

print("\n=== 7. 3 blok bekleniyor (180s) ===")
time.sleep(180)

# Final check
print("\n=== 8. FINAL SONUÇ ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'})
    else:
        req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())

h = http('/get_height').get('height')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Chain height: {h}')
print(f'Mempool: {len(pool)} txs')

rpc('refresh')
r = rpc('get_transfers', {'out': True})
out_txs = r.get('result', {}).get('out', [])
print(f'Outgoing TXs: {len(out_txs)}')
for tx in out_txs:
    bh = tx.get('height', 0)
    conf = tx.get('confirmations', 0)
    amt = tx.get('amount', 0)
    fee = tx.get('fee', 0)
    txid = tx.get('txid','?')
    if amt >= 10000000000:
        print()
        print('============================')
        print(f'TX Hash:       {txid}')
        print(f'Amount:        {amt/1e8:.8f} OVNX')
        print(f'Fee:           {fee/1e8:.8f} OVNX')
        print(f'Block Height:  {bh}')
        print(f'Confirmations: {conf}')
        if bh > 0:
            print(f'*** ONAYLANDI at block {bh}! ***')
        else:
            r2 = http('/get_transactions', {'txs_hashes': [txid]})
            for t in r2.get('txs', []):
                db = t.get('block_height', 0)
                ip = t.get('in_pool', True)
                if db > 0:
                    print(f'*** DAEMON CONFIRMED at block {db}! ***')
                elif ip:
                    print(f'Hala mempool - bekliyor')
        print('============================')
"
""")

ssh.close()
