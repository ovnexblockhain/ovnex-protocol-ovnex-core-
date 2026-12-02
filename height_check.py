import urllib.request, json
resp = urllib.request.urlopen("http://127.0.0.1:28081/get_info", timeout=5)
d = json.loads(resp.read())
print("HEIGHT:", d.get("height"), "TX_POOL:", d.get("tx_pool_size"))