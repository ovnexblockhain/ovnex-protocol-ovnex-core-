#!/usr/bin/env python3
"""
Görev 2 Final: Binary çalışıyor, pattern düzeltildi
"Specify Electrum seed:" -> doğrudan seed gir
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

# Binary çalışıyor, pexpect pattern güncelle
wallet_py = """#!/usr/bin/env python3
import os, sys, pexpect, time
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

print(f"Baslatiliyor: {cmd[:70]}...")
child = pexpect.spawn(cmd, timeout=300, encoding='utf-8')
child.logfile_read = sys.stdout

try:
    # Bu binary dil sorusu sormadan dogrudan "Specify Electrum seed:" geliyor
    # Fakat dil sorusu da sorabilir — her ikisini de yakala
    idx = child.expect([
        'Specify Electrum seed',   # 0 - Dogrudan seed sor
        'language',                # 1 - Dil sec
        'Language',                # 2 - Dil sec (buyuk)
        pexpect.EOF,               # 3
        pexpect.TIMEOUT            # 4
    ], timeout=30)
    
    print(f"\\n[Adim 1 idx={idx}]")
    
    if idx in [1, 2]:
        # Dil sec -> Ingilizce (1)
        child.sendline('1')
        # Simdi seed sor
        child.expect(['Specify Electrum seed', 'mnemonic', 'seed'], timeout=20)
    elif idx in [3, 4]:
        print(f"HATA: {child.before[:300]}")
        sys.exit(1)
    
    # Seed gir
    print(f"\\nSeed giriliyor...")
    child.sendline(SEED)
    
    # Restore height
    idx2 = child.expect(['height', 'Height', 'scan from', 'block', pexpect.TIMEOUT], timeout=20)
    print(f"\\n[Adim 2 idx={idx2}]")
    child.sendline('0')
    
    # Wallet aciliyor / sync basliyor
    idx3 = child.expect([
        r'\\[wallet',        # Prompt geldi
        'Starting refresh',  
        'Opened wallet',
        'Error',
        pexpect.TIMEOUT
    ], timeout=180)
    print(f"\\n[Adim 3 idx={idx3}]")
    
    if idx3 == 3:
        print("HATA:", child.before[:200])
        sys.exit(1)
    
    # Refresh
    print("\\nRefresh baslatiyor...")
    child.sendline('refresh')
    idx4 = child.expect(['Refresh done', 'refresh done', r'\\[wallet'], timeout=180)
    print(f"\\n[Refresh idx={idx4}]")
    
    # Balance
    print("\\nBalance sorgusu...")
    child.sendline('balance')
    idx5 = child.expect(['Balance:', 'balance:', r'\\[wallet', pexpect.TIMEOUT], timeout=30)
    print(f"\\n[Balance idx={idx5}]")
    bal_before = child.before
    bal_after  = child.after if child.after else ''
    print("\\n=== BALANCE ===")
    print(bal_before)
    print(bal_after)
    
    # Birkaç satir daha oku
    try:
        more = child.read_nonblocking(size=500, timeout=3)
        print(more)
    except: pass
    
    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=15)
    print("\\nWallet kapatildi.")

except pexpect.TIMEOUT as e:
    print(f"\\nTIMEOUT: {child.before[:400]}")
except pexpect.EOF as e:
    print(f"\\nEOF: {child.before[:400]}")
except Exception as e:
    print(f"\\nException: {e}")
    if hasattr(child, 'before'): print(child.before[:400])
finally:
    try: child.close(force=True)
    except: pass

if os.path.exists('/home/azureuser/ovnex/wallet/founder.wallet'):
    print("\\n==> founder.wallet OLUSTU")
    os.system('ls -lh /home/azureuser/ovnex/wallet/')
else:
    print("\\n==> founder.wallet OLUSMADI")
"""

sftp_text(wallet_py, "/home/azureuser/ovnex/wallet/create_wallet_final.py", executable=True)

print("\n=== Wallet restore çalıştırılıyor ===")
out = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /home/azureuser/ovnex/wallet/create_wallet_final.py 2>&1", timeout=350)
print(f"\nTam çıktı:\n{out}")

print("\n=== Wallet dosyası kontrol ===")
wcheck = run("ls -la /home/azureuser/ovnex/wallet/founder.wallet 2>/dev/null && echo EXISTS || echo NOT_FOUND")

if "EXISTS" in wcheck:
    print("  ✓ Wallet oluştu! wallet-rpc başlatılıyor...")
    run("sudo systemctl start ovnex-wallet-rpc 2>/dev/null || true")
    time.sleep(12)
    svc_status = run("sudo systemctl is-active ovnex-wallet-rpc 2>/dev/null || echo inactive")
    print(f"  → ovnex-wallet-rpc: {svc_status}")

    if "active" in svc_status:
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
            except Exception as je:
                print(f"  JSON parse: {je}")
else:
    # Teorik hesap
    print("  ✗ Wallet dosyası oluşmadı")
    h = run("curl -s http://127.0.0.1:28081/get_height | python3 -c \"import sys,json; print(json.load(sys.stdin)['height'])\" 2>/dev/null")
    try:
        height = int(h.strip())
        premine = 3_000_000
        dev_per_block = 92.5064 * 0.05
        total = premine + dev_per_block * height
        print(f"\n  Teorik Bakiye (height={height}):")
        print(f"  3,000,000 OVNX premine + {dev_per_block:.4f} OVNX/blok × {height} = {total:,.2f} OVNX")
    except: pass

ssh.close()
print("\nGörev 2 Final tamamlandı.")
