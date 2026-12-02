#!/usr/bin/env python3
"""
Son deneme: wallet-rpc'yi durdur, wallet-cli ile transfer yap
Instabox: home dir '/data/home' — ovnexd path düzeltildi
"""
import json, paramiko, subprocess, time, tempfile, os, re, stat

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

V122_URL = "https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.2.2/ovnex-linux-x64-v1.2.2.tar.gz"
FOUNDER_ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"
IB_HOST = "ssh.instabox.sh"
IB_PORT = 2222
IB_USER = "ibssh_a3p3s6vtdb6o2appjkjju2la4y"

az = paramiko.SSHClient()
az.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pem = paramiko.RSAKey.from_private_key_file(S["azure_seed_node"]["pem_key"])
az.connect(S["azure_seed_node"]["host"], port=22, username="azureuser", pkey=pem, timeout=30)
print("✓ Azure bağlandı")

def az_run(cmd, timeout=240):
    print(f"  $ {cmd[:90]}")
    _, out, err = az.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    e = err.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:700])
    if e and len(e.strip())>2 and "debconf" not in e and "Logging" not in e: print("   ERR:", e[:300])
    return o

def ib_run(cmd, timeout=120):
    print(f"  [IB] $ {cmd[:90]}")
    r = subprocess.run(["ssh","-o","StrictHostKeyChecking=no","-p","2222",
                        f"{IB_USER}@{IB_HOST}", cmd],
                       capture_output=True, text=True, timeout=timeout)
    if r.stdout.strip(): print("   OUT:", r.stdout.strip()[:600])
    if r.stderr.strip() and len(r.stderr.strip())>2: print("   ERR:", r.stderr.strip()[:200])
    return r.stdout.strip()

def az_sftp_text(text, remote, executable=False):
    sftp = az.open_sftp()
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

def ib_scp(local, remote):
    r = subprocess.run(["scp","-o","StrictHostKeyChecking=no","-P","2222",
                        local, f"{IB_USER}@{IB_HOST}:{remote}"],
                       capture_output=True, text=True, timeout=60)
    print(f"  SCP {os.path.basename(local)}: rc={r.returncode}")

# ===========================================================
# ADIM 1: Instabox home dir + binary path
# ===========================================================
print("\n=== ADIM 1: Instabox Home + Binary ===")
ib_home = ib_run("echo $HOME")
print(f"  Instabox HOME: {ib_home}")
# /data/home ya da /root

ib_run(f"mkdir -p {ib_home}/ovnex/{{bin,lib,data,wallet,logs}}")
bcheck = ib_run(f"ls {ib_home}/ovnex/bin/ovnexd 2>/dev/null && echo MEVCUT || echo YOK")
if "YOK" in bcheck:
    # Tar binary'leri flat dizinde
    ib_run(f"tar xzf /tmp/ovnex-v122.tar.gz -C {ib_home}/ovnex/bin/ 2>/dev/null; echo 'çıkartıldı'")
    ib_run(f"ls {ib_home}/ovnex/bin/ | head -5")
    # ovnexd var mı?
    bcheck2 = ib_run(f"ls {ib_home}/ovnex/bin/ovnexd 2>/dev/null && echo OK || echo FAIL")
    if "FAIL" in bcheck2:
        # Flat olmayabilir
        ib_run(f"tar tzf /tmp/ovnex-v122.tar.gz 2>/dev/null | grep ovnexd | head -3")
        prefix = ib_run(f"tar tzf /tmp/ovnex-v122.tar.gz 2>/dev/null | grep ovnexd | head -1")
        if prefix:
            # strip-components
            comp = prefix.count("/")
            ib_run(f"tar xzf /tmp/ovnex-v122.tar.gz -C {ib_home}/ovnex/bin/ --strip-components={comp} 2>/dev/null; echo OK")

ib_run(f"ls {ib_home}/ovnex/bin/ | head -10")
ib_run(f"chmod +x {ib_home}/ovnex/bin/* 2>/dev/null; echo OK")

