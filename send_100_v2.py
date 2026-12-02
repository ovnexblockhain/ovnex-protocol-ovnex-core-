#!/usr/bin/env python3
"""
Send 100 OVNX - with proper Zephyr-fork transfer parameters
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
print("Connected.")

transfer_script = f"""python3 << 'PYEOF'
import urllib.request, json

def rpc(m, p={{}}):
    d = json.dumps({{'jsonrpc':'2.0','id':'0','method':m,'params':p}}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={{'Content-Type':'application/json'}})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())

DEST_ADDR = '{TEST_WALLET_ADDR}'
AMOUNT = 10000000000  # 100 OVNX = 100 * 10^8 atomic

print("=== Unlocked balance check ===")
r = rpc('get_balance', {{'account_index': 0, 'all_assets': True}})
if 'result' in r:
    for b in r['result'].get('balances', []):
        if b.get('balance', 0) > 0:
            print(f"  {{b['asset_type']}}: {{b['balance']/1e8:.4f}} total, {{b['unlocked_balance']/1e8:.4f}} unlocked, blocks_to_unlock={{b['blocks_to_unlock']}}")

print("\\n=== Transfer attempt 1: with source_asset=ZEPH ===")
r = rpc('transfer', {{
    'destinations': [{{'address': DEST_ADDR, 'amount': AMOUNT}}],
    'source_asset': 'ZEPH',
    'destination_asset': 'ZEPH',
    'account_index': 0,
    'subaddr_indices': [],
    'priority': 0,
    'get_tx_key': True,
    'do_not_relay': False,
}})
if 'result' in r:
    res = r['result']
    print(f"TX Hash: {{res.get('tx_hash')}}")
    print(f"TX Key:  {{res.get('tx_key')}}")
    print(f"Fee:     {{res.get('fee', 0)/1e8:.8f}} OVNX")
    print(f"Amount:  {{res.get('amount', 0)/1e8:.8f}} OVNX")
else:
    print(f"Error 1: {{r.get('error')}}")
    
    print("\\n=== Transfer attempt 2: get_transfers to check outputs ===")
    r2 = rpc('get_transfers', {{'in': True, 'out': False, 'pending': False, 'failed': False, 'pool': False, 'filter_by_height': False}})
    if 'result' in r2:
        txs = r2['result'].get('in', [])
        print(f"Incoming txs count: {{len(txs)}}")
        for tx in txs[:3]:
            print(f"  Height={{tx.get('height')}} Amount={{tx.get('amount',0)/1e8:.4f}} locked={{tx.get('locked')}} confirmations={{tx.get('confirmations')}}")
    else:
        print(f"get_transfers error: {{r2}}")
    
    print("\\n=== Transfer attempt 3: smaller amount (1 OVNX) ===")
    r3 = rpc('transfer', {{
        'destinations': [{{'address': DEST_ADDR, 'amount': 100000000}}],
        'source_asset': 'ZEPH',
        'destination_asset': 'ZEPH',
        'account_index': 0,
        'priority': 0,
        'get_tx_key': True,
        'do_not_relay': False,
    }})
    if 'result' in r3:
        res = r3['result']
        print(f"TX Hash: {{res.get('tx_hash')}}")
        print(f"Fee:     {{res.get('fee', 0)/1e8:.8f}} OVNX")
    else:
        print(f"Error 3: {{r3.get('error')}}")
        
    print("\\n=== Check wallet internal state ===")
    r4 = rpc('get_accounts', {{'asset_type': 'ZEPH'}})
    print(f"Accounts: {{r4.get('result', r4.get('error'))}}")
PYEOF
"""

stdin, stdout, stderr = ssh.exec_command(transfer_script, timeout=180)
print(stdout.read().decode())
err = stderr.read().decode()
if err: print("STDERR:", err[:300])

ssh.close()
