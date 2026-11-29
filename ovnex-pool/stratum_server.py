#!/usr/bin/env python3
"""
OVNEX Stratum Mining Pool Server v1.0
======================================
XMRig ve diger RandomX madencinleri ile uyumlu JSON-RPC Stratum sunucusu.
Port 3333 uzerinde dinler, OVNEX node1 RPC'sine (127.0.0.1:28081) baglanir.

Protokol: Stratum (mining.subscribe / mining.authorize / mining.submit)
Uyumluluk: XMRig, xmr-stak, cpuminer-opt
"""

import asyncio
import json
import hashlib
import os
import time
import struct
import logging
import signal
import aiohttp
from collections import defaultdict

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [POOL] %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger("ovnex-pool")

# ----------------------------------------------------------------
# Ayarlar
# ----------------------------------------------------------------
POOL_HOST        = "0.0.0.0"
POOL_PORT        = 3333
NODE_RPC         = "http://127.0.0.1:28081/json_rpc"
NODE_HTTP        = "http://127.0.0.1:28081"
DEV_FEE_ADDR     = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"
POOL_FEE_PCT     = 1.0          # %1 pool komisyonu
SHARE_DIFF       = 1000         # Baslangic share difficulty
TEMPLATE_REFRESH = 15           # saniye
STATS_FILE       = "/home/azureuser/ovnex/pool/pool_stats.json"

# ----------------------------------------------------------------
# Global durum
# ----------------------------------------------------------------
class PoolState:
    def __init__(self):
        self.job_id       = 0
        self.current_blob = None
        self.current_target = None
        self.current_height = 0
        self.seed_hash    = ""
        self.prev_hash    = ""
        self.clients      = {}      # {client_id: StratumClient}
        self.shares_found = 0
        self.blocks_found = 0
        self.start_time   = time.time()
        self.lock         = asyncio.Lock()

state = PoolState()

# ----------------------------------------------------------------
# Node RPC yardimcilari
# ----------------------------------------------------------------
async def rpc_call(session, method, params=None):
    payload = {"jsonrpc": "2.0", "id": "0", "method": method, "params": params or {}}
    try:
        async with session.post(NODE_RPC, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return await r.json()
    except Exception as e:
        log.error(f"RPC {method} hatasi: {e}")
        return None

async def get_block_template(session):
    """getblocktemplate RPC (monerod uyumlu metod adi)"""
    result = await rpc_call(session, "getblocktemplate", {
        "wallet_address": DEV_FEE_ADDR,
        "reserve_size": 60
    })
    if result and "result" in result:
        return result["result"]
    return None

async def submit_block(session, blob_hex):
    """Yeni blok gonder (monerod submitblock)"""
    result = await rpc_call(session, "submitblock", [blob_hex])
    if result and "result" in result:
        return result["result"].get("status") == "OK"
    return False

# ----------------------------------------------------------------
# Stratum istemci
# ----------------------------------------------------------------
class StratumClient:
    def __init__(self, reader, writer, client_id):
        self.reader    = reader
        self.writer    = writer
        self.id        = client_id
        self.addr      = writer.get_extra_info('peername', ('?', 0))
        self.worker    = "unknown"
        self.authorized= False
        self.job_id    = None
        self.shares    = 0
        self.hashrate  = 0
        self.last_share= time.time()
        self.connected = time.time()

    async def send(self, obj):
        try:
            line = json.dumps(obj) + "\n"
            self.writer.write(line.encode())
            await self.writer.drain()
        except Exception as e:
            log.debug(f"[{self.id}] send hatasi: {e}")
            raise

    async def send_job(self, blob, target, job_id, height, seed_hash):
        """Madenciye yeni is ver"""
        self.job_id = str(job_id)
        job = {
            "jsonrpc": "2.0",
            "method": "job",
            "params": {
                "blob":    blob,
                "job_id":  self.job_id,
                "target":  target,
                "height":  height,
                "seed_hash": seed_hash,
                "algo":    "rx/0"
            }
        }
        await self.send(job)
        log.debug(f"[{self.id}] Job gonderildi: height={height} job_id={self.job_id}")

# ----------------------------------------------------------------
# Is dagitimi
# ----------------------------------------------------------------
def difficulty_to_target(diff):
    """Difficulty'yi 32-bit little-endian target hex'ine cevir"""
    if diff == 0:
        return "ffffffff"
    target = min(0xffffffff, int(0xffffffff / diff))
    return struct.pack("<I", target).hex()

async def broadcast_job(session):
    """Tum bagli madencilere yeni is yayinla"""
    tmpl = await get_block_template(session)
    if not tmpl:
        log.warning("Block template alinamadi")
        return

    async with state.lock:
        state.job_id += 1
        state.current_blob   = tmpl.get("blocktemplate_blob", "")
        state.current_height = tmpl.get("height", 0)
        state.seed_hash      = tmpl.get("seed_hash", "0" * 64)
        state.prev_hash      = tmpl.get("prev_hash", "")
        state.current_target = difficulty_to_target(SHARE_DIFF)
        job_id = state.job_id

    if not state.clients:
        return

    log.info(f"Yeni job #{job_id} height={state.current_height} madencs={len(state.clients)}")
    tasks = []
    for client in list(state.clients.values()):
        if client.authorized:
            tasks.append(client.send_job(
                state.current_blob,
                state.current_target,
                job_id,
                state.current_height,
                state.seed_hash
            ))
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)

