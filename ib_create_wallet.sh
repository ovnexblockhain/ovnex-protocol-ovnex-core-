export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
mkdir -p ~/ovnex/wallet ~/ovnex/logs

# Start wallet-rpc WITHOUT a wallet file (it will accept create_wallet RPC)
pkill -f "ovnex-wallet-rpc" 2>/dev/null; sleep 2

nohup ~/ovnex/bin/ovnex-wallet-rpc \
    --rpc-bind-port 28085 \
    --rpc-bind-ip 127.0.0.1 \
    --wallet-dir ~/ovnex/wallet \
    --daemon-address 127.0.0.1:28081 \
    --trusted-daemon \
    --disable-rpc-login \
    > ~/ovnex/logs/test-wallet-rpc.log 2>&1 &
echo "wallet-rpc PID: $!"
sleep 15
pgrep -f "ovnex-wallet-rpc" && echo "RUNNING" || echo "NOT RUNNING"
echo "--- Log ---"
tail -10 ~/ovnex/logs/test-wallet-rpc.log | grep -v "SSL"

echo "--- Wallet olusturma ---"
python3 << 'PYEOF'
import urllib.request, json

def rpc(port, m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    r = urllib.request.Request(f'http://127.0.0.1:{port}/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(r, timeout=15) as resp:
        return json.loads(resp.read())

# Create new wallet
print("Creating new wallet...")
r = rpc(28085, 'create_wallet', {
    'filename': 'test',
    'password': 'test_wallet_2026',
    'language': 'English'
})
print("Create result:", r)

# Get address
r = rpc(28085, 'get_address', {'account_index': 0})
if 'result' in r:
    print(f"TEST WALLET ADDRESS: {r['result']['address']}")
else:
    print("Address error:", r)
PYEOF