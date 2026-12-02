# -*- coding: utf-8 -*-
"""
OVNEX ADIM 1 - Ikiz Node Kurulumu ve 25 Blok Madencilik
Paramiko SSH key auth ile 45.33.110.60:33237
"""
import paramiko
import time
import json
import sys

FIRE_HOST = "45.33.110.60"
FIRE_PORT = 33237
FIRE_USER = "user"
SSH_KEY   = r"C:\Users\osman\.ssh\id_ed25519"

FOUNDER_ADDR = (
    "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUd"
    "FaoSvBvGsehieLA821Qd2KsEHn"
)

def connect():
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    pkey = paramiko.Ed25519Key.from_private_key_file(SSH_KEY)
    client.connect(FIRE_HOST, port=FIRE_PORT, username=FIRE_USER, pkey=pkey, timeout=30)
    print("[OK] SSH baglantisi kuruldu: {}:{}".format(FIRE_HOST, FIRE_PORT))
    return client

def run(client, cmd, timeout=60):
    print("[CMD] {}".format(cmd[:120]))
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out:
        print("[OUT] {}".format(out[:800]))
    if err:
        print("[ERR] {}".format(err[:400]))
    return out, err

def main():
    client = connect()

    # 1. Mevcut container(lar)i durdur ve kaldir
    print("\n--- 1. Mevcut container'lari temizle ---")
    run(client, "docker stop ovnex_node ovnex_node1 ovnex_node2 2>/dev/null || true")
    run(client, "docker rm   ovnex_node ovnex_node1 ovnex_node2 2>/dev/null || true")

    # 2. Dizinleri olustur
    print("\n--- 2. Veri dizinleri olustur ---")
    run(client, "mkdir -p /data/node1 /data/node2 /data/home/ovnex/logs")

    # 3. Docker bridge gateway IP'sini bul
    print("\n--- 3. Docker bridge gateway IP'sini bul ---")
    gw_out, _ = run(client, "docker network inspect bridge | grep Gateway")
    # Ornek: "Gateway": "172.17.0.1"
    import re
    gw_match = re.search(r'"Gateway":\s*"([^"]+)"', gw_out)
    gateway = gw_match.group(1) if gw_match else "172.17.0.1"
    print("[INFO] Docker gateway: {}".format(gateway))

    # 4. Ozel Docker networku olustur (container isim DNS cozumlemesi icin)
    print("\n--- 4. ovnex_net Docker networku ---")
    run(client, "docker network create ovnex_net 2>/dev/null || true")

    # 5. Node1 container baslatma
    print("\n--- 5. Node1 container baslat ---")
    node1_cmd = (
        "docker run -d --name ovnex_node1 --network ovnex_net "
        "--restart unless-stopped "
        "-v /data/node1:/ovnex/data "
        "-v /data/home/ovnex/logs:/ovnex/logs "
        "-v /data/home/ovnex/bin:/ovnex/bin "
        "-p 127.0.0.1:28081:28081 "
        "-p 28080:28080 "
        "ovnex_ubuntu22_libs:latest "
        "/ovnex/bin/ovnexd "
        "--data-dir /ovnex/data "
        "--log-file /ovnex/logs/node1.log "
        "--log-level 1 "
        "--rpc-bind-ip 0.0.0.0 "
        "--rpc-bind-port 28081 "
        "--p2p-bind-port 28080 "
        "--confirm-external-bind "
        "--no-igd "
        "--non-interactive "
        "--add-exclusive-node ovnex_node2:38080"
    )
    run(client, node1_cmd)

    # 6. Node2 container baslatma
    print("\n--- 6. Node2 container baslat ---")
    node2_cmd = (
        "docker run -d --name ovnex_node2 --network ovnex_net "
        "--restart unless-stopped "
        "-v /data/node2:/ovnex/data "
        "-v /data/home/ovnex/logs:/ovnex/logs "
        "-v /data/home/ovnex/bin:/ovnex/bin "
        "-p 127.0.0.1:38081:38081 "
        "-p 38080:38080 "
        "ovnex_ubuntu22_libs:latest "
        "/ovnex/bin/ovnexd "
        "--data-dir /ovnex/data "
        "--log-file /ovnex/logs/node2.log "
        "--log-level 1 "
        "--rpc-bind-ip 0.0.0.0 "
        "--rpc-bind-port 38081 "
        "--p2p-bind-port 38080 "
        "--confirm-external-bind "
        "--no-igd "
        "--non-interactive "
        "--add-exclusive-node ovnex_node1:28080"
    )
    run(client, node2_cmd)

    # 7. Container'larin baslamasini bekle
    print("\n--- 7. 30 saniye bekleniyor (startup) ---")
    time.sleep(30)

    # 8. Her iki node'un durumunu kontrol et
    print("\n--- 8. Node durumlari kontrol ---")
    rpc_payload = '{"jsonrpc":"2.0","id":"0","method":"get_info","params":{}}'
    
    for _ in range(6):  # 3 dakika max
        node1_out, _ = run(client, 
            "curl -s -m 10 -X POST http://127.0.0.1:28081/json_rpc "
            "-H 'Content-Type: application/json' "
            "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_info\",\"params\":{}}'")
        node2_out, _ = run(client,
            "curl -s -m 10 -X POST http://127.0.0.1:38081/json_rpc "
            "-H 'Content-Type: application/json' "
            "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_info\",\"params\":{}}'")
        
        n1_ok = '"status":"OK"' in node1_out or '"status": "OK"' in node1_out
        n2_ok = '"status":"OK"' in node2_out or '"status": "OK"' in node2_out
        
        print("[STATUS] Node1 OK={}, Node2 OK={}".format(n1_ok, n2_ok))
        
        if n1_ok and n2_ok:
            print("[INFO] Her iki node hazir!")
            break
        
        print("[WAIT] 30 saniye daha bekleniyor...")
        time.sleep(30)
    else:
        # Sadece Node1 ile devam et
        print("[WARN] Ikisi birden OK degil, Node1 ile devam ediyorum")

    # 9. Node1'de mining baslat
    print("\n--- 9. Mining baslat (Node1) ---")
    mining_payload = json.dumps({
        "miner_address": FOUNDER_ADDR,
        "threads_count": 2
    })
    mine_out, _ = run(client,
        "curl -s -m 30 -X POST http://127.0.0.1:28081/start_mining "
        "-H 'Content-Type: application/json' "
        "-d '{\"miner_address\":\"" + FOUNDER_ADDR + "\",\"threads_count\":2}'")
    print("[MINING START] {}".format(mine_out))

    # 10. Mining status dogrula
    time.sleep(5)
    status_out, _ = run(client, "curl -s -m 10 http://127.0.0.1:28081/mining_status")
    print("[MINING STATUS] {}".format(status_out))

    # 11. 25 blok kazilana kadar bekle
    print("\n--- 10. 25 blok kazilana kadar bekleniyor (maks 30 dk) ---")
    start_time = time.time()
    last_height = 0
    block_data = []

    for attempt in range(60):  # 60 x 30s = 30 dk
        time.sleep(30)
        elapsed = int(time.time() - start_time)
        
        info_out, _ = run(client,
            "curl -s -m 10 -X POST http://127.0.0.1:28081/json_rpc "
            "-H 'Content-Type: application/json' "
            "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_info\",\"params\":{}}'")
        
        try:
            info = json.loads(info_out)
            height = info.get("result", {}).get("height", 0)
        except:
            height = 0
        
        print("[HEIGHT] {:3d} | elapsed={}s".format(height, elapsed))
        
        if height >= 25:
            print("[DONE] 25 blok kazildi!")
            last_height = height
            break
        last_height = height

    # 12. Blok 10 hardfork v2 dogrulama
    print("\n--- 11. Hardfork v2 blok 10 dogrulama ---")
    hf_out, _ = run(client,
        "curl -s -m 10 -X POST http://127.0.0.1:28081/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_block_header_by_height\","
        "\"params\":{\"height\":10}}'")
    print("[BLOCK 10] {}".format(hf_out))
    
    try:
        hf_data = json.loads(hf_out)
        blk10_ver = hf_data.get("result", {}).get("block_header", {}).get("major_version", 0)
        print("[HARDFORK] Blok 10 version={}".format(blk10_ver))
    except:
        blk10_ver = "parse_error"

    # 13. Son 25 blogun veri ozeti
    print("\n--- 12. Son 25 blok ozeti ---")
    max_h = last_height if last_height > 0 else 25
    for h in range(max(1, max_h - 24), max_h + 1):
        blk_out, _ = run(client,
            "curl -s -m 10 -X POST http://127.0.0.1:28081/json_rpc "
            "-H 'Content-Type: application/json' "
            "-d '{{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_block_header_by_height\","
            "\"params\":{{\"height\":{}}}}}'".format(h))
        try:
            bd = json.loads(blk_out)
            bh = bd.get("result", {}).get("block_header", {})
            block_data.append({
                "height": bh.get("height", h),
                "hash": bh.get("hash", "")[:16] + "...",
                "reward": bh.get("reward", 0),
                "difficulty": bh.get("difficulty", 0),
                "timestamp": bh.get("timestamp", 0),
                "major_version": bh.get("major_version", 0)
            })
            print("[BLK {:3d}] reward={} diff={} ver={}".format(
                h,
                bh.get("reward", 0),
                bh.get("difficulty", 0),
                bh.get("major_version", 0)
            ))
        except Exception as e:
            print("[BLK {:3d}] parse error: {}".format(h, e))

    # Sonuclari kaydet
    result = {
        "last_height": last_height,
        "blk10_version": blk10_ver,
        "blocks": block_data
    }
    with open(r"C:\Ovnex_Blockhain\step1_result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print("\n[SAVE] Sonuclar step1_result.json dosyasina kaydedildi")

    client.close()
    print("\n[DONE] ADIM 1 tamamlandi. Son height: {}".format(last_height))
    return last_height, blk10_ver, block_data

if __name__ == "__main__":
    main()
