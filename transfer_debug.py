import urllib.request
import json
import subprocess
import time

def rpc_call(method, params=None):
    if params is None:
        params = {}
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp = urllib.request.urlopen(req, timeout=120)
    return json.loads(resp.read())

# Log level'ı arttır
subprocess.run(["kill", "-USR1", "$(pgrep -f 'ovnex-wallet-rpc')"], shell=True)

# sweep_all dene - tüm fonları bir adrese gönder
recipient = "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"

# Önce sweep_all ile test et
print("sweep_all test:")
try:
    r = rpc_call("sweep_all", {
        "address": recipient,
        "account_index": 0,
        "get_tx_keys": True,
        "do_not_relay": True,  # Önce relay etme, sadece oluştur
        "below_amount": 0
    })
    print("sweep_all result:", r)
except Exception as e:
    print("sweep_all error:", e)

# Transfer_split ile dene
print("\ntransfer_split test:")
try:
    r2 = rpc_call("transfer_split", {
        "destinations": [{"amount": 10000000000, "address": recipient}],
        "account_index": 0,
        "ring_size": 7,
        "priority": 2,
        "get_tx_keys": True
    })
    print("transfer_split result:", r2)
except Exception as e:
    print("transfer_split error:", e)

# Log kontrol
r3 = subprocess.run(["tail", "-30", "/tmp/wallet_rpc_restored.log"], capture_output=True, text=True)
print("\nWallet RPC log (last 30 lines):")
print(r3.stdout)