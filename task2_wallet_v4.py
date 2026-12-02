#!/usr/bin/env python3
"""
Görev 2 v4: Ubuntu 22.04 libprotobuf.so.23'ü Docker ile çek
Binary Ubuntu 22.04'te derlendi, orijinal protobuf 3.12 ABI gerekiyor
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

def run(cmd, timeout=180):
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

print("\n=== ADIM 1: Docker ile Ubuntu 22.04 libprotobuf.so.23 çek ===")
docker_check = run("which docker 2>/dev/null || echo NO_DOCKER")
print(f"  Docker: {docker_check}")

if "NO_DOCKER" not in docker_check:
    # Docker ile Ubuntu 22.04 container başlat ve libprotobuf.so.23'ü çıkart
    out = run("""
docker run --rm ubuntu:22.04 bash -c '
apt-get update -qq 2>/dev/null
apt-get install -y libprotobuf23 2>/dev/null
cat /usr/lib/x86_64-linux-gnu/libprotobuf.so.23.0.4
' > /home/azureuser/ovnex/lib/libprotobuf.so.23.0.4 2>/dev/null
echo "Docker cekme: $?"
""", timeout=180)
    print(f"  Docker sonuç: {out[:200]}")

    # Dosya boyutunu kontrol et
    out2 = run("ls -lh /home/azureuser/ovnex/lib/libprotobuf.so.23.0.4 2>/dev/null || echo NOT_FOUND")
    print(f"  Dosya: {out2}")
    if "NOT_FOUND" not in out2:
        run("ln -sf /home/azureuser/ovnex/lib/libprotobuf.so.23.0.4 /home/azureuser/ovnex/lib/libprotobuf.so.23")
        print("  ✓ Symlink kuruldu")
else:
    print("  Docker yok — apt ile Ubuntu 22.04 uyumlu libprotobuf23 indir")
    # Docker yoksa: apt-get ile libprotobuf23 paketini .deb olarak indir ve çıkart
    out = run("""
mkdir -p /tmp/proto_deb
cd /tmp/proto_deb
# Ubuntu 22.04 Jammy'den libprotobuf23 .deb'i indir
wget -q "http://archive.ubuntu.com/ubuntu/pool/main/p/protobuf/libprotobuf23_3.12.4-1ubuntu7_amd64.deb" -O libprotobuf23.deb 2>&1 | tail -3
ls -lh libprotobuf23.deb 2>/dev/null || echo "INDIRME BASARISIZ"
""", timeout=120)
    print(f"  İndirme: {out}")

    out2 = run("""
