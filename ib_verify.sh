export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
echo "=== Instabox Node Height ==="
curl -s http://127.0.0.1:28081/get_height 2>/dev/null

echo ""
echo "=== Test Wallet Balance ==="
python3 << 'PYEOF'
import urllib.request, json, time

def rpc(port, m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

TX_HASH = "e0c33842344c5b1f4dba7f3e755ec7d98e24056309eafbc1892bf4159a082803"

# Refresh test wallet
print("Refreshing test wallet...")
r = rpc(28085, 'refresh', {'start_height': 0})
print(f"Refresh: blocks_fetched={r.get('result', {}).get('blocks_fetched', 'err')}")

# Check balance
r = rpc(28085, 'get_balance', {'account_index': 0, 'all_assets': True})
if 'result' in r:
    balances = r['result'].get('balances', [])
    if balances:
        for b in balances:
            if b.get('balance', 0) > 0:
                total = b['balance']
                unlocked = b['unlocked_balance']
                print(f"\nTest Wallet {b['asset_type']} Balance:")
                print(f"  Total:    {total/1e8:.8f} OVNX")
                print(f"  Unlocked: {unlocked/1e8:.8f} OVNX")
    else:
        print("Balance: 0 (tx may not have confirmed yet)")
else:
    print("Balance error:", r.get('error'))

# Check incoming transfers
print("\nChecking incoming transfers...")
r = rpc(28085, 'get_transfers', {'in': True, 'out': False, 'pending': True, 'failed': False, 'pool': True})
if 'result' in r:
    incoming = r['result'].get('in', []) + r['result'].get('pool', [])
    print(f"Incoming transactions: {len(incoming)}")
    for tx in incoming:
        print(f"  TX: {tx.get('txid', '?')[:32]}...")
        print(f"  Amount: {tx.get('amount',0)/1e8:.8f} OVNX")
        print(f"  Height: {tx.get('height', 'mempool')}")
        print(f"  Confirmations: {tx.get('confirmations', 0)}")
        if TX_HASH[:16] in tx.get('txid', ''):
            print("  *** THIS IS OUR TX! ***")
else:
    print("get_transfers error:", r.get('error'))
PYEOF