import json, urllib.request, time

def rpc(method, params=None, port=28081):
    payload = json.dumps({"jsonrpc": "2.0", "id": "0", "method": method, "params": params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:" + str(port) + "/json_rpc", data=payload,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

print("=== Genesis Block (height 0) ===")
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
    print("height: " + str(r.get("height")))
    print("status: " + str(r.get("status")))
    print("difficulty: " + str(r.get("difficulty")))
    print("connections out: " + str(r.get("outgoing_connections_count")) + "  in: " + str(r.get("incoming_connections_count")))
except Exception as e:
    print("Hata: " + str(e))

print("\n=== Block 1 Reward Check ===")
try:
    res = rpc("get_block_header_by_height", {"height": 1})
    hdr = res.get("result", {}).get("block_header", {})
    reward = hdr.get("reward", 0)
    print("Block 1 reward: " + str(reward) + " atomic = " + str(reward/1e8) + " OVNX")
    if 80 <= reward/1e8 <= 110:
        print("[OK] Block reward ~95 OVNX range!")
    else:
        print("[WARN] Beklenmedik block reward!")
except Exception as e:
    print("Hata (block 1 henuz yok olabilir): " + str(e))

print("\n=== Mining Status ===")
try:
    ms = rpc("mining_status")
    r = ms.get("result", {})
    print("active: " + str(r.get("active")))
    print("speed: " + str(r.get("speed")) + " H/s")
    print("address: " + str(r.get("address", ""))[:30] + "...")
except Exception as e:
    print("Hata: " + str(e))