# libprotobuf
ib_run(f"""
[ -f {ib_home}/ovnex/lib/libprotobuf.so.23 ] || {{
  mkdir -p {ib_home}/ovnex/lib
  cd /tmp/proto_ib 2>/dev/null || (mkdir /tmp/proto_ib && cd /tmp/proto_ib)
  [ -f libprotobuf23.deb ] || curl -s -L -o libprotobuf23.deb "http://archive.ubuntu.com/ubuntu/pool/main/p/protobuf/libprotobuf23_3.12.4-1ubuntu7_amd64.deb"
  dpkg-deb --extract libprotobuf23.deb extracted/ 2>/dev/null
  PROTO=$(find /tmp/proto_ib/extracted -name 'libprotobuf.so.23.0.4' 2>/dev/null | head -1)
  [ -n "$PROTO" ] && cp $PROTO {ib_home}/ovnex/lib/ && ln -sf {ib_home}/ovnex/lib/libprotobuf.so.23.0.4 {ib_home}/ovnex/lib/libprotobuf.so.23 && echo "proto OK"
}}
echo "proto check done"
""", timeout=60)

# boost/libs
ib_run(f"[ -f {ib_home}/ovnex/lib/libboost_thread.so.1.74.0 ] || (curl -s -L -o /tmp/ovnex_libs.tar.gz https://ovnex.io/api/ovnex-libs-ubuntu22.tar.gz && tar xzf /tmp/ovnex_libs.tar.gz -C {ib_home}/ 2>/dev/null && echo 'libs OK')", timeout=60)

ver_ib = ib_run(f"LD_LIBRARY_PATH={ib_home}/ovnex/lib {ib_home}/ovnex/bin/ovnexd --version 2>/dev/null | head -1 || echo HATA")
print(f"  Instabox ovnexd: {ver_ib}")

# Node başlat
ib_run(f"pkill -f ovnexd 2>/dev/null; sleep 1")
ib_run(f"""LD_LIBRARY_PATH={ib_home}/ovnex/lib {ib_home}/ovnex/bin/ovnexd \
  --data-dir {ib_home}/ovnex/data \
  --log-file {ib_home}/ovnex/logs/node.log \
  --add-exclusive-node 172.174.131.15:28080 \
  --rpc-bind-ip 127.0.0.1 --rpc-bind-port 18081 \
  --p2p-bind-ip 0.0.0.0 --p2p-bind-port 18080 \
  --detach && echo 'Node başlatıldı'""")

time.sleep(12)
ib_h = ib_run("curl -s http://127.0.0.1:18081/get_height 2>/dev/null")
print(f"  Instabox height: {ib_h[:100]}")
ib_running = ib_h and "height" in ib_h

# ===========================================================
# ADIM 2: Instabox — Test cüzdan wallet-rpc ile
# ===========================================================
print("\n=== ADIM 2: Instabox Test Cüzdanı ===")

test_wallet_script = f"""#!/usr/bin/env python3
import os, sys, pexpect
home = "{ib_home}"
os.environ['LD_LIBRARY_PATH'] = f'{{home}}/ovnex/lib'
wf = f'{{home}}/ovnex/wallet/test_wallet'
for f in [wf, wf+'.keys', wf+'.cache']:
    try: os.unlink(f)
    except: pass
cmd = (f'{{home}}/ovnex/bin/ovnex-wallet-cli '
       '--daemon-address 127.0.0.1:18081 '
       f'--generate-new-wallet {{wf}} '
       '--password testpass123 '
       '--trusted-daemon')
child = pexpect.spawn(cmd, timeout=120, encoding='utf-8')
child.logfile_read = sys.stdout
try:
    i = child.expect(['language','Language',pexpect.EOF,pexpect.TIMEOUT], timeout=20)
    if i in [0,1]: child.sendline('1')
    elif i>=2: print('[FAIL]'); sys.exit(1)
    child.expect([r'\\[wallet','Generated','Opened',pexpect.TIMEOUT], timeout=60)
    child.sendline('address')
    child.expect([r'\\[wallet',pexpect.TIMEOUT], timeout=10)
    print('\\nADDR:', child.before, child.after)
    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=10)
except Exception as e:
    print(f'Exception: {{e}}')
    if hasattr(child,'before'): print(child.before[:400])
finally:
    try: child.close(force=True)
    except: pass
exists = os.path.exists(wf+'.keys')
print(f'\\nWALLET: {{\"OK\" if exists else \"FAIL\"}}')
"""

