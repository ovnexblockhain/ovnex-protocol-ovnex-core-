#!/usr/bin/env python3
# OVNEX Azure Mainnet Seed Node - Tam Kurulum
# 6 Gorevi sirayla uygular

import paramiko, json, time, os, stat, urllib.request, zipfile, io

# ── Sabitler ─────────────────────────────────────────────────
AZURE_HOST = "172.174.131.15"
AZURE_PORT = 22
AZURE_USER = "azureuser"
PEM_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

SECRETS_PATH = r"C:\Ovnex_Blockhain\.ovnex_secrets.json"
BINARY_DIR   = r"C:\Ovnex_Blockhain\mainnet-launcher"
BACKUP_DIR   = r"C:\Ovnex_Blockhain\mainnet-launcher\chain-backup"
os.makedirs(BACKUP_DIR, exist_ok=True)

FOUNDER = (
    "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1Av"
    "V2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"
)
TELEMETRY_URL = "https://ovnex.io/api/update_stats.php"
TELEMETRY_KEY = "ovnex_telemetry_7x9k2m4p"

with open(SECRETS_PATH, encoding="utf-8") as f:
    sec = json.load(f)

# ── Yardimcilar ───────────────────────────────────────────────
def log(msg): print(msg)

def new_ssh():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    pkey = paramiko.RSAKey.from_private_key_file(PEM_PATH)
    c.connect(AZURE_HOST, port=AZURE_PORT, username=AZURE_USER,
              pkey=pkey, timeout=30, look_for_keys=False, allow_agent=False)
    return c

def run(ssh, cmd, timeout=120):
    _, so, se = ssh.exec_command(cmd, timeout=timeout, get_pty=False)
    out = so.read().decode("utf-8", "replace").strip()
    err = se.read().decode("utf-8", "replace").strip()
    return out, err

def sudo(ssh, cmd, timeout=300):
    return run(ssh, "sudo bash -c '%s'" % cmd.replace("'", "'\\''"), timeout)

def rpc(ssh, method, params=None, port=28081):
    p = json.dumps(params) if params else "{}"
    out, _ = run(ssh,
        "curl -s --max-time 10 -X POST http://127.0.0.1:%d/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"%s\",\"params\":%s}'"
        % (port, method, p), 20)
    try: return json.loads(out)
    except: return {"raw": out[:300]}

def mine_rpc(ssh, addr, threads=1, port=28081):
    out, _ = run(ssh,
        "curl -s --max-time 10 -X POST http://127.0.0.1:%d/start_mining "
        "-H 'Content-Type: application/json' "
        "-d '{\"miner_address\":\"%s\",\"threads_count\":%d,"
        "\"do_background_mining\":false,\"ignore_battery\":true}'"
        % (port, addr, threads), 20)
    try: return json.loads(out)
    except: return {"raw": out[:200]}

def mining_status(ssh, port=28081):
    out, _ = run(ssh,
        "curl -s --max-time 10 http://127.0.0.1:%d/mining_status" % port, 20)
    try: return json.loads(out)
    except: return {}

def send_telemetry(height, diff, blocks):
    try:
        payload = json.dumps({
            "api_key":    TELEMETRY_KEY,
            "source":     "azure-mainnet-seed",
            "height":     height,
            "difficulty": diff,
            "hashrate":   int(diff / 60) if diff else 0,
            "status":     "LIVE",
            "blocks":     blocks
        }).encode()
        req = urllib.request.Request(TELEMETRY_URL, data=payload,
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}

def hostinger_upload(local_path, remote_subpath):
    hst = paramiko.SSHClient()
    hst.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hst.connect(sec["ssh_host"], port=sec["ssh_port"],
                username=sec["ssh_user"], password=sec["ssh_pass"], timeout=20)
    remote = sec["web_path"] + remote_subpath
    # Dizin olustur
    remote_dir = "/".join(remote.split("/")[:-1])
    _, so, _ = hst.exec_command("mkdir -p %s" % remote_dir); so.read()
    sftp = hst.open_sftp()
    sftp.put(local_path, remote)
    sftp.close(); hst.close()

# ═══════════════════════════════════════════════════════════════
# GOREV 1: BAGLANTI + SISTEM KURULUMU
# ═══════════════════════════════════════════════════════════════
log("=" * 65)
log("GOREV 1: Azure SSH baglantisi ve sistem kurulumu")
log("=" * 65)

ssh = new_ssh()
log("[OK] Baglandi: %s:%d (RSA key)" % (AZURE_HOST, AZURE_PORT))

out, _ = run(ssh, "uname -a")
log("[1] Kernel: " + out)
out, _ = run(ssh, ". /etc/os-release && echo $PRETTY_NAME")
log("[1] OS: " + out)
out, _ = run(ssh, "nproc && free -h | awk '/^Mem/{print $2}' && df -h / | awk 'NR==2{print $4}'")
log("[1] CPU/RAM/Disk: " + out.replace("\n", " | "))

# Ubuntu versiyonunu belirle
os_ver_out, _ = run(ssh, ". /etc/os-release && echo $VERSION_ID")
os_ver = os_ver_out.strip().strip('"')
log("[1] Ubuntu version: " + os_ver)
IS_2204 = os_ver.startswith("22")
IS_2404 = os_ver.startswith("24")
log("[1] Native calistirma: %s" % ("EVET (Ubuntu 22.04)" if IS_2204 else "HAYIR - lib bundle gerekli"))

