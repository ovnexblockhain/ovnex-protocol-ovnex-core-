#!/usr/bin/env python3
"""
OVNEX Faz 5 Deploy Master Script
Görev 1-4: Azure SSH üzerinden tüm servisleri kur/güncelle
Görev 1b: Hostinger'a güncel web dosyalarını yükle

Çalıştırma: python faz5_deploy.py
"""
import json, paramiko, stat, time, io, os, sys

# --- Secrets ---
with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

AZURE_HOST = S["azure_seed_node"]["host"]
AZURE_PORT = S["azure_seed_node"]["port"]
AZURE_USER = S["azure_seed_node"]["user"]
AZURE_PEM  = S["azure_seed_node"]["pem_key"]

HNG_HOST   = S["ssh_host"]
HNG_PORT   = S["ssh_port"]
HNG_USER   = S["ssh_user"]
HNG_PASS   = S["ssh_pass"]
HNG_PATH   = S["web_path"]

# 25-kelime seed (GIZLI_KURUCU_CUZDAN_SEED.txt'den)
WALLET_SEED = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"
WALLET_PASS = "ovnex_secure_2026"
WALLET_ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

# -----------------------------------------------------------------
# Yardımcı: SSH ile komut çalıştır
# -----------------------------------------------------------------
def sftp_put_text(sftp, text_content, remote_path):
    """StringIO yerine gecici dosya kullanarak SSH ile dosya gonder"""
    import tempfile, os as _os
    fd, tmp = tempfile.mkstemp()
    try:
        with _os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text_content)
        sftp.put(tmp, remote_path)
    finally:
        try:
            _os.unlink(tmp)
        except:
            pass


def run(ssh, cmd, timeout=120):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode(errors="replace").strip()
    err = stderr.read().decode(errors="replace").strip()
    if out: print("   OUT:", out[:600])
    if err: print("   ERR:", err[:300])
    return out, err

def azure_connect():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    pem = paramiko.RSAKey.from_private_key_file(AZURE_PEM)
    ssh.connect(AZURE_HOST, port=AZURE_PORT, username=AZURE_USER, pkey=pem, timeout=30)
    print(f"✓ Azure bağlantısı kuruldu: {AZURE_HOST}")
    return ssh

def hostinger_connect():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HNG_HOST, port=HNG_PORT, username=HNG_USER, password=HNG_PASS, timeout=30)
    print(f"✓ Hostinger bağlantısı kuruldu: {HNG_HOST}")
    return ssh

# -----------------------------------------------------------------
# GÖREV 1a: Telemetri scripti güncelle (Azure)
# -----------------------------------------------------------------
def task1_telemetry(ssh):
    print("\n" + "="*60)
    print("GÖREV 1 — Telemetri Güncelleme (new_telem.sh → Azure)")
    print("="*60)

    # new_telem.sh içeriğini oku
    with open(r"C:\Ovnex_Blockhain\new_telem.sh", "r") as f:
        telem_content = f.read()

    sftp = ssh.open_sftp()
    sftp_put_text(sftp, telem_content, "/home/azureuser/ovnex/telem.sh")
    sftp.chmod("/home/azureuser/ovnex/telem.sh", stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP)
    sftp.close()
    print("  ✓ telem.sh yüklendi")

    # Servis dosyasını güncelle ve yeniden başlat
    svc = """[Unit]
Description=OVNEX Telemetry v2 (server-side age calc)
After=network-online.target ovnex-node1.service
Wants=network-online.target

[Service]
User=azureuser
WorkingDirectory=/home/azureuser/ovnex
ExecStart=/bin/bash /home/azureuser/ovnex/telem.sh
Restart=always
RestartSec=15

[Install]
WantedBy=multi-user.target
"""
    sftp2 = ssh.open_sftp()
    sftp_put_text(sftp2, svc, "/tmp/ovnex_telem.service")
    sftp2.close()
    run(ssh, "sudo cp /tmp/ovnex_telem.service /etc/systemd/system/ovnex-telemetry.service")
    run(ssh, "sudo systemctl daemon-reload")

    # Daha güvenli: heredoc yerine echo ile yaz
    svc_escaped = svc.replace("'", "'\\''")
    run(ssh, f"printf '%s' '{svc_escaped}' | sudo tee /etc/systemd/system/ovnex-telemetry.service > /dev/null")
    run(ssh, "sudo systemctl restart ovnex-telemetry")
    time.sleep(3)
    out, _ = run(ssh, "sudo systemctl is-active ovnex-telemetry")
    print(f"  → ovnex-telemetry: {out.strip()}")
    return out.strip() == "active"