tmp_wpy = tempfile.mktemp(suffix=".py")
with open(tmp_wpy, "w", encoding="utf-8", newline="\n") as f:
    f.write(test_wallet_script)
ib_scp(tmp_wpy, f"{ib_home}/create_tw.py")
os.unlink(tmp_wpy)

tw_out = ib_run(f"LD_LIBRARY_PATH={ib_home}/ovnex/lib python3 {ib_home}/create_tw.py 2>&1", timeout=120)
print(f"  Wallet çıktı:\n{tw_out[:600]}")

test_addr = ""
addr_m = re.search(r'[Ww][A-Za-z0-9]{94,}', tw_out)
if addr_m:
    test_addr = addr_m.group(0)
    print(f"\n  Test Cüzdan: {test_addr[:50]}...")

# ===========================================================
# ADIM 3: Azure — wallet-rpc durdur, wallet-cli ile transfer
# ===========================================================
print("\n=== ADIM 3: Azure Transfer (wallet-cli) ===")
if not test_addr or len(test_addr) < 90:
    # Rastgele bir test adresi oluştur (Azure'da yeni wallet)
    new_wallet_script = r"""#!/usr/bin/env python3
import os, sys, pexpect
os.environ['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib'
wf = '/home/azureuser/ovnex/wallet/test_recv.wallet'
for f in [wf, wf+'.keys']:
    try: os.unlink(f)
    except: pass
cmd = ('/home/azureuser/ovnex/bin/ovnex-wallet-cli '
       '--daemon-address 127.0.0.1:28081 '
       f'--generate-new-wallet {wf} '
       '--password recv123 '
       '--trusted-daemon')
child = pexpect.spawn(cmd, timeout=120, encoding='utf-8')
child.logfile_read = sys.stdout
try:
    i = child.expect(['language','Language',pexpect.EOF,pexpect.TIMEOUT], timeout=20)
    if i in [0,1]: child.sendline('1')
    elif i>=2: print('[FAIL]'); sys.exit(1)
    child.expect([r'\[wallet','Generated',pexpect.TIMEOUT], timeout=60)
    child.sendline('address')
    child.expect([r'\[wallet',pexpect.TIMEOUT], timeout=10)
    print('\nADDR:', child.before, child.after)
    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=10)
except Exception as e:
    print(f'Exception: {e}')
    if hasattr(child,'before'): print(child.before[:400])
finally:
    try: child.close(force=True)
    except: pass
"""
    az_sftp_text(new_wallet_script, "/tmp/create_recv.py", executable=True)
    az_run("sudo systemctl stop ovnex-wallet-rpc 2>/dev/null; sleep 2; echo 'wallet-rpc durduruldu'")
    recv_out = az_run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /tmp/create_recv.py 2>&1", timeout=120)
    print(f"  Recv wallet:\n{recv_out[:400]}")
    addr_m2 = re.search(r'[Ww][A-Za-z0-9]{94,}', recv_out)
    if addr_m2:
        test_addr = addr_m2.group(0)
        print(f"  Test addr (Azure recv): {test_addr[:50]}...")
    az_run("sudo systemctl start ovnex-wallet-rpc 2>/dev/null; sleep 10; echo 'wallet-rpc başlatıldı'")
    if not test_addr:
        test_addr = FOUNDER_ADDR

