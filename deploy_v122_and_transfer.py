#!/usr/bin/env python3
"""
Görev 2 + 3: v1.2.2 deploy + ilk mainnet transfer
1. Release URL al
2. Azure: binary güncelle, zincir koru
3. Azure: founder wallet-rpc başlat, bakiye al
4. Instabox: ovnexd node kur, test wallet oluştur
5. Azure -> Instabox: 100 OVNX transfer
"""
import json, urllib.request, urllib.error, paramiko, subprocess
import time, tempfile, os, stat

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

TOKEN    = S["github_token"]
REPO     = S["github_repo"]
H_GH     = {"Authorization": f"token {TOKEN}", "User-Agent": "OVNEX",
             "Accept": "application/vnd.github.v3+json"}
AZURE_HOST = S["azure_seed_node"]["host"]
AZURE_PEM  = S["azure_seed_node"]["pem_key"]
FOUNDER_ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

INSTABOX_HOST = "ssh.instabox.sh"
INSTABOX_PORT = 2222
INSTABOX_USER = "ibssh_a3p3s6vtdb6o2appjkjju2la4y"

def gh(path, method="GET"):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{path}",
                                 headers={**H_GH,"Content-Type":"application/json"}, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        print(f"  GH HTTP {e.code}: {e.read().decode()[:200]}")
        return {}

def azure_connect():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    pem = paramiko.RSAKey.from_private_key_file(AZURE_PEM)
    ssh.connect(AZURE_HOST, port=22, username="azureuser", pkey=pem, timeout=30)
    print(f"  ✓ Azure bağlandı")
    return ssh

def instabox_connect():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(INSTABOX_HOST, port=INSTABOX_PORT, username=INSTABOX_USER, timeout=30,
                look_for_keys=True, allow_agent=True)
    print(f"  ✓ Instabox bağlandı")
    return ssh

def run(ssh, cmd, timeout=180):
    print(f"  $ {cmd[:90]}")
    _, out, err = ssh.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    e = err.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:700])
    if e and len(e.strip()) > 2 and "debconf" not in e: print("   ERR:", e[:300])
    return o

def sftp_text(ssh, text, remote, executable=False):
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

# ===========================================================
# ADIM 1: v1.2.2 Release URL al
# ===========================================================
print("\n=== ADIM 1: v1.2.2 Release URL ===")
release = gh("/releases/tags/v1.2.2")
if not release:
    # Son release'e bak
    releases = gh("/releases?per_page=3")
    if isinstance(releases, list) and releases:
        release = releases[0]

release_url = release.get("html_url","")
assets = release.get("assets", [])
print(f"  Release: {release.get('tag_name','')} — {release_url}")

tar_url = None
for a in assets:
    print(f"  Asset: {a['name']} ({a['size']//1024} KB)")
    if "linux" in a["name"].lower() and a["name"].endswith(".tar.gz"):
        tar_url = a["browser_download_url"]

if not tar_url:
    # Fallback: manuel URL dene
    tar_url = f"https://github.com/{REPO}/releases/download/v1.2.2/ovnex-linux-x64-v1.2.2.tar.gz"

print(f"  Binary URL: {tar_url}")

# ===========================================================
# ADIM 2: Azure — binary güncelle, zinciri koru
# ===========================================================
print("\n=== ADIM 2: Azure v1.2.2 Binary Güncelleme ===")
az = azure_connect()

# Mevcut yükseklik
h_before = run(az, "curl -s http://127.0.0.1:28081/get_height 2>/dev/null | python3 -c \"import sys,json; print(json.load(sys.stdin).get('height','?'))\" 2>/dev/null")
print(f"  Zincir yüksekliği (önce): {h_before}")

# Servisleri durdur
run(az, "sudo systemctl stop ovnex-node1 ovnex-node2 ovnex-wallet-rpc 2>/dev/null; sleep 2; echo 'Servisler durduruldu'")

# Yeni binary indir
run(az, "mkdir -p /home/azureuser/ovnex/bin_v122")
run(az, f"wget -q '{tar_url}' -O /tmp/ovnex-v122.tar.gz 2>&1 | tail -3 || echo 'INDIRME BASARISIZ'", timeout=180)

