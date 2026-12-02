import json, urllib.request, time

def rpc(method, params=None, port=28081):
    payload = json.dumps({"jsonrpc": "2.0", "id": "0", "method": method, "params": params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:" + str(port) + "/json_rpc", data=payload,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

# Birkaç blok kazılmasını bekle
print("Waiting 90s for blocks to be mined...")
time.sleep(90)

print("\n=== Genesis Block (height 0) ===")
try:
    res = rpc("get_block_header_by_height", {"height": 0})
    hdr = res.get("result", {}).get("block_header", {})
    reward = hdr.get("reward", 0)
    print("hash: " + str(hdr.get("hash", ""))[:20] + "...")
    print("reward: " + str(reward) + " atomic = " + str(reward/1e8) + " OVNX")
    if abs(reward/1e8 - 3000000) < 1:
        print("[OK] Genesis premine: 3,000,000 OVNX DOGRU!")
    else:
        print("[WARN] Genesis: beklenen 3M, bulunan " + str(reward/1e8))
except Exception as e:
    print("Hata: " + str(e))

print("\n=== Chain Info ===")
try:
    info = rpc("get_info")
    r = info.get("result", {})
    height = r.get("height", 0)
    print("height: " + str(height))
    print("status: " + str(r.get("status")))
    print("difficulty: " + str(r.get("difficulty")))
    print("connections out: " + str(r.get("outgoing_connections_count")) + "  in: " + str(r.get("incoming_connections_count")))
except Exception as e:
    print("Hata: " + str(e))

# Ilk 5 blok
print("\n=== Block Rewards (1-5) ===")
for h in range(1, 6):
    try:
        res = rpc("get_block_header_by_height", {"height": h})
        hdr = res.get("result", {}).get("block_header", {})
        reward = hdr.get("reward", 0)
        ovnx = reward/1e8
        status = "[OK]" if 80 <= ovnx <= 110 else "[WARN]"
        print("Block " + str(h) + ": " + str(reward) + " atomic = " + str(round(ovnx, 4)) + " OVNX " + status)
    except Exception as e:
        print("Block " + str(h) + ": henuz yok - " + str(e))
    time.sleep(0.3)