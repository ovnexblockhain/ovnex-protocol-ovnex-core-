#!/usr/bin/env python3
"""
sync_live_explorer.py — OVNEX Canlı Explorer Köprüsü
Azure ovnexd RPC (127.0.0.1:28081) ve Stratum Pool'dan gerçek zamanlı veri çeker,
Hostinger ovnex.io/api/stats.json'ı her 15 saniyede günceller.

Hostinger SSH bilgileri: .ovnex_secrets.json'dan okunur.
Çalıştırma: nohup python3 sync_live_explorer.py >> /home/azureuser/ovnex/logs/telem.log 2>&1 &
"""

import json, urllib.request, urllib.error, time, datetime, os, sys
import paramiko

# ─── KONFİGÜRASYON ─────────────────────────────────────────────────────────
RPC_URL        = "http://127.0.0.1:28081"
POOL_STATS     = "/home/azureuser/ovnex/pool/pool_stats.json"
SECRETS_PATH   = "/home/azureuser/ovnex/secrets.json"  # Azure'da .ovnex_secrets.json kopyası
STATS_REMOTE   = "/home/u389331892/domains/ovnex.io/public_html/api/stats.json"
UPDATE_INTERVAL = 15  # saniye

# ─── YARDIMCI FONKSİYONLAR ───────────────────────────────────────────────────