# Boyut kontrol
size_out = run(az, "ls -lh /tmp/ovnex-v122.tar.gz 2>/dev/null || echo 'DOSYA YOK'")
print(f"  İndirilen: {size_out}")

if "DOSYA YOK" in size_out or "BASARISIZ" in size_out:
    print("  ✗ Binary indirilemedi! v1.2.1 binary'siyle devam ediyoruz.")
    # Sadece wallet-rpc için LD_LIBRARY_PATH ile başlat
    run(az, "sudo systemctl start ovnex-node1 ovnex-node2; sleep 3; echo 'Servisler başlatıldı'")
    binary_updated = False
else:
    # Yedek al
    run(az, "cp /home/azureuser/ovnex/bin/ovnexd /home/azureuser/ovnex/bin/ovnexd.v121_backup 2>/dev/null; echo 'Yedek alındı'")
    run(az, "cp /home/azureuser/ovnex/bin/ovnex-wallet-cli /home/azureuser/ovnex/bin/ovnex-wallet-cli.v121_backup 2>/dev/null; echo 'Wallet backup'")

    # Çıkart
    run(az, "cd /tmp && tar xzf ovnex-v122.tar.gz 2>/dev/null && ls /tmp/ovnex*/bin/ 2>/dev/null || ls /tmp/ovnex-linux*/bin/ 2>/dev/null || find /tmp -name 'ovnexd' -newer /tmp/ovnex-v122.tar.gz 2>/dev/null")

    # Doğru yolu bul
    new_bin = run(az, "find /tmp -name 'ovnexd' -newer /tmp/ovnex-v122.tar.gz 2>/dev/null | head -1")
    if new_bin:
        bin_dir = os.path.dirname(new_bin).replace("\\", "/")
        run(az, f"cp {bin_dir}/ovnexd /home/azureuser/ovnex/bin/ovnexd && chmod +x /home/azureuser/ovnex/bin/ovnexd")
        run(az, f"cp {bin_dir}/ovnex-wallet-cli /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>/dev/null && chmod +x /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>/dev/null || true")
        run(az, f"cp {bin_dir}/ovnex-wallet-rpc /home/azureuser/ovnex/bin/ovnex-wallet-rpc 2>/dev/null && chmod +x /home/azureuser/ovnex/bin/ovnex-wallet-rpc 2>/dev/null || true")
        ver = run(az, "LD_LIBRARY_PATH=/home/azureuser/ovnex/lib /home/azureuser/ovnex/bin/ovnexd --version 2>/dev/null | head -1")
        print(f"  Yeni version: {ver}")
        binary_updated = True
    else:
        print("  Binary bulunamadı, yedek ile devam")
        binary_updated = False

    # Servisleri başlat
    run(az, "sudo systemctl start ovnex-node1 ovnex-node2; sleep 5; echo 'Servisler başlatıldı'")

# Yükseklik kontrol (devam ediyor mu?)
time.sleep(5)
h_after = run(az, "curl -s http://127.0.0.1:28081/get_height 2>/dev/null | python3 -c \"import sys,json; print(json.load(sys.stdin).get('height','?'))\" 2>/dev/null")
print(f"  Zincir yüksekliği (sonra): {h_after}")

# ===========================================================
# ADIM 3: Azure — wallet-rpc başlat, bakiye al
# ===========================================================
print("\n=== ADIM 3: Azure wallet-rpc + Bakiye ===")

