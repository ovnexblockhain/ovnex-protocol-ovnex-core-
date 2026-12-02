import paramiko, json, time, os, tarfile, urllib.request, zipfile, stat

# --- Baglantilar ---
FIRE_HOST = "45.33.110.60"
FIRE_PORT = 39643
FIRE_USER = "user"
FIRE_PASS = "ovnex206"

SECRETS_PATH = r"C:\Ovnex_Blockhain\.ovnex_secrets.json"
KEY_PATH     = r"C:\Users\osman\.ssh\id_ed25519"
BINARY_DIR   = r"C:\Ovnex_Blockhain\mainnet-launcher"
BACKUP_DIR   = r"C:\Ovnex_Blockhain\mainnet-launcher\chain-backup"
os.makedirs(BACKUP_DIR, exist_ok=True)

FOUNDER = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

with open(SECRETS_PATH, encoding="utf-8") as f:
    sec = json.load(f)

def log(msg):
    print(msg)

def ssh_connect_pass(host, port, user, pw):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(host, port=port, username=user, password=pw,
              timeout=20, look_for_keys=False, allow_agent=False)
    return c

def ssh_connect_key(host, port, user, key_path):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    pkey = paramiko.Ed25519Key.from_private_key_file(key_path)
    c.connect(host, port=port, username=user, pkey=pkey,
              timeout=20, look_for_keys=False, allow_agent=False)
    return c

def run(ssh, cmd, timeout=60):
    _, so, se = ssh.exec_command(cmd, timeout=timeout, get_pty=False)
    out = so.read().decode("utf-8", "replace").strip()
    err = se.read().decode("utf-8", "replace").strip()
    return out, err

def rpc(ssh, method, params=None, port=28081):
    p = json.dumps(params) if params else "{}"
    out, _ = run(ssh,
        "curl -s -X POST http://127.0.0.1:%d/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"%s\",\"params\":%s}' 2>/dev/null"
        % (port, method, p), 20)
    try: return json.loads(out)
    except: return {"raw": out}

def http_post(ssh, endpoint, body, port=28081):
    out, _ = run(ssh,
        "curl -s -X POST http://127.0.0.1:%d/%s "
        "-H 'Content-Type: application/json' "
        "-d '%s' 2>/dev/null" % (port, endpoint, body), 20)
    try: return json.loads(out)
    except: return {"raw": out}

def send_telemetry(height, diff, blocks_data):
    try:
        payload = json.dumps({
            "api_key": "ovnex_telemetry_7x9k2m4p",
            "source":  "instabox-batman",
            "height":  height,
            "difficulty": diff,
            "hashrate": int(diff / 60) if diff else 0,
            "status":  "LIVE",
            "blocks":  blocks_data
        }).encode()
        req = urllib.request.Request(
            "https://ovnex.io/api/update_stats.php",
            data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}

# =====================================================================
# BAGLANTI
# =====================================================================
log("=" * 60)
log("OVNEX FAZ5 OTURUM 7 - instabox-batman")
log("=" * 60)

# Once sifre ile dene, sonra key
ssh = None
try:
    ssh = ssh_connect_pass(FIRE_HOST, FIRE_PORT, FIRE_USER, FIRE_PASS)
    log("[OK] Sifre ile baglandi: %s:%d" % (FIRE_HOST, FIRE_PORT))
except Exception as e1:
    log("[!!] Sifre ile baglanti basarisiz: %s" % e1)
    try:
        ssh = ssh_connect_key(FIRE_HOST, FIRE_PORT, FIRE_USER, KEY_PATH)
        log("[OK] Key ile baglandi")
    except Exception as e2:
        log("[FAIL] Her iki yontem de basarisiz: %s" % e2)
        exit(1)

# Sistem bilgisi
out, _ = run(ssh, "uname -a && id && echo HOME=$HOME")
log("[1] Sistem: " + out)
out, _ = run(ssh, "cat /etc/os-release | head -3")
log("[1] OS: " + out)