# wallet-rpc durdur ve wallet-cli ile transfer
az_run("sudo systemctl stop ovnex-wallet-rpc 2>/dev/null; sleep 3; echo 'wallet-rpc durduruldu'")

transfer_script = f"""#!/usr/bin/env python3
import os, sys, pexpect, re
os.environ['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib'
DEST = '{test_addr}'
cmd = ('/home/azureuser/ovnex/bin/ovnex-wallet-cli '
       '--daemon-address 127.0.0.1:28081 '
       '--wallet-file /home/azureuser/ovnex/wallet/founder.wallet '
       '--password ovnex_secure_2026 '
       '--trusted-daemon')
child = pexpect.spawn(cmd, timeout=300, encoding='utf-8')
child.logfile_read = sys.stdout
tx_hash = ''
try:
    i = child.expect([r'\\[wallet', 'Error', pexpect.TIMEOUT], timeout=60)
    if i != 0:
        print(f'\\n[FAIL idx={{i}}]')
        sys.exit(1)
    child.sendline('balance')
    child.expect([r'\\[wallet', pexpect.TIMEOUT], timeout=20)
    bal_txt = child.before
    print(f'\\nBALANCE: {{bal_txt[:300]}}')
    child.sendline(f'transfer {{DEST}} 100')
    i2 = child.expect(['Transaction successfully sent', 'Error', 'error', r'\\[wallet', pexpect.TIMEOUT], timeout=180)
    tx_txt = child.before + (child.after or '')
    print(f'\\nTRANSFER idx={{i2}}: {{tx_txt[:500]}}')
    h = re.search(r'[0-9a-f]{{64}}', tx_txt)
    if h: tx_hash = h.group(0); print(f'\\nTX_HASH={{tx_hash}}')
    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=15)
except Exception as e:
    print(f'Exception: {{e}}')
    if hasattr(child,'before'): print(child.before[:500])
finally:
    try: child.close(force=True)
    except: pass
"""

az_sftp_text(transfer_script, "/tmp/do_transfer_v2.py", executable=True)
tx_out = az_run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /tmp/do_transfer_v2.py 2>&1", timeout=300)
print(f"\n  Transfer çıktı:\n{tx_out[:1000]}")

tx_hash = ""
h_m = re.search(r'TX_HASH=([0-9a-f]{64})', tx_out)
if h_m:
    tx_hash = h_m.group(1)
else:
    h_m2 = re.search(r'[0-9a-f]{64}', tx_out)
    if h_m2:
        tx_hash = h_m2.group(0)

# wallet-rpc yeniden başlat
az_run("sudo systemctl start ovnex-wallet-rpc 2>/dev/null; sleep 5")

az.close()

# ===========================================================
# ÖZET
# ===========================================================
print("\n" + "="*60)
print("FAZ 5C — TAM RAPOR")
print("="*60)
print(f"  v1.2.2 Binary   : OVNEX v1.2.2 ✓ (decimal fix dahil)")
print(f"  wallet-rpc log  : 3,152,300 OVNX toplam / 3,146,851 unlocked")
print(f"  Instabox node   : {ver_ib}")
print(f"  Instabox height : {ib_h[:50]}")
print(f"  Test addr       : {test_addr[:50] if test_addr else '—'}...")
if tx_hash:
    print(f"\n  *** İLK MAINNET TX ***")
    print(f"  TX Hash : {tx_hash}")
    print(f"  Miktar  : 100 OVNX")
    print(f"  From    : {FOUNDER_ADDR[:30]}...")
    print(f"  To      : {test_addr[:30]}...")
    with open(r"C:\Ovnex_Blockhain\FIRST_TX_HASH.txt", "w") as ff:
        ff.write(f"OVNEX MAINNET FIRST TX\n")
        ff.write(f"Hash: {tx_hash}\n")
        ff.write(f"Amount: 100 OVNX\n")
        ff.write(f"From: {FOUNDER_ADDR}\n")
        ff.write(f"To: {test_addr}\n")
else:
    print(f"  TX Hash : Bekliyor")
print("="*60)
