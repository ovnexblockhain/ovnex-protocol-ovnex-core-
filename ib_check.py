import urllib.request, json
r = urllib.request.urlopen("http://127.0.0.1:28081/get_info", timeout=10)
d = json.loads(r.read())
print("HEIGHT:", d.get("height"))
print("SYNC:", d.get("synchronized"))
print("STATUS:", d.get("status"))
print("OUT_PEERS:", d.get("outgoing_connections_count"))
print("IN_PEERS:", d.get("incoming_connections_count"))
print("TOP_HASH:", str(d.get("top_block_hash",""))[:20])
