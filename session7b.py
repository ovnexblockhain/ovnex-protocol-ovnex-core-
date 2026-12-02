import paramiko, json, time, os, zipfile, urllib.request

FIRE_HOST = "45.33.110.60"
FIRE_PORT = 39643
FIRE_USER = "user"
FIRE_PASS = "ovnex206"
SECRETS   = r"C:\Ovnex_Blockhain\.ovnex_secrets.json"
KEY_PATH  = r"C:\Users\osman\.ssh\id_ed25519"
BINARY_DIR= r"C:\Ovnex_Blockhain\mainnet-launcher"
BACKUP_DIR= r"C:\Ovnex_Blockhain\mainnet-launcher\chain-backup"
os.makedirs(BACKUP_DIR, exist_ok=True)
FOUNDER   = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

with open(SECRETS, encoding="utf-8") as f:
    sec = json.load(f)

def new_ssh():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(FIRE_HOST, port=FIRE_PORT, username=FIRE_USER, password=FIRE_PASS,
                  timeout=20, look_for_keys=False, allow_agent=False)
        return c
    except Exception:
        pkey = paramiko.Ed25519Key.from_private_key_file(KEY_PATH)
        c2 = paramiko.SSHClient()
        c2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        c2.connect(FIRE_HOST, port=FIRE_PORT, username=FIRE_USER, pkey=pkey,
                   timeout=20, look_for_keys=False, allow_agent=False)
        return c2

def run(ssh, cmd, timeout=60):
    try:
        _, so, se = ssh.exec_command(cmd, timeout=timeout, get_pty=False)
        return so.read().decode("utf-8","replace").strip(), se.read().decode("utf-8","replace").strip()
    except Exception as e:
        return "", str(e)

def rpc_curl(ssh, method, params=None, port=28081):
    p = json.dumps(params) if params else "{}"
    out, _ = run(ssh,
        "curl -s --max-time 10 -X POST http://127.0.0.1:%d/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"%s\",\"params\":%s}'"
        % (port, method, p), 20)
    try: return json.loads(out)
    except: return {"raw": out[:200]}

def http_post_curl(ssh, endpoint, body_str, port=28081):
    out, _ = run(ssh,
        "curl -s --max-time 10 -X POST http://127.0.0.1:%d/%s "
        "-H 'Content-Type: application/json' "
        "-d '%s'" % (port, endpoint, body_str), 20)
    try: return json.loads(out)
    except: return {"raw": out[:200]}

