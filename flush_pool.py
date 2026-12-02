import urllib.request, json

# flush_txpool ile mempool'u temizle
try:
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":"flush_txpool","params":{"txids":[]}}).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:28081/json_rpc",
        data=data,
        headers={"Content-Type":"application/json"}
    )
    resp = urllib.request.urlopen(req, timeout=10)
    d = json.loads(resp.read())
    print("flush_txpool result:", d)
except Exception as e:
    print("flush ERROR:", e)

# Durum kontrol
import time
time.sleep(2)
try:
    resp2 = urllib.request.urlopen("http://127.0.0.1:28081/get_info", timeout=5)
    d2 = json.loads(resp2.read())
    print("After flush - HEIGHT:", d2.get("height"), "TX_POOL:", d2.get("tx_pool_size"))
except Exception as e:
    print("Status ERROR:", e)