# Docker var mi?
out_dk, _ = run(ssh, "docker --version 2>/dev/null || echo 'docker_yok'")
log("[1] Docker: " + out_dk[:80])
has_docker = "Docker version" in out_dk

# Mevcut ovnexd surecleri
out_pid, _ = run(ssh, "pgrep -a ovnexd || echo 'ovnexd_yok'")
log("[1] Mevcut ovnexd: " + out_pid[:200])

# Binary var mi?
out_bin, _ = run(ssh, "ls -lh ~/ovnex/bin/ovnexd 2>/dev/null || echo 'binary_yok'")
log("[1] Binary: " + out_bin)

# =====================================================================
# BINARY YUKLEME (gerekirse)
# =====================================================================
if "binary_yok" in out_bin:
    log("[2] Binary yuklenecek...")
    run(ssh, "mkdir -p ~/ovnex/bin ~/ovnex/data ~/ovnex/logs ~/ovnex/lib")
    sftp = ssh.open_sftp()
    for fname in ["ovnexd", "ovnex-wallet-cli"]:
        lp = os.path.join(BINARY_DIR, fname)
        rp = "/home/%s/ovnex/bin/%s" % (FIRE_USER, fname)
        if os.path.exists(lp):
            mb = os.path.getsize(lp) // 1024 // 1024
            log("    Yukleniyor %s (%dMB)..." % (fname, mb))
            sftp.put(lp, rp)
            sftp.chmod(rp, 0o755)
            log("    [OK] %s yuklendi" % fname)
    # Lib bundle yukle
    lib_local = os.path.join(BINARY_DIR, "linux-v1.0.0", "lib")
    if os.path.isdir(lib_local):
        run(ssh, "mkdir -p ~/ovnex/bin/lib")
        for lib in os.listdir(lib_local):
            lp2 = os.path.join(lib_local, lib)
            if os.path.isfile(lp2):
                sftp.put(lp2, "/home/%s/ovnex/bin/lib/%s" % (FIRE_USER, lib))
        log("    [OK] Lib bundle yuklendi")
    sftp.close()
else:
    log("[2] Binary mevcut, yukleme atlanıyor")