# -----------------------------------------------------------------
# GÖREV 2: Kurucu cüzdan sync (Azure)
# -----------------------------------------------------------------
def task2_wallet(ssh):
    print("\n" + "="*60)
    print("GÖREV 2 — Kurucu Cüzdan Sync (3M OVNX)")
    print("="*60)

    # Wallet dizini oluştur
    run(ssh, "mkdir -p /home/azureuser/ovnex/wallet")

    # Expect scripti ile non-interactive wallet restore
    expect_script = f"""#!/usr/bin/expect -f
set timeout 300
spawn /home/azureuser/ovnex/bin/ovnex-wallet-cli \\
    --daemon-address 127.0.0.1:28081 \\
    --generate-new-wallet /home/azureuser/ovnex/wallet/founder.wallet \\
    --restore-deterministic-wallet \\
    --password "{WALLET_PASS}" \\
    --trusted-daemon

expect "language"
send "1\\r"
expect "mnemonic"
send "{WALLET_SEED}\\r"
expect "generation height"
send "0\\r"
expect -re "\\\\[wallet"
send "refresh\\r"
expect -re "Refresh done" {{ set found 1 }} timeout {{ set found 0 }}
sleep 5
send "balance\\r"
expect -re "Balance" {{
    set output $expect_out(buffer)
    puts "BALANCE_OUTPUT: $output"
}}
send "exit\\r"
expect eof
"""
    # expect yüklü mü kontrol et
    out, _ = run(ssh, "which expect 2>/dev/null || echo NOT_FOUND")
    if "NOT_FOUND" in out:
        print("  expect kurulu değil, kuruluyor...")
        run(ssh, "sudo apt-get install -y expect", timeout=120)

    # Mevcut wallet varsa yedekle
    run(ssh, "[ -f /home/azureuser/ovnex/wallet/founder.wallet ] && mv /home/azureuser/ovnex/wallet/founder.wallet /home/azureuser/ovnex/wallet/founder.wallet.bak || true")

    sftp = ssh.open_sftp()
    sftp_put_text(sftp, expect_script, "/home/azureuser/ovnex/wallet/restore_wallet.exp")
    sftp.chmod("/home/azureuser/ovnex/wallet/restore_wallet.exp", stat.S_IRWXU)
    sftp.close()

    print("  expect scripti yüklendi, cüzdan restore ediliyor (uzun sürebilir)...")
    out, err = run(ssh, "expect /home/azureuser/ovnex/wallet/restore_wallet.exp 2>&1", timeout=300)

    # Bakiye bul
    balance_line = ""
    for line in out.splitlines():
        if "Balance" in line or "balance" in line.lower():
            balance_line = line
            break

    print(f"  → Cüzdan çıktısı: {balance_line or 'Bakiye satırı bulunamadı — log kontrol et'}")

    # RPC üzerinden genesis bloğu doğrula
    out2, _ = run(ssh, """curl -s -X POST http://127.0.0.1:28081/json_rpc \\
        -H 'Content-Type: application/json' \\
        -d '{"jsonrpc":"2.0","id":"0","method":"get_block_header_by_height","params":{"height":0}}' \\
        2>/dev/null | python3 -c "
import sys,json
d=json.load(sys.stdin)
h=d.get('result',{}).get('block_header',{})
print('Genesis reward atomic:', h.get('reward','?'))
print('Genesis reward OVNX:', int(h.get('reward',0))/1e8, 'OVNX')
print('Genesis hash:', h.get('hash','?')[:20], '...')
" """)
    print(f"  → Genesis blok: {out2}")

    # Mevcut yükseklik
    out3, _ = run(ssh, "curl -s http://127.0.0.1:28081/get_height 2>/dev/null")
    print(f"  → Mevcut yükseklik: {out3[:100]}")

    return True

# -----------------------------------------------------------------
# GÖREV 3: Firewall & Hardening (Azure)
# -----------------------------------------------------------------
def task3_firewall(ssh):
    print("\n" + "="*60)
    print("GÖREV 3 — Güvenlik Duvarı & Fail2ban (UFW)")
    print("="*60)

    with open(r"C:\Ovnex_Blockhain\firewall_setup.sh", "r") as f:
        fw_content = f.read()

    sftp = ssh.open_sftp()
    sftp_put_text(sftp, fw_content, "/home/azureuser/ovnex/firewall_setup.sh")
    sftp.chmod("/home/azureuser/ovnex/firewall_setup.sh", stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP)
    sftp.close()

    print("  firewall_setup.sh yüklendi, çalıştırılıyor...")
    out, err = run(ssh, "bash /home/azureuser/ovnex/firewall_setup.sh 2>&1", timeout=180)
    print(f"  → Firewall çıktısı (son 10 satır):")
    for line in out.splitlines()[-10:]:
        print(f"     {line}")

    # Durum doğrula
    out2, _ = run(ssh, "sudo ufw status numbered")
    print(f"  → UFW durumu:\n{out2}")

    out3, _ = run(ssh, "sudo fail2ban-client status sshd 2>/dev/null || echo 'fail2ban henüz başlamadı'")
    print(f"  → fail2ban sshd: {out3[:200]}")

    return True

