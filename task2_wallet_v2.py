#!/usr/bin/env python3
"""
Görev 2 v2: lib dizinini temizle, sadece eksik libprotobuf.so.23 ekle
LD_PRELOAD ile sadece o kütüphaneyi yükle, sistem libc'ye dokunma
"""
import paramiko, json, time, tempfile, os, stat

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

WALLET_SEED = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"
WALLET_PASS = "ovnex_secure_2026"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pem = paramiko.RSAKey.from_private_key_file(S["azure_seed_node"]["pem_key"])
ssh.connect(S["azure_seed_node"]["host"], port=22, username="azureuser", pkey=pem, timeout=30)
print("✓ Azure bağlandı")

def run(cmd, timeout=120):
    print(f"  $ {cmd[:100]}")
    _, out, err = ssh.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    e = err.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:700])
    if e and "debconf" not in e and len(e.strip()) > 2: print("   ERR:", e[:300])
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

print("\n=== ADIM 1: lib dizinini temizle (sadece protobuf kalsın) ===")
# Eski lib klasöründeki tehlikeli sistem kütüphanelerini sil
run("ls /home/azureuser/ovnex/lib/ 2>/dev/null")
run("find /home/azureuser/ovnex/lib -name 'libc.so*' -o -name 'libm.so*' -o -name 'libpthread*' -o -name 'libdl*' | xargs rm -f 2>/dev/null; echo 'temizlendi'")
run("ls /home/azureuser/ovnex/lib/ 2>/dev/null | head -20")

print("\n=== ADIM 2: protobuf.so.32 → protobuf.so.23 symlink ===")
# Sistemdeki protobuf.so.32'yi .23 olarak lib'e koyuyoruz
run("ln -sf /usr/lib/x86_64-linux-gnu/libprotobuf.so.32 /home/azureuser/ovnex/lib/libprotobuf.so.23")
run("ln -sf /usr/lib/x86_64-linux-gnu/libprotobuf.so.32 /home/azureuser/ovnex/lib/libprotobuf.so")
run("ls -la /home/azureuser/ovnex/lib/ | grep proto")

print("\n=== ADIM 3: ldd kontrol (sadece protobuf path ekleyerek) ===")
# LD_LIBRARY_PATH sadece lib klasörü + sistem lib
out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu ldd /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>&1 | grep 'not found'")
if not out or out.strip() == "":
    print("  ✓ TÜM KÜTÜPHANELER TAMAM — wallet-cli çalışabilir")
else:
    print(f"  ✗ Hâlâ eksik: {out}")

print("\n=== ADIM 4: Wallet dosyaları mevcut mu? ===")
run("ls -la /home/azureuser/ovnex/wallet/ 2>/dev/null")
# Eski dosyaları temizle
run("rm -f /home/azureuser/ovnex/wallet/founder.wallet /home/azureuser/ovnex/wallet/founder.wallet.keys 2>/dev/null; echo temizlendi")

print("\n=== ADIM 5: Pexpect ile wallet restore (LD_LIBRARY_PATH doğru şekilde) ===")

# pip3 install için break-system-packages kullan
run("pip3 install pexpect --break-system-packages --quiet 2>&1 | tail -3", timeout=60)

wallet_py = r"""#!/usr/bin/env python3
import os, sys, time

os.environ['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu:' + os.environ.get('LD_LIBRARY_PATH','')

try:
    import pexpect
except ImportError:
    print("pexpect yok, popen ile deneniyor...")
    sys.exit(1)

SEED = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"
PASS = "ovnex_secure_2026"

os.makedirs("/home/azureuser/ovnex/wallet", exist_ok=True)
for f in ["/home/azureuser/ovnex/wallet/founder.wallet",
          "/home/azureuser/ovnex/wallet/founder.wallet.keys"]:
    try: os.unlink(f)
    except: pass

cmd = ("/home/azureuser/ovnex/bin/ovnex-wallet-cli "
       "--daemon-address 127.0.0.1:28081 "
       "--generate-new-wallet /home/azureuser/ovnex/wallet/founder.wallet "
       "--restore-deterministic-wallet "
       f"--password {PASS} "
       "--trusted-daemon")

print(f"Komut: {cmd[:80]}...")
env = os.environ.copy()

try:
    child = pexpect.spawn(cmd, timeout=300, encoding='utf-8', env=env)
    child.logfile_read = sys.stdout

    print("\n--- Dil seçimi bekleniyor ---")
    i = child.expect(['language', 'Language', 'Error', 'error', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
    print(f"\n[expect idx={i}]")
    if i in [2,3,4,5]:
        print("HATA — beklenmedik çıkış")
        print(child.before[:500] if child.before else "")
        sys.exit(1)
    child.sendline('1')

    print("\n--- Seed bekleniyor ---")
    i2 = child.expect(['mnemonic', 'Mnemonic', 'seed', 'Seed', 'Enter your', pexpect.TIMEOUT], timeout=20)
    print(f"\n[expect idx={i2}]")
    child.sendline(SEED)

    print("\n--- Restore height bekleniyor ---")
    i3 = child.expect(['height', 'Height', 'block', 'scan', pexpect.TIMEOUT], timeout=20)
    print(f"\n[expect idx={i3}]")
    child.sendline('0')

    print("\n--- Wallet açılış bekleniyor ---")
    i4 = child.expect([r'\[wallet', 'Starting refresh', 'Opened wallet', 'Error', pexpect.TIMEOUT], timeout=180)
    print(f"\n[expect idx={i4}]")

    print("\n--- refresh komutu ---")
    child.sendline('refresh')
    i5 = child.expect(['Refresh done', 'refresh done', r'\[wallet', pexpect.TIMEOUT], timeout=180)
    print(f"\n[refresh idx={i5}]")

    print("\n--- balance komutu ---")
    child.sendline('balance')
    i6 = child.expect(['Balance:', 'balance:', r'\[wallet', pexpect.TIMEOUT], timeout=30)
    print(f"\n[balance idx={i6}]")
    bal_output = child.before + (child.after or "")
    print(f"\n=== BALANCE OUTPUT ===\n{bal_output}\n")

    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=15)

except pexpect.EOF:
    print(f"\n[EOF — before: {child.before[:300] if child.before else ''}]")
except pexpect.TIMEOUT:
    print(f"\n[TIMEOUT — before: {child.before[:300] if child.before else ''}]")
except Exception as e:
    print(f"\nException: {e}")
    if hasattr(child, 'before'): print(child.before[:300])
finally:
    try: child.close(force=True)
    except: pass

# Dosya oluştu mu?
import os
if os.path.exists("/home/azureuser/ovnex/wallet/founder.wallet"):
    print("\n✓ founder.wallet OLUSTU")
    os.system("ls -lh /home/azureuser/ovnex/wallet/")
else:
    print("\n✗ founder.wallet oluşmadı")
"""

