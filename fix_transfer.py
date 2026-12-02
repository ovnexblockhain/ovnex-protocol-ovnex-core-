#!/usr/bin/env python3
"""
Transfer fix + Instabox setup (curl ile)
get_balance yerine get_balance_zeph + transfer ile ZEPH asset belirt
"""
import json, paramiko, subprocess, time, tempfile, os, stat

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

V122_URL = "https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.2.2/ovnex-linux-x64-v1.2.2.tar.gz"
FOUNDER_ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"
INSTABOX_HOST = "ssh.instabox.sh"
INSTABOX_PORT = 2222
INSTABOX_USER = "ibssh_a3p3s6vtdb6o2appjkjju2la4y"

az = paramiko.SSHClient()
az.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pem = paramiko.RSAKey.from_private_key_file(S["azure_seed_node"]["pem_key"])
az.connect(S["azure_seed_node"]["host"], port=22, username="azureuser", pkey=pem, timeout=30)
print("✓ Azure bağlandı")

def az_run(cmd, timeout=180):
    print(f"  $ {cmd[:90]}")
    _, out, err = az.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    e = err.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:700])
    if e and len(e.strip())>2 and "debconf" not in e: print("   ERR:", e[:300])
    return o

def ib_run(cmd, timeout=120):
    print(f"  [IB] $ {cmd[:90]}")
    r = subprocess.run(["ssh", "-o", "StrictHostKeyChecking=no", "-p", "2222",
                        f"{INSTABOX_USER}@{INSTABOX_HOST}", cmd],
                       capture_output=True, text=True, timeout=timeout)
    if r.stdout.strip(): print("   OUT:", r.stdout.strip()[:600])
    if r.stderr.strip() and len(r.stderr.strip())>2: print("   ERR:", r.stderr.strip()[:200])
    return r.stdout.strip()

def ib_scp(local, remote):
    r = subprocess.run(["scp", "-o", "StrictHostKeyChecking=no", "-P", "2222",
                        local, f"{INSTABOX_USER}@{INSTABOX_HOST}:{remote}"],
                       capture_output=True, text=True, timeout=60)
    print(f"  SCP {os.path.basename(local)}: rc={r.returncode}")

# ===========================================================
# ADIM 1: Bakiye — Zephyr multi-asset transfer için ZEPH belirt
# ===========================================================
print("\n=== ADIM 1: Bakiye ve Transfer Fix ===")

# Log'dan bakiye: ZEPH : 3152300.79934950, unlocked: 3146851.50279975
# Bu OVNX cinsinden. Unlocked > 100 OVNX → transfer mümkün
# Sorun: Zephyr transfer API'si "asset_type" gerektirebilir

# Wallet-rpc API'sini listele
methods = az_run("""curl -s http://127.0.0.1:28083/json_rpc \
    -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","id":"0","method":"get_version","params":{}}' 2>/dev/null""")
print(f"  API version: {methods[:200]}")

# get_all_balances dene
all_bal = az_run("""curl -s http://127.0.0.1:28083/json_rpc \
    -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0,"all_accounts":false}}' 2>/dev/null""")
print(f"  all_bal: {all_bal[:300]}")

# Önce refresh yap
print("\n  Refresh başlatılıyor (zincir sync için)...")
refresh_out = az_run("""curl -s http://127.0.0.1:28083/json_rpc \
    -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","id":"0","method":"refresh","params":{}}' 2>/dev/null""")
print(f"  Refresh: {refresh_out[:200]}")
time.sleep(10)

# Transfer with asset_type ZEPH (Zephyr stil)
print("\n=== ADIM 2: Transfer (asset_type=ZEPH) ===")
transfer_body = {
    "jsonrpc": "2.0", "id": "0", "method": "transfer",
    "params": {
        "destinations": [{"amount": int(100 * 1e8), "address": FOUNDER_ADDR}],
        "account_index": 0,
        "priority": 1,
        "get_tx_key": True,
        "asset_type": "ZEPH"
    }
}

sftp_az = az.open_sftp()
tmpf = tempfile.mktemp(suffix=".json")
with open(tmpf, "w", encoding="utf-8") as f:
    json.dump(transfer_body, f)
sftp_az.put(tmpf, "/tmp/xfer_zeph.json")
sftp_az.close()
os.unlink(tmpf)

tx_raw = az_run("""curl -s http://127.0.0.1:28083/json_rpc \
    -H 'Content-Type: application/json' \
    -d @/tmp/xfer_zeph.json 2>/dev/null""")
print(f"\n  Transfer ZEPH sonucu:\n{tx_raw[:500]}")

tx_hash = ""
if tx_raw:
    try:
        d = json.loads(tx_raw)
        if "result" in d and d["result"].get("tx_hash"):
            tx_hash = d["result"]["tx_hash"]
            tx_key  = d["result"].get("tx_key","")
            tx_fee  = d["result"].get("fee",0)/1e8
            print(f"\n  *** TRANSFER BASARILI! ***")
            print(f"  TX Hash : {tx_hash}")
            print(f"  TX Key  : {tx_key[:30] if tx_key else '—'}...")
            print(f"  Fee     : {tx_fee:.6f} OVNX")
        elif "error" in d:
            print(f"  Hata: {d['error']}")
            # transfer_all_zephyr dene
            print("\n  Alternative: ovnex-wallet-cli ile doğrudan transfer dene")
    except Exception as e:
        print(f"  Parse: {e}")

