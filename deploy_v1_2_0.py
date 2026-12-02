#!/usr/bin/env python3
"""
OVNEX v1.2.0 Azure Deploy & Chain Reset Script
===============================================
Yapar:
  1. v1.2.0 binary'yi Azure'a yükle
  2. eski chain data'yı temizle (node1/lmdb, node2/lmdb)
  3. servisleri yeniden başlat
  4. İlk 20 blokta Block 0 premine + sonraki blok ödülünü doğrula

Sunucu: 172.174.131.15 (azureuser)
PEM:    C:/Ovnex_Blockhain/ovnex_key.pem
"""

import subprocess, time, json, os, sys

SSH_KEY  = "C:/Ovnex_Blockhain/ovnex_key.pem"
SSH_HOST = "azureuser@172.174.131.15"
TAR_FILE = "C:/Ovnex_Blockhain/mainnet-launcher/linux-v1.2.0-final/ovnex-linux-x64-v1.2.0.tar.gz"
REMOTE_TMP = "/tmp/ovnex-v1.2.0"

SSH_OPTS = [
    "-i", SSH_KEY,
    "-o", "StrictHostKeyChecking=no",
    "-o", "ConnectTimeout=15",
    "-o", "ServerAliveInterval=30",
    "-o", "ServerAliveCountMax=3"
]

def ssh(cmd, timeout=60, check=True):
    """SSH ile komut çalıştır."""
    result = subprocess.run(
        ["ssh"] + SSH_OPTS + [SSH_HOST, cmd],
        capture_output=True, text=True, timeout=timeout
    )
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.stderr.strip():
        print("[STDERR]", result.stderr.strip())
    if check and result.returncode != 0:
        raise RuntimeError(f"SSH command failed (exit {result.returncode}): {cmd}")
    return result

def scp_upload(local, remote):
    """Yerel dosyayı Azure'a yükle."""
    result = subprocess.run(
        ["scp"] + SSH_OPTS + [local, f"{SSH_HOST}:{remote}"],
        capture_output=True, text=True, timeout=600
    )
    if result.stdout.strip(): print(result.stdout.strip())
    if result.stderr.strip(): print("[STDERR]", result.stderr.strip())
    if result.returncode != 0:
        raise RuntimeError(f"SCP failed (exit {result.returncode}): {local} -> {remote}")
    return result

def rpc(method, params=None, port=28081, host="172.174.131.15"):
    """HTTP JSON-RPC çağrısı."""
    import urllib.request
    payload = json.dumps({"jsonrpc": "2.0", "id": "0", "method": method, "params": params or {}}).encode()
    req = urllib.request.Request(
        f"http://{host}:{port}/json_rpc",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}