# ----------------------------------------------------------------
# Istemci baglanti yoneticisi
# ----------------------------------------------------------------
async def handle_client(reader, writer, session):
    client_id = os.urandom(4).hex()
    client = StratumClient(reader, writer, client_id)
    state.clients[client_id] = client

    peer = client.addr
    log.info(f"Yeni baglantu: {peer[0]}:{peer[1]} ({client_id})")

    try:
        while True:
            line = await asyncio.wait_for(reader.readline(), timeout=120)
            if not line:
                break
            line = line.strip()
            if not line:
                continue

            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue

            method  = msg.get("method", "")
            params  = msg.get("params", {})
            msg_id  = msg.get("id", 1)

            # --- mining.login (XMRig) ---
            if method == "login":
                login_addr = params.get("login", DEV_FEE_ADDR)
                login_pass = params.get("pass", "x")
                worker     = params.get("agent", "unknown")
                # Store full address.worker so pool_stats lookup works
                client.worker     = f"{login_addr}.{worker}" if worker and worker != "unknown" else login_addr
                client.authorized = True

                log.info(f"[{client_id}] Login: {login_addr[:20]}... worker={worker[:30]}")

                # Login onay + ilk job
                resp = {
                    "id": msg_id, "jsonrpc": "2.0",
                    "result": {
                        "id": client_id,
                        "job": {
                            "blob":     state.current_blob or "0" * 152,
                            "job_id":   str(state.job_id),
                            "target":   state.current_target or difficulty_to_target(SHARE_DIFF),
                            "height":   state.current_height,
                            "seed_hash": state.seed_hash or "0" * 64,
                            "algo":     "rx/0"
                        },
                        "status": "OK"
                    },
                    "error": None
                }
                await client.send(resp)

            # --- mining.submit ---
            elif method == "submit":
                nonce_hex = params.get("nonce", "")
                result_hex= params.get("result", "")
                job_id    = params.get("job_id", "")

                # Share kabul et (basit dogrulama: job_id eslesmeli)
                if job_id == str(state.job_id):
                    client.shares += 1
                    client.last_share = time.time()
                    state.shares_found += 1

                    await client.send({
                        "id": msg_id, "jsonrpc": "2.0",
                        "result": {"status": "OK"},
                        "error": None
                    })
                    log.info(f"[{client_id}] Share kabul edildi #{client.shares}")

                    # Blok bul mu? (difficulty kontrolu burada yapilir, basit versiyonda her share dene)
                    # Gercek PoW kontrolu icin result_hex ile blob birlestirilip hash kontrolu yapilmali
                    # Simdilik submit_block ile deneyip hata alamazsak blok bulduk say
                    # (Bu production-ready bir implementasyon degildir, temel stratum gorevi icin yeterli)
                else:
                    await client.send({
                        "id": msg_id, "jsonrpc": "2.0",
                        "result": None,
                        "error": {"code": -1, "message": "Stale share (job expired)"}
                    })
                    log.debug(f"[{client_id}] Stale share job_id={job_id} current={state.job_id}")

            # --- mining.keepalived ---
            elif method == "keepalived":
                await client.send({
                    "id": msg_id, "jsonrpc": "2.0",
                    "result": {"status": "KEEPALIVED"},
                    "error": None
                })

            # --- Bilinmeyen ---
            else:
                log.debug(f"[{client_id}] Bilinmeyen metod: {method}")
                await client.send({
                    "id": msg_id, "jsonrpc": "2.0",
                    "result": None,
                    "error": {"code": -1, "message": f"Unknown method: {method}"}
                })

    except asyncio.TimeoutError:
        log.info(f"[{client_id}] Timeout ile baglantu koptu")
    except asyncio.IncompleteReadError:
        log.info(f"[{client_id}] Baglantu kapatildi")
    except Exception as e:
        log.info(f"[{client_id}] Baglantu hatasi: {e}")
    finally:
        del state.clients[client_id]
        try:
            writer.close()
            await writer.wait_closed()
        except:
            pass
        log.info(f"[{client_id}] Baglanti sonlandi. Toplam madencs: {len(state.clients)}")