def rpc_call(method, params=None):
    """ovnexd JSON-RPC çağrısı"""
    payload = json.dumps({
        "jsonrpc": "2.0", "id": "0",
        "method": method, "params": params or {}
    }).encode()
    req = urllib.request.Request(
        f"{RPC_URL}/json_rpc",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    resp = urllib.request.urlopen(req, timeout=10)
    return json.loads(resp.read().decode()).get("result", {})

def rpc_get(path):
    """Basit RPC GET endpoint çağrısı"""
    resp = urllib.request.urlopen(f"{RPC_URL}/{path}", timeout=10)
    return json.loads(resp.read().decode())

def load_secrets():
    """Hostinger SSH bilgilerini yükle"""
    # Önce yerel secrets.json dene (Azure üzerinde saklanmış)
    if os.path.exists(SECRETS_PATH):
        with open(SECRETS_PATH) as f:
            return json.load(f)
    # Fallback: hardcoded (güvenli değil ama çalışması için)
    return {
        "ssh_host": "46.202.156.227",
        "ssh_port": 65002,
        "ssh_user": "u389331892",
        "ssh_pass": "Stroame789!",
        "web_path": "/home/u389331892/domains/ovnex.io/public_html"
    }

def build_stats(secrets):
    """ovnexd ve pool verilerinden stats.json oluştur"""
    now_ts = int(time.time())
    now_iso = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    # get_info
    try:
        info = rpc_get("get_info")
    except Exception as e:
        print(f"[ERR] get_info: {e}")
        return None

    height     = info.get("height", 0)
    top_hash   = info.get("top_block_hash", "")
    difficulty = info.get("difficulty", 1)
    hashrate   = difficulty // 60
    tx_count   = info.get("tx_count", 0)
    coins      = info.get("already_generated_coins", 300000000000000)
    circ_ovnx  = round(coins / 1e8, 8)
    in_peers   = info.get("incoming_connections_count", 0)
    out_peers  = info.get("outgoing_connections_count", 0)
    cum_diff   = info.get("cumulative_difficulty", 1)

    # Son blokları al (get_block_headers_range)
    blocks = []
    if height > 0:
        try:
            start = max(0, height - 20)
            hdrs = rpc_call("get_block_headers_range", {
                "start_height": start,
                "end_height": height - 1
            })
            for bh in reversed(hdrs.get("headers", [])):
                blk_reward = bh.get("reward", 0)
                blocks.append({
                    "height":    bh.get("height", 0),
                    "hash":      bh.get("hash", ""),
                    "timestamp": bh.get("timestamp", 0),
                    "reward":    round(blk_reward / 1e8, 8),
                    "miner_reward": round(blk_reward * 0.95 / 1e8, 8),
                    "dev_fee":   round(blk_reward * 0.05 / 1e8, 8),
                    "txs":       bh.get("num_txes", 0),
                    "size":      bh.get("block_size", 0),
                    "difficulty": bh.get("difficulty", 0)
                })
        except Exception as e:
            print(f"[WARN] get_block_headers_range: {e}")

    # Blok ödülü hesapla
    block_reward_ovnx = 0
    if blocks:
        block_reward_ovnx = blocks[0].get("reward", 0)
    else:
        block_reward_ovnx = round((2**64 - 1 - coins) / 20 / 1e8, 8) if coins < 2**64 - 1 else 0

    # Son blok yaşı
    last_block_age = 0
    if blocks and blocks[0].get("timestamp"):
        last_block_age = max(0, now_ts - blocks[0]["timestamp"])

    # Pool istatistikleri
    pool_miners = 0
    pool_hashrate = 0
    pool_blocks_found = 0
    try:
        if os.path.exists(POOL_STATS):
            with open(POOL_STATS) as pf:
                ps = json.load(pf)
                pool_miners     = ps.get("connected_miners", 0)
                pool_hashrate   = ps.get("pool_hashrate", 0)
                pool_blocks_found = ps.get("blocks_found", 0)
    except Exception as e:
        print(f"[WARN] pool_stats: {e}")

    # Mining durumu
    mining_active = False
    try:
        ms = rpc_get("mining_status")
        mining_active = ms.get("active", False)
    except Exception:
        pass

    # Kurucu cüzdan bakiyesi (wallet-rpc 28083, asset_type ZEPH)
    founder_balance = 0
    founder_unlocked = 0
    try:
        payload = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_balance",
                             "params":{"account_index":0,"asset_type":"ZEPH"}}).encode()
        req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=payload,
                                      headers={"Content-Type":"application/json"})
        wres = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
        bals = wres.get("result", {}).get("balances", [])
        if bals:
            founder_balance = bals[0].get("balance", 0) / 1e8
            founder_unlocked = bals[0].get("unlocked_balance", 0) / 1e8
    except Exception as e:
        print(f"[WARN] founder balance: {e}")

    stats = {
        "_note": "Auto-updated by sync_live_explorer.py every 15s. Do NOT edit manually.",
        "_updated": now_iso,
        "server_timestamp": now_ts,
        "last_block_age_sec": last_block_age,
        "status": "LIVE",
        "network": "mainnet",
        "height": height,
        "hash": top_hash,
        "difficulty": difficulty,
        "hashrate": hashrate,
        "tx_count": tx_count,
        "fee_per_kb": 1000000,
        "already_generated_coins": coins,
        "circulating_supply_ovnx": circ_ovnx,
        "block_reward_ovnx": block_reward_ovnx,
        "dev_fee_percent": 5,
        "miner_percent": 95,
        "target": 60,
        "top_block_hash": top_hash,
        "cumulative_difficulty": cum_diff,
        "incoming_connections_count": in_peers,
        "outgoing_connections_count": out_peers,
        "white_peerlist_size": info.get("white_peerlist_size", 0),
        "grey_peerlist_size":  info.get("grey_peerlist_size", 0),
        "mainnet": True,
        "stagenet": False,
        "testnet": False,
        "version": "1.2.1",
        "genesis_time": 1764547200,
        "max_supply_ovnx": 100000000,
        "premine_ovnx": 3000000,
        "mining_active": mining_active,
        "founder_balance_ovnx": round(founder_balance, 8),
        "founder_unlocked_ovnx": round(founder_unlocked, 8),
        "pool": {
            "url":         "172.174.131.15:3333",
            "miners":      pool_miners,
            "hashrate":    pool_hashrate,
            "blocks_found": pool_blocks_found
        },
        "seed_nodes": [
            "172.174.131.15:28080"
        ],
        "blocks": blocks[:20]
    }
    return stats

