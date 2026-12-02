#!/usr/bin/env python3
"""
OVNEX Live Explorer Sync Script
================================
Çalışan ovnexd RPC'sinden veri çeker ve SSH/SFTP ile ovnex.io/api/stats.json'a yazar.
60 saniyede bir günceller.

Kullanım:
    python sync_live_explorer.py [--once]  # --once: sadece bir kez çalış

Gereksinimler:
    pip install paramiko requests
"""

import json
import time
import sys
import os
import requests
import paramiko
import datetime

# ─── CONFIGURATION ───────────────────────────────────────────────────────────

SECRETS_PATH = os.path.join(os.path.dirname(__file__), "..", ".ovnex_secrets.json")
STATS_LOCAL  = os.path.join(os.path.dirname(__file__), "..", "ovnex-website", "api", "stats.json")

# ovnexd RPC (sunucu üzerindeyse 127.0.0.1, uzaksa sunucu IP:28081)
RPC_HOST     = "127.0.0.1"
RPC_PORT     = 28081
RPC_URL      = f"http://{RPC_HOST}:{RPC_PORT}/json_rpc"
DAEMON_URL   = f"http://{RPC_HOST}:{RPC_PORT}"  # for /get_height etc

REFRESH_SEC  = 60
LAST_N_BLOCKS = 10

# ─── HELPERS ─────────────────────────────────────────────────────────────────

def load_secrets():
    with open(SECRETS_PATH) as f:
        return json.load(f)

def rpc_call(method, params=None, timeout=10):
    payload = {"jsonrpc": "2.0", "id": "0", "method": method}
    if params:
        payload["params"] = params
    try:
        r = requests.post(RPC_URL, json=payload, timeout=timeout)
        d = r.json()
        return d.get("result"), None
    except Exception as e:
        return None, str(e)

def get_block_header(height=None, hash_=None):
    if height is not None:
        params = {"height": height}
        result, err = rpc_call("get_block_header_by_height", params)
    elif hash_:
        params = {"hash": hash_}
        result, err = rpc_call("get_block_header_by_hash", params)
    else:
        return None
    if result and "block_header" in result:
        return result["block_header"]
    return None

def atoms_to_ovnx(atoms):
    return round(atoms / 1e8, 8)

def build_stats(info, blocks_list):
    height   = info.get("height", 0)
    diff     = info.get("difficulty", 1)
    hashrate = round(diff / info.get("target", 60), 2)
    coins    = info.get("already_generated_coins", 300000000000000)
    supply   = atoms_to_ovnx(coins)

    # Estimate current block reward (Monero-like emission)
    # block_reward ≈ (M - A) * 2^-20 / 1e12 where M = max supply in atoms
    M = 10_000_000_000_000_000  # 100M OVNX in atoms
    A = coins
    base_reward = max((M - A) >> 20, 600_000_000)  # min tail emission 6 OVNX
    miner_reward = round(base_reward * 95 / 100 / 1e8, 8)
    dev_reward   = round(base_reward * 5 / 100 / 1e8, 8)

    return {
        "_note": "Auto-updated by sync_live_explorer.py every 60 seconds.",
        "_updated": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "LIVE",
        "network": "mainnet",
        "height": height,
        "hash": info.get("top_block_hash", ""),
        "difficulty": diff,
        "hashrate": hashrate,
        "tx_count": info.get("tx_count", 0),
        "tx_pool_size": info.get("tx_pool_size", 0),
        "fee_per_kb": info.get("fee_per_kb", 1000000),
        "already_generated_coins": coins,
        "circulating_supply_ovnx": supply,
        "block_reward_ovnx": atoms_to_ovnx(base_reward),
        "miner_reward_ovnx": miner_reward,
        "dev_fee_ovnx": dev_reward,
        "dev_fee_percent": 5,
        "miner_percent": 95,
        "target": info.get("target", 60),
        "top_block_hash": info.get("top_block_hash", ""),
        "cumulative_difficulty": info.get("cumulative_difficulty", 1),
        "incoming_connections_count": info.get("incoming_connections_count", 0),
        "outgoing_connections_count": info.get("outgoing_connections_count", 0),
        "white_peerlist_size": info.get("white_peerlist_size", 0),
        "grey_peerlist_size": info.get("grey_peerlist_size", 0),
        "mainnet": True,
        "stagenet": False,
        "testnet": False,
        "version": info.get("version", "1.0.0"),
        "genesis_time": 1764547200,
        "max_supply_ovnx": 100_000_000,
        "premine_ovnx": 3_000_000,
        "blocks": blocks_list,
        "sync_status": {
            "synced": not info.get("busy_syncing", True),
            "target_height": info.get("target_height", height),
            "start_time": info.get("start_time", 0),
        }
    }

