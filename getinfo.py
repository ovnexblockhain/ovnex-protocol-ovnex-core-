import json, sys, time, urllib.request

req = urllib.request.Request(
    "http://127.0.0.1:28081/get_info",
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req, timeout=10) as r:
    d = json.load(r)

h = d.get("height", 0)
adj = d.get("adjusted_time", 0)
srv = int(time.time())
top = d.get("top_block_hash", "")
diff = d.get("difficulty", 0)
print("height=" + str(h))
print("adjusted_time=" + str(adj))
print("server_time=" + str(srv))
print("top_hash=" + top[:20])
print("difficulty=" + str(diff))
