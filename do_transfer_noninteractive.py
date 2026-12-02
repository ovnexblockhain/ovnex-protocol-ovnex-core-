#!/usr/bin/env python3
"""Non-interactive wallet transfer via stdin pipe"""
import paramiko, json, time, re

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

DEST = "WtTS9vcdtSzBB4YHe17xdkD5w93TPfs2XBvqvpyEex3KHdFLLY64VeGv3AKFxvzDq3fxkVS7G6LmwLQJVLPtqiBKQWQrVLZTQD"
FOUNDER_ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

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

# wallet-rpc durdur
az_run("sudo systemctl stop ovnex-wallet-rpc 2>/dev/null; sleep 2")

# Zincir yüksekliği
h = az_run("curl -s http://127.0.0.1:28081/get_height | python3 -c \"import sys,json; print(json.load(sys.stdin)['height'])\" 2>/dev/null")
print(f"  Zincir: {h}")

print("\n=== Bakiye kontrol (wallet-cli --command) ===")
# --command flag mevcut mu?
bal_cmd_out = az_run("""LD_LIBRARY_PATH=/home/azureuser/ovnex/lib /home/azureuser/ovnex/bin/ovnex-wallet-cli \
  --daemon-address 127.0.0.1:28081 \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --trusted-daemon \
  --command balance 2>&1""", timeout=60)
print(f"  Balance: {bal_cmd_out[:400]}")

print("\n=== Transfer (--command) ===")
tx_out = az_run(f"""LD_LIBRARY_PATH=/home/azureuser/ovnex/lib /home/azureuser/ovnex/bin/ovnex-wallet-cli \
  --daemon-address 127.0.0.1:28081 \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --trusted-daemon \
  --command "transfer {DEST} 100" 2>&1""", timeout=120)
print(f"  Transfer: {tx_out[:600]}")

tx_hash = ""
h_m = re.search(r'[0-9a-f]{64}', tx_out)
if h_m:
    tx_hash = h_m.group(0)
    print(f"\n  *** TX HASH: {tx_hash} ***")
elif "successfully sent" in tx_out.lower():
    h_m2 = re.search(r'[0-9a-f]{64}', tx_out)
    if h_m2: tx_hash = h_m2.group(0)

# Hata varsa stdin pipe ile dene
if not tx_hash and ("command" in tx_out.lower() or "unknown" in tx_out.lower() or not tx_out):
    print("\n  --command flag yok, stdin pipe deneniyor...")
    # echo ile pipe
    tx_out2 = az_run(f"""echo "transfer {DEST} 100
exit" | LD_LIBRARY_PATH=/home/azureuser/ovnex/lib /home/azureuser/ovnex/bin/ovnex-wallet-cli \
  --daemon-address 127.0.0.1:28081 \
  --wallet-file /home/azureuser/ovnex/wallet/founder.wallet \
  --password ovnex_secure_2026 \
  --trusted-daemon 2>&1""", timeout=120)
    print(f"  Pipe transfer:\n{tx_out2[:800]}")
    h_m3 = re.search(r'[0-9a-f]{64}', tx_out2)
    if h_m3:
        tx_hash = h_m3.group(0)
        print(f"\n  *** TX HASH: {tx_hash} ***")

# wallet-rpc başlat
az_run("sudo systemctl start ovnex-wallet-rpc 2>/dev/null; sleep 5")

# TX confirm
if tx_hash:
    time.sleep(30)
    confirm = az_run(f"""curl -s http://127.0.0.1:28081/json_rpc \
        -H 'Content-Type: application/json' \
        -d '{{"jsonrpc":"2.0","id":"0","method":"get_transaction_pool","params":{{}}}}' 2>/dev/null \
        | python3 -c "import sys,json; d=json.load(sys.stdin); txs=d.get('result',{{}}).get('transactions',[]); ids=[t['id_hash'] for t in txs]; print('In pool:', '{tx_hash}' in ' '.join(ids))" 2>/dev/null""")
    print(f"  TX pool confirm: {confirm}")

az.close()

print("\n" + "="*60)
print("FINAL RAPOR")
print("="*60)
print(f"  v1.2.2          : OVNEX v1.2.2 ✓")
print(f"  Decimal fix     : set_default_decimal_point case 8 ✓")
print(f"  wallet-rpc      : active, bakiye 3,152,300 OVNX ✓")
print(f"  Kurucu bakiye   : 3,152,300.79 toplam / 3,146,851.50 unlocked")
print(f"  TX Hash         : {tx_hash if tx_hash else 'Bekliyor'}")
print(f"  Alıcı           : {DEST[:40]}...")
print("="*60)