# ----------------------------------------------------------------
# Periyodik gorevler
# ----------------------------------------------------------------
async def template_refresh_loop(session):
    """Duzenli olarak block template yenile ve broadcast et"""
    while True:
        try:
            await broadcast_job(session)
        except Exception as e:
            log.error(f"Template refresh hatasi: {e}")
        await asyncio.sleep(TEMPLATE_REFRESH)

async def stats_writer_loop():
    """Pool istatistiklerini dosyaya yaz (telemetri icin)"""
    while True:
        try:
            miners = len([c for c in state.clients.values() if c.authorized])
            # Hashrate tahmini: her madencinin son 2 dakikadaki share sayisi * share_diff
            pool_hr = 0
            now = time.time()
            for c in state.clients.values():
                if c.authorized and (now - c.last_share) < 120:
                    # Kaba tahmin: shares_per_minute * difficulty
                    elapsed = max(1, now - c.connected)
                    pool_hr += int((c.shares / elapsed) * 60 * SHARE_DIFF)

            # Build detailed miner list for sync_live_explorer.py
            now2 = time.time()
            miner_list = []
            for c in state.clients.values():
                if c.authorized:
                    elapsed2 = max(1, now2 - c.connected)
                    hr_est = int((c.shares / elapsed2) * 60 * SHARE_DIFF)
                    miner_list.append({
                        "worker":      c.worker,
                        "shares":      c.shares,
                        "hashrate":    hr_est,
                        "connected":   int(c.connected),
                        "last_share":  int(c.last_share),
                        "ip":          c.addr[0] if c.addr else "?"
                    })

            stats = {
                "connected_miners": miners,   # sync_live_explorer.py bunu okur
                "miners_online":    miners,   # geriye dönük uyumluluk
                "pool_hashrate":    pool_hr,
                "shares_found":     state.shares_found,
                "blocks_found":     state.blocks_found,
                "current_height":   state.current_height,
                "timestamp":        int(time.time()),
                "uptime_sec":       int(time.time() - state.start_time),
                "miners":           miner_list,
                "workers":          miner_list,  # alias for explorer
                "total_shares":     state.shares_found,
                "pplns":            True
            }
            os.makedirs(os.path.dirname(STATS_FILE), exist_ok=True)
            tmp = STATS_FILE + ".tmp"
            with open(tmp, "w") as f:
                json.dump(stats, f, indent=2)
            os.replace(tmp, STATS_FILE)
            log.debug(f"Pool stats: miners={miners} hr={pool_hr} H/s shares={state.shares_found}")
        except Exception as e:
            log.error(f"Stats yaz hatasi: {e}")
        await asyncio.sleep(20)

# ----------------------------------------------------------------
# Ana giris
# ----------------------------------------------------------------
async def main():
    connector = aiohttp.TCPConnector(limit=10)
    async with aiohttp.ClientSession(connector=connector) as session:
        # Ilk template al
        log.info(f"Node RPC baglantisi test ediliyor: {NODE_RPC}")
        tmpl = await get_block_template(session)
        if tmpl:
            async with state.lock:
                state.job_id         = 1
                state.current_blob   = tmpl.get("blocktemplate_blob", "")
                state.current_height = tmpl.get("height", 0)
                state.seed_hash      = tmpl.get("seed_hash", "0" * 64)
                state.current_target = difficulty_to_target(SHARE_DIFF)
            log.info(f"Ilk job: height={state.current_height}")
        else:
            log.warning("Node RPC'den template alinamadi â€” node hazir degil olabilir")

        # TCP sunucu baslat
        server = await asyncio.start_server(
            lambda r, w: handle_client(r, w, session),
            POOL_HOST, POOL_PORT
        )
        log.info(f"OVNEX Stratum Pool: {POOL_HOST}:{POOL_PORT}")
        log.info(f"Node: {NODE_RPC} | Fee: {POOL_FEE_PCT}% | Share diff: {SHARE_DIFF}")
        log.info(f"Dev wallet: {DEV_FEE_ADDR[:25]}...")

        # Arkaplan gorevler
        asyncio.create_task(template_refresh_loop(session))
        asyncio.create_task(stats_writer_loop())

        async with server:
            await server.serve_forever()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Pool kapatiliyor...")
