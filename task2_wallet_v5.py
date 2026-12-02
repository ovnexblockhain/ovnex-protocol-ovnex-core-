#!/usr/bin/env python3
"""
Görev 2 v5: Tam expect pattern — tüm promptlara yanıt ver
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
    print(f"  $ {cmd[:90]}")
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

# Eski wallet dosyalarını temizle
run("rm -f /home/azureuser/ovnex/wallet/founder.wallet /home/azureuser/ovnex/wallet/founder.wallet.keys")

wallet_py = """#!/usr/bin/env python3
import os, sys, pexpect, time
os.environ['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib:' + os.environ.get('LD_LIBRARY_PATH','')

SEED = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"
PASS = "ovnex_secure_2026"
TARGET_ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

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

print(f"cmd: {cmd[:70]}...")
child = pexpect.spawn(cmd, timeout=300, encoding='utf-8')
child.logfile_read = sys.stdout

# Tüm beklenebilecek promtları bir loop'ta yönet
prompts = [
    'Specify Electrum seed',   # 0
    'language',                # 1
    'Language',                # 2
    'offset passphrase',       # 3 -> bos enter
    'specific blockchain height', # 4 -> 0
    'optional, default',       # 5 -> 0
    r'\\[wallet',               # 6 -> komut modu
    'Starting refresh',        # 7
    'Opened wallet',           # 8
    'Refresh done',            # 9
    'Error',                   # 10
    pexpect.EOF,               # 11
    pexpect.TIMEOUT            # 12
]

step = 0
wallet_opened = False
balance_output = ""

try:
    while True:
        idx = child.expect(prompts, timeout=180)
        print(f"\\n[STEP {step} -> idx={idx}: {repr(child.after)[:40]}]")
        step += 1

        if idx == 0:  # Seed sor
            child.sendline(SEED)
        elif idx in [1, 2]:  # Dil sec
            child.sendline('1')
        elif idx == 3:  # Offset passphrase -> bos
            child.sendline('')
        elif idx in [4, 5]:  # Restore height
            child.sendline('0')
        elif idx == 6:  # [wallet prompt] -> komut modu
            wallet_opened = True
            if not balance_output:
                # Önce refresh
                child.sendline('refresh')
            else:
                break
        elif idx == 7:  # Starting refresh - bekle
            pass  # devam et
        elif idx == 8:  # Opened wallet
            wallet_opened = True
        elif idx == 9:  # Refresh done
            # Balance al
            child.sendline('balance')
        elif idx == 10:  # Error
            err_txt = child.before + (child.after or "")
            print(f"\\n[ERROR] {err_txt[:300]}")
            if "date format" in err_txt:
                # Height soruda hata, 0 gönder
                child.sendline('0')
            else:
                break
        elif idx in [11, 12]:  # EOF/TIMEOUT
            print(f"\\n[DONE idx={idx}]")
            break

        # Balance çıktısını yakala
        if 'Balance' in (child.before or '') or 'balance' in (child.before or '').lower():
            balance_output = child.before + (child.after or '')
            print(f"\\n=== BALANCE ALINDI ===\\n{balance_output}\\n")
            child.sendline('exit')
            # Çıkışı bekle
            try: child.expect(pexpect.EOF, timeout=15)
            except: pass
            break

        if step > 25:
            print("\\nMAX STEP ASILD! Cikiyor...")
            child.sendline('exit')
            break

except Exception as e:
    print(f"\\nException: {e}")
    if hasattr(child, 'before'): print(child.before[:400])
finally:
    try: child.close(force=True)
    except: pass

# Sonuç
if os.path.exists('/home/azureuser/ovnex/wallet/founder.wallet'):
    print("\\n==> founder.wallet OLUSTU")
    os.system('ls -lh /home/azureuser/ovnex/wallet/founder.wallet*')
    # Adres kontrol
    if balance_output:
        print(f"Balance output: {balance_output[:300]}")
else:
    print("\\n==> founder.wallet OLUSMADI")
"""

sftp_text(wallet_py, "/home/azureuser/ovnex/wallet/create_wallet_v5.py", executable=True)

print("\n=== Wallet restore v5 ===")
out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /home/azureuser/ovnex/wallet/create_wallet_v5.py 2>&1", timeout=350)
print(f"\nTam çıktı:\n{out}")

print("\n=== Wallet sonuç kontrol ===")
wcheck = run("ls -la /home/azureuser/ovnex/wallet/founder.wallet* 2>/dev/null | head -5")

# Üretilen adres doğru mu?
# Eğer farklı adres ürettiyse: seed'in 25.ci kelimesi checksum, 24 kelime gerçek seed
# Mevcut wallet'ın log'unu kontrol et
run("grep -i 'Generated\|address\|view key' /home/azureuser/ovnex/bin/ovnex-wallet-cli.log 2>/dev/null | tail -5")

# wallet-rpc başlat
wexists = run("ls /home/azureuser/ovnex/wallet/founder.wallet 2>/dev/null && echo OK || echo NO")
if "OK" in wexists:
    print("\n  wallet-rpc başlatılıyor...")
    run("sudo systemctl daemon-reload")
    run("sudo systemctl restart ovnex-wallet-rpc 2>/dev/null || true")
    time.sleep(15)
    svc = run("sudo systemctl is-active ovnex-wallet-rpc 2>/dev/null || echo inactive")
    print(f"  → Service: {svc}")
    if "active" in svc and "inactive" not in svc:
        time.sleep(5)
        bal = run("""curl -s http://127.0.0.1:28083/json_rpc \
            -H 'Content-Type: application/json' \
            -d '{"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}' 2>/dev/null""")
        print(f"\n  Bakiye RPC: {bal}")
        if bal:
            import json as _j
            try:
                d = _j.loads(bal)
                total   = d.get("result",{}).get("balance",0)
                unlocked = d.get("result",{}).get("unlocked_balance",0)
                print(f"\n  *** KURUCU CÜZDAN BAKİYESİ ***")
                print(f"  Toplam   : {total/1e8:,.4f} OVNX")
                print(f"  Serbest  : {unlocked/1e8:,.4f} OVNX")
                if total == 0 and unlocked == 0:
                    print("  (Sıfır görünüyorsa: refresh tamamlanmadı veya farklı adres)")
            except Exception as je:
                print(f"  JSON: {je}")
    else:
        # Service log kontrol
        run("journalctl -u ovnex-wallet-rpc --no-pager -n 10 2>/dev/null")

# Teorik bakiye
print("\n=== Teorik Bakiye Hesabı ===")
h = run("curl -s http://127.0.0.1:28081/get_height | python3 -c \"import sys,json; print(json.load(sys.stdin)['height'])\" 2>/dev/null")
try:
    height = int(h.strip())
    premine = 3_000_000
    dev_per_block = 92.5064 * 0.05
    miner_per_block = 92.5064 * 0.95
    dev_total = dev_per_block * height
    total = premine + dev_total
    print(f"  Zincir yüksekliği: {height} blok")
    print(f"  Genesis premine:   3,000,000.0000 OVNX")
    print(f"  Dev fee/blok:      {dev_per_block:.4f} OVNX")
    print(f"  Dev fee toplam:    +{dev_total:,.4f} OVNX ({height} blok)")
    print(f"  TOPLAM TAHMİN:     {total:,.4f} OVNX")
    print(f"  (Miner kazanımları: ~{miner_per_block:.4f} OVNX/blok = ~{miner_per_block*height:,.2f} OVNX toplam)")
except Exception as e:
    print(f"  Height: {h} ({e})")

ssh.close()
print("\nGörev 2 v5 tamamlandı.")
