#!/usr/bin/env python3
"""
Görev 2: libprotobuf.so.23 fix + kurucu cüzdan sync
Non-interactive expect yerine ovnex-wallet-rpc kullanarak bakiye al
"""
import paramiko, json, time, stat, tempfile, os

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

AZURE_HOST = S["azure_seed_node"]["host"]
AZURE_PEM  = S["azure_seed_node"]["pem_key"]
WALLET_SEED = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"
WALLET_PASS = "ovnex_secure_2026"
WALLET_ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pem = paramiko.RSAKey.from_private_key_file(AZURE_PEM)
ssh.connect(AZURE_HOST, port=22, username="azureuser", pkey=pem, timeout=30)

def run(cmd, timeout=120):
    print(f"  $ {cmd[:90]}")
    _, out, err = ssh.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    e = err.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:800])
    if e and "debconf" not in e and "warning" not in e.lower(): print("   ERR:", e[:300])
    return o

def sftp_text(text, remote):
    sftp = ssh.open_sftp()
    fd, tmp = tempfile.mkstemp()
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        sftp.put(tmp, remote)
        sftp.chmod(remote, stat.S_IRWXU)
    finally:
        try: os.unlink(tmp)
        except: pass
    sftp.close()

print("\n=== ADIM 1: libprotobuf.so.23 teşhis ===")
out = run("ldd /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>&1 | grep -i proto")
out2 = run("ls /home/azureuser/ovnex/lib/ 2>/dev/null | grep proto || echo 'YOK'")
out3 = run("find /usr/lib /usr/local/lib /lib -name 'libprotobuf*' 2>/dev/null | head -10 || echo 'BULUNAMADI'")
print(f"  lib klasoru: {out2}")
print(f"  sistem proto: {out3}")

print("\n=== ADIM 2: libprotobuf.so.23 temin et ===")
# Önce sistem paketinden dene
run("sudo apt-get install -y libprotobuf-dev libprotobuf32t64 2>/dev/null || sudo apt-get install -y libprotobuf23 2>/dev/null || true", timeout=120)
out4 = run("find /usr/lib /lib -name 'libprotobuf.so*' 2>/dev/null")
print(f"  Sistem'de bulunan: {out4}")

# lib dizinine symlink veya kopyala
run("mkdir -p /home/azureuser/ovnex/lib")
if "libprotobuf.so" in out4:
    # En uygun sürümü bul ve symlink kur
    proto_lib = out4.strip().split("\n")[0]
    run(f"cp {proto_lib} /home/azureuser/ovnex/lib/libprotobuf.so.23 2>/dev/null || ln -sf {proto_lib} /home/azureuser/ovnex/lib/libprotobuf.so.23 2>/dev/null || true")
    print(f"  → {proto_lib} → libprotobuf.so.23")

# Test et
out5 = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib ldd /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>&1 | grep 'not found' || echo 'TUM KUTUPHANELER TAMAM'")
print(f"  ldd kontrol: {out5}")

print("\n=== ADIM 3: Cüzdan oluşturma scripti (pexpect ile) ===")
# pexpect kur
run("pip3 install pexpect --quiet 2>&1 | tail -2", timeout=60)

wallet_script = f"""#!/usr/bin/env python3
import pexpect, sys, os, time

os.environ['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib:' + os.environ.get('LD_LIBRARY_PATH','')

# Mevcut dosyayi sil
for f in ['/home/azureuser/ovnex/wallet/founder.wallet',
          '/home/azureuser/ovnex/wallet/founder.wallet.keys']:
    try: os.unlink(f)
    except: pass

os.makedirs('/home/azureuser/ovnex/wallet', exist_ok=True)

cmd = ('/home/azureuser/ovnex/bin/ovnex-wallet-cli '
       '--daemon-address 127.0.0.1:28081 '
       '--generate-new-wallet /home/azureuser/ovnex/wallet/founder.wallet '
       '--restore-deterministic-wallet '
       '--password {WALLET_PASS} '
       '--trusted-daemon')

print(f'Komut: {{cmd}}')
child = pexpect.spawn(cmd, timeout=300, encoding='utf-8')
child.logfile = sys.stdout

try:
    idx = child.expect(['Mnemonic language', 'language', 'Error', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
    if idx in [0, 1]:
        child.sendline('1')
        child.expect(['mnemonic', 'seed', 'Enter your'], timeout=20)
        child.sendline('{WALLET_SEED}')
        child.expect(['height', 'restore height', 'block', 'scan'], timeout=20)
        child.sendline('0')
        child.expect([r'\\[wallet', 'Starting refresh', 'Opened'], timeout=120)
        child.sendline('refresh')
        child.expect(['Refresh done', 'refresh done', r'\\[wallet'], timeout=120)
        child.sendline('balance')
        child.expect([r'\\[wallet', 'Balance', 'balance'], timeout=30)
        output = child.before + child.after
        print('\\n=== BALANCE OUTPUT ===')
        print(output)
        child.sendline('exit')
        child.expect(pexpect.EOF, timeout=10)
    else:
        print('HATA: wallet-cli beklenmedik cikti')
        print(child.before)
except Exception as e:
    print(f'Exception: {{e}}')
    print(child.before if hasattr(child, 'before') else '')
finally:
    try: child.close()
    except: pass
"""