# =====================================================================
# DOCKER YOKSA: lib bundle ile native calistir
# DOCKER VARSA: onceki oturumda commitlenmis image varsa kullan,
#               yoksa yeni image yap
# =====================================================================
def start_node(ssh, node_id, data_dir, rpc_port, p2p_port, peer_port, has_docker):
    """Verilen parametrelerle bir node baslatir. Docker veya native."""
    log("[3.%s] Node%s baslatiliyor (rpc=%d p2p=%d peer=%d)..." % (
        node_id, node_id, rpc_port, p2p_port, peer_port))
    run(ssh, "mkdir -p %s" % data_dir)

    if has_docker:
        # Docker image kontrol
        out_img, _ = run(ssh,
            "docker images ovnex_ubuntu22_libs:latest --format '{{.Repository}}:{{.Tag}}' 2>/dev/null || echo 'yok'")
        log("    Docker image: " + out_img[:60])

        if "yok" in out_img or "ovnex_ubuntu22_libs" not in out_img:
            log("    [!!] Kalici image yok, yeniden olusturuluyor...")
            run(ssh,
                "docker run --name ovnex_base ubuntu:22.04 bash -c '"
                "DEBIAN_FRONTEND=noninteractive apt-get update -qq && "
                "apt-get install -y -qq "
                "libboost-filesystem1.74.0 libboost-thread1.74.0 "
                "libboost-program-options1.74.0 libboost-regex1.74.0 "
                "libboost-serialization1.74.0 libboost-chrono1.74.0 "
                "libzmq5 libsodium23 libssl3 libreadline8 "
                "libunbound8 libhidapi-libusb0 curl && "
                "apt-get clean && rm -rf /var/lib/apt/lists/*'",
                timeout=240)
            run(ssh, "docker commit ovnex_base ovnex_ubuntu22_libs:latest")
            run(ssh, "docker rm ovnex_base 2>/dev/null || true")
            log("    [OK] Image olusturuldu")

        # Onceki container varsa kaldır
        run(ssh, "docker rm -f ovnex_node%s 2>/dev/null || true" % node_id)
        time.sleep(2)

        # Host'taki diger node'un IP'sini bul (Docker bridge)
        gw, _ = run(ssh,
            "docker network inspect bridge 2>/dev/null | "
            "python3 -c \"import sys,json; d=json.load(sys.stdin); "
            "[print(c['IPv4Address'].split('/')[0]) for c in d[0].get('Containers',{}).values()]\" "
            "2>/dev/null || echo ''")
        log("    Docker bridge container IPs: " + gw[:60])

        # Exclusive node: host gateway uzerinden diger node
        exclusive = "172.17.0.1:%d" % peer_port  # Docker host gateway

        CMD = (
            "docker run -d "
            "--name ovnex_node%s "
            "--restart unless-stopped "
            "--network ovnex_net "
            "-v %s:/ovnex/data "
            "-v /data/home/ovnex/logs:/ovnex/logs "
            "-v /data/home/ovnex/bin:/ovnex/bin "
            "-p 127.0.0.1:%d:%d "
            "-p %d:%d "
            "ovnex_ubuntu22_libs:latest "
            "/ovnex/bin/ovnexd "
            "--data-dir /ovnex/data "
            "--log-file /ovnex/logs/node%s.log "
            "--log-level 1 "
            "--rpc-bind-ip 0.0.0.0 "
            "--rpc-bind-port %d "
            "--p2p-bind-port %d "
            "--confirm-external-bind "
            "--no-igd "
            "--non-interactive "
            "--add-exclusive-node ovnex_node%s:%d"
        ) % (
            node_id,
            data_dir,
            rpc_port, rpc_port,
            p2p_port, p2p_port,
            node_id,
            rpc_port, p2p_port,
            "2" if node_id == "1" else "1",
            38080 if node_id == "1" else 28080
        )
        out_run, err_run = run(ssh, CMD, timeout=30)
        log("    Container: " + (out_run or err_run)[:60])
    else:
        # Native: lib bundle ile
        LD = "export LD_LIBRARY_PATH=$HOME/ovnex/bin/lib:$HOME/ovnex/lib:$LD_LIBRARY_PATH"
        run(ssh, "pkill -f 'ovnexd.*%d' 2>/dev/null || true" % rpc_port)
        time.sleep(2)
        START = (
            LD + " && nohup ~/ovnex/bin/ovnexd "
            "--data-dir %s "
            "--log-file ~/ovnex/logs/node%s.log "
            "--log-level 1 "
            "--rpc-bind-ip 127.0.0.1 "
            "--rpc-bind-port %d "
            "--p2p-bind-port %d "
            "--non-interactive "
            "--add-exclusive-node 127.0.0.1:%d "
            "> ~/ovnex/logs/boot_node%s.log 2>&1 &"
        ) % (data_dir, node_id, rpc_port, p2p_port, peer_port, node_id)
        run(ssh, START, timeout=15)

# Docker network olustur (yoksa)
if has_docker:
    run(ssh, "docker network create ovnex_net 2>/dev/null || true")
    log("[2] Docker network 'ovnex_net' hazir")

# Node1 ve Node2 baslatma
start_node(ssh, "1",
    data_dir="/data/node1",
    rpc_port=28081, p2p_port=28080,
    peer_port=38080, has_docker=has_docker)

time.sleep(5)

start_node(ssh, "2",
    data_dir="/data/node2",
    rpc_port=38081, p2p_port=38080,
    peer_port=28080, has_docker=has_docker)

log("[3] Her iki node baslatildi, 30s bekleniyor...")
time.sleep(30)

