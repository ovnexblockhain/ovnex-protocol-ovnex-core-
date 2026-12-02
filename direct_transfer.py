#!/usr/bin/env python3
"""
Direct: Azure SSH'da pexpect transfer — adres sabit string olarak gömülü
"""
import paramiko, json, re, time, tempfile, os, stat

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

# Alıcı: Azure'da yeni oluşturulan recv wallet adresi
DEST = "WtTS9vcdtSzBB4YHe17xdkD5w93TPfs2XBvqvpyEex3KHdFLLY64VeGv3AKFxvzDq3fxkVS7G6LmwLQJVLPtqiBKQWQrVLZTQD"
AMOUNT = "100"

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

# Alıcı adresi doğrula
print(f"\n  Alıcı: {DEST}")
print(f"  Uzunluk: {len(DEST)}")

az_run("sudo systemctl stop ovnex-wallet-rpc 2>/dev/null; sleep 2; echo 'Wallet-rpc durduruldu'")

# Script'i yazarken adres hardcoded
transfer_py = f'''#!/usr/bin/env python3
import os, sys, pexpect, re
os.environ["LD_LIBRARY_PATH"] = "/home/azureuser/ovnex/lib"
DEST = "{DEST}"
AMOUNT = "{AMOUNT}"
print(f"Alici: {{DEST[:30]}}... uzunluk={{len(DEST)}}")
cmd = (
    "/home/azureuser/ovnex/bin/ovnex-wallet-cli "
    "--daemon-address 127.0.0.1:28081 "
    "--wallet-file /home/azureuser/ovnex/wallet/founder.wallet "
    "--password ovnex_secure_2026 "
    "--trusted-daemon "
    "--log-level 0"
)
child = pexpect.spawn(cmd, timeout=300, encoding="utf-8")
log_f = open("/tmp/xfer.log", "w")
child.logfile = log_f
tx_hash = ""
try:
    idx = child.expect([r"\\[wallet", "Error", pexpect.TIMEOUT], timeout=60)
    if idx != 0:
        print(f"[FAIL open={{idx}}]", child.before[:200])
        sys.exit(1)
    print("[OK] Wallet acildi")
    child.sendline("refresh")
    child.expect(["Refresh done", "refresh done", r"\\[wallet"], timeout=120)
    print("[OK] Refresh")
    child.sendline(f"transfer {{DEST}} {{AMOUNT}}")
    for step in range(15):
        idx2 = child.expect([
            "successfully sent",   # 0
            "sent in",             # 1
            "Is this okay",        # 2
            "Yes/No",              # 3
            "[Y/n]",               # 4
            "Error",               # 5
            "error",               # 6
            r"\\[wallet",          # 7
            pexpect.TIMEOUT        # 8
        ], timeout=30)
        buf = child.before + (child.after or "")
        print(f"[step={{step}} idx={{idx2}}]: {{buf[:200]}}")
        if idx2 in [0, 1]:
            hashes = re.findall(r"[0-9a-f]{{64}}", buf)
            for h in hashes:
                if h != "0"*64:
                    tx_hash = h
                    break
            if not tx_hash:
                # Devam et — hash sonraki mesajda gelebilir
                extra = child.read_nonblocking(size=2000, timeout=5) if hasattr(child,"read_nonblocking") else ""
                hashes2 = re.findall(r"[0-9a-f]{{64}}", extra)
                for h in hashes2:
                    if h != "0"*64:
                        tx_hash = h
                        break
            break
        elif idx2 in [2, 3, 4]:
            child.sendline("Y")
        elif idx2 in [5, 6]:
            print(f"[ERR]: {{buf[:300]}}")
            break
        elif idx2 == 7:
            print(f"[PROMPT back]: {{buf[:200]}}")
            break
        elif idx2 == 8:
            print("[TIMEOUT]")
            break
    child.sendline("exit")
    child.expect(pexpect.EOF, timeout=15)
except Exception as e:
    print(f"Exception: {{e}}")
    if hasattr(child, "before"): print(child.before[:400])
finally:
    log_f.close()
    try: child.close(force=True)
    except: pass
# Log'dan hash bul
try:
    with open("/tmp/xfer.log") as lf:
        logc = lf.read()
    for h in re.findall(r"[0-9a-f]{{64}}", logc):
        if h != "0"*64:
            tx_hash = h
            break
    print("\\nLOG TAIL:", logc[-600:])
except: pass
print(f"\\nTX_HASH={{tx_hash}}")
'''

sftp_text(transfer_py, "/tmp/direct_transfer.py", executable=True)
print("  Script yüklendi")

out = az_run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib python3 /tmp/direct_transfer.py 2>&1", timeout=360)
print(f"\n  Çıktı:\n{out[:2000]}")

tx_hash = ""
h_m = re.search(r'TX_HASH=([0-9a-f]{64})', out)
if h_m:
    tx_hash = h_m.group(1)
else:
    for h in re.findall(r'[0-9a-f]{64}', out):
        if h != '0'*64:
            tx_hash = h
            break

az_run("sudo systemctl start ovnex-wallet-rpc 2>/dev/null; sleep 5")
az.close()

print("\n" + "="*60)
if tx_hash:
    print("*** İLK MAINNET TRANSFER BAŞARILI! ***")
    print(f"TX Hash : {tx_hash}")
    print(f"Miktar  : 100 OVNX")
    print(f"To      : {DEST[:40]}...")
    with open(r"C:\Ovnex_Blockhain\FIRST_TX_HASH.txt", "w") as ff:
        ff.write(f"OVNEX MAINNET FIRST TX\nHash: {tx_hash}\nAmount: 100 OVNX\nTo: {DEST}\n")
else:
    print("TX Hash: Bekliyor")
    print("Log:", out[-300:])
print("="*60)
