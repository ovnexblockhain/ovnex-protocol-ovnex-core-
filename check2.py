import urllib.request, json

try:
    resp = urllib.request.urlopen("http://127.0.0.1:28081/get_info", timeout=5)
    d = json.loads(resp.read())
    print("HEIGHT:", d.get("height","?"))
    print("TX_POOL_SIZE:", d.get("tx_pool_size","?"))
    print("STATUS:", d.get("status","?"))
    print("TOP_HASH:", d.get("top_block_hash","?"))
except Exception as e:
    print("ERROR:", e)

# TX pool kontrol
try:
    import json as j2
    data = j2.dumps({"jsonrpc":"2.0","id":"0","method":"get_transaction_pool","params":{}}).encode()
    req = urllib.request.Request("http://127.0.0.1:28081/json_rpc", data=data, headers={"Content-Type":"application/json"})
    resp2 = urllib.request.urlopen(req, timeout=5)
    d2 = j2.loads(resp2.read())
    txs = d2.get("result",{}).get("transactions",[])
    print("POOL_TX_COUNT:", len(txs))
    for tx in txs:
        print("  TX_ID:", tx.get("id_hash","?"), "FEE:", tx.get("fee","?"))
except Exception as e:
    print("POOL_ERROR:", e)