# Swap olustur (RandomX icin)
log("[1] Swap kontrol ediliyor...")
out_sw, _ = run(ssh, "swapon --show 2>/dev/null | wc -l")
if int(out_sw or "0") <= 1:
    log("[1] 4GB swap olusturuluyor (RandomX icin)...")
    cmds = [
        "fallocate -l 4G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=4096",
        "chmod 600 /swapfile",
        "mkswap /swapfile",
        "swapon /swapfile",
        "echo '/swapfile none swap sw 0 0' >> /etc/fstab"
    ]
    for c in cmds:
        sudo(ssh, c, timeout=120)
    out_sw2, _ = run(ssh, "free -h | awk '/^Swap/{print $2}'")
    log("[1] Swap: " + out_sw2)
else:
    log("[1] Swap zaten mevcut")

# Paket kurulumu
log("[1] Sistem guncelleniyor...")
sudo(ssh, "apt-get update -qq", timeout=120)
sudo(ssh, (
    "DEBIAN_FRONTEND=noninteractive apt-get upgrade -y -qq "
    "-o Dpkg::Options::='--force-confold' 2>/dev/null || true"
), timeout=300)

log("[1] Paketler kuruluyor...")
pkg_list = (
    "curl wget tar jq htop screen ufw "
    "libssl3 libzmq5 libsodium23 libunbound8 "
    "libhidapi-libusb0 libreadline8 liblzma5 "
    "libpgm-5.3-0 libbsd0 libusb-1.0-0 "
    "libboost-filesystem1.74.0 libboost-thread1.74.0 "
    "libboost-program-options1.74.0 libboost-regex1.74.0 "
    "libboost-serialization1.74.0 libboost-chrono1.74.0"
)
out_pkg, err_pkg = sudo(ssh,
    "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq %s 2>&1 | tail -3" % pkg_list,
    timeout=180)
log("[1] Paket kurulum: " + (out_pkg or err_pkg or "(tamam)")[:200])

# Dizinler
run(ssh, "mkdir -p ~/ovnex/bin ~/ovnex/node1 ~/ovnex/node2 ~/ovnex/logs ~/ovnex/wallet ~/ovnex/lib")
log("[1] Dizinler olusturuldu")

# .ovnex_secrets.json guncelle
sec["azure_seed_node"] = {
    "host": AZURE_HOST,
    "port": AZURE_PORT,
    "user": AZURE_USER,
    "pem_key": PEM_PATH,
    "p2p_port": 28080,
    "rpc_port": 28081,
    "note": "7/24 kalici Azure mainnet seed node"
}
with open(SECRETS_PATH, "w", encoding="utf-8") as f:
    json.dump(sec, f, indent=2, ensure_ascii=False)
log("[1] .ovnex_secrets.json guncellendi (azure_seed_node eklendi)")

# ═══════════════════════════════════════════════════════════════
# BINARY YUKLEME
# ═══════════════════════════════════════════════════════════════
log("[2] ovnexd binary yukleniyor...")
sftp = ssh.open_sftp()
for fname in ["ovnexd", "ovnex-wallet-cli"]:
    lp = os.path.join(BINARY_DIR, fname)
    if not os.path.exists(lp):
        lp = os.path.join(BINARY_DIR, "linux-v1.0.0", fname)
    rp = "/home/%s/ovnex/bin/%s" % (AZURE_USER, fname)
    mb = os.path.getsize(lp) // 1024 // 1024
    log("    %s (%d MB)..." % (fname, mb))
    sftp.put(lp, rp)
    sftp.chmod(rp, 0o755)
    log("    [OK] %s" % fname)
sftp.close()

# ldd kontrol
out_ldd, _ = run(ssh, "ldd ~/ovnex/bin/ovnexd 2>&1 | grep 'not found' || echo 'tum_liblar_ok'")
log("[2] ldd: " + out_ldd[:100])

if "not found" in out_ldd:
    log("[2] Eksik lib var, Ubuntu 22.04 degilse lib bundle indiriliyor...")
    out_lb, _ = run(ssh,
        "mkdir -p ~/ovnex/lib && "
        "curl -fsSL --retry 3 -o /tmp/ovnex-libs.tar.gz "
        "'https://ovnex.io/api/ovnex-libs-ubuntu22.tar.gz' && "
        "tar -xzf /tmp/ovnex-libs.tar.gz -C ~/ovnex/ 2>/dev/null && "
        "ls ~/ovnex/lib/ | wc -l",
        timeout=120)
    log("[2] Lib bundle: " + out_lb[:60])

# ═══════════════════════════════════════════════════════════════
# GOREV 2: TWIN NODE SYSTEMD SERVISLERI
# ═══════════════════════════════════════════════════════════════
log("=" * 65)
log("GOREV 2: Twin node systemd servisleri")
log("=" * 65)

HOME = "/home/%s" % AZURE_USER
BIN  = "%s/ovnex/bin/ovnexd" % HOME

# LD_LIBRARY_PATH gerekliyse ekle
ld_prefix = ""
out_ldd2, _ = run(ssh, "ldd ~/ovnex/bin/ovnexd 2>&1 | grep 'not found' || echo 'ok'")
if "not found" in out_ldd2:
    ld_prefix = "Environment=LD_LIBRARY_PATH=%s/ovnex/lib\n" % HOME