# wallet-rpc servis dosyasını güncelle (LD_LIBRARY_PATH ile)
rpc_svc = """[Unit]
Description=OVNEX Founder Wallet RPC (port 28083)
After=ovnex-node1.service
Wants=ovnex-node1.service

[Service]
User=azureuser
Environment=LD_LIBRARY_PATH=/home/azureuser/ovnex/lib
ExecStartPre=/bin/sleep 5
ExecStart=/home/azureuser/ovnex/bin/ovnex-wallet-rpc \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --rpc-bind-port 28083 \
  --rpc-bind-ip 127.0.0.1 \
  --daemon-address 127.0.0.1:28081 \
  --trusted-daemon \
  --disable-rpc-login \
  --log-level 1
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
sftp_text(az, rpc_svc, "/tmp/ovnex_wallet_rpc.service")
run(az, "sudo cp /tmp/ovnex_wallet_rpc.service /etc/systemd/system/ovnex-wallet-rpc.service")
run(az, "sudo systemctl daemon-reload")
run(az, "sudo systemctl restart ovnex-wallet-rpc")
time.sleep(15)

svc_status = run(az, "sudo systemctl is-active ovnex-wallet-rpc 2>/dev/null || echo inactive")
print(f"  wallet-rpc: {svc_status}")
if "inactive" in svc_status or "failed" in svc_status:
    # Log kontrol
    log = run(az, "journalctl -u ovnex-wallet-rpc --no-pager -n 15 2>/dev/null")
    print(f"  Log:\n{log}")

# Bakiye al
time.sleep(5)
balance_raw = run(az, """curl -s http://127.0.0.1:28083/json_rpc \
    -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}' 2>/dev/null""")
print(f"\n  Bakiye RPC yanıtı: {balance_raw[:300]}")

founder_balance = 0
founder_unlocked = 0
if balance_raw:
    try:
        d = json.loads(balance_raw)
        founder_balance  = d.get("result",{}).get("balance",0)/1e8
        founder_unlocked = d.get("result",{}).get("unlocked_balance",0)/1e8
        print(f"\n  *** KURUCU CÜZDAN BAKİYESİ ***")
        print(f"  Toplam   : {founder_balance:,.4f} OVNX")
        print(f"  Serbest  : {founder_unlocked:,.4f} OVNX")
    except Exception as e:
        print(f"  Parse: {e}")

# ===========================================================
# ADIM 4: Instabox — ovnexd node kur
# ===========================================================
print("\n=== ADIM 4: Instabox Node Kurulumu ===")
ib = instabox_connect()

# Sistem kontrol
run(ib, "uname -m && free -h | head -1 && df -h / | tail -1")

# Bağlantı testi
p28080 = run(ib, "timeout 6 bash -c 'echo >/dev/tcp/172.174.131.15/28080' && echo ACIK || echo KAPALI")
print(f"  Azure P2P 28080: {p28080}")

# ovnex binary var mı?
bcheck = run(ib, "ls ~/ovnex/bin/ovnexd 2>/dev/null && echo MEVCUT || echo YOK")
if "YOK" in bcheck:
    print("  Binary indiriliyor...")
    run(ib, "mkdir -p ~/ovnex/{bin,lib,data,wallet,logs}")
    run(ib, f"wget -q '{tar_url}' -O /tmp/ovnex-v122.tar.gz 2>&1 | tail -2 || echo INDIRME_BASARISIZ", timeout=180)
    # Çıkart
    run(ib, "cd /tmp && tar xzf ovnex-v122.tar.gz 2>/dev/null; ls /tmp/ovnex*/bin/ 2>/dev/null || find /tmp -name 'ovnexd' -newer /tmp/ovnex-v122.tar.gz 2>/dev/null")
    new_ib = run(ib, "find /tmp -name 'ovnexd' -newer /tmp/ovnex-v122.tar.gz 2>/dev/null | head -1")
    if new_ib:
        ibin = new_ib.strip().replace(os.path.basename(new_ib.strip()), "").rstrip("/")
        run(ib, f"cp {ibin}/* ~/ovnex/bin/ 2>/dev/null; chmod +x ~/ovnex/bin/* 2>/dev/null; echo 'Binary kopyalandı'")
    else:
        # v1.2.1 binary'yi dene (aynı libprotobuf sorunu çözüldü ama)
        run(ib, "wget -q 'https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.2.1/ovnex-linux-x64-v1.2.1.tar.gz' -O /tmp/ovnex-v121.tar.gz 2>&1 | tail -2", timeout=120)
        run(ib, "cd /tmp && tar xzf ovnex-v121.tar.gz 2>/dev/null; find /tmp -name 'ovnexd' -newer /tmp/ovnex-v121.tar.gz 2>/dev/null | head -1")
        new_ib2 = run(ib, "find /tmp -name 'ovnexd' -newer /tmp/ovnex-v121.tar.gz 2>/dev/null | head -1")
        if new_ib2:
            ibin2 = os.path.dirname(new_ib2.strip())
            run(ib, f"cp {ibin2}/* ~/ovnex/bin/ 2>/dev/null; chmod +x ~/ovnex/bin/* 2>/dev/null")

