#!/usr/bin/env python3
"""
Azure: v1.2.2 binary doğru kur + wallet-rpc başlat + bakiye al
"""
import json, paramiko, time, tempfile, os, stat

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

V122_URL = "https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.2.2/ovnex-linux-x64-v1.2.2.tar.gz"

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
    if e and len(e.strip())>2 and "debconf" not in e: print("   ERR:", e[:300])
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

print("\n=== ADIM 1: v1.2.2 tar içeriğini incele ===")
run("sudo systemctl stop ovnex-node1 ovnex-node2 ovnex-wallet-rpc 2>/dev/null; sleep 2")

# İndir ve içeriği gör
run(f"wget -q '{V122_URL}' -O /tmp/ovnex-v122.tar.gz 2>&1 | tail -1 || echo 'İNDİRİLDİ'", timeout=180)
run("ls -lh /tmp/ovnex-v122.tar.gz 2>/dev/null")

# Tar içeriğini listele
tar_list = run("tar tzf /tmp/ovnex-v122.tar.gz 2>/dev/null | grep 'bin/ovnexd\\|bin/ovnex-wallet' | head -10")
print(f"  Tar içeriği: {tar_list}")

print("\n=== ADIM 2: Binary'leri çıkart ve kur ===")
run("rm -rf /tmp/ovnex_v122_extract && mkdir /tmp/ovnex_v122_extract")
run("tar xzf /tmp/ovnex-v122.tar.gz -C /tmp/ovnex_v122_extract 2>/dev/null; echo 'Çıkartıldı'")
ovnexd_path = run("find /tmp/ovnex_v122_extract -name 'ovnexd' 2>/dev/null | head -1")
print(f"  ovnexd: {ovnexd_path}")

if ovnexd_path:
    bin_dir = ovnexd_path.rsplit("/", 1)[0]
    run(f"cp {bin_dir}/ovnexd /home/azureuser/ovnex/bin/ovnexd && chmod +x /home/azureuser/ovnex/bin/ovnexd")
    run(f"cp {bin_dir}/ovnex-wallet-cli /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>/dev/null && chmod +x /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>/dev/null || true")
    run(f"cp {bin_dir}/ovnex-wallet-rpc /home/azureuser/ovnex/bin/ovnex-wallet-rpc 2>/dev/null && chmod +x /home/azureuser/ovnex/bin/ovnex-wallet-rpc 2>/dev/null || true")
    ver = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib /home/azureuser/ovnex/bin/ovnexd --version 2>/dev/null | head -1")
    print(f"  ✓ ovnexd version: {ver}")
    # wallet-rpc test
    rpc_ver = run("LD_LIBRARY_PATH=/home/azureuser/ovnex/lib /home/azureuser/ovnex/bin/ovnex-wallet-rpc --version 2>/dev/null | head -1")
    print(f"  ✓ wallet-rpc version: {rpc_ver}")
else:
    print("  ✗ ovnexd bulunamadı! Tar yapısını kontrol et:")
    run("find /tmp/ovnex_v122_extract -type f -name '*.sh' -o -name 'ovnex*' 2>/dev/null | head -10")

print("\n=== ADIM 3: Servisleri başlat ===")
run("sudo systemctl start ovnex-node1 ovnex-node2; sleep 5")
h = run("curl -s http://127.0.0.1:28081/get_height 2>/dev/null | python3 -c \"import sys,json; print(json.load(sys.stdin).get('height','?'))\" 2>/dev/null")
print(f"  Zincir yüksekliği: {h}")

print("\n=== ADIM 4: wallet-rpc başlat ===")
rpc_svc = """[Unit]
Description=OVNEX Founder Wallet RPC v1.2.2
After=ovnex-node1.service
Wants=ovnex-node1.service

[Service]
User=azureuser
Environment=LD_LIBRARY_PATH=/home/azureuser/ovnex/lib
ExecStartPre=/bin/sleep 8
ExecStart=/home/azureuser/ovnex/bin/ovnex-wallet-rpc \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --rpc-bind-port 28083 \
  --rpc-bind-ip 127.0.0.1 \
  --daemon-address 127.0.0.1:28081 \
  --trusted-daemon \
  --disable-rpc-login \
  --log-level 1
Restart=on-failure
RestartSec=15

[Install]
WantedBy=multi-user.target
"""
sftp_text(rpc_svc, "/tmp/wallet_rpc.service")
run("sudo cp /tmp/wallet_rpc.service /etc/systemd/system/ovnex-wallet-rpc.service")
run("sudo systemctl daemon-reload")
run("sudo systemctl restart ovnex-wallet-rpc")
print("  Wallet-rpc başlatıldı, 20 saniye bekleniyor...")
time.sleep(20)

svc = run("sudo systemctl is-active ovnex-wallet-rpc 2>/dev/null")
print(f"  wallet-rpc: {svc}")
log = run("journalctl -u ovnex-wallet-rpc --no-pager -n 8 2>/dev/null")
print(f"  Log:\n{log}")

print("\n=== ADIM 5: Bakiye al ===")
time.sleep(5)
for attempt in range(5):
    bal_raw = run("""curl -s http://127.0.0.1:28083/json_rpc \
        -H 'Content-Type: application/json' \
        -d '{"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}' 2>/dev/null""")
    if bal_raw and "result" in bal_raw:
        break
    print(f"  RPC henüz hazır değil ({attempt+1}/5), 10s bekle...")
    time.sleep(10)

print(f"\n  Bakiye RPC:\n{bal_raw[:400]}")
if bal_raw:
    try:
        d = json.loads(bal_raw)
        if "result" in d:
            total   = d["result"].get("balance",0)/1e8
            unlocked = d["result"].get("unlocked_balance",0)/1e8
            print(f"\n  *** KURUCU CÜZDAN BAKİYESİ ***")
            print(f"  Toplam   : {total:,.4f} OVNX")
            print(f"  Serbest  : {unlocked:,.4f} OVNX")
        elif "error" in d:
            print(f"  RPC Error: {d['error']}")
    except Exception as e:
        print(f"  Parse: {e}")

# Adres doğrula
addr_raw = run("""curl -s http://127.0.0.1:28083/json_rpc \
    -H 'Content-Type: application/json' \
    -d '{"jsonrpc":"2.0","id":"0","method":"get_address","params":{"account_index":0}}' 2>/dev/null""")
if addr_raw:
    try:
        a = json.loads(addr_raw).get("result",{}).get("address","")
        print(f"  Adres: {a[:40]}... {'✓ DOGRU' if a.startswith('WtTSWhEY') else '✗ FARKLI'}")
    except: pass

ssh.close()
print("\nAzure deploy tamamlandı.")
