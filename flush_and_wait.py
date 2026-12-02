#!/usr/bin/env python3
"""
Flush TX, wait for block, then resend TX quickly
"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
TEST_WALLET_ADDR = "WtTSMDkwj3fRr2XtMU1JPqHCZ9BnVYPLFJjwhrLaDNq1aKx8ozBRqy35rXkbgJhvQ1TFMxW4FUcXRaouDjf571tw4URRqz4c3G"
TX2 = "8c06025753e7e21f7dd1e2a51eb4a7b73761674700db915a5a4c08f9e8d86966"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

def run(ssh, cmd, timeout=30):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:700])
    return out

print("=== TX2 flush ===")
run(ssh, f"""python3 -c "
import urllib.request, json
def jrpc(m, p={{}}):
    d = json.dumps({{'jsonrpc':'2.0','id':'0','method':m,'params':p}}).encode()
    req = urllib.request.Request('http://127.0.0.1:28081/json_rpc', data=d, headers={{'Content-Type':'application/json'}})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
r = jrpc('flush_txpool', {{'txids': ['{TX2}']}})
print('flush:', r)
"
""")

print("\n90 saniye bekleniyor (mempool empty, blok gelmeli)...")
time.sleep(90)

run(ssh, r"""python3 -c "
import urllib.request, json
def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
h = http('/get_height').get('height')
pool = http('/get_transaction_pool').get('transactions', [])
ms = http('/mining_status')
print(f'Height: {h}  Mempool: {len(pool)}  Speed: {ms.get(\"speed\")}H/s')
"
""")

print("\n=== wallet-rpc başlat + transfer ===")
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
print("20 saniye bekleniyor...")
time.sleep(20)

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
    'account_index': 0, 'priority': 2,
    'get_tx_key': True, 'do_not_relay': False,
}})
if 'result' in r:
    res = r['result']
    print(f'TX: {{res.get(\"tx_hash\")}}')
    print(f'Fee: {{res.get(\"fee\",0)/1e8:.8f}} OVNX')
    print(f'Amount: {{res.get(\"amount\",0)/1e8:.8f}} OVNX')
else:
    print(f'HATA: {{r.get(\"error\")}}')
"
""", timeout=120)

print("\n=== Log temizle + 3 blok bekle (180s) ===")
run(ssh, "echo '' > /home/azureuser/ovnex/logs/node1.log")
time.sleep(180)

run(ssh, r"""grep -nE '(error|fail|FAIL|mined block|verif|pricing|Coinbase|mismatch|OVNEX.*tx|tx.*OVNEX)' /home/azureuser/ovnex/logs/node1.log 2>/dev/null | grep -v 'stacktrace\|disabled\|empty PR' | tail -30 | cat""")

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
print(f'Height: {h}  Mempool: {len(pool)}')

# Check all outgoing
rpc('refresh')
r = rpc('get_transfers', {'out': True})
for tx in r.get('result', {}).get('out', []):
    bh = tx.get('height', 0)
    conf = tx.get('confirmations', 0)
    amt = tx.get('amount', 0)
    txid = tx.get('txid','?')
    if amt >= 10000000000:
        print(f'TX: {txid[:40]}')
        print(f'Amount: {amt/1e8:.4f} OVNX  Block: {bh}  Conf: {conf}')
        if bh > 0:
            print(f'=== CONFIRMED at block {bh}! ===')
            # Also get daemon confirmation
            r2 = http('/get_transactions', {'txs_hashes': [txid]})
            for t in r2.get('txs', []):
                print(f'Daemon block: {t.get(\"block_height\")}  in_pool: {t.get(\"in_pool\")}')
"
""")

ssh.close()