sftp_text(wallet_py, "/home/azureuser/ovnex/wallet/create_wallet_v2.py", executable=True)

out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:/usr/lib/x86_64-linux-gnu python3 /home/azureuser/ovnex/wallet/create_wallet_v2.py 2>&1", timeout=300)
print(f"\nWallet script çıktısı:\n{out}")

print("\n=== ADIM 6: Wallet dosyası kontrol ===")
wallet_check = run("ls -la /home/azureuser/ovnex/wallet/founder.wallet 2>/dev/null || echo NOT_FOUND")

if "NOT_FOUND" not in wallet_check:
    print("  ✓ Wallet oluştu! wallet-rpc başlatılıyor...")

    # wallet-rpc servisini başlat
    run("sudo systemctl daemon-reload")
    run("sudo systemctl start ovnex-wallet-rpc 2>/dev/null || true")
    time.sleep(8)
    out_svc = run("sudo systemctl is-active ovnex-wallet-rpc 2>/dev/null || echo inactive")
    print(f"  → ovnex-wallet-rpc: {out_svc}")

    if "active" in out_svc:
        time.sleep(5)
        bal = run("""curl -s http://127.0.0.1:28083/json_rpc \
            -H 'Content-Type: application/json' \
            -d '{"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}' 2>/dev/null""")
        print(f"  → Bakiye RPC yanıtı: {bal}")
        if bal:
            try:
                import json as _j
                d = _j.loads(bal)
                total = d.get("result",{}).get("balance",0)
                unlocked = d.get("result",{}).get("unlocked_balance",0)
                print(f"\n  *** KURUCU CÜZDAN BAKİYESİ ***")
                print(f"  Toplam   : {total/1e8:,.4f} OVNX")
                print(f"  Serbest  : {unlocked/1e8:,.4f} OVNX")
            except: pass
else:
    print("  ✗ Wallet dosyası oluşmadı")
    # Fallback: Sadece RPC üzerinden genesis doğrula
    print("\n  === Fallback: Genesis blok doğrulaması ===")
    genesis = run("""curl -s http://127.0.0.1:28081/json_rpc \
        -H 'Content-Type: application/json' \
        -d '{"jsonrpc":"2.0","id":"0","method":"get_block_header_by_height","params":{"height":0}}' 2>/dev/null \
        | python3 -c "import sys,json; d=json.load(sys.stdin); h=d['result']['block_header']; print('Reward:', int(h['reward'])/1e8, 'OVNX')" 2>/dev/null""")
    height = run("curl -s http://127.0.0.1:28081/get_height 2>/dev/null | python3 -c \"import sys,json; d=json.load(sys.stdin); print('Height:', d['height'])\" 2>/dev/null")
    print(f"  Genesis: {genesis}")
    print(f"  Height: {height}")
    # Teorik bakiye hesapla
    print("\n  Teorik bakiye hesabı:")
    theory = run("""python3 -c "
h = 0  # height alacagiz
height_val = int(open('/dev/stdin').read().split(':')[-1].strip())
# Genesis 3M + her blok 92.5 * 0.95 miner + 92.5 * 0.05 dev = 92.5 toplam
# Dev fee %5: 92.5 * 0.05 = 4.625 OVNX/blok
premine = 3000000
dev_per_block = 92.5064 * 0.05
dev_total = dev_per_block * height_val
total_est = premine + dev_total
print(f'Blok sayisi: {height_val}')
print(f'3M Premine + Dev Fee ({dev_per_block:.4f} OVNX/blok * {height_val} blok)')
print(f'Teorik toplam: {total_est:,.2f} OVNX')
" <<< "Height: $(curl -s http://127.0.0.1:28081/get_height | python3 -c 'import sys,json; print(json.load(sys.stdin)[\"height\"])')" 2>/dev/null""")
    print(f"  {theory}")

ssh.close()
print("\nGörev 2 v2 tamamlandı.")
