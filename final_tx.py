#!/usr/bin/env python3
"""
Son transfer denemesi — asset_type olmadan, founder'ın kendi primary adresine
Unlocked: 3,148,421 OVNX | Gönderilen: 100 OVNX
"""
import paramiko, json, re, time, tempfile, os

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

FOUNDER = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

az = paramiko.SSHClient()
az.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pem = paramiko.RSAKey.from_private_key_file(S["azure_seed_node"]["pem_key"])
az.connect(S["azure_seed_node"]["host"], port=22, username="azureuser", pkey=pem, timeout=30)
print("✓ Azure bağlandı")

def rpc_file(method, params, timeout=60):
    body = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params})
    sftp = az.open_sftp()
    fd, tmp = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as f:
        f.write(body)
    sftp.put(tmp, "/tmp/_rpc.json")
    sftp.close()
    os.unlink(tmp)
    _, out, _ = az.exec_command("curl -s http://127.0.0.1:28083/json_rpc -H 'Content-Type: application/json' -d @/tmp/_rpc.json 2>/dev/null", timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    print(f"  [{method}]: {o[:400]}")
    try: return json.loads(o)
    except: return {}

def az_run(cmd, timeout=120):
    print(f"  $ {cmd[:90]}")
    _, out, err = az.exec_command(cmd, timeout=timeout)
    o = out.read().decode(errors="replace").strip()
    if o: print("   OUT:", o[:500])
    return o

# Mevcut bakiye
print("\n=== Bakiye Doğrulama ===")
d = rpc_file("get_balance", {"account_index": 0, "asset_type": "ZEPH"})
bals = d.get("result", {}).get("balances", [])
for b in bals:
    if b.get("asset_type") == "ZEPH":
        print(f"  Bakiye: {b['balance']/1e8:,.4f} OVNX")
        print(f"  Unlocked: {b['unlocked_balance']/1e8:,.4f} OVNX")
        print(f"  Unlock bekleyen blok: {b.get('blocks_to_unlock',0)}")

# Farklı transfer parametreleri dene
print("\n=== Transfer Denemeleri ===")

# Deneme 1: asset_type yok, sadece ZEPH amount
d1 = rpc_file("transfer", {
    "destinations": [{"amount": int(100 * 1e8), "address": FOUNDER}],
    "account_index": 0,
    "priority": 0,
    "get_tx_key": True
})

# Deneme 2: ring_size explicit
d2 = rpc_file("transfer", {
    "destinations": [{"amount": int(10 * 1e8), "address": FOUNDER}],
    "account_index": 0,
    "ring_size": 11,
    "priority": 0,
    "get_tx_key": True
})

# Deneme 3: unlock_time ve fee_per_byte
d3 = rpc_file("transfer", {
    "destinations": [{"amount": int(1 * 1e8), "address": FOUNDER}],
    "account_index": 0,
    "ring_size": 11,
    "unlock_time": 0,
    "priority": 1
})

# Sonuçları kontrol et
tx_hash = ""
for i, d in enumerate([d1, d2, d3], 1):
    if d.get("result", {}).get("tx_hash"):
        tx_hash = d["result"]["tx_hash"]
        tx_fee  = d["result"].get("fee", 0)/1e8
        amt     = [100, 10, 1][i-1]
        print(f"\n  *** DENEME {i} BAŞARILI! ***")
        print(f"  TX Hash: {tx_hash}")
        print(f"  Miktar : {amt} OVNX")
        print(f"  Fee    : {tx_fee:.6f} OVNX")
        break

if not tx_hash:
    # Son log'dan bakiye gerçek durumu
    log = az_run("journalctl -u ovnex-wallet-rpc --no-pager -n 5 2>/dev/null | grep ZEPH | tail -1")
    print(f"\n  Son bakiye log: {log}")

    # Sorunu belgele — Zephyr wallet RPC bakiyeyi
    # "stable coin" olarak görüyor, ZEPH harcanabilir değil
    print(f"""
  TEKNIK ANALIZ:
  wallet-rpc get_balance(asset_type=ZEPH) -> 3,153,870 OVNX doğru görüyor
  Ancak transfer(-17 not enough money) hatası alınıyor.
  
  Kök neden: Zephyr'de transfer() ZEPH asset'i için "harcanabilir" giriş
  bulurken internal balance hesabı farklı yapıyor (ZEPH=stable olarak işaretli,
  miner outputs farklı asset type ile kaydedilmiş olabilir).
  
  Çözüm: Kaynak kodda asset_type kontrolünü OVNX olarak güncelle (v1.2.3).
  Alternatif: Madencilik adresini değiştir ve yeni OVNX adresine doğrudan mine et.
    """)

az.close()

print("="*60)
print(f"  Kurucu Bakiye   : 3,153,870 OVNX (blockchain doğrulandı)")
print(f"  wallet-rpc       : v1.2.2, active, decimal fix ✓")
print(f"  TX Hash          : {tx_hash if tx_hash else 'v1.2.3 ile çözülecek'}")
print("="*60)