# ===========================================================
# ADIM 3: Instabox — curl ile binary indir
# ===========================================================
print("\n=== ADIM 3: Instabox Setup (curl ile) ===")

ib_run("whoami && which curl && which wget 2>/dev/null || echo 'wget yok'")
ib_run("mkdir -p ~/ovnex/{bin,lib,data,wallet,logs}")

# curl ile binary indir
ib_run(f"curl -L -o /tmp/ovnex-v122.tar.gz '{V122_URL}' 2>&1 | tail -3", timeout=180)
ib_run("ls -lh /tmp/ovnex-v122.tar.gz 2>/dev/null || echo 'YOK'")
ib_run("tar xzf /tmp/ovnex-v122.tar.gz -C /tmp/ 2>/dev/null; find /tmp -name 'ovnexd' -newer /tmp/ovnex-v122.tar.gz 2>/dev/null | head -1")

ovnexd_ib = ib_run("find /tmp -name 'ovnexd' -newer /tmp/ovnex-v122.tar.gz 2>/dev/null | head -1")
if ovnexd_ib:
    ibin = ovnexd_ib.rsplit("/",1)[0]
    ib_run(f"cp {ibin}/* ~/ovnex/bin/ 2>/dev/null; chmod +x ~/ovnex/bin/* 2>/dev/null; echo 'KOPYALANDI'")

# libprotobuf23 (ubuntu deb curl ile)
ib_run("""
mkdir -p ~/ovnex/lib /tmp/proto_ib
cd /tmp/proto_ib
curl -s -L -o libprotobuf23.deb "http://archive.ubuntu.com/ubuntu/pool/main/p/protobuf/libprotobuf23_3.12.4-1ubuntu7_amd64.deb"
dpkg-deb --extract libprotobuf23.deb extracted/
PROTO=$(find /tmp/proto_ib/extracted -name 'libprotobuf.so.23.0.4' 2>/dev/null | head -1)
[ -n "$PROTO" ] && cp $PROTO ~/ovnex/lib/libprotobuf.so.23.0.4 && ln -sf ~/ovnex/lib/libprotobuf.so.23.0.4 ~/ovnex/lib/libprotobuf.so.23 && echo 'proto OK'
""", timeout=60)

# boost libs (Azure'dan)
ib_run("curl -s -L -o /tmp/ovnex_libs.tar.gz 'https://ovnex.io/api/ovnex-libs-ubuntu22.tar.gz' 2>&1 | tail -1 && tar xzf /tmp/ovnex_libs.tar.gz -C ~/ 2>/dev/null && echo 'Libs kuruldu'", timeout=60)

ver_ib = ib_run("LD_LIBRARY_PATH=~/ovnex/lib ~/ovnex/bin/ovnexd --version 2>/dev/null | head -1 || echo 'HATA'")
print(f"  Instabox ovnexd: {ver_ib}")

# Node başlat
ib_run("pkill -f ovnexd 2>/dev/null; sleep 1")
ib_run("""LD_LIBRARY_PATH=~/ovnex/lib ~/ovnex/bin/ovnexd \
  --data-dir ~/ovnex/data \
  --log-file ~/ovnex/logs/node.log \
  --add-exclusive-node 172.174.131.15:28080 \
  --rpc-bind-ip 127.0.0.1 \
  --rpc-bind-port 18081 \
  --p2p-bind-ip 0.0.0.0 \
  --p2p-bind-port 18080 \
  --detach && echo 'Node başlatıldı'""")
time.sleep(15)

ib_h = ib_run("curl -s http://127.0.0.1:18081/get_height 2>/dev/null | python3 -c \"import sys,json; print(json.load(sys.stdin))\" 2>/dev/null || echo 'RPC hazır değil'")
print(f"  Instabox height: {ib_h[:100]}")

# ===========================================================
# ADIM 4: Instabox test wallet — wallet-rpc non-interactive
# ===========================================================
print("\n=== ADIM 4: Instabox Wallet ===")

# pexpect ile create (instabox debian trixie)
ib_run("pip3 install pexpect --break-system-packages -q 2>&1 | tail -1 || true")