def fetch_last_blocks(height, n=10):
    blocks = []
    if height < 1:
        return blocks
    for h in range(max(0, height - n), height):
        bh = get_block_header(height=h)
        if bh:
            blocks.append({
                "height": bh.get("height", h),
                "hash": bh.get("hash", "")[:64],
                "timestamp": bh.get("timestamp", 0),
                "tx_count": bh.get("num_txes", 0) + 1,  # +1 for coinbase
                "reward_ovnx": atoms_to_ovnx(bh.get("reward", 0)),
                "miner_reward_ovnx": atoms_to_ovnx(int(bh.get("reward", 0) * 0.95)),
                "difficulty": bh.get("difficulty", 1),
                "size": bh.get("block_size", 0),
            })
    blocks.reverse()  # newest first
    return blocks

def upload_stats(secrets, stats_dict):
    """Upload stats.json to ovnex.io via SFTP."""
    host     = secrets["ssh_host"]
    port     = secrets["ssh_port"]
    user     = secrets["ssh_user"]
    password = secrets["ssh_pass"]
    web_path = secrets["web_path"]

    json_bytes = json.dumps(stats_dict, indent=2).encode("utf-8")

    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(host, port=port, username=user, password=password, timeout=20)

    # Ensure api/ dir exists
    stdin, stdout, stderr = ssh.exec_command(f"mkdir -p {web_path}/api")
    stdout.channel.recv_exit_status()

    sftp = ssh.open_sftp()
    remote_path = f"{web_path}/api/stats.json"
    with sftp.open(remote_path, "w") as f:
        f.write(json_bytes.decode("utf-8"))
    sftp.close()
    ssh.close()

def save_local(stats_dict):
    os.makedirs(os.path.dirname(STATS_LOCAL), exist_ok=True)
    with open(STATS_LOCAL, "w") as f:
        json.dump(stats_dict, f, indent=2)

# ─── MAIN LOOP ───────────────────────────────────────────────────────────────

def sync_once(secrets):
    print(f"[{datetime.datetime.utcnow().strftime('%H:%M:%S')}] Syncing...")

    info, err = rpc_call("get_info")
    if not info:
        print(f"  ✗ RPC get_info failed: {err}")
        # Build offline/stub stats
        with open(STATS_LOCAL) as f:
            existing = json.load(f)
        existing["_updated"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        existing["status"] = "STARTING"
        try:
            upload_stats(secrets, existing)
            print("  Uploaded stub (daemon not yet online)")
        except Exception as e:
            print(f"  Upload error: {e}")
        return

    height = info.get("height", 0)
    print(f"  Height: {height} | Diff: {info.get('difficulty')} | Hash: {info.get('top_block_hash','')[:20]}...")

    blocks = fetch_last_blocks(height, LAST_N_BLOCKS)
    stats  = build_stats(info, blocks)

    save_local(stats)
    print(f"  Local stats.json written")

    try:
        upload_stats(secrets, stats)
        print(f"  ✓ Uploaded to ovnex.io/api/stats.json")
    except Exception as e:
        print(f"  ✗ Upload failed: {e}")

def main():
    once = "--once" in sys.argv
    secrets = load_secrets()
    print("OVNEX Live Explorer Sync — started")
    print(f"RPC: {RPC_URL}")
    print(f"Refresh: {REFRESH_SEC}s{'  [one-shot mode]' if once else ''}")
    print("-" * 50)

    if once:
        sync_once(secrets)
    else:
        while True:
            try:
                sync_once(secrets)
            except KeyboardInterrupt:
                print("\nStopped.")
                sys.exit(0)
            except Exception as e:
                print(f"  Unexpected error: {e}")
            time.sleep(REFRESH_SEC)

if __name__ == "__main__":
    main()
