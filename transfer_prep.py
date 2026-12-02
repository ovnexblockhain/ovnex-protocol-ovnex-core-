import urllib.request
import json
import time

print("=== Transfer Hazırlık ===")

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp = urllib.request.urlopen(req, timeout=30)
    return json.loads(resp.read())

# Gerçek bakiye
r = rpc_call("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
balances = r.get("result", {}).get("balances", [])
if balances:
    bal = balances[0]["balance"]
    unl = balances[0]["unlocked_balance"]
    blocks_to_unlock = balances[0]["blocks_to_unlock"]
    print(f"Balance: {bal:,} atomic = {bal/1e8:,.8f} OVNX")
    print(f"Unlocked: {unl:,} atomic = {unl/1e8:,.8f} OVNX")
    print(f"Blocks to unlock: {blocks_to_unlock}")

# Alıcı cüzdan adresi (test_recv.wallet adresini al veya yeni oluştur)
# Önce yeni bir alt adres (subaddress) oluştur
print("\nYeni alici alt adres olusturuluyor...")
try:
    r2 = rpc_call("create_address", {"account_index": 0, "label": "test_recipient_100ovnx"})
    print("New address:", r2)
    recipient_addr = r2.get("result", {}).get("address", "")
    print(f"Recipient address: {recipient_addr}")
except Exception as e:
    print("create_address error:", e)
    # Mevcut 2. adresi kullan (index 1)
    r3 = rpc_call("get_address", {"account_index": 0, "address_index": [1]})
    print("Existing address:", r3)

# Chain height
r4 = rpc_call("get_height")
print(f"\nChain height: {r4.get('result',{}).get('height','?')}")
print("Transfer için hazır!")