# Container loglarini goster
if has_docker:
    for n in ["1", "2"]:
        out_log, _ = run(ssh, "docker logs ovnex_node%s 2>&1 | tail -8" % n)
        log("[3] Node%s log:\n%s" % (n, out_log[:300]))
    out_stat, _ = run(ssh, "docker ps | grep ovnex_node || echo 'yok'")
    log("[3] Container durumu:\n" + out_stat[:200])

# =====================================================================
# RPC BEKLE VE SYNC KONTROL
# =====================================================================
log("[4] RPC + sync kontrol ediliyor...")
node1_ok = False
node2_ok = False
for i in range(12):
    time.sleep(5)
    r1 = rpc(ssh, "get_info", port=28081).get("result", {})
    r2 = rpc(ssh, "get_info", port=38081).get("result", {})
    h1 = r1.get("height")
    h2 = r2.get("height")
    s1 = r1.get("status", "?")
    s2 = r2.get("status", "?")
    if h1 is not None: node1_ok = True
    if h2 is not None: node2_ok = True
    log("  [%ds] Node1: height=%s status=%s | Node2: height=%s status=%s" % (
        (i+1)*5, h1, s1, h2, s2))
    if node1_ok and node2_ok:
        break
    if i == 6:
        for n in ["1", "2"]:
            ll, _ = run(ssh, "docker logs ovnex_node%s 2>&1 | grep -i 'error\\|peer\\|connect\\|sync' | tail -5" % n)
            log("  Node%s P2P log: %s" % (n, ll[:200]))

# =====================================================================
# MINING BASLAT
# =====================================================================
log("[5] Mining baslatiliyor (Node1 -> Kurucu Cuzdan)...")

# /start_mining endpoint (Monero HTTP API)
mine_resp = http_post(ssh,
    "start_mining",
    '{\"miner_address\":\"%s\",\"threads_count\":2,\"do_background_mining\":false}' % FOUNDER,
    port=28081)
log("[5] start_mining yanit: " + str(mine_resp)[:150])

time.sleep(3)
ms = http_post(ssh, "mining_status", "{}", port=28081)
log("[5] mining_status: active=%s address=%s..." % (
    ms.get("active"), str(ms.get("address",""))[:30]))

# =====================================================================
# 25 BLOK BEKLE
# =====================================================================
log("[6] 25 blok kazilana kadar bekleniyor (maks 35 dakika)...")
h_start = rpc(ssh, "get_info", port=28081).get("result", {}).get("height", 0)
TARGET  = max(h_start + 23, 25)
log("    Mevcut: %d | Hedef: %d" % (h_start, TARGET))

h_son   = h_start
diff_son = 0
deadline = time.time() + 2100  # 35 dk
while time.time() < deadline:
    time.sleep(20)
    r = rpc(ssh, "get_info", port=28081).get("result", {})
    h    = r.get("height", h_son)
    diff_son = r.get("difficulty", 0)
    h_son = h
    delta = h - h_start
    log("  Height: %d (+%d blok) diff=%s" % (h, delta, diff_son))

    # Mining durdu mu?
    ms2 = http_post(ssh, "mining_status", "{}", port=28081)
    if not ms2.get("active", False) and delta < 2:
        log("  [!!] Mining durdu, yeniden baslatiliyor...")
        mine_resp2 = http_post(ssh,
            "start_mining",
            '{\"miner_address\":\"%s\",\"threads_count\":2,\"do_background_mining\":false}' % FOUNDER,
            port=28081)
        log("  Yeniden start: " + str(mine_resp2)[:100])

    if h >= TARGET:
        log("  [OK] Hedef asildi! Height=%d" % h)
        break

# =====================================================================
# HARDFORK v2 DOGRULAMA (blok 10)
# =====================================================================
log("[7] Hardfork v2 dogrulanıyor (blok 10)...")
bh10 = rpc(ssh, "get_block_header_by_height", {"height": 10}, port=28081)
bh10r = bh10.get("result", {}).get("block_header", {})
log("    Blok 10: version=%s reward=%.8f OVNX hash=%s..." % (
    bh10r.get("major_version"), bh10r.get("reward",0)/1e8,
    str(bh10r.get("hash",""))[:24]))