cd /tmp/proto_deb
# .deb dosyasını çıkart
dpkg-deb --extract libprotobuf23.deb extracted/ 2>/dev/null
find /tmp/proto_deb/extracted -name 'libprotobuf.so*' 2>/dev/null
""")
    print(f"  Çıkartılan: {out2}")

    if "libprotobuf.so" in out2:
        proto_path = out2.strip().split("\n")[0]
        run(f"cp {proto_path} /home/azureuser/ovnex/lib/")
        # Symlink
        fname = os.path.basename(proto_path)
        run(f"ln -sf /home/azureuser/ovnex/lib/{fname} /home/azureuser/ovnex/lib/libprotobuf.so.23 2>/dev/null || mv /home/azureuser/ovnex/lib/{fname} /home/azureuser/ovnex/lib/libprotobuf.so.23")
        print(f"  ✓ {fname} → libprotobuf.so.23")

print("\n=== ADIM 2: Ubuntu 22.04 libstdc++ .deb'i de indir ===")
out = run("""
mkdir -p /tmp/stdcxx_deb
cd /tmp/stdcxx_deb
# Ubuntu 22.04'ten libstdc++6
wget -q "http://archive.ubuntu.com/ubuntu/pool/main/g/gcc-12/libstdc++6_12.3.0-1ubuntu1~22.04_amd64.deb" -O libstdcxx.deb 2>&1 | tail -2
ls -lh libstdcxx.deb
dpkg-deb --extract libstdcxx.deb extracted/ 2>/dev/null
find /tmp/stdcxx_deb/extracted -name 'libstdc++.so*' 2>/dev/null
""", timeout=120)
print(f"  libstdc++: {out}")

if "libstdc++" in out:
    for line in out.strip().splitlines():
        if "libstdc++" in line and "/tmp" in line:
            so_path = line.strip()
            run(f"cp {so_path} /home/azureuser/ovnex/lib/ 2>/dev/null || true")
            fname = os.path.basename(so_path)
            # libstdc++.so.6 olarak da bağla
            if fname != "libstdc++.so.6":
                run(f"ln -sf /home/azureuser/ovnex/lib/{fname} /home/azureuser/ovnex/lib/libstdc++.so.6 2>/dev/null || true")
            print(f"  ✓ {fname}")

print("\n=== ADIM 3: Final ldd kontrol ===")
out_ldd = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib ldd /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>&1 | grep 'not found'")
if not out_ldd.strip():
    print("  ✓ TÜM KÜTÜPHANELER TAMAM")
else:
    print(f"  Eksik: {out_ldd}")

print("\n=== ADIM 4: wallet-cli --help testi ===")
help_out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib timeout 10 /home/azureuser/ovnex/bin/ovnex-wallet-cli --help 2>&1 | head -3")
print(f"  --help: {help_out}")

binary_works = "not found" not in help_out.lower() and "error" not in help_out.lower() and "symbol" not in help_out.lower()

if binary_works:
    print("\n=== ADIM 5: Wallet restore (pexpect) ===")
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
    i = child.expect(['language','Language',pexpect.EOF,pexpect.TIMEOUT], timeout=30)
    if i>=2: print(f"\\n[FAIL] {child.before[:300]}"); sys.exit(1)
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
    print("\\n=== BALANCE ==="); print(child.before); print(child.after)
    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=15)
except Exception as e:
    print(f"Exception: {e}"); print(child.before[:500] if hasattr(child,'before') else "")
finally:
    try: child.close(force=True)
    except: pass
import os as _os
if _os.path.exists('/home/azureuser/ovnex/wallet/founder.wallet'):
    print("\\n✓ founder.wallet OLUSTU")
    _os.system('ls -lh /home/azureuser/ovnex/wallet/')
else:
    print("\\n✗ OLUSTURULAMADI")
"""
    sftp_text(wallet_py, "/home/azureuser/ovnex/wallet/create_wallet_v4.py", executable=True)
    out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /home/azureuser/ovnex/wallet/create_wallet_v4.py 2>&1", timeout=300)
    print(f"\nCikti:\n{out}")

    wcheck = run("ls /home/azureuser/ovnex/wallet/founder.wallet 2>/dev/null && echo EXISTS || echo NOT_FOUND")
    if "EXISTS" in wcheck:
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
                print(f"\n  *** KURUCU CUZDAN BAKİYESİ ***")
                print(f"  Toplam   : {total/1e8:,.4f} OVNX")
                print(f"  Serbest  : {unlocked/1e8:,.4f} OVNX")
            except: pass
else:
    print("\n  Binary hâlâ çalışmıyor — Teorik bakiye hesabı:")
    h = run("curl -s http://127.0.0.1:28081/get_height | python3 -c \"import sys,json; print(json.load(sys.stdin)['height'])\" 2>/dev/null")
    try:
        height = int(h.strip())
        premine = 3_000_000
        dev_per_block = 92.5064 * 0.05
        total = premine + dev_per_block * height
        print(f"  Height={height}: 3,000,000 + {dev_per_block:.4f}×{height} = {total:,.2f} OVNX")
    except: print(f"  Height: {h}")

ssh.close()
print("\nGörev 2 v4 tamamlandı.")
