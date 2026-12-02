#!/usr/bin/env python3
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
TEST_WALLET_ADDR = "WtTSMDkwj3fRr2XtMU1JPqHCZ9BnVYPLFJjwhrLaDNq1aKx8ozBRqy35rXkbgJhvQ1TFMxW4FUcXRaouDjf571tw4URRqz4c3G"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

def run(ssh, cmd, timeout=30):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:700])
    return out

# Wait for wallet to fully sync
print("20 saniye bekleniyor (wallet sync)...")
time.sleep(20)

print("\n=== GÖREV 2 — KURUCU CÜZDAN BAKİYESİ ===")
run(ssh, r"""python3 -c "
import urllib.request, json

def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def http(path):
    req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

h = http('/get_height').get('height', 0)
print(f'Chain height: {h}')

rpc('refresh')
r = rpc('get_balance', {'account_index': 0, 'all_assets': True})
print()
print('=== KURUCU CÜZDAN BAKİYESİ (v1.2.2) ===')
for b in r.get('result', {}).get('balances', []):
    if b.get('balance', 0) > 0:
        total = b['balance']
        unlocked = b['unlocked_balance']
        print(f'Asset: {b[\"asset_type\"]}')
        print(f'  Toplam:      {total/1e8:.8f} OVNX')
        print(f'  Harcanabilir:{unlocked/1e8:.8f} OVNX')
        print(f'  Atomic:      {total}')
"
""")

print("\n=== GÖREV 3 — TRANSFER TX DURUMU ===")
run(ssh, r"""python3 -c "
import urllib.request, json

def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def http(path, data=None):
    if data:
        d = json.dumps(data).encode()
        req = urllib.request.Request('http://127.0.0.1:28081' + path, data=d, headers={'Content-Type':'application/json'})
    else:
        req = urllib.request.Request('http://127.0.0.1:28081' + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

rpc('refresh')
r = rpc('get_transfers', {'out': True})
out_txs = r.get('result', {}).get('out', [])
print(f'Outgoing TX sayisi: {len(out_txs)}')
for tx in out_txs:
    bh = tx.get('height', 0)
    conf = tx.get('confirmations', 0)
    amt = tx.get('amount', 0)
    fee = tx.get('fee', 0)
    txid = tx.get('txid', '?')
    if amt >= 10000000000:  # >= 100 OVNX
        print()
        print(f'=== 100 OVNX TRANSFER ===')
        print(f'TX Hash:       {txid}')
        print(f'Amount:        {amt/1e8:.8f} OVNX')
        print(f'Fee:           {fee/1e8:.8f} OVNX')
        print(f'Block Height:  {bh}')
        print(f'Confirmations: {conf}')
        if bh > 0:
            print(f'DURUM: ONAYLANDI (block {bh})')
        else:
            # check daemon
            pool = http('/get_transaction_pool').get('transactions', [])
            in_pool = any(t.get('id_hash') == txid for t in pool)
            r2 = http('/get_transactions', {'txs_hashes': [txid]})
            txs2 = r2.get('txs', [])
            if txs2:
                in_pool2 = txs2[0].get('in_pool', True)
                bh2 = txs2[0].get('block_height', 0)
                print(f'Daemon: in_pool={in_pool2} block_height={bh2}')
                if bh2 > 0:
                    print(f'DURUM: ONAYLANDI (daemon block {bh2})')
                elif in_pool2:
                    print(f'DURUM: MEMPOOL (bekliyor)')
            else:
                print(f'DURUM: TX bulunamadi')
"
""")

ssh.close()