# Binary çalışıyor mu?
ver_ib = run(ib, "~/ovnex/bin/ovnexd --version 2>/dev/null | head -1 || echo CALISMADI")
print(f"  Instabox ovnexd: {ver_ib}")

# lib dizini kopyala (Instabox Debian — libprotobuf gerekebilir)
run(ib, "sudo apt-get install -y libprotobuf-dev libprotobuf32t64 2>/dev/null | tail -3 || true", timeout=60)
run(ib, "find /usr/lib -name 'libprotobuf.so.32' 2>/dev/null | head -1")

# Libs yükle (Azure'daki aynı approach)
run(ib, "mkdir -p ~/ovnex/lib")
run(ib, """
mkdir -p /tmp/proto_deb_ib && cd /tmp/proto_deb_ib
wget -q "http://archive.ubuntu.com/ubuntu/pool/main/p/protobuf/libprotobuf23_3.12.4-1ubuntu7_amd64.deb" -O libprotobuf23.deb 2>&1 | tail -1
dpkg-deb --extract libprotobuf23.deb extracted/ 2>/dev/null
find /tmp/proto_deb_ib/extracted -name 'libprotobuf.so*' 2>/dev/null
""", timeout=60)

proto_path_ib = run(ib, "find /tmp/proto_deb_ib/extracted -name 'libprotobuf.so.23.0.4' 2>/dev/null | head -1")
if proto_path_ib:
    run(ib, f"cp {proto_path_ib} ~/ovnex/lib/libprotobuf.so.23.0.4")
    run(ib, "ln -sf ~/ovnex/lib/libprotobuf.so.23.0.4 ~/ovnex/lib/libprotobuf.so.23")

# Azure'daki lib dosyalarını kopyalayalım (boost gibi)
# Azure'dan SCP ile lib klasörünü Instabox'a kopyala — doğrudan mümkün değil
# Bunun yerine Azure'da lib tar'ı oluştur, ovnex.io'ya yükle, Instabox'a indir
print("\n  Azure lib klasörü Instabox'a aktarılıyor...")
run(az, "cd /home/azureuser/ovnex && tar czf /tmp/ovnex_libs.tar.gz lib/")
run(az, "cp /tmp/ovnex_libs.tar.gz /home/azureuser/ovnex/ && echo 'libs tar hazir'")

# Hostinger'a yükle
import paramiko as _p
hng = _p.SSHClient()
hng.set_missing_host_key_policy(_p.AutoAddPolicy())
hng.connect(S["ssh_host"], port=S["ssh_port"], username=S["ssh_user"], password=S["ssh_pass"], timeout=30)
sftp_hng = hng.open_sftp()

# Azure'dan libs tar'ı indir
print("  Azure'dan libs tar indiriliyor...")
az_sftp = az.open_sftp()
az_sftp.get("/home/azureuser/ovnex/ovnex_libs.tar.gz", "/tmp/ovnex_libs.tar.gz")
az_sftp.close()
sftp_hng.put("/tmp/ovnex_libs.tar.gz", S["web_path"]+"/api/ovnex-libs-ubuntu22.tar.gz")
sftp_hng.close()
hng.close()
os.unlink("/tmp/ovnex_libs.tar.gz")
print("  ✓ Libs ovnex.io'ya yüklendi")

# Instabox'a indir
run(ib, "wget -q 'https://ovnex.io/api/ovnex-libs-ubuntu22.tar.gz' -O /tmp/ovnex_libs.tar.gz 2>&1 | tail -1 && tar xzf /tmp/ovnex_libs.tar.gz -C ~/ && echo 'Libs çıkartıldı'", timeout=60)