# =====================================================================
# SON 25 BLOK BİLGİLERİ
# =====================================================================
log("[8] Son bloklarin detaylari cekiliyor...")
blocks_data = []
start_bh = max(1, h_son - 25)
for bhn in range(start_bh, h_son):
    bhr = rpc(ssh, "get_block_header_by_height", {"height": bhn}, port=28081
              ).get("result", {}).get("block_header", {})
    if bhr:
        rew  = bhr.get("reward", 0)
        dev  = rew * 5 // 100
        mrew = rew - dev
        blocks_data.append({
            "height":    bhr.get("height"),
            "hash":      bhr.get("hash",""),
            "timestamp": bhr.get("timestamp"),
            "difficulty":bhr.get("difficulty"),
            "reward":    rew,
            "tx_count":  bhr.get("num_txes", 0)
        })
        log("  Blok %d: %.8f OVNX (miner=%.8f devfee=%.8f) hash=%s..." % (
            bhr.get("height",0), rew/1e8, mrew/1e8, dev/1e8,
            str(bhr.get("hash",""))[:20]))

# =====================================================================
# TELEMETRI GONDER
# =====================================================================
log("[9] Telemetri gonderiliyor...")
t_resp = send_telemetry(h_son, diff_son, blocks_data)
log("    Yanit: " + str(t_resp)[:100])

# =====================================================================
# ZİNCİR YEDEĞİ
# =====================================================================
log("[10] Zincir yedegi aliniyor...")

# Node1'i durdur
rpc(ssh, "stop_daemon", port=28081)
time.sleep(8)
run(ssh, "docker stop ovnex_node1 2>/dev/null || pkill -f 'rpc-bind-port 28081' 2>/dev/null || true")
time.sleep(3)

# tar.gz olustur
out_tar, err_tar = run(ssh,
    "tar czf /tmp/chain_backup.tar.gz -C /data/node1 lmdb/ 2>/dev/null && "
    "ls -lh /tmp/chain_backup.tar.gz || "
    "tar czf /tmp/chain_backup.tar.gz -C ~/ovnex/data lmdb/ 2>/dev/null && "
    "ls -lh /tmp/chain_backup.tar.gz",
    timeout=120)
log("    tar.gz: " + (out_tar or err_tar or "(bos)")[:100])

# Yerel indir
local_bak = os.path.join(BACKUP_DIR, "chain_backup.tar.gz")
try:
    sftp_b = ssh.open_sftp()
    sftp_b.get("/tmp/chain_backup.tar.gz", local_bak)
    sftp_b.close()
    sz = os.path.getsize(local_bak) // 1024
    log("    [OK] Yerel yedek: %s (%d KB)" % (local_bak, sz))
except Exception as e:
    log("    [!!] Yerel indirme hatasi: %s" % e)

# Hostinger'a yukle
log("    Hostinger'a yukleniyor...")
try:
    ssh_h = paramiko.SSHClient()
    ssh_h.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh_h.connect(sec["ssh_host"], port=sec["ssh_port"],
                  username=sec["ssh_user"], password=sec["ssh_pass"], timeout=20)
    _, so, _ = ssh_h.exec_command("mkdir -p %s/api" % sec["web_path"])
    so.read()
    sftp_h = ssh_h.open_sftp()
    remote_bak = sec["web_path"] + "/api/chain_backup.tar.gz"
    sftp_h.put(local_bak, remote_bak)
    sftp_h.close()
    ssh_h.close()
    log("    [OK] Hostinger: https://ovnex.io/api/chain_backup.tar.gz")
except Exception as e:
    log("    [!!] Hostinger yukleme hatasi: %s" % e)