sftp_text(wallet_script, "/home/azureuser/ovnex/wallet/create_wallet.py")
print("  Wallet script yüklendi, çalıştırılıyor...")
out6 = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /home/azureuser/ovnex/wallet/create_wallet.py 2>&1", timeout=300)
print(f"  CIKTI:\n{out6}")

print("\n=== ADIM 4: Cüzdan oluştu mu? ===")
run("ls -la /home/azureuser/ovnex/wallet/ 2>/dev/null")

print("\n=== ADIM 5: ovnex-wallet-rpc servisi kur (127.0.0.1:28083) ===")
# Önce wallet-rpc ile balance al (non-interactive)
rpc_svc = """[Unit]
Description=OVNEX Founder Wallet RPC (port 28083)
After=ovnex-node1.service
Wants=ovnex-node1.service

[Service]
User=azureuser
Environment=LD_LIBRARY_PATH=/home/azureuser/ovnex/lib
ExecStart=/home/azureuser/ovnex/bin/ovnex-wallet-rpc \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --rpc-bind-port 28083 \
  --rpc-bind-ip 127.0.0.1 \
  --daemon-address 127.0.0.1:28081 \
  --trusted-daemon \
  --disable-rpc-login
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
"""

fd2, tmp2 = tempfile.mkstemp()
with os.fdopen(fd2, "w", encoding="utf-8", newline="\n") as f:
    f.write(rpc_svc)
sftp2 = ssh.open_sftp()
sftp2.put(tmp2, "/tmp/ovnex_wallet_rpc.service")
sftp2.close()
os.unlink(tmp2)

run("sudo cp /tmp/ovnex_wallet_rpc.service /etc/systemd/system/ovnex-wallet-rpc.service")
run("sudo systemctl daemon-reload")

# Wallet dosyası varsa servisi başlat
wfile = run("ls /home/azureuser/ovnex/wallet/founder.wallet 2>/dev/null || echo NOT_FOUND")
if "NOT_FOUND" not in wfile:
    run("sudo systemctl enable ovnex-wallet-rpc 2>/dev/null || true")
    run("sudo systemctl restart ovnex-wallet-rpc 2>/dev/null || true")
    time.sleep(8)
    out7 = run("sudo systemctl is-active ovnex-wallet-rpc")
    print(f"  → ovnex-wallet-rpc: {out7}")
    # RPC üzerinden bakiye al
    time.sleep(5)
    out8 = run("""curl -s -X POST http://127.0.0.1:28083/json_rpc \
        -H 'Content-Type: application/json' \
        -d '{"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}' 2>/dev/null""")
    print(f"  → Bakiye RPC: {out8}")
    if out8:
        import json as _json
        try:
            d = _json.loads(out8)
            bal = d.get("result", {}).get("balance", 0)
            unl = d.get("result", {}).get("unlocked_balance", 0)
            print(f"\n  *** CÜZDAN BAKİYESİ ***")
            print(f"  Toplam   : {bal/1e8:.4f} OVNX")
            print(f"  Serbest  : {unl/1e8:.4f} OVNX")
        except: pass
else:
    print("  UYARI: Wallet dosyası oluşturulamadı — pexpect çıktısını kontrol et")

ssh.close()
print("\nGörev 2 tamamlandı.")