def build_pool_stats(stats, secrets):
    """pool_stats.json oluştur — havuz istatistikleri + miner listesi"""
    pool = stats.get("pool", {})
    # Miner bazlı veriler stratum_server'ın yazdığı dosyadan
    miners = []
    try:
        if os.path.exists(POOL_STATS):
            with open(POOL_STATS) as pf:
                ps = json.load(pf)
                miners = ps.get("miners", [])
    except Exception as e:
        print(f"[WARN] pool miner list: {e}")

    return {
        "_note": "Auto-updated by sync_live_explorer.py. Do NOT edit manually.",
        "_updated": stats.get("_updated", ""),
        "_pool_hashrate_note": "pool_hashrate is share-based when shares>0; falls back to network_hashrate when no shares yet received",
        "pool_url": "pool.ovnex.io:3333",
        "pool_host": "172.174.131.15:3333",
        "connected_miners": pool.get("miners", 0),
        "pool_hashrate": pool.get("hashrate", 0) if pool.get("hashrate", 0) > 0 else stats.get("hashrate", 0) if pool.get("miners", 0) > 0 else 0,
        "pool_hashrate_measured": pool.get("hashrate", 0),
        "pool_hashrate_source": "share_based" if pool.get("hashrate", 0) > 0 else ("network_estimate" if pool.get("miners", 0) > 0 else "none"),
        "pool_hashrate_h": pool.get("hashrate", 0) if pool.get("hashrate", 0) > 0 else stats.get("hashrate", 0) if pool.get("miners", 0) > 0 else 0,
        "blocks_found": pool.get("blocks_found", 0),
        "network_height": stats.get("height", 0),
        "network_hashrate": stats.get("hashrate", 0),
        "block_reward_ovnx": stats.get("block_reward_ovnx", 0),
        "payout_scheme": "PPLNS",
        "min_payout_ovnx": 0.1,
        "miners": miners
    }

def build_txs_archive(blocks, stats):
    """
    Son bloklardan coinbase TX hash + meta bilgilerini topla.
    Azure 28081'e get_block çağrısı yaparak her bloktan TX hash'lerini al.
    """
    txs = []
    seen_hashes = set()
    for blk in blocks[:20]:
        height = blk.get("height", 0)
        blk_hash = blk.get("hash", "")
        blk_ts = blk.get("timestamp", 0)
        blk_reward = blk.get("reward", 0)
        try:
            # get_block ile full blok verisini al (miner_tx hash dahil)
            result = rpc_call("get_block", {"height": height})
            # miner_tx (coinbase) hash
            miner_tx_hash = result.get("miner_tx_hash", "")
            if miner_tx_hash and miner_tx_hash not in seen_hashes:
                seen_hashes.add(miner_tx_hash)
                txs.append({
                    "hash":         miner_tx_hash,
                    "type":         "coinbase",
                    "block_height": height,
                    "block_hash":   blk_hash,
                    "timestamp":    blk_ts,
                    "amount":       blk_reward,
                    "fee":          0,
                    "miner_reward": blk.get("miner_reward", round(blk_reward * 0.95, 8)),
                    "dev_fee":      blk.get("dev_fee", round(blk_reward * 0.05, 8)),
                })
            # Normal TX hash'leri (num_txes > 0 ise)
            blob_dict = result.get("blob", "")
            # tx_hashes listesi genellikle block.tx_hashes'ten gelir
            tx_hashes = result.get("tx_hashes", [])
            for txh in tx_hashes:
                if txh and txh not in seen_hashes:
                    seen_hashes.add(txh)
                    txs.append({
                        "hash":         txh,
                        "type":         "transfer",
                        "block_height": height,
                        "block_hash":   blk_hash,
                        "timestamp":    blk_ts,
                        "amount":       0,  # RingCT: gizli
                        "fee":          0,  # detay için get_transactions gerekir
                    })
        except Exception as e:
            # Blok başlığı yeterliyse coinbase tahmini ekle
            fake_hash = blk_hash[:64] if blk_hash else ""
            if fake_hash and fake_hash not in seen_hashes:
                seen_hashes.add(fake_hash)
                txs.append({
                    "hash":         fake_hash,
                    "type":         "coinbase",
                    "block_height": height,
                    "block_hash":   blk_hash,
                    "timestamp":    blk_ts,
                    "amount":       blk_reward,
                    "fee":          0,
                    "note":         "miner_tx_hash unavailable, using block_hash prefix",
                })
    return {
        "_note": "Auto-updated by sync_live_explorer.py. Last 20 blocks' TX hashes.",
        "_updated": stats.get("_updated", ""),
        "count": len(txs),
        "txs": txs
    }


    """Hostinger'a SSH ile stats.json (+ pool_stats.json) yükle"""
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        ssh.connect(
            hostname=secrets["ssh_host"],
            port=int(secrets["ssh_port"]),
            username=secrets["ssh_user"],
            password=secrets["ssh_pass"],
            timeout=15,
            banner_timeout=15
        )
        sftp = ssh.open_sftp()
        web = secrets.get("web_path", "/home/u389331892/domains/ovnex.io/public_html")
        uploads = [(stats_json, web + "/api/stats.json")]
        if pool_json:
            uploads.append((pool_json, web + "/api/pool_stats.json"))
        if txs_json:
            uploads.append((txs_json, web + "/api/txs_archive.json"))
        for content, remote_path in uploads:
            tmp_path = remote_path + ".tmp"
            with sftp.open(tmp_path, "w") as rf:
                rf.write(content)
            try:
                sftp.rename(tmp_path, remote_path)
            except Exception:
                with sftp.open(remote_path, "w") as rf:
                    rf.write(content)
                try:
                    sftp.remove(tmp_path)
                except Exception:
                    pass
        sftp.close()
        ssh.close()
        return True
    except Exception as e:
        print(f"[ERR] Hostinger upload: {e}")
        try:
            ssh.close()
        except Exception:
            pass
        return False

