#!/usr/bin/env python3
"""
Görev 1: Daytona makinesini OVNEX havuzuna bağla ve madencilik başlat
AMD EPYC 9354P 64-core — XMRig ile 172.174.131.15:3333
"""
import paramiko, time, json, tempfile, os, stat

DAYTONA_HOST = "ssh.app.daytona.io"
DAYTONA_USER = "xJw91kfipngMhxU9m6iSrAuuzvyb0zqm"
POOL_STRATUM = "172.174.131.15:3333"
POOL_P2P     = "172.174.131.15:28080"
WALLET_ADDR  = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(DAYTONA_HOST, username=DAYTONA_USER, timeout=30,
            look_for_keys=True, allow_agent=True)
print(f"✓ Daytona bağlandı: {DAYTONA_HOST}")

def run(cmd, timeout=180):
    print(f"  $ {cmd[:100]}")
    _, out, err = ssh.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    e = err.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:600])
    if e and len(e) < 300: print("   ERR:", e[:200])
    return o

def sftp_text(text, remote, executable=False):
    sftp = ssh.open_sftp()
    fd, tmp = tempfile.mkstemp()
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        sftp.put(tmp, remote)
        if executable:
            sftp.chmod(remote, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP)
    finally:
        try: os.unlink(tmp)
        except: pass
    sftp.close()

print("\n=== ADIM 1: Sistem bilgisi ===")
run("cat /proc/cpuinfo | grep 'model name' | head -1")
run("nproc && free -h | head -2")

print("\n=== ADIM 2: Port erişim testi (Azure NSG) ===")
p28080 = run("timeout 8 bash -c 'echo >/dev/tcp/172.174.131.15/28080' 2>&1 && echo 'ACIK' || echo 'KAPALI'")
p3333  = run("timeout 8 bash -c 'echo >/dev/tcp/172.174.131.15/3333' 2>&1 && echo 'ACIK' || echo 'KAPALI'")
print(f"  28080 P2P:    {p28080}")
print(f"  3333 Stratum: {p3333}")

ports_open = "ACIK" in p3333

print("\n=== ADIM 3: XMRig indir ve kur ===")
# XMRig mevcut mu?
xmrig_exists = run("which xmrig 2>/dev/null || ls ~/xmrig/xmrig 2>/dev/null || echo NOT_FOUND")
if "NOT_FOUND" in xmrig_exists:
    # Resmi XMRig binary indir
    run("mkdir -p ~/xmrig")
    out = run("""
cd ~/xmrig
# En son XMRig 6.x release'i indir
XMRIG_VER=$(curl -s https://api.github.com/repos/xmrig/xmrig/releases/latest 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['tag_name'].lstrip('v'))" 2>/dev/null || echo "6.22.2")
echo "XMRig version: $XMRIG_VER"
wget -q "https://github.com/xmrig/xmrig/releases/download/v${XMRIG_VER}/xmrig-${XMRIG_VER}-linux-static-x64.tar.gz" -O xmrig.tar.gz 2>&1 | tail -3
ls -lh xmrig.tar.gz 2>/dev/null || echo "INDIRME BASARISIZ"
""", timeout=120)
    # Çıkart
    run("cd ~/xmrig && tar xzf xmrig.tar.gz --strip-components=1 2>/dev/null && ls -la ~/xmrig/xmrig 2>/dev/null || echo 'TAR BASARISIZ'")
    xmrig_path = run("ls ~/xmrig/xmrig 2>/dev/null || echo NOT_FOUND")
else:
    print(f"  XMRig mevcut: {xmrig_exists}")
    xmrig_path = xmrig_exists.strip().split("\n")[0]

# Çalıştırılabilir mi?
run("chmod +x ~/xmrig/xmrig 2>/dev/null || true")
run("~/xmrig/xmrig --version 2>/dev/null | head -1 || echo 'Versiyon alinamadi'")

print("\n=== ADIM 4: XMRig config dosyası ===")
# Portlar açıksa doğrudan pool, kapalıysa URL ile dene
pool_url = POOL_STRATUM if ports_open else POOL_STRATUM

xmrig_config = f"""{{
  "autosave": false,
  "background": false,
  "colors": true,
  "title": true,
  "randomx": {{
    "init": -1,
    "init-avx2": -1,
    "mode": "auto",
    "1gb-pages": false,
    "rdmsr": true,
    "wrmsr": true,
    "cache_qos": false,
    "numa": true,
    "scratchpad_prefetch_mode": 1
  }},
  "cpu": {{
    "enabled": true,
    "huge-pages": true,
    "huge-pages-jit": false,
    "hw-aes": null,
    "priority": 0,
    "memory-pool": false,
    "yield": true,
    "max-threads-hint": 90,
    "asm": true,
    "argon2-impl": null
  }},
  "pools": [
    {{
      "algo": "rx/0",
      "coin": null,
      "url": "{pool_url}",
      "user": "{WALLET_ADDR}",
      "pass": "daytona-worker1",
      "rig-id": "daytona-epyc-64c",
      "nicehash": false,
      "keepalive": true,
      "enabled": true,
      "tls": false,
      "tls-fingerprint": null,
      "daemon": false,
      "socks5": null,
      "self-select": null,
      "submit-to-origin": false
    }}
  ],
  "donate-level": 0,
  "donate-over-proxy": 0,
  "log-file": "/tmp/xmrig_ovnex.log",
  "print-time": 60,
  "health-print-time": 60,
  "pause-on-battery": false,
  "pause-on-active": false
}}
"""
sftp_text(xmrig_config, "/root/xmrig/config_ovnex.json")
print("  XMRig config yazıldı")

print("\n=== ADIM 5: XMRig arka planda başlat ===")
# Mevcut xmrig öldür
run("pkill -f 'xmrig' 2>/dev/null || true")
time.sleep(2)

# Nohup ile başlat
run("nohup ~/xmrig/xmrig -c ~/xmrig/config_ovnex.json --no-color > /tmp/xmrig_ovnex.log 2>&1 &")
time.sleep(15)  # İlk başlatma için bekle

# Log kontrol
out_log = run("cat /tmp/xmrig_ovnex.log 2>/dev/null | head -40")
print(f"  XMRig log:\n{out_log}")

# PID kontrol
out_pid = run("pgrep -a xmrig 2>/dev/null || echo 'xmrig sureci bulunamadi'")
print(f"  XMRig PID: {out_pid}")

# Hashrate sat
time.sleep(30)
out_hr = run("cat /tmp/xmrig_ovnex.log 2>/dev/null | grep -i 'speed\|hashrate\|accepted\|connected\|pool' | tail -10")
print(f"\n  === Madencilik Durumu ===\n{out_hr}")

ssh.close()
print("\nGörev 1 tamamlandı.")
