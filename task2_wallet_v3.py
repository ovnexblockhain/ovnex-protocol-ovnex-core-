#!/usr/bin/env python3
"""
Görev 2 v3: libstdc++.so.6 de eski — sistemdeki yeni versiyonu kullan
Sadece /home/azureuser/ovnex/lib'deki EKSİK kütüphaneler kalmalı,
sistem'de bulunanlar için lib dizini devreye girmemeli.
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

print("\n=== ADIM 1: lib dizininden sistem'de olan tüm çakışan kütüphaneleri sil ===")
# Sistem kütüphaneleri lib'deki eski versiyonları eziyor
# Sadece sistemde BULUNMAYAN olanları lib'de bırak
cleanup_script = """
cd /home/azureuser/ovnex/lib
for f in libc.so* libm.so* libpthread* libdl* libstdc++* libgcc_s* libtinfo* libreadline* libssl* libcrypto* libz* liblzma* libresolv* libgssapi* libkrb5* libk5crypto* libkeyutils* libcom_err* libgmp*; do
    [ -f "$f" ] || [ -L "$f" ] && { echo "Siliniyor: $f"; rm -f "$f"; } || true
done
echo "Kalan lib dosyalari:"
ls -la /home/azureuser/ovnex/lib/
"""
run(cleanup_script)

print("\n=== ADIM 2: protobuf.so.23 symlink yenile ===")
run("ln -sf /usr/lib/x86_64-linux-gnu/libprotobuf.so.32 /home/azureuser/ovnex/lib/libprotobuf.so.23")

print("\n=== ADIM 3: ldd ile tam kontrol ===")
out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib ldd /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>&1")
print(f"  ldd output: {out[:500]}")

missing = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib ldd /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>&1 | grep 'not found'")
if not missing.strip():
    print("  ✓ TÜM KÜTÜPHANELER TAMAM")
else:
    print(f"  Eksik: {missing}")
    # Eksik olanları bul ve lib'e kopyala
    for line in missing.strip().splitlines():
        libname = line.strip().split()[0]
        sys_path = run(f"find /usr/lib /lib /usr/local/lib -name '{libname}*' 2>/dev/null | head -1")
        if sys_path and "find" not in sys_path:
            run(f"cp {sys_path} /home/azureuser/ovnex/lib/{libname} 2>/dev/null || true")
            print(f"  Kopyalandı: {sys_path} -> {libname}")

    missing2 = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib ldd /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>&1 | grep 'not found'")
    print(f"  Son durum: {missing2 if missing2 else 'TÜM EKSIKLER GIDERILDI'}")

print("\n=== ADIM 4: Doğrudan test çalıştır ===")
# --help ile test
test_out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib timeout 10 /home/azureuser/ovnex/bin/ovnex-wallet-cli --help 2>&1 | head -5")
print(f"  --help: {test_out[:200]}")

print("\n=== ADIM 5: Pexpect wallet restore ===")
run("pip3 install pexpect --break-system-packages --quiet 2>&1 | tail -1", timeout=60)

wallet_py = """#!/usr/bin/env python3
import os, sys, pexpect

os.environ['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib:' + os.environ.get('LD_LIBRARY_PATH','')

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

child = pexpect.spawn(cmd, timeout=300, encoding='utf-8')
child.logfile_read = sys.stdout

try:
    i = child.expect(['language', 'Language', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
    if i >= 2:
        print(f"\\n[FAIL idx={i}] before:", child.before[:300])
        sys.exit(1)
    child.sendline('1')

    child.expect(['mnemonic','Mnemonic','seed','Seed','Enter your'], timeout=20)
    child.sendline(SEED)

    child.expect(['height','Height','block','scan'], timeout=20)
    child.sendline('0')

    child.expect([r'\\[wallet','Starting refresh','Opened'], timeout=180)
    child.sendline('refresh')
    child.expect(['Refresh done','refresh done',r'\\[wallet'], timeout=180)
    child.sendline('balance')
    child.expect([r'\\[wallet','Balance:'], timeout=30)
    print("\\n=== BALANCE ===")
    print(child.before)
    print(child.after)
    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=15)
except Exception as e:
    print(f"Exception: {e}")
    if hasattr(child,'before'): print(child.before[:500])
finally:
    try: child.close(force=True)
    except: pass

if os.path.exists('/home/azureuser/ovnex/wallet/founder.wallet'):
    print("\\n✓ founder.wallet OLUSTU")
    os.system('ls -lh /home/azureuser/ovnex/wallet/')
else:
    print("\\n✗ founder.wallet olusmadi")
"""

sftp_text(wallet_py, "/home/azureuser/ovnex/wallet/create_wallet_v3.py", executable=True)
out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /home/azureuser/ovnex/wallet/create_wallet_v3.py 2>&1", timeout=300)
print(f"\nWallet çıktısı:\n{out}")

print("\n=== ADIM 6: Sonuç ===")
wcheck = run("ls -la /home/azureuser/ovnex/wallet/founder.wallet 2>/dev/null && echo EXISTS || echo NOT_FOUND")

if "EXISTS" in wcheck:
    print("  ✓ Wallet oluştu! wallet-rpc başlatılıyor...")
    run("sudo systemctl start ovnex-wallet-rpc 2>/dev/null || true")
    time.sleep(10)
    bal = run("""curl -s http://127.0.0.1:28083/json_rpc \
        -H 'Content-Type: application/json' \
        -d '{"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}' 2>/dev/null""")
    print(f"\n  Bakiye RPC: {bal}")
    if bal:
        import json as _j
        try:
            d = _j.loads(bal)
            total = d.get("result",{}).get("balance",0)
            unlocked = d.get("result",{}).get("unlocked_balance",0)
            print(f"\n  *** KURUCU CÜZDAN ***")
            print(f"  Toplam   : {total/1e8:,.4f} OVNX")
            print(f"  Serbest  : {unlocked/1e8:,.4f} OVNX")
        except: pass
else:
    print("  ✗ Wallet dosyası yok")
    # Teorik hesap
    h = run("curl -s http://127.0.0.1:28081/get_height | python3 -c \"import sys,json; print(json.load(sys.stdin)['height'])\" 2>/dev/null")
    try:
        height = int(h.strip())
        premine = 3_000_000
        dev_fee_per_block = 92.5064 * 0.05
        total = premine + dev_fee_per_block * height
        print(f"\n  Teorik bakiye (height={height}):")
        print(f"  3,000,000 OVNX premine + {dev_fee_per_block:.4f} OVNX/blok × {height} blok = {total:,.2f} OVNX")
    except: pass

ssh.close()