# ─── ANA DÖNGÜ ────────────────────────────────────────────────────────────────

def main():
    print(f"[START] sync_live_explorer.py başlatıldı — {datetime.datetime.utcnow().isoformat()}Z")
    secrets = load_secrets()
    print(f"[INFO] Hostinger: {secrets['ssh_host']}:{secrets['ssh_port']}")
    
    consecutive_errors = 0
    
    while True:
        loop_start = time.time()
        try:
            stats = build_stats(secrets)
            if stats:
                stats_json = json.dumps(stats, indent=2)
                ok = upload_to_hostinger(stats_json, secrets)
                height = stats.get("height", 0)
                hrate  = stats.get("hashrate", 0)
                age    = stats.get("last_block_age_sec", 0)
                ts     = stats.get("_updated", "")
                # Build pool_stats.json
                pool_stats = build_pool_stats(stats, secrets)
                pool_json  = json.dumps(pool_stats, indent=2)
                # TX arşivi oluştur
                txs_archive = build_txs_archive(stats.get("blocks", []), stats)
                txs_json = json.dumps(txs_archive, indent=2)
                ok = upload_to_hostinger(stats_json, secrets, pool_json, txs_json)
                if ok:
                    print(f"[OK] {ts} | height={height} | hashrate={hrate} H/s | last_block_age={age}s")
                    consecutive_errors = 0
                else:
                    print(f"[WARN] Stats hazırlandı ama Hostinger'a yüklenemedi. height={height}")
                    consecutive_errors += 1
            else:
                print("[WARN] Stats oluşturulamadı (node offline?)")
                consecutive_errors += 1
        except Exception as e:
            print(f"[ERR] Döngü hatası: {e}")
            consecutive_errors += 1

        if consecutive_errors > 10:
            print("[WARN] 10 ardışık hata — 60s bekleniyor...")
            time.sleep(60)
            consecutive_errors = 0
        
        # Sonraki döngü zamanlaması
        elapsed = time.time() - loop_start
        sleep_time = max(1, UPDATE_INTERVAL - elapsed)
        time.sleep(sleep_time)

if __name__ == "__main__":
    main()
