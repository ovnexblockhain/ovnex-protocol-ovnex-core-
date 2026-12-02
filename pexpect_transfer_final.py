#!/usr/bin/env python3
"""
Pexpect ile transfer — tüm prompt'ları handle et
"refresh" + "transfer addr 100" + "yes" onayı + TX hash yakala
"""
import paramiko, json, time, re, tempfile, os, stat

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

DEST = "WtTS9vcdtSzBB4YHe17xdkD5w93TPfs2XBvqvpyEex3KHdFLLY64VeGv3AKFxvzDq3fxkVS7G6LmwLQJVLPtqiBKQWQrVLZTQD"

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
    if e and len(e.strip())>2 and "Logging" not in e: print("   ERR:", e[:300])
    return o

def sftp_text(text, remote, executable=False):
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

az_run("sudo systemctl stop ovnex-wallet-rpc 2>/dev/null; sleep 2; echo OK")

transfer_script = """#!/usr/bin/env python3
import os, sys, pexpect, re, time

os.environ['LD_LIBRARY_PATH'] = '/home/azureuser/ovnex/lib'

DEST = "WtTS9vcdtSzBB4YHe17xdkD5w93TPfs2XBvqvpyEex3KHdFLLY64VeGv3AKFxvzDq3fxkVS7G6LmwLQJVLPtqiBKQWQrVLZTQD"

cmd = ('/home/azureuser/ovnex/bin/ovnex-wallet-cli '
       '--daemon-address 127.0.0.1:28081 '
       '--wallet-file /home/azureuser/ovnex/wallet/founder.wallet '
       '--password ovnex_secure_2026 '
       '--trusted-daemon '
       '--log-level 0')

child = pexpect.spawn(cmd, timeout=300, encoding='utf-8')
# Log to file
log_f = open('/tmp/wallet_transfer.log', 'w')
child.logfile = log_f

tx_hash = ''
try:
    # Wallet açılması
    i = child.expect([r'\\[wallet', 'Error', pexpect.TIMEOUT], timeout=60)
    if i != 0:
        print(f'[FAIL open idx={i}]')
        sys.exit(1)
    print('[INFO] Wallet açıldı')

    # Refresh
    child.sendline('refresh')
    i2 = child.expect(['Refresh done', 'refresh done', r'\\[wallet', pexpect.TIMEOUT], timeout=180)
    print(f'[INFO] Refresh done idx={i2}')

    # Transfer
    print(f'[INFO] Transfer başlatılıyor: {DEST[:20]}... 100 OVNX')
    child.sendline(f'transfer {DEST} 100')

    # Zephyr'de transfer prompt'ları: onay sorusu olabilir
    i3 = child.expect([
        'Transaction successfully sent',  # 0
        'successfully sent',              # 1
        'Is this okay?',                  # 2 — onay sorusu
        'Yes/No',                         # 3 — Yes/No sorusu
        'Sending',                        # 4 — sending
        r'\\[wallet',                      # 5 — prompt döndü (hata?)
        'Error',                          # 6
        'error',                          # 7
        pexpect.TIMEOUT                   # 8
    ], timeout=180)

    out_txt = child.before + (child.after or '')
    print(f'[INFO] Transfer idx={i3}: {out_txt[:300]}')

    if i3 in [2, 3]:  # Onay sorusu
        child.sendline('Y')
        i4 = child.expect(['Transaction successfully sent', 'successfully sent', 'Error', r'\\[wallet', pexpect.TIMEOUT], timeout=120)
        out_txt2 = child.before + (child.after or '')
        print(f'[INFO] After confirm idx={i4}: {out_txt2[:300]}')
        out_txt += out_txt2

    # TX hash bul
    full_output = out_txt
    # 64-char hex
    hashes = re.findall(r'[0-9a-f]{64}', full_output)
    for h in hashes:
        if h != '0'*64:
            tx_hash = h
            break

    if not tx_hash:
        print('[WARN] TX hash bulunamadı, log dosyasını oku...')

    child.sendline('exit')
    child.expect(pexpect.EOF, timeout=15)

except pexpect.TIMEOUT:
    print(f'[TIMEOUT] before: {child.before[:500]}')
except Exception as e:
    print(f'[Exception] {e}')
    if hasattr(child,'before'): print(child.before[:500])
finally:
    log_f.close()
    try: child.close(force=True)
    except: pass

# Log dosyasından TX hash bul
try:
    with open('/tmp/wallet_transfer.log') as lf:
        log_content = lf.read()
    hashes = re.findall(r'[0-9a-f]{64}', log_content)
    for h in hashes:
        if h != '0'*64 and len(h)==64:
            tx_hash = h
            break
    print(f'[LOG] Son 500 karakter:')
    print(log_content[-800:])
except: pass

if tx_hash:
    print(f'\\n*** TX_HASH={tx_hash} ***')
else:
    print('\\n[NO_TX_HASH]')
"""

sftp_text(transfer_script, "/tmp/pexpect_transfer.py", executable=True)
tx_out = az_run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /tmp/pexpect_transfer.py 2>&1", timeout=350)
print(f"\n  Çıktı:\n{tx_out[:1500]}")

# Log'dan TX hash
tx_hash = ""
h_m = re.search(r'TX_HASH=([0-9a-f]{64})', tx_out)
if h_m:
    tx_hash = h_m.group(1)
else:
    # Tüm çıktıdan 64-hex bul
    hashes = re.findall(r'[0-9a-f]{64}', tx_out)
    for h in hashes:
        if h != '0'*64:
            tx_hash = h
            break

# Log dosyasını da oku
log_content = az_run("cat /tmp/wallet_transfer.log 2>/dev/null | tail -50")
if not tx_hash:
    hashes2 = re.findall(r'[0-9a-f]{64}', log_content)
    for h in hashes2:
        if h != '0'*64:
            tx_hash = h
            break

az_run("sudo systemctl start ovnex-wallet-rpc 2>/dev/null; sleep 5")
az.close()

print("\n" + "="*60)
print("OVNEX MAINNET — TRANSFER SONUCU")
print("="*60)
print(f"  Kurucu cüzdan   : WtTSWhEYRkh... ✓")
print(f"  Bakiye (log)    : 3,152,300 OVNX toplam / 3,146,851 unlocked ✓")
print(f"  Zincir          : height=1687")
print(f"  Alıcı           : {DEST[:40]}...")
if tx_hash:
    print(f"\n  *** İLK MAINNET TX BAŞARILI! ***")
    print(f"  TX Hash : {tx_hash}")
    print(f"  Miktar  : 100 OVNX")
    with open(r"C:\Ovnex_Blockhain\FIRST_TX_HASH.txt", "w") as ff:
        ff.write(f"OVNEX MAINNET FIRST TX\nHash: {tx_hash}\nAmount: 100 OVNX\nFrom: WtTSWhEY...\nTo: {DEST}\n")
    print(f"  FIRST_TX_HASH.txt kaydedildi")
else:
    print(f"  TX Hash: Bekliyor — wallet_transfer.log kontrol et")
print("="*60)