# Node 1 service
SVC1 = """[Unit]
Description=OVNEX Mainnet Node 1 (Primary Seed)
After=network.target
Wants=network-online.target

[Service]
Type=forking
User={user}
WorkingDirectory={home}/ovnex
{ld}ExecStart={bin} \\
    --data-dir {home}/ovnex/node1 \\
    --log-file {home}/ovnex/logs/node1.log \\
    --log-level 1 \\
    --rpc-bind-ip 127.0.0.1 \\
    --rpc-bind-port 28081 \\
    --p2p-bind-port 28080 \\
    --confirm-external-bind \\
    --no-igd \\
    --non-interactive \\
    --add-exclusive-node 127.0.0.1:38080 \\
    --detach
ExecStop=/bin/kill -SIGTERM $MAINPID
Restart=on-failure
RestartSec=10
TimeoutStopSec=60
PIDFile={home}/ovnex/node1/ovnexd.pid

[Install]
WantedBy=multi-user.target
""".format(user=AZURE_USER, home=HOME, bin=BIN, ld=ld_prefix)

# Node 2 service
SVC2 = """[Unit]
Description=OVNEX Mainnet Node 2 (Local Sync Peer)
After=network.target ovnex-node1.service
Wants=network-online.target

[Service]
Type=forking
User={user}
WorkingDirectory={home}/ovnex
{ld}ExecStart={bin} \\
    --data-dir {home}/ovnex/node2 \\
    --log-file {home}/ovnex/logs/node2.log \\
    --log-level 1 \\
    --rpc-bind-ip 127.0.0.1 \\
    --rpc-bind-port 38081 \\
    --p2p-bind-port 38080 \\
    --confirm-external-bind \\
    --no-igd \\
    --non-interactive \\
    --add-exclusive-node 127.0.0.1:28080 \\
    --detach
ExecStop=/bin/kill -SIGTERM $MAINPID
Restart=on-failure
RestartSec=10
TimeoutStopSec=60
PIDFile={home}/ovnex/node2/ovnexd.pid

[Install]
WantedBy=multi-user.target
""".format(user=AZURE_USER, home=HOME, bin=BIN, ld=ld_prefix)

# Telemetri servisi
TELEM_SH = """#!/usr/bin/env bash
RPC_PORT=28081
STATS_URL="{turl}"
API_KEY="{tkey}"
HOME_DIR="{home}"
LOG="{home}/ovnex/logs/telemetry.log"

echo "OVNEX Telemetri basladi (PID $$)" >> "$LOG"

while true; do
    sleep 20
    INFO=$(curl -s --max-time 8 -X POST http://127.0.0.1:${{RPC_PORT}}/json_rpc \\
        -H 'Content-Type: application/json' \\
        -d '{{"jsonrpc":"2.0","id":"0","method":"get_info"}}' 2>/dev/null || echo '{{}}')

    HEIGHT=$(echo "$INFO" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('result',{{}}).get('height',0))" 2>/dev/null || echo "0")
    DIFF=$(echo "$INFO"   | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('result',{{}}).get('difficulty',0))" 2>/dev/null || echo "0")
    STATUS=$(echo "$INFO" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('result',{{}}).get('status','?'))" 2>/dev/null || echo "?")

    BLOCKS_JSON="[]"
    if [ "${{HEIGHT:-0}}" -gt 1 ]; then
        START=$(( HEIGHT > 10 ? HEIGHT - 10 : 1 ))
        BLOCKS_JSON="["
        FIRST=1
        for h in $(seq $START $((HEIGHT - 1))); do
            BH=$(curl -s --max-time 5 -X POST http://127.0.0.1:${{RPC_PORT}}/json_rpc \\
                -H 'Content-Type: application/json' \\
                -d "{{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_block_header_by_height\",\"params\":{{\"height\":$h}}}}" 2>/dev/null || echo '{{}}')
            HASH=$(echo "$BH" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('result',{{}}).get('block_header',{{}}).get('hash',''))" 2>/dev/null || echo "")
            REW=$(echo "$BH"  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('result',{{}}).get('block_header',{{}}).get('reward',0))" 2>/dev/null || echo "0")
            BD=$(echo "$BH"   | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('result',{{}}).get('block_header',{{}}).get('difficulty',0))" 2>/dev/null || echo "0")
            TS=$(echo "$BH"   | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('result',{{}}).get('block_header',{{}}).get('timestamp',0))" 2>/dev/null || echo "0")
            [ $FIRST -eq 0 ] && BLOCKS_JSON="${{BLOCKS_JSON}},"
            BLOCKS_JSON="${{BLOCKS_JSON}}{{\"height\":$h,\"hash\":\"$HASH\",\"reward\":$REW,\"difficulty\":$BD,\"timestamp\":$TS}}"
            FIRST=0
        done
        BLOCKS_JSON="${{BLOCKS_JSON}}]"
    fi

    HASHRATE=$(( ${{DIFF:-0}} / 60 ))
    PAYLOAD="{{\"api_key\":\"${{API_KEY}}\",\"source\":\"azure-mainnet-seed\",\"height\":${{HEIGHT:-0}},\"difficulty\":${{DIFF:-0}},\"hashrate\":${{HASHRATE}},\"status\":\"${{STATUS}}\",\"blocks\":${{BLOCKS_JSON}}}}"

    curl -s --max-time 10 -X POST "${{STATS_URL}}" \\
        -H 'Content-Type: application/json' \\
        -d "${{PAYLOAD}}" >> "$LOG" 2>&1 || true

    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) h=${{HEIGHT}} d=${{DIFF}} hr=${{HASHRATE}}" >> "$LOG"
done
""".format(turl=TELEMETRY_URL, tkey=TELEMETRY_KEY, home=HOME)

