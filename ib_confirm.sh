export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
echo "=== Node Height ==="
curl -s http://127.0.0.1:28081/get_height 2>/dev/null

python3 << 'PYEOF'
import urllib.request, json

def rpc(port, m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())

rpc(28085, 'refresh')

r = rpc(28085, 'get_transfers', {'in': True, 'pending': True, 'pool': False})
if 'result' in r:
    incoming = r['result'].get('in', [])
    for tx in incoming:
        print(f"\n=== INCOMING TX ===")
        print(f"TX Hash:       {tx.get('txid', '?')}")
        print(f"Amount:        {tx.get('amount',0)/1e8:.8f} OVNX")
        print(f"Block Height:  {tx.get('height', 0)}")
        print(f"Confirmations: {tx.get('confirmations', 0)}")
        print(f"Unlocked:      {not tx.get('locked', True)}")

r = rpc(28085, 'get_balance', {'account_index': 0, 'all_assets': True})
if 'result' in r:
    for b in r['result'].get('balances', []):
        if b.get('balance', 0) > 0:
            print(f"\nBalance: {b['balance']/1e8:.8f} OVNX (unlocked: {b['unlocked_balance']/1e8:.8f})")
PYEOF