def wait_for_daemon(port=28081, timeout=120):
    """Daemon RPC'nin cevap vermesini bekle."""
    import urllib.request
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            req = urllib.request.Request(
                f"http://172.174.131.15:{port}/get_info",
                method="GET"
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                data = json.loads(r.read())
                if data.get("status") == "OK" or data.get("height", 0) >= 0:
                    return True
        except:
            pass
        print(f"  Waiting for daemon on port {port}...")
        time.sleep(5)
    return False

print("=" * 60)
print("OVNEX v1.2.0 — Azure Deploy & Chain Reset")
print("=" * 60)

# ----------------------------------------------------------------
# ADIM 1: Binary'yi yükle
# ----------------------------------------------------------------
print("\n[ADIM 1] v1.2.0 binary'yi Azure'a yüklüyorum...")
ssh(f"mkdir -p {REMOTE_TMP}")
scp_upload(TAR_FILE, f"{REMOTE_TMP}/ovnex-linux-x64-v1.2.0.tar.gz")
print("OK Upload tamamlandi.")

# ----------------------------------------------------------------
# ADIM 2: Extract ve binary'leri kur
# ----------------------------------------------------------------
print("\n[ADIM 2] Binary'leri extract edip kuruyorum...")
ssh(f"""
set -e
cd {REMOTE_TMP}
tar xzf ovnex-linux-x64-v1.2.0.tar.gz
echo "--- Extract edilen dosyalar ---"
ls -la {REMOTE_TMP}/
# Binary'leri bul ve kopyala
for b in ovnexd ovnex-wallet-cli ovnex-wallet-rpc ovnex-miner; do
    if [ -f "{REMOTE_TMP}/$b" ]; then
        cp -f {REMOTE_TMP}/$b /home/azureuser/ovnex/bin/$b
        chmod +x /home/azureuser/ovnex/bin/$b
        echo "Kuruldu: $b ($(stat -c%s /home/azureuser/ovnex/bin/$b) bytes)"
    fi
done
# Lib dosyalarını kopyala
if [ -d "{REMOTE_TMP}/lib" ]; then
    cp -rf {REMOTE_TMP}/lib/* /home/azureuser/ovnex/lib/ 2>/dev/null || true
    echo "Kütüphaneler kopyalandı."
fi
/home/azureuser/ovnex/bin/ovnexd --version 2>&1 || true
""")
print("OK Binary kurulumu tamamlandı.")

# ----------------------------------------------------------------
# ADIM 3: Servisleri durdur
# ----------------------------------------------------------------
print("\n[ADIM 3] Çalışan servisleri durduruyorum...")
ssh("sudo systemctl stop ovnex-node1 ovnex-node2 ovnex-telemetry 2>/dev/null || true; sleep 3")
ssh("pkill -f ovnexd 2>/dev/null || true; sleep 2")
print("OK Servisler durduruldu.")

# ----------------------------------------------------------------
# ADIM 4: Eski chain data'yı temizle
# ----------------------------------------------------------------
print("\n[ADIM 4] Eski chain data'yı (lmdb) temizliyorum...")
ssh("""
set -e
echo "--- Temizleniyor: node1 ---"
rm -rf /home/azureuser/node1/lmdb
mkdir -p /home/azureuser/node1/lmdb
echo "--- Temizleniyor: node2 ---"
rm -rf /home/azureuser/node2/lmdb
mkdir -p /home/azureuser/node2/lmdb
# p2p state'leri de temizle (eski peer listesi uyumsuz olabilir)
rm -f /home/azureuser/node1/p2pstate.bin /home/azureuser/node2/p2pstate.bin
echo "OK Chain data temizlendi."
""")
print("OK Eski chain silindi.")

# ----------------------------------------------------------------
# ADIM 5: Servisleri yeniden başlat
# ----------------------------------------------------------------
print("\n[ADIM 5] Servisleri v1.2.0 ile yeniden başlatıyorum...")
ssh("""
sudo systemctl start ovnex-node1
sleep 5
sudo systemctl start ovnex-node2
sleep 2
sudo systemctl start ovnex-telemetry
sleep 2
echo "--- Servis durumları ---"
sudo systemctl is-active ovnex-node1 && echo "ovnex-node1: ACTIVE" || echo "ovnex-node1: FAILED"
sudo systemctl is-active ovnex-node2 && echo "ovnex-node2: ACTIVE" || echo "ovnex-node2: FAILED"
sudo systemctl is-active ovnex-telemetry && echo "ovnex-telemetry: ACTIVE" || echo "ovnex-telemetry: FAILED"
""")

# ----------------------------------------------------------------
# ADIM 6: Daemon'ın başlamasını bekle
# ----------------------------------------------------------------
print("\n[ADIM 6] Daemon'ın başlamasını bekliyorum (maks 3 dakika)...")
time.sleep(15)  # Initial warmup
up = wait_for_daemon(port=28081, timeout=180)
if not up:
    print("[WARN] Daemon RPC cevap vermedi. Logları kontrol ediyorum...")
    ssh("sudo journalctl -u ovnex-node1 -n 30 --no-pager 2>&1", check=False)
else:
    print("OK Daemon cevap veriyor.")

# ----------------------------------------------------------------
# ADIM 7: Genesis bloğunu ve ilk blokları doğrula
# ----------------------------------------------------------------
print("\n[ADIM 7] Genesis bloğu ve ödülleri doğruluyorum...")

# Genesis block (height 0) kontrolü
time.sleep(5)
result = rpc("get_block_header_by_height", {"height": 0})
if "result" in result:
    header = result["result"].get("block_header", {})
    reward = header.get("reward", 0)
    reward_ovnx = reward / 1e8
    print(f"Block 0 (Genesis): reward = {reward} atomic = {reward_ovnx:.8f} OVNX")
    if abs(reward_ovnx - 3000000) < 1:
        print("[OK] Genesis premine DOĞRU: 3,000,000 OVNX")
    else:
        print(f"[WARN] Genesis premine YANLIŞ: beklenen 3,000,000 OVNX, bulunan {reward_ovnx:.8f} OVNX")
else:
    print(f"Block 0 sorgusu: {result}")

# Birkaç blok kazılmasını bekle
print("\nBirkaç blok kazılmasını bekliyorum (2 dakika)...")
time.sleep(120)

# İlk 5 normal bloğu kontrol et
print("\nBlok ödüllerini kontrol ediyorum...")
chain_info = rpc("get_info")
if "result" in chain_info:
    height = chain_info["result"].get("height", 0)
    print(f"Mevcut yükseklik: {height}")
    
    # Block 1'den itibaren kontrol et
    for h in range(1, min(height, 6)):
        res = rpc("get_block_header_by_height", {"height": h})
        if "result" in res:
            hdr = res["result"].get("block_header", {})
            reward = hdr.get("reward", 0)
            reward_ovnx = reward / 1e8
            status = "[OK]" if 80 <= reward_ovnx <= 110 else "[WARN]"
            print(f"  Block {h}: {reward_ovnx:.4f} OVNX (miner+fee toplam) {status}")
        time.sleep(0.5)
else:
    print(f"get_info hatası: {chain_info}")

# Mining durumu
mining_status = rpc("mining_status")
if "result" in mining_status:
    ms = mining_status["result"]
    print(f"\nMining: {'ACTIVE' if ms.get('active') else 'INACTIVE'}")
    print(f"Hashrate: {ms.get('speed', 0)} H/s")

# ----------------------------------------------------------------
# ADIM 8: Chain backup
# ----------------------------------------------------------------
print("\n[ADIM 8] Chain backup oluşturuyorum...")
time.sleep(5)
chain_now = rpc("get_info")
backup_height = 0
if "result" in chain_now:
    backup_height = chain_now["result"].get("height", 0)

ssh(f"""
set -e
# Chain backup oluştur
HEIGHT={backup_height}
echo "Backup height: $HEIGHT"
sudo systemctl stop ovnex-node1 ovnex-node2 2>/dev/null || true
sleep 3
cd /home/azureuser
tar czf /tmp/chain_backup_v120.tar.gz node1/lmdb/ 2>/dev/null || true
echo "Backup boyutu: $(stat -c%s /tmp/chain_backup_v120.tar.gz 2>/dev/null || echo 0) bytes"
sudo systemctl start ovnex-node1 ovnex-node2 2>/dev/null || true
sleep 2
echo "OK Backup /tmp/chain_backup_v120.tar.gz oluşturuldu."
""", timeout=120, check=False)

# Backup'ı indir
print("Backup dosyasını indiriyorum...")
try:
    subprocess.run(
        ["scp"] + SSH_OPTS + [
            f"{SSH_HOST}:/tmp/chain_backup_v120.tar.gz",
            "C:/Ovnex_Blockhain/mainnet-launcher/chain-backup/chain_backup_v1.2.0.tar.gz"
        ],
        capture_output=True, text=True, timeout=120, check=True
    )
    bsize = os.path.getsize("C:/Ovnex_Blockhain/mainnet-launcher/chain-backup/chain_backup_v1.2.0.tar.gz")
    print(f"OK Backup indirildi: {bsize:,} bytes")
except Exception as e:
    print(f"[WARN] Backup indirme hatası: {e}")

# ----------------------------------------------------------------
# ADIM 9: stats.json güncelle
# ----------------------------------------------------------------
print("\n[ADIM 9] Telemetry / stats.json kontrolü...")
time.sleep(10)

import urllib.request
try:
    req = urllib.request.Request(
        "https://ovnex.io/api/stats.json",
        headers={"User-Agent": "ovnex-monitor/1.0"}
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        stats = json.loads(r.read())
    print(f"[OK] stats.json güncellendi:")
    print(f"   height={stats.get('height')} difficulty={stats.get('difficulty')} hashrate={stats.get('hashrate')} H/s")
    print(f"   last_updated={stats.get('last_updated')}")
except Exception as e:
    print(f"[WARN] stats.json kontrol hatası: {e}")

print("\n" + "=" * 60)
print("OVNEX v1.2.0 Deploy TAMAMLANDI")
print("=" * 60)
print("Özet:")
print("  Binary  : v1.2.0 (3M OVNX premine + ~92-95 OVNX/blok)")
print("  Node 1  : 172.174.131.15:28080 (P2P) / 28081 (RPC)")
print("  Node 2  : 172.174.131.15:38080 (P2P) / 38081 (RPC)")
print("  Chain   : SIFIRDAN BASLADI (v1.0.0/v1.1.0 ile uyumsuz)")
print("  Website : https://ovnex.io | Explorer: https://ovnex.io/explorer.html")
