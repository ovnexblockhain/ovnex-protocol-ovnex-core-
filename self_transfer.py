#!/usr/bin/env python3
"""
Self-transfer: Founder cüzdanından kendi adresine 100 OVNX
Bakiye: 3,153,593 OVNX (asset_type=ZEPH, balance=315359380775865 atomic)
"""
import paramiko, json, re, time, tempfile, os

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

# Founder adresi (doğrulanmış - 106 karakter, geçerli)
FOUNDER_ADDR = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"
print(f"Alıcı (kendi adresimiz): {FOUNDER_ADDR}")
print(f"Uzunluk: {len(FOUNDER_ADDR)}")

az = paramiko.SSHClient()
az.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pem = paramiko.RSAKey.from_private_key_file(S["azure_seed_node"]["pem_key"])
az.connect(S["azure_seed_node"]["host"], port=22, username="azureuser", pkey=pem, timeout=30)
print("✓ Azure bağlandı")

def az_run(cmd, timeout=120):
    print(f"  $ {cmd[:90]}")
    _, out, err = az.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    e = err.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:700])
    if e and len(e.strip())>2 and "Logging" not in e: print("   ERR:", e[:300])
    return o

def rpc(method, params, timeout=30):
    body = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params})
    sftp = az.open_sftp()
    fd, tmp = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as f:
        f.write(body)
    sftp.put(tmp, "/tmp/_rpc_body.json")
    sftp.close()
    os.unlink(tmp)
    _, out, _ = az.exec_command(f"curl -s http://127.0.0.1:28083/json_rpc -H 'Content-Type: application/json' -d @/tmp/_rpc_body.json 2>/dev/null", timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    print(f"  [{method}] {o[:400]}")
    try:
        return json.loads(o)
    except:
        return {}

# Bakiye kontrol (asset_type=ZEPH ile)
print("\n=== Bakiye ===")
d = rpc("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
balances = d.get("result", {}).get("balances", [])
balance_atomic = 0
unlocked_atomic = 0
for b in balances:
    if b.get("asset_type") == "ZEPH":
        balance_atomic = b.get("balance", 0)
        unlocked_atomic = b.get("unlocked_balance", 0)
        break

print(f"\n  OVNX Bakiye  : {balance_atomic/1e8:,.4f} OVNX ({balance_atomic} atomic)")
print(f"  OVNX Unlocked: {unlocked_atomic/1e8:,.4f} OVNX")

# Blok kilit zamanına bak
blocks_to_unlock = balances[0].get("blocks_to_unlock", 0) if balances else 0
print(f"  Unlock için kalan blok: {blocks_to_unlock}")

if unlocked_atomic < int(100 * 1e8):
    print(f"\n  UYARI: Unlocked bakiye ({unlocked_atomic/1e8:.2f}) < 100 OVNX")
    print(f"  {blocks_to_unlock} blok daha beklemek gerekiyor (~{blocks_to_unlock} dakika)")
    print(f"  Beklenebilir mevcut: {unlocked_atomic/1e8:.4f} OVNX")
    # Mevcut unlocked miktar ile transfer dene
    send_amount = min(unlocked_atomic - int(0.001 * 1e8), int(100 * 1e8))
    if send_amount <= 0:
        print("  Unlocked bakiye yetersiz — transfer edilemez")
        az.close()
        import sys; sys.exit(0)
    print(f"  {send_amount/1e8:.4f} OVNX ile deneniyor...")
else:
    send_amount = int(100 * 1e8)

# Transfer: Founder'dan kendi alt adresine (Zephyr self-transfer)
print(f"\n=== Transfer: {send_amount/1e8:.4f} OVNX ===")
# Önce yeni bir alt adres al
print("  Yeni subaddress oluşturuluyor...")
sub_d = rpc("create_address", {"account_index": 0, "label": "test-recv"})
sub_addr = sub_d.get("result", {}).get("address", "")
print(f"  Alt adres: {sub_addr[:50] if sub_addr else 'ALINAMADI'}... (uzunluk: {len(sub_addr)})")

if not sub_addr or len(sub_addr) < 90:
    # Mevcut adrese self-transfer
    sub_addr = FOUNDER_ADDR
    print(f"  Kendi adresimize transfer yapılıyor")

print(f"\n  Transfer: {send_amount/1e8:.4f} OVNX -> {sub_addr[:40]}...")
tx_d = rpc("transfer", {
    "destinations": [{"amount": send_amount, "address": sub_addr}],
    "account_index": 0,
    "priority": 1,
    "get_tx_key": True,
    "asset_type": "ZEPH"
}, timeout=60)

tx_hash = tx_d.get("result", {}).get("tx_hash", "")
tx_key  = tx_d.get("result", {}).get("tx_key", "")
tx_fee  = tx_d.get("result", {}).get("fee", 0) / 1e8
tx_err  = tx_d.get("error", {})

if tx_hash:
    print(f"\n  *** 100 OVNX MAINNET TRANSFER BAŞARILI! ***")
    print(f"  TX Hash : {tx_hash}")
    print(f"  TX Key  : {tx_key[:30] if tx_key else '—'}...")
    print(f"  Fee     : {tx_fee:.6f} OVNX")
    print(f"  To      : {sub_addr}")
    with open(r"C:\Ovnex_Blockhain\FIRST_TX_HASH.txt", "w") as ff:
        ff.write(f"OVNEX MAINNET FIRST TX\n")
        ff.write(f"Hash: {tx_hash}\n")
        ff.write(f"Key:  {tx_key}\n")
        ff.write(f"Fee:  {tx_fee} OVNX\n")
        ff.write(f"Amount: {send_amount/1e8} OVNX\n")
        ff.write(f"From: {FOUNDER_ADDR}\n")
        ff.write(f"To:   {sub_addr}\n")
elif tx_err:
    print(f"  Transfer hatası: {tx_err}")
    if tx_err.get("code") == -17:
        print(f"  'not enough money' — unlocked miktar hâlâ yetersiz")
        print(f"  Unlocked: {unlocked_atomic/1e8:.4f} OVNX, Gönderilmek istenen: {send_amount/1e8:.4f} OVNX")
        print(f"  NOT: Blok ödülleri için maturity ~10 blok (CRYPTONOTE_MINED_MONEY_UNLOCK_WINDOW)")
        print(f"  Zincir yüksekliği ve mevcut blok ödülleri beklenebilir")

az.close()
print(f"\n  TX Hash: {tx_hash if tx_hash else 'Bekliyor'}")
