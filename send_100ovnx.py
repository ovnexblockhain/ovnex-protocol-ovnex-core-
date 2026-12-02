import urllib.request
import json
import time

print("=== 100 OVNX Transfer ===")

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp = urllib.request.urlopen(req, timeout=60)
    return json.loads(resp.read())

# Alıcı adres (az önce oluşturduğumuz subaddress)
recipient = "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"

# 100 OVNX = 10,000,000,000 atomic (COIN = 10^8)
amount_atomic = 10000000000  # 100 * 10^8

print(f"Sending {amount_atomic/1e8:.8f} OVNX to:")
print(f"  {recipient}")

# Transfer gönder
params = {
    "destinations": [
        {
            "amount": amount_atomic,
            "address": recipient
        }
    ],
    "account_index": 0,
    "subaddr_indices": [],
    "priority": 1,  # Normal priority
    "ring_size": 7,
    "get_tx_key": True,
    "do_not_relay": False,
    "get_tx_hex": True,
    "get_tx_metadata": True
}

print("\nTransfer gönderiliyor...")
try:
    r = rpc_call("transfer", params)
    print("TRANSFER RESULT:")
    result = r.get("result", {})
    if "tx_hash" in result:
        print(f"TX HASH: {result['tx_hash']}")
        print(f"TX KEY: {result.get('tx_key', '?')}")
        print(f"Fee: {result.get('fee', 0)/1e8:.8f} OVNX")
        print(f"Amount: {result.get('amount', 0)/1e8:.8f} OVNX")
        print(f"\nTRANSFER BASARILI!")
    elif "error" in r:
        print(f"ERROR: {r['error']}")
    else:
        print("Full response:", r)
except Exception as e:
    print(f"Transfer exception: {e}")

# 10 saniye bekle ve mempool kontrol
time.sleep(10)
print("\nMempool kontrol:")
r2 = rpc_call("get_transfers", {"pending": True, "account_index": 0})
pending = r2.get("result", {}).get("pending", [])
print(f"Pending txs: {len(pending)}")
for t in pending:
    print(f"  {t.get('txid','')} amount={t.get('amount',0)/1e8:.8f} OVNX")