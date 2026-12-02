import json, urllib.request

ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

# Test getblocktemplate
payload = json.dumps({
    "jsonrpc": "2.0", "id": "0",
    "method": "get_block_template",
    "params": {"wallet_address": ADDR, "reserve_size": 60}
}).encode()
req = urllib.request.Request(
    "http://127.0.0.1:28081/json_rpc",
    data=payload,
    headers={"Content-Type": "application/json"}
)
try:
    r = urllib.request.urlopen(req, timeout=5)
    d = json.load(r)
    if "result" in d:
        keys = list(d["result"].keys())
        print("get_block_template: OK keys=" + str(keys))
        height = d["result"].get("height", 0)
        blob = d["result"].get("blocktemplate_blob", "")[:20]
        print("height=" + str(height) + " blob[:20]=" + blob)
    else:
        print("get_block_template error: " + str(d))
except Exception as e:
    print("FAIL: " + str(e))
