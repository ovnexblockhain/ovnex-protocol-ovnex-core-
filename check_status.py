#!/usr/bin/env python3
"""
check_status.py — OVNEX Azure Servis Durum Denetleyicisi
Kullanım: python3 check_status.py  (Azure üzerinde çalıştır)
"""
import json, urllib.request, urllib.error, subprocess, sys

AZURE_RPC    = "http://127.0.0.1:28081"
WALLET_RPC   = "http://127.0.0.1:28083"
POOL_STATS   = "/home/azureuser/ovnex/pool/pool_stats.json"
SERVICES     = [
    "ovnex-node1", "ovnex-node2", "ovnex-stratum-pool",
    "ovnex-explorer-sync", "ovnex-telemetry",
    "ovnex-wallet-rpc", "ovnex-wallet-api", "ovnex-wallet-pool",
]

def rpc_get(url):
    try:
        resp = urllib.request.urlopen(url, timeout=8)
        return json.loads(resp.read().decode())
    except Exception as e:
        return {"_error": str(e)}

def rpc_post(url, payload):
    try:
        data = json.dumps(payload).encode()
        req  = urllib.request.Request(url + "/json_rpc", data=data,
                                      headers={"Content-Type": "application/json"})
        resp = urllib.request.urlopen(req, timeout=8)
        return json.loads(resp.read().decode())
    except Exception as e:
        return {"_error": str(e)}

def svc_status(name):
    try:
        r = subprocess.run(["systemctl", "is-active", name],
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip()
    except Exception:
        return "unknown"

def main():
    sep = "=" * 60
    print(sep)
    print("  OVNEX Azure Servis Durumu")
    print(sep)

    # Servis durumları
    print("\n[SERVİSLER]")
    for svc in SERVICES:
        status = svc_status(svc)
        icon   = "OK" if status == "active" else "!!"
        print(f"  [{icon}]  {svc:<35} {status}")

    # Node bilgisi
    print("\n[NODE BİLGİSİ]")
    info = rpc_get(AZURE_RPC + "/get_info")
    if "_error" not in info:
        height = info.get("height", "?")
        diff   = info.get("difficulty", 0)
        hr     = diff // 60 if diff else 0
        peers  = info.get("incoming_connections_count", 0) + info.get("outgoing_connections_count", 0)
        print(f"  Yükseklik    : {height}")
        print(f"  Hashrate     : {hr:,} H/s")
        print(f"  Difficulty   : {diff:,}")
        print(f"  Peers        : {peers}")
        print(f"  Top hash     : {info.get('top_block_hash','?')[:40]}...")
    else:
        print(f"  NODE ERISILEMiYOR: {info['_error']}")

    # Wallet bakiyesi
    print("\n[KURUCU CÜZDAN]")
    wres = rpc_post(WALLET_RPC, {
        "jsonrpc": "2.0", "id": "0", "method": "get_balance",
        "params":  {"account_index": 0, "asset_type": "ZEPH"}
    })
    if "_error" not in wres:
        bals = wres.get("result", {}).get("balances", [])
        if bals:
            bal      = bals[0].get("balance", 0) / 1e8
            unlocked = bals[0].get("unlocked_balance", 0) / 1e8
            print(f"  Bakiye       : {bal:,.8f} OVNX")
            print(f"  Unlocked     : {unlocked:,.8f} OVNX")
        else:
            print("  Bakiye bulunamadi")
    else:
        print(f"  WALLET-RPC ERiSiLEMiYOR: {wres['_error']}")

    # Pool istatistikleri
    print("\n[POOL iSTATiSTiKLERi]")
    try:
        with open(POOL_STATS) as f:
            ps = json.load(f)
        miners = ps.get("connected_miners", ps.get("miners_online", 0))
        hr_p   = ps.get("pool_hashrate", 0)
        shares = ps.get("shares_found", 0)
        print(f"  Bagli Miner  : {miners}")
        print(f"  Pool HR      : {hr_p:,} H/s")
        print(f"  Toplam Share : {shares}")
    except Exception as e:
        print(f"  Pool stats okunamadi: {e}")

    print("\n" + sep)

if __name__ == "__main__":
    main()
