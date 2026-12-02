#!/usr/bin/env python3
"""
Clean transfer attempt with full status tracking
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
    if out: print(out[:700])
    if err and len(err) < 200: print("ERR:", err[:150])
    return out

# Check mempool and pending transfers
print("=== Mempool + Pending TX ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path, data=None):
    d = json.dumps(data).encode() if data else None
    req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'} if d else {})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())
def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())

h = http('/get_height').get('height', 0)
print(f'Height: {h}')
pool = http('/get_transaction_pool').get('transactions', [])
print(f'Mempool: {len(pool)} txs')
for tx in pool:
    print(f'  {tx.get(\"id_hash\",\"?\")[:40]} fee={tx.get(\"fee\",0)}')

rpc('refresh')
# Check all outgoing including pending
r = rpc('get_transfers', {'out': True, 'pending': True, 'failed': True, 'in': False})
res = r.get('result', {})
print(f'Out txs: {len(res.get(\"out\",[]))}')
print(f'Pending txs: {len(res.get(\"pending\",[]))}')
print(f'Failed txs: {len(res.get(\"failed\",[]))}')
for tx in res.get('out', []) + res.get('pending', []):
    print(f'  {tx.get(\"txid\",\"?\")[:40]} amt={tx.get(\"amount\",0)/1e8:.4f} height={tx.get(\"height\")}')
"
""")

# If mempool is clean, send a fresh transfer
print("\n=== Yeni transfer gönderiliyor ===")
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
    'source_asset': 'ZEPH',
    'destination_asset': 'ZEPH',
    'account_index': 0,
    'priority': 2,
    'get_tx_key': True,
    'do_not_relay': False,
}})
if 'result' in r:
    res = r['result']
    tx_hash = res.get('tx_hash','?')
    tx_key  = res.get('tx_key','?')
    fee     = res.get('fee', 0)
    amount  = res.get('amount', 0)
    print(f'TX Hash: {{tx_hash}}')
    print(f'TX Key:  {{tx_key}}')
    print(f'Amount:  {{amount/1e8:.8f}} OVNX')
    print(f'Fee:     {{fee/1e8:.8f}} OVNX')
else:
    print(f'HATA: {{r.get(\"error\")}}')
"
""", timeout=120)

# Wait 2 blocks
print("\n2 blok bekleniyor (120 saniye)...")
time.sleep(120)

# Final confirmation check
print("\n=== FINAL ONAY KONTROLÜ ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(path, data=None):
    d = json.dumps(data).encode() if data else None
    req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'} if d else {})
    with urllib.request.urlopen(req, timeout=10) as r:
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
r = rpc('get_transfers', {'out': True, 'pending': True})
all_out = r.get('result', {}).get('out', []) + r.get('result', {}).get('pending', [])
print(f'Toplam outgoing: {len(all_out)}')
for tx in all_out:
    bh = tx.get('height', 0)
    conf = tx.get('confirmations', 0)
    amt = tx.get('amount', 0)
    txid = tx.get('txid', '?')
    fee = tx.get('fee', 0)
    if amt >= 10000000000:
        print()
        print('============================')
        print(f'TX Hash:       {txid}')
        print(f'Amount:        {amt/1e8:.8f} OVNX')
        print(f'Fee:           {fee/1e8:.8f} OVNX')
        print(f'Block Height:  {bh}')
        print(f'Confirmations: {conf}')
        if bh > 0:
            print(f'DURUM: *** ONAYLANDI! (block {bh}) ***')
        else:
            # daemon check
            r2 = http('/get_transactions', {'txs_hashes': [txid]})
            for t in r2.get('txs', []):
                daemon_bh = t.get('block_height', 0)
                in_pool = t.get('in_pool', True)
                if daemon_bh > 0:
                    print(f'DURUM: *** DAEMON CONFIRMED (block {daemon_bh}) ***')
                elif in_pool:
                    print(f'DURUM: Mempool bekliyor')
                else:
                    print(f'DURUM: Bilinmiyor')
        print('============================')
"
""")

ssh.close()
print("Done.")