def send_telem(height, diff, blocks):
    try:
        payload = json.dumps({
            "api_key":"ovnex_telemetry_7x9k2m4p",
            "source":"instabox-batman",
            "height":height, "difficulty":diff,
            "hashrate":int(diff/60) if diff else 0,
            "status":"LIVE", "blocks":blocks
        }).encode()
        req = urllib.request.Request(
            "https://ovnex.io/api/update_stats.php",
            data=payload, headers={"Content-Type":"application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}

print("=" * 60)
print("OVNEX SESSION7B - BUSY FIX + TWIN NODE + MINING")
print("=" * 60)

ssh = new_ssh()
print("[OK] Baglandi: %s:%d" % (FIRE_HOST, FIRE_PORT))
out, _ = run(ssh, "uname -a | cut -d' ' -f1-4 && docker --version 2>/dev/null | cut -d' ' -f3 | tr -d ','")
print("[1] Sistem: " + out.replace("\n"," | "))

# Mevcut container durumu
out_ps, _ = run(ssh, "docker ps -a --format 'table {{.Names}}\\t{{.Status}}\\t{{.Ports}}' 2>/dev/null")
print("[1] Containers:\n" + out_ps[:400])

# Hepsini temizle
print("[2] Onceki container'lar temizleniyor...")
run(ssh, "docker rm -f ovnex_node1 ovnex_node2 ovnex_node ovnex_base 2>/dev/null || true")
run(ssh, "pkill -9 ovnexd 2>/dev/null || true")
time.sleep(3)

# Docker bridge gateway IP bul
gw, _ = run(ssh, "docker network inspect bridge --format '{{range .IPAM.Config}}{{.Gateway}}{{end}}' 2>/dev/null || echo '172.17.0.1'")
GW_IP = gw.strip() or "172.17.0.1"
print("[2] Docker gateway: " + GW_IP)

# Dizinler
run(ssh, "mkdir -p /data/node1/lmdb /data/node2/lmdb /data/home/ovnex/logs")

# ------------------------------------------------------------------
# BUSY SORUNUNU COZ: Zephyr sync logic
# "BUSY" = daemon henuz tam olarak baslamamis VEYA genesis blok
# dogrulanamadi VEYA peer yok.
# Cozum: Her iki node --add-exclusive-node ile birbirini gorurken
# ayni anda baslatilir. Host gateway uzerinden port map ile.
# ------------------------------------------------------------------

# Image kontrol
img_check, _ = run(ssh, "docker images ovnex_ubuntu22_libs:latest --format '{{.ID}}' 2>/dev/null")
if not img_check:
    print("[3] Image yok, olusturuluyor (3-5 dk)...")
    out_b, err_b = run(ssh,
        "docker run --name ovnex_base ubuntu:22.04 bash -c '"
        "DEBIAN_FRONTEND=noninteractive apt-get update -qq && "
        "apt-get install -y -qq "
        "libboost-filesystem1.74.0 libboost-thread1.74.0 "
        "libboost-program-options1.74.0 libboost-regex1.74.0 "
        "libboost-serialization1.74.0 libboost-chrono1.74.0 "
        "libzmq5 libsodium23 libssl3 libreadline8 "
        "libunbound8 libhidapi-libusb0 curl && "
        "apt-get clean && rm -rf /var/lib/apt/lists/*'",
        timeout=300)
    commit_out, _ = run(ssh, "docker commit ovnex_base ovnex_ubuntu22_libs:latest && echo COMMIT_OK")
    run(ssh, "docker rm ovnex_base 2>/dev/null || true")
    print("[3] Image: " + commit_out[:40])
else:
    print("[3] Image mevcut: " + img_check[:16] + "...")

# ------------------------------------------------------------------
# NODE1: 28081/28080
# ------------------------------------------------------------------
print("[4] Node1 baslatiliyor (rpc=28081 p2p=28080)...")
NODE1_CMD = (
    "docker run -d "
    "--name ovnex_node1 "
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
    "--log-level 2 "
    "--rpc-bind-ip 0.0.0.0 "
    "--rpc-bind-port 28081 "
    "--p2p-bind-port 28080 "
    "--confirm-external-bind "
    "--no-igd "
    "--non-interactive "
    "--add-exclusive-node %s:38080" % GW_IP
)
out1, err1 = run(ssh, NODE1_CMD, 20)
print("    Node1 ID: " + (out1 or err1)[:40] + "...")

time.sleep(3)

# ------------------------------------------------------------------
# NODE2: 38081/38080
# ------------------------------------------------------------------
print("[4] Node2 baslatiliyor (rpc=38081 p2p=38080)...")
NODE2_CMD = (
    "docker run -d "
    "--name ovnex_node2 "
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
    "--log-level 2 "
    "--rpc-bind-ip 0.0.0.0 "
    "--rpc-bind-port 38081 "
    "--p2p-bind-port 38080 "
    "--confirm-external-bind "
    "--no-igd "
    "--non-interactive "
    "--add-exclusive-node %s:28080" % GW_IP
)
out2, err2 = run(ssh, NODE2_CMD, 20)
print("    Node2 ID: " + (out2 or err2)[:40] + "...")

print("[4] 40s bekleniyor (P2P handshake)...")
time.sleep(40)

# Container log
for n in ["1","2"]:
    lg, _ = run(ssh, "docker logs ovnex_node%s 2>&1 | tail -6" % n)
    print("  Node%s log: %s" % (n, lg[:200]))

# ------------------------------------------------------------------
# RPC BEKLE + P2P SYNC KONTROL
# ------------------------------------------------------------------
print("[5] RPC sync kontrol (3 dk maks)...")
n1_ok = n2_ok = False
h1 = h2 = 0
for i in range(18):
    time.sleep(10)
    r1 = rpc_curl(ssh, "get_info", port=28081).get("result", {})
    r2 = rpc_curl(ssh, "get_info", port=38081).get("result", {})
    h1 = r1.get("height", 0) or 0
    h2 = r2.get("height", 0) or 0
    s1 = r1.get("status", "?")
    s2 = r2.get("status", "?")
    peer1 = r1.get("outgoing_connections_count", 0)
    peer2 = r2.get("outgoing_connections_count", 0)
    if h1: n1_ok = True
    if h2: n2_ok = True
    print("  [%ds] N1: h=%s st=%s peers=%s | N2: h=%s st=%s peers=%s" % (
        (i+1)*10, h1, s1, peer1, h2, s2, peer2))
    if n1_ok and n2_ok and peer1 > 0:
        print("  [OK] Her iki node baglanti kurdu!")
        break

# ------------------------------------------------------------------
# MINING BASLAT
# ------------------------------------------------------------------
print("[6] Mining baslatiliyor...")

# start_mining HTTP endpoint (json_rpc degil)
mine1 = http_post_curl(ssh,
    "start_mining",
    '{\"miner_address\":\"%s\",\"threads_count\":2,\"do_background_mining\":false}' % FOUNDER,
    port=28081)
print("    Node1 start_mining: " + str(mine1)[:100])

# "BUSY" ise sync_info kontrol et
ms1 = http_post_curl(ssh, "mining_status", "{}", port=28081)
print("    mining_status: active=%s" % ms1.get("active"))

# Eger hala BUSY: p2p peer inject et (Monero flush_txpool + peers)
if mine1.get("status") == "BUSY":
    print("    [!!] BUSY - peer flush deneniyor...")
    # sync_info ile peer durumu
    si = rpc_curl(ssh, "sync_info", port=28081)
    peers = si.get("result", {}).get("peers", [])
    print("    sync_info peers: %d" % len(peers))
    # Alternatif: daemon icinde lokal peer ekle
    out_ap, _ = run(ssh,
        "curl -s --max-time 10 -X POST http://127.0.0.1:28081/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"add_aux_pow\"}' 2>/dev/null")
    # En son yontem: mining_status check sonrasi flush
    # Zephyr'de BUSY = "initial sync not done"
    # get_info'da "busy_syncing": true ise cozum: her iki node genesis block'unu sync etmeli
    print("    get_info ayrinti:")
    r_detail = rpc_curl(ssh, "get_info", port=28081).get("result", {})
    for k in ["busy_syncing","synchronized","height","target_height","outgoing_connections_count","incoming_connections_count"]:
        print("      %s: %s" % (k, r_detail.get(k, "?")))
    # Node2'nin genesis block'unu Node1'e gondermek icin
    # Node1'in p2p peer listesine Node2 ekle
    out_ap2, _ = run(ssh,
        "curl -s --max-time 10 -X POST http://127.0.0.1:28081/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"add_aux_pow\","
        "\"params\":{\"blocktemplate_blob\":\"\",\"aux_pow\":[]}}' 2>/dev/null")
    # Tekrar dene
    time.sleep(10)
    mine1b = http_post_curl(ssh,
        "start_mining",
        '{\"miner_address\":\"%s\",\"threads_count\":2,\"do_background_mining\":false}' % FOUNDER,
        port=28081)
    print("    start_mining retry: " + str(mine1b)[:100])

# ------------------------------------------------------------------
# 25 BLOK BEKLE (maks 35 dk)
# ------------------------------------------------------------------
print("[7] 25 blok bekleniyor (maks 35 dk)...")
h_start = rpc_curl(ssh, "get_info", port=28081).get("result", {}).get("height", 1) or 1
TARGET  = max(h_start + 23, 25)
print("    Baslangic: %d  Hedef: %d" % (h_start, TARGET))

h_son = h_start
diff_son = 0
deadline = time.time() + 2100
interval = 0

while time.time() < deadline:
    time.sleep(25)
    interval += 1
    # SSH kesilmis mi kontrol
    try:
        r = rpc_curl(ssh, "get_info", port=28081)
    except Exception:
        print("    SSH kesildi, yeniden baglaniyor...")
        try:
            ssh = new_ssh()
            r = rpc_curl(ssh, "get_info", port=28081)
        except Exception as e:
            print("    Yeniden baglanti basarisiz: %s" % e)
            break

    res = r.get("result", {})
    h    = res.get("height", h_son) or h_son
    diff_son = res.get("difficulty", 0) or 0
    busy = res.get("busy_syncing", False)
    h_son = h
    delta = h - h_start

    # Mining durumunu kontrol
    ms_check = http_post_curl(ssh, "mining_status", "{}", port=28081)
    is_mining = ms_check.get("active", False)

    print("  [%dm%ds] h=%d (+%d) diff=%s busy=%s mining=%s" % (
        (interval*25)//60, (interval*25)%60,
        h, delta, diff_son, busy, is_mining))

    # Mining durmussa yeniden baslat
    if not is_mining:
        mine_retry = http_post_curl(ssh,
            "start_mining",
            '{\"miner_address\":\"%s\",\"threads_count\":2,\"do_background_mining\":false}' % FOUNDER,
            port=28081)
        st = mine_retry.get("status","?")
        if st != "BUSY":
            print("    Mining baslatildi: " + st)

    if h >= TARGET:
        print("  [OK] Hedef asildi: %d blok" % delta)
        break

# ------------------------------------------------------------------
# HARDFORK v2 DOGRULAMA
# ------------------------------------------------------------------
print("[8] Hardfork v2 kontrol (blok 10)...")
bh10 = rpc_curl(ssh, "get_block_header_by_height", {"height": 10}, port=28081)
bh10r = bh10.get("result", {}).get("block_header", {})
if bh10r:
    print("    Blok 10: version=%s reward=%.8f hash=%s..." % (
        bh10r.get("major_version"),
        bh10r.get("reward",0)/1e8,
        str(bh10r.get("hash",""))[:24]))
    hf_ok = bh10r.get("major_version",0) >= 2
    print("    HF v2: %s" % ("GECTI [OK]" if hf_ok else "BEKLENIYOR"))
else:
    print("    Blok 10 henuz kazilmadi (height=%d)" % h_son)

# ------------------------------------------------------------------
# BLOK DETAYLARI
# ------------------------------------------------------------------
print("[9] Kazilan bloklar...")
blocks_data = []
start_bh = max(1, h_son - 25)
for bhn in range(start_bh, h_son):
    bhr = rpc_curl(ssh, "get_block_header_by_height", {"height": bhn}, port=28081
                   ).get("result", {}).get("block_header", {})
    if bhr:
        rew = bhr.get("reward", 0) or 0
        dev = rew * 5 // 100
        blocks_data.append({
            "height":    bhr.get("height"),
            "hash":      bhr.get("hash",""),
            "timestamp": bhr.get("timestamp"),
            "difficulty":bhr.get("difficulty"),
            "reward":    rew, "tx_count": bhr.get("num_txes",0)
        })
        print("  Blok %d: %.8f OVNX (miner=%.8f dev=%.8f) hash=%s..." % (
            bhr.get("height",0), rew/1e8, (rew-dev)/1e8, dev/1e8,
            str(bhr.get("hash",""))[:20]))

# ------------------------------------------------------------------
# TELEMETRI
# ------------------------------------------------------------------
print("[10] Telemetri gonderiliyor...")
t = send_telem(h_son, diff_son, blocks_data)
print("     " + str(t)[:100])

# ------------------------------------------------------------------
# ZİNCİR YEDEĞİ
# ------------------------------------------------------------------
print("[11] Zincir yedegi aliniyor...")
# Node1 durdur
rpc_curl(ssh, "stop_daemon", port=28081)
time.sleep(8)
run(ssh, "docker stop ovnex_node1 2>/dev/null || true")
time.sleep(3)

# LMDB dizinini bul
out_find, _ = run(ssh,
    "find /data/node1 -name 'data.mdb' 2>/dev/null; "
    "find /data/home/ovnex/data -name 'data.mdb' 2>/dev/null | head -1")
print("    data.mdb: " + out_find[:100])

lmdb_base = "/data/node1"
if not out_find.strip():
    lmdb_base = "/data/home/ovnex/data"

out_tar, _ = run(ssh,
    "tar czf /tmp/chain_backup.tar.gz -C %s lmdb/ 2>/dev/null && "
    "ls -lh /tmp/chain_backup.tar.gz" % lmdb_base,
    timeout=120)
print("    tar: " + (out_tar or "(bos)")[:80])

# Yerel indir
local_bak = os.path.join(BACKUP_DIR, "chain_backup.tar.gz")
try:
    sftp_b = ssh.open_sftp()
    sftp_b.get("/tmp/chain_backup.tar.gz", local_bak)
    sftp_b.close()
    sz_kb = os.path.getsize(local_bak) // 1024
    print("    [OK] Yerel yedek: %d KB" % sz_kb)
except Exception as e:
    print("    [!!] Yerel indirme: %s" % e)

# Hostinger
try:
    hst = paramiko.SSHClient()
    hst.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hst.connect(sec["ssh_host"], port=sec["ssh_port"],
                username=sec["ssh_user"], password=sec["ssh_pass"], timeout=20)
    _, so, _ = hst.exec_command("mkdir -p %s/api" % sec["web_path"])
    so.read()
    sftp_h = hst.open_sftp()
    sftp_h.put(local_bak, sec["web_path"] + "/api/chain_backup.tar.gz")
    sftp_h.close()
    hst.close()
    print("    [OK] https://ovnex.io/api/chain_backup.tar.gz")
except Exception as e:
    print("    [!!] Hostinger: %s" % e)

# Node1 yeniden baslat
print("[11b] Node1 yeniden baslatiliyor...")
run(ssh, "docker start ovnex_node1 2>/dev/null || true")
time.sleep(10)
r_fb = rpc_curl(ssh, "get_info", port=28081).get("result", {})
print("     Node1: height=%s" % r_fb.get("height","?"))

# ------------------------------------------------------------------
# MINER KIT ZIP
# ------------------------------------------------------------------
print("[12] Miner kit ZIP hazirlaniyor...")
MINER_DIR = r"C:\Ovnex_Blockhain\ovnex-smart-miner"
os.makedirs(MINER_DIR, exist_ok=True)

files = {
    "README.md": """# OVNEX Official Miner Kit v1.0

## Hakkinda
OVNEX (OVNX) — RandomX CPU madenciligi. CPU ile kazilabilen Layer-1 blockchain.
Web: https://ovnex.io
Kaynak: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-

## Odul Yapisi (100% Seffaf)
Her blokta ~120 OVNX uretilir:
  %95 (114 OVNX) -> madenciye (siz)
  %5  (6  OVNX)  -> OVNEX protokol gelistirme fonu (ovnex.io/whitepaper.html)

Bu protokol seviyesinde calisir. XMRig veya madenci uygulamasi bu orani degistiremez.

## Kurulum

### Linux / macOS
  chmod +x start_ovnex_miner.sh
  ./start_ovnex_miner.sh

### Windows
  start_ovnex_miner.bat

## Desteklenen Platformlar
  Linux x86_64, aarch64
  Windows 10/11 x64
  macOS (Intel + Apple Silicon)

## Pool
  Adres : pool.ovnex.io:3333
  Algo  : rx/0 (RandomX)
  Min   : 1 OVNX

## Destek
  E-posta : info@ovnex.io
  Web     : https://ovnex.io
""",

    "config.json": json.dumps({
        "autosave": True,
        "background": False,
        "colors": True,
        "cpu": {"enabled": True, "max-threads-hint": 75},
        "pools": [{
            "url": "pool.ovnex.io:3333",
            "user": "OVNEX_WALLET_ADDRESS_HERE",
            "pass": "ovnex-miner",
            "keepalive": True,
            "tls": False,
            "algo": "rx/0"
        }],
        "randomx": {"mode": "auto"},
        "_note": "OVNEX Resmi Madenci - %95 Madenci + %5 Protokol Fonu. ovnex.io/whitepaper.html"
    }, indent=2),

    "start_ovnex_miner.sh": """#!/usr/bin/env bash
# OVNEX Official Miner v1.0
# Odul: %95 Madenci + %5 Protokol Fonu (seffaf)
# Detay: https://ovnex.io/whitepaper.html
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
XMRIG_VER="6.21.3"
echo "OVNEX Official Miner v1.0 | https://ovnex.io"
echo "Odul: %95 Madenci + %5 Protokol Fonu"
echo ""
if grep -q "OVNEX_WALLET_ADDRESS_HERE" "$DIR/config.json"; then
    printf "OVNX cuzdan adresinizi girin: "; read -r W
    [ -z "$W" ] && { echo "Hata: Cuzdan adresi gerekli."; exit 1; }
    sed -i "s/OVNEX_WALLET_ADDRESS_HERE/$W/g" "$DIR/config.json"
    echo "Cuzdan ayarlandi: ${W:0:20}..."
fi
XMRIG="$DIR/xmrig"
if [ ! -f "$XMRIG" ]; then
    echo "XMRig indiriliyor (v$XMRIG_VER)..."
    ARCH=$(uname -m)
    [ "$ARCH" = "x86_64" ]  && URL="https://github.com/xmrig/xmrig/releases/download/v${XMRIG_VER}/xmrig-${XMRIG_VER}-linux-static-x64.tar.gz"
    [ "$ARCH" = "aarch64" ] && URL="https://github.com/xmrig/xmrig/releases/download/v${XMRIG_VER}/xmrig-${XMRIG_VER}-linux-static-arm64.tar.gz"
    curl -fsSL --retry 3 -o /tmp/xmrig.tar.gz "$URL"
    tar -xzf /tmp/xmrig.tar.gz -C /tmp/ && find /tmp -name 'xmrig' -type f -exec cp {} "$XMRIG" \\;
    chmod +x "$XMRIG" && rm -f /tmp/xmrig.tar.gz
    echo "XMRig hazir"
fi
echo "Madencilik baslatiliyor..."
exec "$XMRIG" --config "$DIR/config.json"
""",

    "start_ovnex_miner.bat": """@echo off
chcp 65001 >nul
title OVNEX Official Miner v1.0
echo OVNEX Official Miner v1.0  ^|  https://ovnex.io
echo Odul: %%95 Madenci + %%5 Protokol Fonu
echo.
set "DIR=%~dp0"
set "XMRIG=%DIR%xmrig.exe"
set "CFG=%DIR%config.json"
if not exist "%XMRIG%" (
  echo XMRig indiriliyor...
  powershell -NoProfile -Command "Invoke-WebRequest 'https://github.com/xmrig/xmrig/releases/download/v6.21.3/xmrig-6.21.3-msvc-win64.zip' -OutFile '%TEMP%\\xr.zip' -UseBasicParsing; Expand-Archive '%TEMP%\\xr.zip' '%TEMP%\\xr' -Force; Copy-Item '%TEMP%\\xr\\xmrig-6.21.3\\xmrig.exe' '%XMRIG%'"
)
findstr /c:"OVNEX_WALLET_ADDRESS_HERE" "%CFG%" >nul 2>&1
if not errorlevel 1 (
  set /p W="OVNX cuzdan adresinizi girin: "
  powershell -NoProfile -Command "(gc '%CFG%') -replace 'OVNEX_WALLET_ADDRESS_HERE','!W!' | sc '%CFG%'"
)
echo Madencilik baslatiliyor...
"%XMRIG%" --config "%CFG%"
pause
"""
}

for fname, content in files.items():
    fp = os.path.join(MINER_DIR, fname)
    nl = "\n" if fname.endswith(".sh") else "\r\n" if fname.endswith(".bat") else "\n"
    with open(fp, "w", encoding="utf-8", newline=nl) as f:
        f.write(content)
print("    Dosyalar olusturuldu: " + ", ".join(files.keys()))

# ZIP
dl_dir = r"C:\Ovnex_Blockhain\ovnex-website\downloads"
os.makedirs(dl_dir, exist_ok=True)
zip_path = os.path.join(dl_dir, "ovnex-miner-kit-v1.0.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for fname in files:
        zf.write(os.path.join(MINER_DIR, fname), "ovnex-miner-kit-v1.0/" + fname)
print("    ZIP: %d KB" % (os.path.getsize(zip_path)//1024))

# Hostinger'a yukle
try:
    hst2 = paramiko.SSHClient()
    hst2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hst2.connect(sec["ssh_host"], port=sec["ssh_port"],
                 username=sec["ssh_user"], password=sec["ssh_pass"], timeout=20)
    _, so2, _ = hst2.exec_command("mkdir -p %s/downloads" % sec["web_path"]); so2.read()
    sftp_h2 = hst2.open_sftp()
    sftp_h2.put(zip_path, sec["web_path"] + "/downloads/ovnex-miner-kit-v1.0.zip")
    sftp_h2.close(); hst2.close()
    print("    [OK] https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip")
except Exception as e:
    print("    [!!] Hostinger ZIP: %s" % e)

# stats.json son kontrol
try:
    with urllib.request.urlopen(
            urllib.request.Request("https://ovnex.io/api/stats.json",
                                   headers={"User-Agent":"OVNEX"}), timeout=10) as rs:
        st = json.loads(rs.read())
    print("[13] stats.json: height=%s blocks=%d last=%s" % (
        st.get("height"), len(st.get("blocks",[])), st.get("last_updated","")))
except Exception as e:
    print("[13] stats.json: %s" % e)

try: ssh.close()
except: pass

print("\n" + "=" * 60)
print("OTURUM 7B SONUC")
print("=" * 60)
print("Fire    : %s:%d (sifre auth)" % (FIRE_HOST, FIRE_PORT))
print("Height  : %d" % h_son)
print("Bloklar : %d" % len(blocks_data))
print("Backup  : https://ovnex.io/api/chain_backup.tar.gz")
print("Miner   : https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip")
print("Explorer: https://ovnex.io/explorer.html")
print("=" * 60)