# Node1'i yeniden baslat
log("[10b] Node1 yeniden baslatiliyor...")
start_node(ssh, "1", "/data/node1", 28081, 28080, 38080, has_docker)
time.sleep(15)
r_final = rpc(ssh, "get_info", port=28081).get("result", {})
log("    Node1 yeniden basladi: height=%s" % r_final.get("height"))

ssh.close()

# =====================================================================
# MINER KIT
# =====================================================================
log("[11] OVNEX Miner Kit hazirlaniyor...")
MINER_DIR = r"C:\Ovnex_Blockhain\ovnex-smart-miner"
os.makedirs(MINER_DIR, exist_ok=True)

# README.md
readme = """# OVNEX Official Miner Kit v1.0

## OVNEX Nedir?
OVNEX (OVNX), RandomX algoritmasi kullanan CPU ile kazilabilen bir Layer-1 blockchain.
Web: https://ovnex.io | Repo: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-

## Odul Yapisi (Tamamen Seffaf)
Her blokta ~120 OVNX uretilir:
- %95 (114 OVNX) -> madenciye (siz)
- %5  (6 OVNX)   -> OVNEX protokol gelistirme fonu

Bu bolusme protokol katmaninda calisir (ovnexd icinde), XMRig uygulamasinda degil.
Ayrintilar: https://ovnex.io/whitepaper.html

## Hizli Baslangic

### Linux/macOS
```bash
./start_ovnex_miner.sh
```

### Windows
```
start_ovnex_miner.bat
```

## Yaplandirma (config.json)
`OVNEX_WALLET_ADDRESS_HERE` satirini kendi OVNX cuzdan adresinizle degistirin.
Yeni cuzdan olusturmak icin: https://ovnex.io/pool.html

## Pool Bilgisi
- Pool: pool.ovnex.io:3333  (yakininda acilacak)
- Algo: RandomX (rx/0)
- Min odeme: 1 OVNX

## Destek
info@ovnex.io | https://ovnex.io
"""
with open(os.path.join(MINER_DIR, "README.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write(readme)

# config.json
config_json = """{
  "autosave": true,
  "background": false,
  "colors": true,
  "cpu": {
    "enabled": true,
    "max-threads-hint": 75
  },
  "pools": [
    {
      "url": "pool.ovnex.io:3333",
      "user": "OVNEX_WALLET_ADDRESS_HERE",
      "pass": "ovnex-miner",
      "keepalive": true,
      "tls": false,
      "algo": "rx/0"
    }
  ],
  "randomx": {
    "mode": "auto"
  },
  "_note": "OVNEX Resmi Madenci - Blok odulunun %95i size, %5i protokol fonuna gider. ovnex.io/whitepaper.html"
}
"""
with open(os.path.join(MINER_DIR, "config.json"), "w", encoding="utf-8", newline="\n") as f:
    f.write(config_json)

# start_ovnex_miner.sh (Linux)
sh_script = """#!/usr/bin/env bash
# OVNEX Official Miner v1.0 - Linux/macOS
# Resmi miner: https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip
# Kaynak kodu: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-
#
# ODÜL YAPISI (SEFFAF):
#   Her blok ~120 OVNX uretir.
#   %95 (114 OVNX) -> madenci (siz)
#   %5  (6 OVNX)   -> OVNEX protokol gelistirme fonu
#   Bu bolusme ovnexd icinde calisir, XMRig bunu degistirmez.
#   Detay: https://ovnex.io/whitepaper.html

set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
XMRIG_VER="6.21.3"

echo ""
echo "====================================================="
echo "  OVNEX Official Miner v1.0"
echo "  Algo: RandomX (CPU-only)"
echo "  Odül: %95 Madenci + %5 Protokol Fonu"
echo "  https://ovnex.io"
echo "====================================================="
echo ""

# Cüzdan adresini al
if grep -q "OVNEX_WALLET_ADDRESS_HERE" "$DIR/config.json"; then
    echo "Cuzdan adresinizi girin (ovnex.io/pool.html adresinden olusturabilirsiniz):"
    read -r WALLET
    if [ -z "$WALLET" ]; then
        echo "HATA: Gecerli bir cuzdan adresi gerekli."
        exit 1
    fi
    sed -i "s/OVNEX_WALLET_ADDRESS_HERE/$WALLET/g" "$DIR/config.json"
    echo "[OK] Cuzdan ayarlandi: ${WALLET:0:20}..."
fi

# XMRig indir
XMRIG_BIN="$DIR/xmrig"
if [ ! -f "$XMRIG_BIN" ]; then
    echo "[*] XMRig indiriliyor (v$XMRIG_VER)..."
    ARCH=$(uname -m)
    if [ "$ARCH" = "x86_64" ]; then
        URL="https://github.com/xmrig/xmrig/releases/download/v${XMRIG_VER}/xmrig-${XMRIG_VER}-linux-static-x64.tar.gz"
    elif [ "$ARCH" = "aarch64" ]; then
        URL="https://github.com/xmrig/xmrig/releases/download/v${XMRIG_VER}/xmrig-${XMRIG_VER}-linux-static-arm64.tar.gz"
    else
        echo "HATA: Desteklenmeyen mimari: $ARCH"
        exit 1
    fi
    curl -fsSL --retry 3 -o /tmp/xmrig.tar.gz "$URL"
    tar -xzf /tmp/xmrig.tar.gz -C /tmp/
    find /tmp -name 'xmrig' -type f -exec cp {} "$XMRIG_BIN" \\;
    chmod +x "$XMRIG_BIN"
    rm -f /tmp/xmrig.tar.gz
    echo "[OK] XMRig hazir"
fi

echo ""
echo "[*] Madencilik baslatiliyor..."
echo "    Pool   : $(grep '\"url\"' $DIR/config.json | head -1 | cut -d'\"' -f4)"
echo "    Cuzdan : $(grep '\"user\"' $DIR/config.json | head -1 | cut -d'\"' -f4 | cut -c1-30)..."
echo ""
exec "$XMRIG_BIN" --config "$DIR/config.json"
"""
with open(os.path.join(MINER_DIR, "start_ovnex_miner.sh"), "w", encoding="utf-8", newline="\n") as f:
    f.write(sh_script)

# start_ovnex_miner.bat (Windows)
bat_script = """@echo off
chcp 65001 >nul
title OVNEX Official Miner v1.0

echo.
echo =====================================================
echo   OVNEX Official Miner v1.0
echo   Algo: RandomX (CPU-only)
echo   Odul: %%95 Madenci + %%5 Protokol Fonu
echo   https://ovnex.io
echo =====================================================
echo.
echo ODUL YAPISI (SEFFAF):
echo   Her blok ~120 OVNX uretiyor.
echo   %%95 (114 OVNX) =^> size (madenci)
echo   %%5  (6 OVNX)   =^> OVNEX protokol gelistirme fonu
echo   Detay: https://ovnex.io/whitepaper.html
echo.

set SCRIPT_DIR=%~dp0
set XMRIG_EXE=%SCRIPT_DIR%xmrig.exe
set CONFIG=%SCRIPT_DIR%config.json

rem XMRig indir
if not exist "%XMRIG_EXE%" (
    echo [*] XMRig indiriliyor...
    powershell -Command "& { $url='https://github.com/xmrig/xmrig/releases/download/v6.21.3/xmrig-6.21.3-msvc-win64.zip'; $out='%TEMP%\\xmrig.zip'; Invoke-WebRequest $url -OutFile $out -UseBasicParsing; Expand-Archive $out -DestinationPath '%TEMP%\\xmrig_extract' -Force; Copy-Item '%TEMP%\\xmrig_extract\\xmrig-6.21.3\\xmrig.exe' '%SCRIPT_DIR%xmrig.exe' }"
    if not exist "%XMRIG_EXE%" (
        echo HATA: XMRig indirilemedi. Manuel olarak https://xmrig.com/download adresinden indirin.
        pause
        exit /b 1
    )
    echo [OK] XMRig hazir
)

rem Cuzdan adresi kontrol
findstr /c:"OVNEX_WALLET_ADDRESS_HERE" "%CONFIG%" >nul 2>&1
if not errorlevel 1 (
    echo Cuzdan adresinizi girin:
    echo (ovnex.io/pool.html adresinden olusturabilirsiniz)
    set /p WALLET="Adres: "
    if "!WALLET!"=="" (
        echo HATA: Gecerli bir cuzdan adresi gerekli.
        pause
        exit /b 1
    )
    powershell -Command "(Get-Content '%CONFIG%') -replace 'OVNEX_WALLET_ADDRESS_HERE', '!WALLET!' | Set-Content '%CONFIG%'"
    echo [OK] Cuzdan ayarlandi.
)

echo.
echo [*] Madencilik baslatiliyor...
echo     Config: %CONFIG%
echo.
"%XMRIG_EXE%" --config "%CONFIG%"
pause
"""
with open(os.path.join(MINER_DIR, "start_ovnex_miner.bat"), "w", encoding="utf-8", newline="\n") as f:
    f.write(bat_script)

log("[11] Miner kit dosyalari olusturuldu:")
for f in os.listdir(MINER_DIR):
    log("     " + f)

# ZIP olustur
os.makedirs(r"C:\Ovnex_Blockhain\ovnex-website\downloads", exist_ok=True)
ZIP_PATH = r"C:\Ovnex_Blockhain\ovnex-website\downloads\ovnex-miner-kit-v1.0.zip"
with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
    for fname in os.listdir(MINER_DIR):
        fp = os.path.join(MINER_DIR, fname)
        if os.path.isfile(fp):
            zf.write(fp, "ovnex-miner-kit-v1.0/" + fname)
sz_zip = os.path.getsize(ZIP_PATH) // 1024
log("[11] ZIP: %s (%d KB)" % (ZIP_PATH, sz_zip))

# Hostinger'a yukle
log("[11] Hostinger'a zip yukleniyor...")
try:
    ssh_h2 = paramiko.SSHClient()
    ssh_h2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh_h2.connect(sec["ssh_host"], port=sec["ssh_port"],
                   username=sec["ssh_user"], password=sec["ssh_pass"], timeout=20)
    _, so, _ = ssh_h2.exec_command("mkdir -p %s/downloads" % sec["web_path"])
    so.read()
    sftp_h2 = ssh_h2.open_sftp()
    sftp_h2.put(ZIP_PATH, sec["web_path"] + "/downloads/ovnex-miner-kit-v1.0.zip")
    sftp_h2.close()
    ssh_h2.close()
    log("[11] [OK] https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip CANLI")
except Exception as e:
    log("[11] [!!] Hostinger yuklem hatasi: %s" % e)

# stats.json son kontrol
try:
    req_s = urllib.request.Request("https://ovnex.io/api/stats.json",
                                   headers={"User-Agent": "OVNEX-Agent"})
    with urllib.request.urlopen(req_s, timeout=10) as rs:
        stats = json.loads(rs.read())
    log("[12] stats.json: height=%s last_updated=%s blocks=%d" % (
        stats.get("height"), stats.get("last_updated"), len(stats.get("blocks",[]))))
except Exception as e:
    log("[12] stats.json kontrol hatasi: %s" % e)

log("\n" + "=" * 60)
log("FAZ 5 OTURUM 7 TAMAMLANDI")
log("=" * 60)
log("Fire sunucu  : %s:%d" % (FIRE_HOST, FIRE_PORT))
log("Height       : %d" % h_son)
log("Kazilan blok : %d" % len(blocks_data))
log("Chain backup : https://ovnex.io/api/chain_backup.tar.gz")
log("Miner kit    : https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip")
log("Explorer     : https://ovnex.io/explorer.html")
log("=" * 60)