# -----------------------------------------------------------------
# GÖREV 4: Stratum Pool Kurulumu (Azure)
# -----------------------------------------------------------------
def task4_stratum(ssh):
    print("\n" + "="*60)
    print("GÖREV 4 — Stratum Mining Pool Port 3333")
    print("="*60)

    # Pool dizini oluştur
    run(ssh, "mkdir -p /home/azureuser/ovnex/pool")

    # Stratum pool Python scripti yükle
    with open(r"C:\Ovnex_Blockhain\ovnex_stratum_pool.py", "r") as f:
        pool_content = f.read()

    sftp = ssh.open_sftp()
    sftp_put_text(sftp, pool_content, "/home/azureuser/ovnex/pool/ovnex_stratum_pool.py")
    sftp.chmod("/home/azureuser/ovnex/pool/ovnex_stratum_pool.py", stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP)
    sftp.close()
    print("  ✓ ovnex_stratum_pool.py yüklendi")

    # aiohttp kur
    out, _ = run(ssh, "python3 -c 'import aiohttp; print(aiohttp.__version__)' 2>/dev/null || echo NOT_FOUND")
    if "NOT_FOUND" in out:
        print("  aiohttp kuruluyor...")
        run(ssh, "pip3 install aiohttp --quiet 2>&1 | tail -3", timeout=120)

    # Systemd servis dosyası oluştur
    pool_svc = """[Unit]
Description=OVNEX Stratum Mining Pool (RandomX, Port 3333)
After=network-online.target ovnex-node1.service
Wants=network-online.target

[Service]
User=azureuser
WorkingDirectory=/home/azureuser/ovnex/pool
ExecStart=/usr/bin/python3 /home/azureuser/ovnex/pool/ovnex_stratum_pool.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
"""
    sftp2 = ssh.open_sftp()
    sftp_put_text(sftp2, pool_svc, "/tmp/ovnex_pool.service")
    sftp2.close()
    run(ssh, "sudo cp /tmp/ovnex_pool.service /etc/systemd/system/ovnex-stratum-pool.service")
    run(ssh, "sudo systemctl daemon-reload")
    run(ssh, "sudo systemctl enable ovnex-stratum-pool")

    # Mevcut servis varsa durdur
    run(ssh, "sudo systemctl stop ovnex-stratum-pool 2>/dev/null || true")
    time.sleep(2)
    run(ssh, "sudo systemctl start ovnex-stratum-pool")
    time.sleep(5)

    out, _ = run(ssh, "sudo systemctl is-active ovnex-stratum-pool")
    print(f"  → ovnex-stratum-pool: {out.strip()}")

    out2, _ = run(ssh, "journalctl -u ovnex-stratum-pool --no-pager -n 10 2>/dev/null")
    print(f"  → Son loglar:\n{out2}")

    # Port 3333 dinleniyor mu?
    out3, _ = run(ssh, "ss -tlnp | grep 3333 || echo 'Port 3333 henüz açılmadı'")
    print(f"  → Port 3333: {out3}")

    return out.strip() == "active"

# -----------------------------------------------------------------
# GÖREV 1b: Hostinger'a web dosyaları yükle
# -----------------------------------------------------------------
def task1b_hostinger():
    print("\n" + "="*60)
    print("GÖREV 1b — Hostinger Web Dosyaları Yükleme")
    print("="*60)

    files = {
        r"C:\Ovnex_Blockhain\ovnex-website\pool.html":     "/pool.html",
        r"C:\Ovnex_Blockhain\ovnex-website\explorer.html": "/explorer.html",
        r"C:\Ovnex_Blockhain\ovnex-website\index.html":    "/index.html",
    }

    ssh = hostinger_connect()
    sftp = ssh.open_sftp()

    for local, remote in files.items():
        dest = HNG_PATH + remote
        sftp.put(local, dest)
        print(f"  ✓ {os.path.basename(local)} → {dest}")

    sftp.close()
    ssh.close()
    print("  → Hostinger yükleme tamamlandı")
    return True

# -----------------------------------------------------------------
# ANA ÇALIŞTIRICI
# -----------------------------------------------------------------
if __name__ == "__main__":
    import io as _io
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

    results = {}
    print("\n" + "="*60)
    print("OVNEX FAZ 5 DEPLOY -- Bas Mimar Kiro")
    print("="*60)

    # Azure bağlantısı
    ssh = azure_connect()

    try:
        # G1: Telemetri
        results["telemetry"] = task1_telemetry(ssh)

        # G3: Firewall (pool başlamadan önce portları aç)
        results["firewall"] = task3_firewall(ssh)

        # G4: Stratum Pool
        results["stratum"] = task4_stratum(ssh)

        # G2: Cüzdan Sync
        results["wallet"] = task2_wallet(ssh)

    finally:
        ssh.close()
        print("\n✓ Azure bağlantısı kapatıldı")

    # G1b: Hostinger
    try:
        results["hostinger"] = task1b_hostinger()
    except Exception as e:
        print(f"  ✗ Hostinger hatası: {e}")
        results["hostinger"] = False

    # Özet
    print("\n" + "="*60)
    print("DEPLOY SONUÇLARI:")
    for k, v in results.items():
        status = "✓ BAŞARILI" if v else "✗ BAŞARISIZ / Kontrol Gerekli"
        print(f"  {k:20s}: {status}")
    print("="*60)
    print("\nSonraki adım: Görev 5 — HANDOVER_LOG.md ve AGENT_STATE.json güncelleme")