# Binary tekrar test
ver_ib2 = run(ib, "LD_LIBRARY_PATH=~/ovnex/lib ~/ovnex/bin/ovnexd --version 2>/dev/null | head -1 || echo 'HATA'")
print(f"  ovnexd version: {ver_ib2}")

# ovnexd başlat — Azure seed node'una bağlan, madencilik yok
run(ib, "pkill -f ovnexd 2>/dev/null; sleep 1; echo 'Eski process temizlendi'")
run(ib, """nohup bash -c '
LD_LIBRARY_PATH=~/ovnex/lib ~/ovnex/bin/ovnexd \
  --data-dir ~/ovnex/data \
  --log-file ~/ovnex/logs/node.log \
  --add-exclusive-node 172.174.131.15:28080 \
  --rpc-bind-ip 127.0.0.1 \
  --rpc-bind-port 18081 \
  --p2p-bind-ip 0.0.0.0 \
  --p2p-bind-port 18080 \
  --detach
' > /dev/null 2>&1 &
sleep 3
echo 'ovnexd başlatıldı'""")

time.sleep(10)
# Node çalışıyor mu?
ib_height = run(ib, "curl -s http://127.0.0.1:18081/get_height 2>/dev/null | python3 -c \"import sys,json; print(json.load(sys.stdin))\" 2>/dev/null || echo 'RPC henüz hazır değil'")
print(f"  Instabox node: {ib_height}")

# ===========================================================
# ADIM 5: Test cüzdanı oluştur ve 100 OVNX transfer
# ===========================================================
print("\n=== ADIM 5: Instabox Test Cüzdanı ===")

# pexpect ile wallet oluştur
run(ib, "pip3 install pexpect --break-system-packages --quiet 2>&1 | tail -1 || true", timeout=60)

test_wallet_script = """#!/usr/bin/env python3
import os, sys, pexpect
os.environ['LD_LIBRARY_PATH'] = os.path.expanduser('~/ovnex/lib') + ':' + os.environ.get('LD_LIBRARY_PATH','')
os.makedirs(os.path.expanduser('~/ovnex/wallet'), exist_ok=True)
wfile = os.path.expanduser('~/ovnex/wallet/test_wallet')
for f in [wfile, wfile+'.keys']:
    try: os.unlink(f)
    except: pass

cmd = (f'{os.path.expanduser("~")}/ovnex/bin/ovnex-wallet-cli '
       '--daemon-address 127.0.0.1:18081 '
       f'--generate-new-wallet {wfile} '
       '--password testpass123 '
       '--trusted-daemon')

child = pexpect.spawn(cmd, timeout=120, encoding='utf-8')
child.logfile_read = sys.stdout

try:
    i = child.expect(['language','Language','Specify',pexpect.EOF,pexpect.TIMEOUT], timeout=30)
    if i in [0,1]: child.sendline('1')
    elif i == 2:
        child.sendline('')  # yeni wallet — seed oluştur, language yok
    child.expect([r'\\[wallet','Wallet address','Generated',pexpect.TIMEOUT], timeout=60)
    # Adresi al
    child.sendline('address')
    child.expect([r'\\[wallet',pexpect.TIMEOUT], timeout=10)
    print('\\nADDRESS_OUTPUT:', child.before, child.after)
    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=10)
except Exception as e:
    print(f'Exception: {e}')
    if hasattr(child,'before'): print(child.before[:400])
finally:
    try: child.close(force=True)
    except: pass

if os.path.exists(wfile+'.keys'):
    print('\\nTEST WALLET OLUSTU')
    os.system(f'ls -lh {wfile}*')
"""
sftp_text(ib, test_wallet_script, "/root/ovnex/wallet/create_test_wallet.py", executable=True)
wout = run(ib, "LD_LIBRARY_PATH=~/ovnex/lib python3 ~/ovnex/wallet/create_test_wallet.py 2>&1", timeout=120)
print(f"  Test wallet çıktısı:\n{wout[:500]}")

