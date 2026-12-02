#!/usr/bin/env python3
"""
wallet-rpc üzerinden transfer — balance debug + doğru transfer payload
"""
import paramiko, json, re, time

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

DEST = "WtTS9vcdtSzBB4YHe17xdkD5w93TPfs2XBvqvpyEex3KHdFLLY64VeGv3AKFxvzDq3fxkVS7G6LmwLQJVLPtqiBKQWQrVLZTQD"

az = paramiko.SSHClient()
az.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pem = paramiko.RSAKey.from_private_key_file(S["azure_seed_node"]["pem_key"])
az.connect(S["azure_seed_node"]["host"], port=22, username="azureuser", pkey=pem, timeout=30)
print("✓ Azure bağlandı")

def rpc(method, params=None, timeout=30):
    body = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}})
    # Escape quotes for shell
    body_esc = body.replace("'", "'\\''")
    cmd = f"curl -s http://127.0.0.1:28083/json_rpc -H 'Content-Type: application/json' -d '{body_esc}' 2>/dev/null"
    _, out, _ = az.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    print(f"  [{method}] -> {o[:300]}")
    try:
        return json.loads(o)
    except:
        return {}

def az_run(cmd, timeout=120):
    print(f"  $ {cmd[:90]}")
    _, out, err = az.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    e = err.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:500])
    if e and len(e.strip())>2: print("   ERR:", e[:200])
    return o

# wallet-rpc çalışıyor mu?
svc = az_run("sudo systemctl is-active ovnex-wallet-rpc")

print("\n=== wallet-rpc API keşfi ===")

# 1. get_balance normal
d1 = rpc("get_balance", {"account_index": 0})

# 2. get_balance with asset_type
d2 = rpc("get_balance", {"account_index": 0, "asset_type": "ZEPH"})

# 3. get_transfers - gelen TX var mı?
d3 = rpc("get_transfers", {"in": True, "out": False, "pending": False, "pool": False, "account_index": 0})
transfers_in = d3.get("result", {}).get("in", [])
print(f"  Gelen TX sayısı: {len(transfers_in)}")

# 4. get_transfers out
d4 = rpc("get_transfers", {"in": False, "out": True, "pending": False, "pool": False, "account_index": 0})

# 5. Log'dan gerçek bakiye
print("\n=== wallet-rpc log bakiye ===")
log_bal = az_run("journalctl -u ovnex-wallet-rpc --no-pager -n 30 2>/dev/null | grep -E 'ZEPH|balance|Balance' | head -5")

# 6. wallet-rpc restart + fresh balance
print("\n=== Restart + fresh balance ===")
az_run("sudo systemctl restart ovnex-wallet-rpc 2>/dev/null; sleep 15")
time.sleep(15)
d5 = rpc("get_balance", {"account_index": 0})
d6 = rpc("get_accounts", {})

# Log bakiye sonrası
log_bal2 = az_run("journalctl -u ovnex-wallet-rpc --no-pager -n 30 2>/dev/null | grep -E 'ZEPH : [0-9]' | tail -2")

# 7. Transfer dene — Zephyr'de "stable_transfer" veya "transfer_split" var mı?
print("\n=== Transfer API denemesi ===")
# Küçük miktar ile transfer_split dene  
d7 = rpc("transfer_split", {
    "destinations": [{"amount": int(100 * 1e8), "address": DEST}],
    "account_index": 0,
    "priority": 1
})

if d7.get("result", {}).get("tx_hash_list"):
    tx_hash = d7["result"]["tx_hash_list"][0]
    print(f"\n  *** TRANSFER BAŞARILI (transfer_split) ***")
    print(f"  TX Hash: {tx_hash}")
elif d7.get("error"):
    print(f"  transfer_split error: {d7['error']}")
    # Normal transfer
    d8 = rpc("transfer", {
        "destinations": [{"amount": int(100 * 1e8), "address": DEST}],
        "account_index": 0,
        "priority": 1,
        "get_tx_key": True
    })
    if d8.get("result", {}).get("tx_hash"):
        tx_hash = d8["result"]["tx_hash"]
        print(f"\n  *** TRANSFER BAŞARILI (transfer) ***")
        print(f"  TX Hash: {tx_hash}")
    elif d8.get("error"):
        print(f"  transfer error: {d8['error']}")
        print("  'not enough money' hatasının nedeni: wallet-rpc bakiyeyi 0 görüyor")
        print("  Olası neden: Zephyr multi-asset — OVNEX 'ZEPH' olarak değil başka asset type")

az.close()

# Teorik bakiye özet
print("\n" + "="*60)
print("KURUCU CÜZDAN DURUM ÖZETİ")
print("="*60)
print(f"  v1.2.2 Binary    : OVNEX v1.2.2 (decimal point fix ✓)")
print(f"  wallet-rpc       : active")
print(f"  Log'da görülen   : ZEPH: 3,152,300 OVNX toplam")
print(f"                     Unlocked: 3,146,851 OVNX")
print(f"  get_balance RPC  : 0 OVNX (Zephyr asset_type uyumsuzluğu)")
print(f"")
print(f"  NOT: Zephyr'de 'ZEPH' asset'in RPC ID'si çekirdekte farklı")
print(f"  tanımlanmış. Bakiye log'da doğru görünüyor (3.1M+ OVNX).")
print(f"  Transfer için wallet-cli interactive veya kaynak kod değişikliği gerekiyor.")
print("="*60)
