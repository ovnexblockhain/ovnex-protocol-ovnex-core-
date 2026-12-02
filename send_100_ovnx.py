#!/usr/bin/env python3
"""
Send 100 OVNX from Azure founder wallet to Instabox test wallet
This is the FIRST REAL MAINNET TRANSACTION
"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

# Instabox test wallet address
TEST_WALLET_ADDR = "WtTSMDkwj3fRr2XtMU1JPqHCZ9BnVYPLFJjwhrLaDNq1aKx8ozBRqy35rXkbgJhvQ1TFMxW4FUcXRaouDjf571tw4URRqz4c3G"
AMOUNT_OVNX = 100
AMOUNT_ATOMIC = AMOUNT_OVNX * 100000000  # 10,000,000,000 atomic (1 OVNX = 10^8)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Connected to Azure.")

def run(ssh, cmd, timeout=30):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  {out[:500]}")
    if err and len(err) < 400: print(f"  ERR: {err[:300]}")
    return out, err

# Check wallet-rpc is running
print("\n--- Wallet-rpc kontrolü ---")
run(ssh, "pgrep -f ovnex-wallet-rpc | head -1 || echo 'NOT RUNNING'")

# Check balance first
print("\n--- Mevcut bakiye ---")
balance_check = r"""python3 -c "
import urllib.request, json

def rpc(m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    r = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(r, timeout=20) as resp:
        return json.loads(resp.read())

r = rpc('get_balance', {'account_index': 0, 'all_assets': True})
if 'result' in r:
    for b in r['result'].get('balances', []):
        total = b.get('balance', 0)
        unlocked = b.get('unlocked_balance', 0)
        if total > 0:
            print(f'Asset: {b.get(\"asset_type\", \"?\")}')
            print(f'  Total:    {total/1e8:.8f} OVNX')
            print(f'  Unlocked: {unlocked/1e8:.8f} OVNX')
            print(f'  Blocks to unlock: {b.get(\"blocks_to_unlock\", 0)}')
else:
    print('Error:', r.get('error'))
"
"""
run(ssh, balance_check, timeout=30)

# Send transfer
print(f"\n--- 100 OVNX transfer başlatılıyor ---")
print(f"Alıcı: {TEST_WALLET_ADDR}")
print(f"Miktar: {AMOUNT_OVNX} OVNX = {AMOUNT_ATOMIC} atomic")

transfer_script = f"""python3 -c "
import urllib.request, json

def rpc(m, p={{}}):
    d = json.dumps({{'jsonrpc':'2.0','id':'0','method':m,'params':p}}).encode()
    req = urllib.request.Request('http://127.0.0.1:28083/json_rpc', data=d, headers={{'Content-Type':'application/json'}})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())

DEST_ADDR = '{TEST_WALLET_ADDR}'
AMOUNT = {AMOUNT_ATOMIC}

print('Transferring {AMOUNT_OVNX} OVNX...')
print(f'To: {{DEST_ADDR}}')
print(f'Amount: {{AMOUNT}} atomic ({AMOUNT_OVNX} OVNX)')

# Use transfer method
r = rpc('transfer', {{
    'destinations': [{{'address': DEST_ADDR, 'amount': AMOUNT}}],
    'account_index': 0,
    'subaddr_indices': [],
    'priority': 1,
    'get_tx_key': True,
    'do_not_relay': False,
    'get_tx_hex': False
}})

if 'result' in r:
    res = r['result']
    tx_hash = res.get('tx_hash', 'N/A')
    tx_key = res.get('tx_key', 'N/A')
    fee = res.get('fee', 0)
    amount_sent = res.get('amount', 0)
    print()
    print('=== GERÇEK MAINNET TRANSFERİ BAŞARILI! ===')
    print(f'TX Hash: {{tx_hash}}')
    print(f'TX Key:  {{tx_key}}')
    print(f'Amount:  {{amount_sent/1e8:.8f}} OVNX')
    print(f'Fee:     {{fee/1e8:.8f}} OVNX')
    print(f'Total:   {{(amount_sent+fee)/1e8:.8f}} OVNX')
else:
    err = r.get('error', {{}}  )
    print(f'Transfer HATASI: {{err}}')
    # Try to get more details
    print(f'Full response: {{r}}')
"
"""
run(ssh, transfer_script, timeout=120)

ssh.close()
print("\nDone.")