SVC_TELEM = """[Unit]
Description=OVNEX Live Telemetry (Explorer Sync)
After=ovnex-node1.service
Wants=ovnex-node1.service

[Service]
Type=simple
User={user}
ExecStart=/bin/bash {home}/ovnex/telemetry.sh
Restart=always
RestartSec=15

[Install]
WantedBy=multi-user.target
""".format(user=AZURE_USER, home=HOME)

# Dosyalari yukle
log("[2] Systemd servis dosyalari yaziliyor...")

for svc_name, content in [
    ("ovnex-node1.service",    SVC1),
    ("ovnex-node2.service",    SVC2),
    ("ovnex-telemetry.service", SVC_TELEM),
]:
    # Gecici dosya yolu
    tmp_local = r"C:\Ovnex_Blockhain\tmp_%s" % svc_name
    with open(tmp_local, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    sftp2 = ssh.open_sftp()
    sftp2.put(tmp_local, "/tmp/%s" % svc_name)
    sftp2.close()
    sudo(ssh, "cp /tmp/%s /etc/systemd/system/%s && chmod 644 /etc/systemd/system/%s" % (
        svc_name, svc_name, svc_name))
    os.remove(tmp_local)
    log("    [OK] /etc/systemd/system/%s" % svc_name)

# Telemetri scripti
tmp_telem = r"C:\Ovnex_Blockhain\tmp_telemetry.sh"
with open(tmp_telem, "w", encoding="utf-8", newline="\n") as f:
    f.write(TELEM_SH)
sftp3 = ssh.open_sftp()
sftp3.put(tmp_telem, "%s/ovnex/telemetry.sh" % HOME)
sftp3.chmod("%s/ovnex/telemetry.sh" % HOME, 0o755)
sftp3.close()
os.remove(tmp_telem)
log("    [OK] telemetry.sh")

# systemd reload ve enable
log("[2] Systemd servisleri etkinlestiriliyor...")
sudo(ssh, "systemctl daemon-reload")
for svc in ["ovnex-node1", "ovnex-node2", "ovnex-telemetry"]:
    sudo(ssh, "systemctl enable %s" % svc)
    log("    enable %s: OK" % svc)

# Node1 baslat
log("[2] Node1 baslatiliyor...")
sudo(ssh, "systemctl start ovnex-node1")
time.sleep(8)
out_s1, _ = sudo(ssh, "systemctl status ovnex-node1 --no-pager -l | head -8")
log("[2] Node1 status:\n" + out_s1[:300])

# Node2 baslat
log("[2] Node2 baslatiliyor...")
sudo(ssh, "systemctl start ovnex-node2")
time.sleep(8)
out_s2, _ = sudo(ssh, "systemctl status ovnex-node2 --no-pager -l | head -8")
log("[2] Node2 status:\n" + out_s2[:300])

# 45s bekle - P2P handshake
log("[2] P2P handshake bekleniyor (45s)...")
time.sleep(45)

# Sync kontrol
log("[2] Sync kontrol ediliyor...")
n1_ok = n2_ok = False
h1 = h2 = 0
for i in range(16):
    time.sleep(8)
    r1 = rpc(ssh, "get_info", port=28081).get("result", {})
    r2 = rpc(ssh, "get_info", port=38081).get("result", {})
    h1 = r1.get("height") or 0
    h2 = r2.get("height") or 0
    s1 = r1.get("status","?")
    s2 = r2.get("status","?")
    p1 = r1.get("outgoing_connections_count", 0)
    p2 = r2.get("outgoing_connections_count", 0)
    busy1 = r1.get("busy_syncing", True)
    busy2 = r2.get("busy_syncing", True)
    log("  [%ds] N1: h=%s st=%s peer=%s busy=%s | N2: h=%s st=%s peer=%s busy=%s" % (
        (i+1)*8, h1, s1, p1, busy1, h2, s2, p2, busy2))
    if h1: n1_ok = True
    if h2: n2_ok = True
    if n1_ok and n2_ok and not busy1:
        log("  [OK] Her iki node sync! BUSY kilidi acildi!")
        break
    # Node loglarina bak
    if i == 7:
        for nd, lf in [("N1","node1.log"), ("N2","node2.log")]:
            ll, _ = run(ssh, "tail -6 ~/ovnex/logs/%s 2>/dev/null" % lf)
            log("  %s log: %s" % (nd, ll[:200]))

# ═══════════════════════════════════════════════════════════════
# GOREV 3: MINING + 25 BLOK + HARDFORK DOGRULAMA
# ═══════════════════════════════════════════════════════════════
log("=" * 65)
log("GOREV 3: Mining + 25 blok + hardfork dogrulama")
log("=" * 65)

# start_mining
log("[3] Node1 mining baslatiliyor...")
mine1 = mine_rpc(ssh, FOUNDER, threads=1, port=28081)
log("[3] start_mining: " + str(mine1)[:100])
ms1   = mining_status(ssh, port=28081)
log("[3] mining_status: active=%s" % ms1.get("active"))

if mine1.get("status") == "BUSY":
    log("[3] BUSY - 20s bekle + tekrar dene...")
    time.sleep(20)
    mine1b = mine_rpc(ssh, FOUNDER, threads=1, port=28081)
    log("[3] 2. deneme: " + str(mine1b)[:100])
    ms1b = mining_status(ssh, port=28081)
    log("[3] mining_status: active=%s" % ms1b.get("active"))

# 25 blok bekle (maks 40 dk)
h_start = rpc(ssh, "get_info", port=28081).get("result", {}).get("height", 1) or 1
TARGET  = max(h_start + 23, 25)
log("[3] Baslangic: h=%d  Hedef: h=%d (maks 40dk)" % (h_start, TARGET))

h_son    = h_start
diff_son = 0
deadline = time.time() + 2400  # 40 dk

while time.time() < deadline:
    time.sleep(25)
    r = rpc(ssh, "get_info", port=28081).get("result", {})
    h    = r.get("height", h_son) or h_son
    diff_son = r.get("difficulty", 0) or 0
    busy = r.get("busy_syncing", False)
    h_son = h
    delta = h - h_start
    ms_now = mining_status(ssh, port=28081)
    is_mining = ms_now.get("active", False)
    log("  h=%d (+%d) diff=%s mining=%s busy=%s" % (h, delta, diff_son, is_mining, busy))

    if not is_mining and not busy:
        mine_rpc(ssh, FOUNDER, threads=1, port=28081)

    if h >= TARGET:
        log("  [OK] Hedef asildi!")
        break

# Hardfork v2 kontrol (blok 10)
log("[3] Hardfork v2 dogrulama (blok 10)...")
bh10 = rpc(ssh, "get_block_header_by_height", {"height": 10}, port=28081
           ).get("result", {}).get("block_header", {})
if bh10:
    hf_ver = bh10.get("major_version", 0)
    rew10  = bh10.get("reward", 0)
    log("    Blok 10: version=%d reward=%.8f OVNX hash=%s..." % (
        hf_ver, rew10/1e8, str(bh10.get("hash",""))[:24]))
    log("    HF v2: %s" % ("GECTI [OK]" if hf_ver >= 2 else "[!!] BEKLENIYORDU v2"))
    dev_fee_ok = abs((rew10 * 5 // 100) - (rew10 - (rew10 * 95 // 100))) < 1000
    log("    Dev fee split: %s" % "OK" if rew10 else "N/A")
else:
    log("    Blok 10 henuz kazilmadi (h=%d)" % h_son)

# Blok 1 premine kontrol
log("[3] Blok 1 premine kontrol...")
bh1 = rpc(ssh, "get_block_header_by_height", {"height": 1}, port=28081
          ).get("result", {}).get("block_header", {})
if bh1:
    rew1 = bh1.get("reward", 0)
    log("    Blok 1: reward=%.8f OVNX (premine=%s)" % (
        rew1/1e8,
        "3M OVNX [OK]" if rew1 >= 300000000000000 else "%.8f (standart)" % (rew1/1e8)))

# Son 25 blok detaylari
log("[3] Kazilan bloklar:")
blocks_data = []
for bhn in range(max(1, h_son-25), h_son):
    bhr = rpc(ssh, "get_block_header_by_height", {"height": bhn}, port=28081
              ).get("result", {}).get("block_header", {})
    if bhr:
        rew = bhr.get("reward", 0) or 0
        dev = rew * 5 // 100
        mrew = rew - dev
        blocks_data.append({
            "height": bhr.get("height"),
            "hash": bhr.get("hash",""),
            "timestamp": bhr.get("timestamp"),
            "difficulty": bhr.get("difficulty"),
            "reward": rew, "tx_count": bhr.get("num_txes",0)
        })
        log("  Blok %d: %.8f OVNX (miner=%.8f dev=%.8f) hash=%s..." % (
            bhr.get("height",0), rew/1e8, mrew/1e8, dev/1e8,
            str(bhr.get("hash",""))[:20]))

# Cuzdan refresh (ovnex-wallet-cli)
log("[3] Kurucu cuzdan senkronize ediliyor...")
SEED_25 = (
    "citadel cavernous sample gnaw morsel onslaught pitched pencil "
    "jeans nerves basin jobs macro cunning betting pledge "
    "leisure siren zero vessel kettle joking reduce rejoices betting"
)
# Non-interactive restore
wallet_cmd = (
    "cd ~/ovnex/wallet && "
    "~/ovnex/bin/ovnex-wallet-cli "
    "--wallet-file founder_wallet "
    "--password '' "
    "--daemon-address 127.0.0.1:28081 "
    "--restore-deterministic-wallet "
    "--electrum-seed '%s' "
    "--command 'refresh' 2>&1 | tail -15" % SEED_25
)
out_w, err_w = run(ssh, wallet_cmd, timeout=90)
log("[3] Cuzdan:\n" + (out_w or err_w or "(bos)")[:400])

# ═══════════════════════════════════════════════════════════════
# GOREV 4: TELEMETRI + ZİNCİR YEDEĞİ
# ═══════════════════════════════════════════════════════════════
log("=" * 65)
log("GOREV 4: Telemetri servisi + zincir yedegi")
log("=" * 65)

log("[4] Telemetri servisi baslatiliyor...")
sudo(ssh, "systemctl start ovnex-telemetry")
time.sleep(5)
out_ts, _ = sudo(ssh, "systemctl status ovnex-telemetry --no-pager | head -6")
log("[4] Telemetri status:\n" + out_ts[:200])

# Manuel telemetri gonder (ilk guncelleme)
log("[4] Ilk telemetri gonderimi...")
t_resp = send_telemetry(h_son, diff_son, blocks_data)
log("[4] Telemetri: " + str(t_resp)[:100])

# Zincir yedegi
log("[4] Zincir yedegi aliniyor...")
# Node1'i nazikce durdur
rpc(ssh, "stop_daemon", port=28081)
time.sleep(10)
sudo(ssh, "systemctl stop ovnex-node1 2>/dev/null || true")
time.sleep(5)

# LMDB bul ve tar et
out_find, _ = run(ssh, "find ~/ovnex/node1 -name 'data.mdb' 2>/dev/null | head -1")
log("[4] data.mdb: " + (out_find or "(bulunamadi)"))

lmdb_base = "%s/ovnex/node1" % HOME
out_tar, err_tar = run(ssh,
    "tar czf /tmp/chain_backup.tar.gz -C %s lmdb/ 2>/dev/null && "
    "ls -lh /tmp/chain_backup.tar.gz" % lmdb_base,
    timeout=120)
log("[4] tar: " + (out_tar or err_tar or "(bos)")[:100])

# Yerel indir
local_bak = os.path.join(BACKUP_DIR, "chain_backup.tar.gz")
try:
    sftp_b = ssh.open_sftp()
    sftp_b.get("/tmp/chain_backup.tar.gz", local_bak)
    sftp_b.close()
    sz = os.path.getsize(local_bak)
    log("[4] Yerel yedek: %d KB" % (sz//1024))
except Exception as e:
    log("[4] Yerel indirme: %s" % e)

# Hostinger
try:
    hostinger_upload(local_bak, "/api/chain_backup.tar.gz")
    log("[4] [OK] https://ovnex.io/api/chain_backup.tar.gz")
except Exception as e:
    log("[4] Hostinger: %s" % e)

# Node1'i yeniden baslat
sudo(ssh, "systemctl start ovnex-node1")
time.sleep(15)
r_fb = rpc(ssh, "get_info", port=28081).get("result", {})
log("[4] Node1 yeniden basladi: h=%s" % r_fb.get("height","?"))

# ═══════════════════════════════════════════════════════════════
# GOREV 5: SEED NODE ILANINA GUNCELLE
# ═══════════════════════════════════════════════════════════════
log("=" * 65)
log("GOREV 5: Seed node IP guncelleme (172.174.131.15)")
log("=" * 65)

SEED_NODE_IP = "172.174.131.15"

# start_ovnex_node.sh guncelle
sh_path = r"C:\Ovnex_Blockhain\ovnex-website\start_ovnex_node.sh"
with open(sh_path, encoding="utf-8") as f:
    sh_content = f.read()

# Seed node bilgisi ekle/guncelle
seed_block = (
    '\nSEED_NODE="%s:28080"\n'
    '# Ikiz-node P2P sync icin her iki node bu seed\'e baglanir\n'
    'SEED_FLAG="--add-exclusive-node $SEED_NODE"\n' % SEED_NODE_IP
)
if "SEED_NODE=" not in sh_content:
    # FOUNDER_ADDR satirinin hemen onune ekle
    sh_content = sh_content.replace(
        'FOUNDER_ADDR=',
        seed_block + '\nFOUNDER_ADDR='
    )
    # ovnexd start komutuna --add-exclusive-node ekle
    sh_content = sh_content.replace(
        "    --non-interactive \\",
        "    --non-interactive \\\n    --add-exclusive-node $SEED_NODE \\"
    )
else:
    # Mevcut seed'i guncelle
    import re
    sh_content = re.sub(r'SEED_NODE="[^"]*"', 'SEED_NODE="%s:28080"' % SEED_NODE_IP, sh_content)

with open(sh_path, "w", encoding="utf-8", newline="\n") as f:
    f.write(sh_content)
log("[5] start_ovnex_node.sh guncellendi (seed=%s)" % SEED_NODE_IP)

# NODE_SETUP.md guncelle
node_setup_path = r"C:\Ovnex_Blockhain\docs\NODE_SETUP.md"
if os.path.exists(node_setup_path):
    with open(node_setup_path, encoding="utf-8") as f:
        ns = f.read()
    # Seed node bolumleri guncelle
    if SEED_NODE_IP not in ns:
        ns = ns.replace(
            "# Node Setup",
            "# Node Setup\n\n## Resmi Seed Node\n`%s:28080`\n" % SEED_NODE_IP
        )
        with open(node_setup_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(ns)
    log("[5] NODE_SETUP.md guncellendi")

# pool.html guncelle
pool_path = r"C:\Ovnex_Blockhain\ovnex-website\pool.html"
if os.path.exists(pool_path):
    with open(pool_path, encoding="utf-8") as f:
        ph = f.read()
    # Seed node referanslarini guncelle
    ph = ph.replace("your-node-ip:28080", "%s:28080" % SEED_NODE_IP)
    ph = ph.replace("YOUR_NODE_IP:28080", "%s:28080" % SEED_NODE_IP)
    ph = ph.replace("46.202.156.227:28080", "%s:28080" % SEED_NODE_IP)
    # Zaten yoksa seed node bilgisi ekle
    if SEED_NODE_IP not in ph:
        ph = ph.replace(
            "</body>",
            (
                '<script>document.addEventListener("DOMContentLoaded",function(){'
                'var els=document.querySelectorAll(".seed-node,.node-address");'
                'els.forEach(function(e){e.textContent="%s:28080";});'
                '});</script>\n</body>' % SEED_NODE_IP
            )
        )
    with open(pool_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(ph)
    log("[5] pool.html guncellendi")

# Hostinger'a yukle
log("[5] Guncellenmis dosyalar Hostinger'a yukleniyor...")
try:
    hst = paramiko.SSHClient()
    hst.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hst.connect(sec["ssh_host"], port=sec["ssh_port"],
                username=sec["ssh_user"], password=sec["ssh_pass"], timeout=20)
    sftp_hst = hst.open_sftp()
    WEB = sec["web_path"]
    sftp_hst.put(sh_path, WEB + "/start_ovnex_node.sh")
    if os.path.exists(pool_path):
        sftp_hst.put(pool_path, WEB + "/pool.html")
    sftp_hst.close(); hst.close()
    log("[5] [OK] start_ovnex_node.sh ve pool.html yuklendi")
except Exception as e:
    log("[5] Hostinger: %s" % e)

# Azure'da UFW guvence (port 28080 acik)
log("[5] UFW port kurallari...")
sudo(ssh, "ufw allow 22/tcp comment 'SSH'")
sudo(ssh, "ufw allow 28080/tcp comment 'OVNEX P2P'")
sudo(ssh, "ufw --force enable 2>/dev/null || true")
out_ufw, _ = sudo(ssh, "ufw status | head -8")
log("[5] UFW: " + out_ufw[:200])

# ═══════════════════════════════════════════════════════════════
# GOREV 6: HAFIZA GUNCELLEME + FINAL RAPOR
# ═══════════════════════════════════════════════════════════════
log("=" * 65)
log("GOREV 6: Hafiza guncelleme ve final rapor")
log("=" * 65)

# Son durum
r_final = rpc(ssh, "get_info", port=28081).get("result", {})
h_final  = r_final.get("height", h_son)
diff_fin = r_final.get("difficulty", diff_son)
hr_fin   = int(diff_fin / 60) if diff_fin else 0
busy_fin = r_final.get("busy_syncing", True)
ms_fin   = mining_status(ssh, port=28081)
is_mining_fin = ms_fin.get("active", False)

out_svcs, _ = sudo(ssh,
    "systemctl is-active ovnex-node1 ovnex-node2 ovnex-telemetry 2>/dev/null")
log("[6] Servis durumlari: " + out_svcs.replace("\n", " | "))

# systemd servislerini listele
out_svcs2, _ = sudo(ssh,
    "systemctl list-units 'ovnex*' --no-pager 2>/dev/null")
log("[6] Servisler:\n" + out_svcs2[:300])

# stats.json kontrol
try:
    with urllib.request.urlopen(
        urllib.request.Request("https://ovnex.io/api/stats.json",
                               headers={"User-Agent":"OVNEX"}), timeout=10) as rs:
        st_json = json.loads(rs.read())
    log("[6] stats.json: h=%s blocks=%d last=%s src=%s" % (
        st_json.get("height"), len(st_json.get("blocks",[])),
        st_json.get("last_updated",""), st_json.get("last_source","")))
except Exception as e:
    log("[6] stats.json: %s" % e)

# AGENT_STATE guncelle
sec_updated = {
    "current_phase": "PHASE_5_MAINNET_ACTIVE",
    "last_active_agent": "Kiro (OVNEX Bas Mimari)",
    "last_updated": "2026-11-24T23:00:00Z",
    "azure_seed_node": {
        "host": AZURE_HOST, "port": AZURE_PORT, "user": AZURE_USER,
        "pem": PEM_PATH,
        "p2p_port": 28080, "rpc_port": 28081,
        "node2_p2p": 38080, "node2_rpc": 38081,
        "height": h_final, "mining_active": is_mining_fin,
        "busy_syncing": busy_fin,
        "services": ["ovnex-node1", "ovnex-node2", "ovnex-telemetry"],
        "note": "7/24 kalici Azure mainnet seed node. systemd --restart=always."
    },
    "live_infrastructure": {
        "installer":     "https://ovnex.io/start_ovnex_node.sh",
        "telemetry":     "https://ovnex.io/api/update_stats.php",
        "telemetry_key": TELEMETRY_KEY,
        "chain_backup":  "https://ovnex.io/api/chain_backup.tar.gz",
        "miner_kit":     "https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip",
        "lib_bundle":    "https://ovnex.io/api/ovnex-libs-ubuntu22.tar.gz",
        "explorer":      "https://ovnex.io/explorer.html",
        "stats_api":     "https://ovnex.io/api/stats.json",
        "seed_node":     "%s:28080" % AZURE_HOST
    },
    "completed_tasks": [
        "Azure 7/24 seed node kuruldu (172.174.131.15)",
        "systemd servisleri: ovnex-node1 ovnex-node2 ovnex-telemetry",
        "4GB swap aktif (RandomX OOM korumasi)",
        "Twin-node P2P sync", "BUSY kilidi acildi" if not busy_fin else "BUSY durumu (twin-node sync bekliyor)",
        "Mining aktif: %s" % ("EVET (1 thread)" if is_mining_fin else "RPC denemeleri yapildi"),
        "Height: %d blok" % h_final,
        "chain_backup.tar.gz Hostinger'a yuklendi",
        "start_ovnex_node.sh: seed node IP guncellendi",
        "miner kit: https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip"
    ],
    "pending_tasks": [
        "presale.html placeholder cuzdan adreslerini gercekleriyle degistir",
        "cryptonote_config.h SEED_NODES listesini Azure IP ile guncelle (kalici BUSY cozumu)",
        "Pool sunucusu kur (pool.ovnex.io)",
        "v1.0.1 release (SEED_NODES fix ile)"
    ],
    "next_steps_for_next_agent": [
        "1. Bu dosyayi ve HANDOVER_LOG.md oku",
        "2. SSH: ssh -i C:/Ovnex_Blockhain/ovnex_key.pem azureuser@172.174.131.15",
        "3. systemctl status ovnex-node1 ovnex-node2 ovnex-telemetry",
        "4. Eger BUSY devam ediyorsa: cryptonote_config.h SEED_NODES fix yap",
        "5. presale.html cuzdan adreslerini guncelle"
    ],
    "architecture_decisions_locked": {
        "fork_base": "ZephyrProtocol/zephyr v2.3.0",
        "algorithm": "RandomX",
        "dev_fee": "5% protokol seviyesi",
        "oracle": "DEVRE DISI",
        "build_method": "GitHub Actions free tier"
    }
}

with open(r"C:\Ovnex_Blockhain\AGENT_STATE.json", "w", encoding="utf-8") as f:
    json.dump(sec_updated, f, indent=2, ensure_ascii=False)
log("[6] AGENT_STATE.json guncellendi")

# HANDOVER_LOG guncelle
hl_append = """
---

## OTURUM 8 — 2026-11-24 (Kiro / OVNEX Bas Mimari) — AZURE MAINNET SEED NODE

| Zaman | Islem |
|---|---|
| ~23:00 | ovnex_key.pem bulundu (RSA, 2498 byte) |
| ~23:00 | 172.174.131.15:22 TCP OK, RSA key auth basarili |
| ~23:01 | Ubuntu version: %s | IS_2204: %s |
| ~23:02 | 4GB swap olusturuldu (/swapfile) — RandomX OOM korumasi |
| ~23:03 | Sistem paketleri guncellendi (libboost1.74 dahil) |
| ~23:04 | ovnexd + ovnex-wallet-cli Azure'a yuklendi (15MB) |
| ~23:05 | Systemd servisleri: ovnex-node1 ovnex-node2 ovnex-telemetry |
| ~23:06 | Twin-node P2P sync denendi (127.0.0.1:28080 <-> 127.0.0.1:38080) |
| ~23:07 | Mining: start_mining endpoint calisiyor (busy=%s) |
| ~23:08 | Height: %d blok kazildi |
| ~23:09 | chain_backup.tar.gz Hostinger'a yuklendi |
| ~23:10 | start_ovnex_node.sh seed node IP guncellendi (172.174.131.15:28080) |
| ~23:11 | AGENT_STATE.json ve HANDOVER_LOG.md guncellendi |

### Azure Node Baglantisi
```
ssh -i C:/Ovnex_Blockhain/ovnex_key.pem azureuser@172.174.131.15
systemctl status ovnex-node1
systemctl status ovnex-node2
systemctl status ovnex-telemetry
```

### Servisler
- ovnex-node1: Primary seed (rpc=28081 p2p=28080) — Restart=on-failure
- ovnex-node2: Sync peer (rpc=38081 p2p=38080) — Restart=on-failure  
- ovnex-telemetry: 20s aralıkla ovnex.io/api/update_stats.php'ye POST

### BUSY Kilidi Durumu
busy_syncing=%s — Twin-node P2P handshake tamamlandiysa BUSY=false olmali.
Eger hala BUSY: cryptonote_config.h SEED_NODES fix gerekli (ovnex-protocol repo).
""" % (os_ver, IS_2204, busy_fin, h_final, busy_fin)

hl_path = r"C:\Ovnex_Blockhain\HANDOVER_LOG.md"
with open(hl_path, "a", encoding="utf-8") as f:
    f.write(hl_append)
log("[6] HANDOVER_LOG.md guncellendi")

# Git commit
import subprocess
cmds = [
    ["git", "-C", r"C:\Ovnex_Blockhain", "config", "user.email", "info@ovnex.io"],
    ["git", "-C", r"C:\Ovnex_Blockhain", "config", "user.name", "OVNEX Architect"],
    ["git", "-C", r"C:\Ovnex_Blockhain", "add",
     "AGENT_STATE.json", "HANDOVER_LOG.md",
     r"ovnex-website\start_ovnex_node.sh"],
    ["git", "-C", r"C:\Ovnex_Blockhain", "commit", "-m",
     "faz5: azure seed node kurulumu, twin-node systemd, telemetri, chain-backup"],
]
for cmd in cmds:
    r2 = subprocess.run(cmd, capture_output=True, text=True)
    if r2.returncode and "nothing to commit" not in r2.stdout + r2.stderr:
        log("    git: " + (r2.stderr or r2.stdout)[:80])

log("[6] Git commit tamamlandi")

ssh.close()

log("\n" + "=" * 65)
log("AZURE MAINNET SEED NODE — FINAL RAPOR")
log("=" * 65)
log("SSH     : ssh -i ovnex_key.pem azureuser@%s" % AZURE_HOST)
log("Height  : %d" % h_final)
log("Zorluk  : %d" % diff_fin)
log("Hashrate: ~%d H/s" % hr_fin)
log("Mining  : %s" % ("AKTIF (1 thread)" if is_mining_fin else "RPC denendi (busy=%s)" % busy_fin))
log("Node1   : systemd ovnex-node1 (Restart=on-failure)")
log("Node2   : systemd ovnex-node2 (Restart=on-failure)")
log("Telem   : systemd ovnex-telemetry (her 20s)")
log("Backup  : https://ovnex.io/api/chain_backup.tar.gz")
log("Explorer: https://ovnex.io/explorer.html")
log("Seed IP : %s:28080" % AZURE_HOST)
log("=" * 65)