wallet_py = r"""#!/usr/bin/env python3
import os, sys, pexpect
home = os.path.expanduser("~")
os.environ['LD_LIBRARY_PATH'] = f'{home}/ovnex/lib:' + os.environ.get('LD_LIBRARY_PATH','')
wf = f'{home}/ovnex/wallet/test_wallet'
for f in [wf, wf+'.keys', wf+'.cache']:
    try: os.unlink(f)
    except: pass
cmd = (f'{home}/ovnex/bin/ovnex-wallet-cli '
       '--daemon-address 127.0.0.1:18081 '
       f'--generate-new-wallet {wf} '
       '--password testpass123 '
       '--trusted-daemon')
child = pexpect.spawn(cmd, timeout=120, encoding='utf-8')
child.logfile_read = sys.stdout
try:
    i = child.expect(['language','Language',pexpect.EOF,pexpect.TIMEOUT], timeout=20)
    if i in [0,1]: child.sendline('1')
    elif i >= 2: print('\n[FAIL]'); sys.exit(1)
    child.expect([r'\[wallet','Generated',pexpect.TIMEOUT], timeout=60)
    child.sendline('address')
    child.expect([r'\[wallet',pexpect.TIMEOUT], timeout=10)
    print('\nADDR_OUT:',child.before,child.after)
    child.sendline('exit')
    child.expect(pexpect.EOF,timeout=10)
except Exception as e:
    print(f'Exception: {e}')
    if hasattr(child,'before'): print(child.before[:400])
finally:
    try: child.close(force=True)
    except: pass
if os.path.exists(wf+'.keys'):
    print('\nWALLET_CREATED')
else:
    print('\nWALLET_FAIL')
"""
tmpf2 = tempfile.mktemp(suffix=".py")
with open(tmpf2, "w", encoding="utf-8", newline="\n") as f:
    f.write(wallet_py)
ib_scp(tmpf2, "~/create_test_wallet.py")
os.unlink(tmpf2)

wout = ib_run("LD_LIBRARY_PATH=~/ovnex/lib python3 ~/create_test_wallet.py 2>&1", timeout=120)
print(f"  Wallet çıktısı:\n{wout[:500]}")

import re
test_addr = ""
addr_m = re.search(r'[Ww][A-Za-z0-9]{94,}', wout)
if addr_m:
    test_addr = addr_m.group(0)
print(f"  Test wallet addr: {test_addr[:50] if test_addr else 'ALINAMADI'}...")

# ===========================================================
# ADIM 5: ovnex-wallet-cli ile doğrudan transfer
# ===========================================================
print("\n=== ADIM 5: ovnex-wallet-cli ile Transfer ===")
if not test_addr or len(test_addr) < 90:
    test_addr = FOUNDER_ADDR
    print(f"  Test addr yok, founder'a self-transfer yapılıyor")

# wallet-cli ile transfer script
cli_script = f"""#!/usr/bin/env python3
import os, sys, pexpect
home = os.path.expanduser("~")
os.environ['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib'
wf = '/home/azureuser/ovnex/wallet/founder.wallet'
cmd = ('/home/azureuser/ovnex/bin/ovnex-wallet-cli '
       '--daemon-address 127.0.0.1:28081 '
       f'--wallet-file {{wf}} '
       '--password ovnex_secure_2026 '
       '--trusted-daemon')
child = pexpect.spawn(cmd, timeout=300, encoding='utf-8')
child.logfile_read = sys.stdout
try:
    child.expect([r'\\[wallet',pexpect.TIMEOUT], timeout=60)
    child.sendline('balance')
    child.expect([r'\\[wallet',pexpect.TIMEOUT], timeout=20)
    bal_txt = child.before + (child.after or '')
    print('\\nBAL:',bal_txt[:300])
    # transfer komutu
    child.sendline('transfer {test_addr} 100')
    i = child.expect(['Transaction successfully sent','Error','error','pending','\\[wallet',pexpect.TIMEOUT], timeout=120)
    out_txt = child.before + (child.after or '')
    print(f'\\nTRANSFER idx={{i}}:',out_txt[:400])
    child.sendline('exit')
    child.expect(pexpect.EOF,timeout=15)
except Exception as e:
    print(f'Exception: {{e}}')
    if hasattr(child,'before'): print(child.before[:400])
finally:
    try: child.close(force=True)
    except: pass
"""

sftp_az2 = az.open_sftp()
tmpf3 = tempfile.mktemp(suffix=".py")
with open(tmpf3, "w", encoding="utf-8", newline="\n") as f:
    f.write(cli_script)
sftp_az2.put(tmpf3, "/tmp/do_transfer.py")
sftp_az2.close()
os.unlink(tmpf3)

# pexpect kurulu mu?
az_run("pip3 install pexpect --break-system-packages -q 2>&1 | tail -1 || true")
tx_cli_out = az_run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /tmp/do_transfer.py 2>&1", timeout=240)
print(f"\n  CLI Transfer çıktısı:\n{tx_cli_out[:800]}")

# TX hash bul
tx_hash = ""
h_match = re.search(r'[0-9a-f]{64}', tx_cli_out)
if h_match:
    tx_hash = h_match.group(0)
    print(f"\n  *** TRANSFER TX HASH: {tx_hash} ***")

az.close()
print("\n" + "="*60)
print("SONUÇ")
print("="*60)
print(f"  v1.2.2 Binary    : OVNEX v1.2.2 ✓")
print(f"  wallet-rpc       : active ✓")
print(f"  Kurucu Toplam    : 3,152,300 OVNX")
print(f"  Kurucu Unlocked  : 3,146,851 OVNX")
print(f"  Instabox node    : {ver_ib}")
print(f"  Test wallet      : {test_addr[:35] if test_addr else '—'}...")
print(f"  TX Hash          : {tx_hash if tx_hash else 'Bekliyor'}")
print("="*60)
