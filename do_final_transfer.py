import urllib.request
import json
import time

print("=== 100 OVNX Transfer Başlıyor ===")

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp = urllib.request.urlopen(req, timeout=120)
    return json.loads(resp.read())

# Alıcı: founder cüzdanının 2. alt adresi (farklı bir adres)
recipient = "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"
amount_atomic = 10000000000  # 100 OVNX = 100 * 10^8

print(f"Sending {amount_atomic/1e8:.8f} OVNX to:")
print(f"  {recipient}")

# Transfer
params = {
    "destinations": [{"amount": amount_atomic, "address": recipient}],
    "account_index": 0,
    "priority": 1,
    "ring_size": 7,
    "get_tx_key": True,
    "do_not_relay": False
}

print("\nTransfer gönderiliyor...")
try:
    r = rpc_call("transfer", params)
    print("Full response:", r)
    result = r.get("result", {})
    err = r.get("error", {})
    
    if "tx_hash" in result:
        print(f"\n=== TRANSFER BASARILI! ===")
        print(f"TX HASH: {result['tx_hash']}")
        print(f"TX KEY: {result.get('tx_key', '?')}")
        print(f"Fee: {result.get('fee', 0)/1e8:.8f} OVNX")
        print(f"Amount: {result.get('amount', 0)/1e8:.8f} OVNX")
    elif err:
        print(f"ERROR ({err.get('code')}): {err.get('message')}")
except Exception as e:
    print(f"Exception: {e}")
    import traceback
    traceback.print_exc()