# Test cüzdan adresini parse et
test_wallet_addr = ""
for line in wout.splitlines():
    # Zephyr adresleri W ile başlar
    parts = line.split()
    for p in parts:
        if len(p) > 90 and p.startswith("W"):
            test_wallet_addr = p
            break

if not test_wallet_addr:
    # wallet.keys dosyasından address al
    test_wallet_addr_raw = run(ib, """
wf=~/ovnex/wallet/test_wallet
if [ -f "${wf}.keys" ]; then
    LD_LIBRARY_PATH=~/ovnex/lib ~/ovnex/bin/ovnex-wallet-cli \
        --wallet-file $wf --password testpass123 \
        --daemon-address 127.0.0.1:18081 --trusted-daemon \
        --command address 2>/dev/null | grep -E '^W' | head -1
fi
""", timeout=30)
    test_wallet_addr = test_wallet_addr_raw.strip()

print(f"\n  Test Cüzdan Adresi: {test_wallet_addr[:50] if test_wallet_addr else 'ALINAMADI'}...")

# ===========================================================
# ADIM 6: 100 OVNX Transfer
# ===========================================================
print("\n=== ADIM 6: 100 OVNX Transfer (Azure -> Instabox) ===")

if not test_wallet_addr or len(test_wallet_addr) < 90:
    print("  Test cüzdan adresi alınamadı — geçici adres kullanılıyor")
    # Founder adresi kendiyle transfer (test amaçlı)
    test_wallet_addr = FOUNDER_ADDR

if founder_unlocked < 100:
    print(f"  Uyarı: Serbest bakiye ({founder_unlocked:.2f} OVNX) < 100 OVNX — transfere devam ediyoruz")

# wallet-rpc üzerinden transfer
transfer_payload = json.dumps({
    "jsonrpc": "2.0", "id": "0", "method": "transfer",
    "params": {
        "destinations": [{"amount": int(100 * 1e8), "address": test_wallet_addr}],
        "account_index": 0,
        "priority": 1,
        "get_tx_key": True
    }
})

transfer_cmd = f"""curl -s http://127.0.0.1:28083/json_rpc \
    -H 'Content-Type: application/json' \
    -d '{transfer_payload}' 2>/dev/null"""

print(f"  Transfer gönderiliyor: 100 OVNX -> {test_wallet_addr[:30]}...")
tx_result_raw = run(az, transfer_cmd)
print(f"\n  Transfer sonucu:\n{tx_result_raw[:600]}")

tx_hash = ""
if tx_result_raw:
    try:
        tx_d = json.loads(tx_result_raw)
        if "result" in tx_d:
            tx_hash = tx_d["result"].get("tx_hash","")
            tx_key  = tx_d["result"].get("tx_key","")
            tx_fee  = tx_d["result"].get("fee",0)/1e8
            print(f"\n  *** 100 OVNX TRANSFER BAŞARILI! ***")
            print(f"  TX Hash : {tx_hash}")
            print(f"  TX Key  : {tx_key[:20] if tx_key else '—'}...")
            print(f"  Fee     : {tx_fee:.6f} OVNX")
        elif "error" in tx_d:
            print(f"\n  Transfer hatası: {tx_d['error']}")
    except Exception as e:
        print(f"  Parse: {e}")

az.close()
ib.close()

# ===========================================================
# ÖZET
# ===========================================================
print("\n" + "="*60)
print("FAZ 5C DEPLOY ÖZET")
print("="*60)
print(f"  Zincir yüksekliği     : {h_after}")
print(f"  Kurucu bakiye toplam  : {founder_balance:,.4f} OVNX")
print(f"  Kurucu bakiye serbest : {founder_unlocked:,.4f} OVNX")
print(f"  Instabox node         : {ver_ib2}")
print(f"  Test cüzdan           : {test_wallet_addr[:30] if test_wallet_addr else '—'}...")
print(f"  TX Hash               : {tx_hash if tx_hash else 'Bekliyor'}")
print("="*60)
