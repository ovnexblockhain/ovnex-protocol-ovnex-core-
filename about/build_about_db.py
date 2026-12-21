#!/usr/bin/env python3
"""
build_about_db.py — OVNEX sistem dokümantasyonu veritabanını üretir.

Kaynak : about/about.json  (+ script içinde tanımlı statik tablolar)
Çıktı  : about/ovnex.db   (SQLite 3)

Yeniden üretmek için:
    python about/build_about_db.py

Not: Hiçbir gizli değer (token, seed, private key, parola) bu veritabanına yazılmaz.
"""

import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "about.json")
DB = os.path.join(HERE, "ovnex.db")


def _lang_of(c):
    """Bileşen için dil etiketi: language -> stack[0] -> ''."""
    if c.get("language"):
        return c["language"]
    stack = c.get("stack")
    if isinstance(stack, list) and stack:
        return stack[0]
    return ""


def main():
    with open(SRC, "r", encoding="utf-8") as f:
        d = json.load(f)

    if os.path.exists(DB):
        os.remove(DB)

    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    # ── Şema ──────────────────────────────────────────────────────────────
    cur.executescript(
        """
        CREATE TABLE db_meta (
            key   TEXT PRIMARY KEY,
            value TEXT
        );

        CREATE TABLE project (
            id      INTEGER PRIMARY KEY,
            name    TEXT, ticker TEXT, class TEXT, consensus TEXT, privacy TEXT,
            fork_base TEXT, lineage TEXT, license TEXT,
            website TEXT, email TEXT, github TEXT,
            core_version TEXT, latest_commit TEXT,
            genesis_timestamp INTEGER, genesis_time_utc TEXT,
            height INTEGER, frozen INTEGER, mining_active INTEGER,
            peers INTEGER, difficulty INTEGER, hashrate_hs INTEGER,
            last_stats_update TEXT, chain_size_mb REAL
        );

        CREATE TABLE network_params (
            key         TEXT PRIMARY KEY,
            value       TEXT,
            unit        TEXT,
            note        TEXT
        );

        CREATE TABLE hardforks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            network     TEXT,
            version     INTEGER,
            height      INTEGER,
            timestamp   INTEGER,
            purpose     TEXT
        );

        CREATE TABLE tokenomics (
            key   TEXT PRIMARY KEY,
            value TEXT
        );

        CREATE TABLE premine_allocation (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            purpose     TEXT,
            percent     INTEGER,
            ovnx        INTEGER
        );

        CREATE TABLE components (
            id          TEXT PRIMARY KEY,
            name        TEXT,
            path        TEXT,
            language    TEXT,
            size_mb     REAL,
            status      TEXT,
            notes       TEXT
        );

        CREATE TABLE component_files (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            component_id TEXT REFERENCES components(id),
            file         TEXT,
            role         TEXT
        );

        CREATE TABLE infrastructure (
            id      TEXT PRIMARY KEY,
            role    TEXT,
            host    TEXT,
            port    INTEGER,
            os      TEXT,
            status  TEXT,
            notes   TEXT
        );

        CREATE TABLE services (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT,
            host        TEXT,
            port        INTEGER,
            protocol    TEXT,
            status      TEXT
        );

        CREATE TABLE api_endpoints (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            path     TEXT,
            method   TEXT,
            purpose  TEXT,
            scope    TEXT
        );

        CREATE TABLE wallets (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            label   TEXT,
            address TEXT,
            note    TEXT
        );

        CREATE TABLE security_notes (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            area     TEXT,
            status   TEXT,
            detail   TEXT
        );

        CREATE TABLE phases (
            id      TEXT PRIMARY KEY,
            date    TEXT,
            summary TEXT
        );

        CREATE TABLE findings (
            id       TEXT PRIMARY KEY,
            severity TEXT,
            title    TEXT,
            area     TEXT,
            status   TEXT
        );

        CREATE TABLE fixes_applied (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            file   TEXT,
            change TEXT,
            verified TEXT
        );

        CREATE TABLE metrics (
            metric      TEXT PRIMARY KEY,
            formula     TEXT,
            reliability TEXT,
            notes       TEXT
        );

        CREATE TABLE docs_index (
            path   TEXT PRIMARY KEY,
            lines  INTEGER,
            topic  TEXT
        );

        CREATE TABLE tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            priority    TEXT,
            description TEXT,
            status      TEXT
        );

        CREATE VIEW v_status AS
            SELECT name, ticker, height, peers, mining_active, frozen,
                   last_stats_update, core_version
            FROM project;

        CREATE VIEW v_open_p0 AS
            SELECT id, title, area, status FROM findings WHERE severity = 'P0';

        CREATE VIEW v_open_findings AS
            SELECT id, severity, title, area, status
            FROM findings WHERE status LIKE 'open%' OR status = 'partial'
            ORDER BY severity;
        """
    )

    # ── project ───────────────────────────────────────────────────────────
    p = d["project"]
    ns = p["network_status"]
    cur.execute(
        """INSERT INTO project (id,name,ticker,class,consensus,privacy,fork_base,lineage,
               license,website,email,github,core_version,latest_commit,genesis_timestamp,
               genesis_time_utc,height,frozen,mining_active,peers,difficulty,hashrate_hs,
               last_stats_update,chain_size_mb)
           VALUES (1,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            p["name"], p["ticker"], p["class"], p["consensus"], p["privacy"],
            p["fork_base"], p["lineage"], p["license"], p["website"], p["email"],
            p["github"], p["core_version"], p["latest_commit"],
            p["genesis_timestamp"], p["genesis_time_utc"],
            ns["height"], int(ns["frozen"]), int(ns["mining_active"]),
            ns["peers"], ns["difficulty"], ns["hashrate_hs"],
            ns["last_stats_update"], ns["chain_size_mb"],
        ),
    )

    # ── network_params ────────────────────────────────────────────────────
    np_ = d["network_params"]
    rows = [
        ("max_supply_ovnx", np_["max_supply_ovnx"], "OVNX", "nominal curve cap"),
        ("atomic_units_per_ovnx", np_["atomic_units_per_ovnx"], "atomic", ""),
        ("decimals", np_["decimals"], "places", ""),
        ("block_time_seconds", np_["block_time_seconds"], "s", "target"),
        ("money_supply_atomic", np_["money_supply_atomic"], "atomic", "MONEY_SUPPLY"),
        ("emission_speed_factor_per_minute", np_["emission_speed_factor_per_minute"], "", "EMISSION_SPEED_FACTOR_PER_MINUTE"),
        ("emission_shift", np_["emission_shift"], "bits", "reward = (MONEY_SUPPLY - generated) >> 19"),
        ("final_subsidy_per_minute_atomic", np_["final_subsidy_per_minute_atomic"], "atomic", "tail emission 0.01 OVNX/min"),
        ("premine_percent", np_["premine_percent"], "%", ""),
        ("premine_ovnx", np_["premine_ovnx"], "OVNX", "genesis single output"),
        ("premine_atomic", np_["premine_atomic"], "atomic", ""),
        ("dev_fee_percent", np_["dev_fee_percent"], "%", "consensus enforced"),
        ("miner_percent", np_["miner_percent"], "%", ""),
        ("first_post_genesis_block_reward_ovnx", np_["first_post_genesis_block_reward_ovnx"], "OVNX", ""),
        ("unlock_window_blocks", np_["unlock_window_blocks"], "blocks", "CRYPTONOTE_MINED_MONEY_UNLOCK_WINDOW"),
        ("p2p_port", np_["ports"]["p2p"], "port", "mainnet"),
        ("rpc_port", np_["ports"]["rpc"], "port", "mainnet"),
        ("zmq_port", np_["ports"]["zmq"], "port", "mainnet"),
        ("address_prefix_string", np_["address"]["prefix_string"], "", ""),
        ("address_length", np_["address"]["length"], "chars", ""),
        ("address_base58_prefix_hex", np_["address"]["base58_prefix_hex"], "hex", ""),
        ("address_network_byte", np_["address"]["network_byte"], "byte", ""),
    ]
    cur.executemany("INSERT INTO network_params (key,value,unit,note) VALUES (?,?,?,?)", rows)

    # ── hardforks ─────────────────────────────────────────────────────────
    for net in ("mainnet", "testnet", "stagenet"):
        for hf in d["hardforks"][net]:
            cur.execute(
                "INSERT INTO hardforks (network,version,height,timestamp,purpose) VALUES (?,?,?,?,?)",
                (net, hf["version"], hf["height"], hf["timestamp"], hf.get("purpose", "")),
            )
    for k, v in d["hardforks"]["disabled_versions"].items():
        cur.execute(
            "INSERT INTO hardforks (network,version,height,timestamp,purpose) VALUES (?,?,?,?,?)",
            ("disabled", None, v, None, k + " sabit 99/99999999 — asla aktif olmaz"),
        )

    # ── tokenomics ────────────────────────────────────────────────────────
    t = d["tokenomics"]
    presale = t["presale"]
    pairs = [
        ("premine_onchain_enforcement", "none (genesis tek çıktı)"),
        ("wrapped_asset", "wOVNX ERC-20/BEP-20, 18 decimals, not deployed"),
        ("exchange_listing", "none"),
        ("presale_price_usd_per_ovnx", presale["price_usd_per_ovnx"]),
        ("presale_ovnx_per_usd", presale["ovnx_per_usd"]),
        ("presale_min_usd", presale["min_usd"]),
        ("presale_max_usd", presale["max_usd"]),
        ("presale_allocation_ovnx", presale["allocation_ovnx"]),
        ("presale_allocation_value_usd", presale["allocation_value_usd"]),
        ("presale_fulfillment", presale["fulfillment"]),
        ("faucet_limits", t["faucet"]["limits"]),
        ("faucet_fulfillment", t["faucet"]["fulfillment"]),
    ]
    cur.executemany("INSERT INTO tokenomics (key,value) VALUES (?,?)",
                    [(k, json.dumps(v) if isinstance(v, (list, dict)) else str(v)) for k, v in pairs])

    for a in t["premine_allocation_plan"]:
        cur.execute("INSERT INTO premine_allocation (purpose,percent,ovnx) VALUES (?,?,?)",
                    (a["purpose"], a["percent_of_premine"], a["ovnx"]))

    # ── components + files ────────────────────────────────────────────────
    comp_files = {
        "ovnex-core": [
            ("src/cryptonote_config.h", "coin params, genesis tx, dev fee, hardfork disable"),
            ("src/cryptonote_core/cryptonote_tx_utils.cpp", "construct_miner_tx 95/5 split + deterministic dev-fee output"),
            ("src/cryptonote_core/blockchain.cpp", "validate_miner_transaction rewrote (premine + dev fee)"),
            ("src/cryptonote_basic/cryptonote_basic_impl.cpp", "get_block_reward genesis premine 3M OVNX"),
            ("src/hardforks/hardforks.cpp", "2-fork mainnet schedule"),
            ("src/oracle/pricing_record.cpp", "compiled but never called (stub)"),
            (".github/workflows/build.yml", "Linux + Windows CI build"),
        ],
        "ovnex-pool": [
            ("stratum_server.py", "Stratum JSON-RPC pool on :3333"),
            ("miner_stats_api.py", "per-miner stats HTTP API on :8080"),
            ("ovnex-pool.service", "systemd unit"),
        ],
        "ovnex-explorer": [
            ("explorer.html", "frontend"),
            ("sync_explorer.py", "RPC -> stats.json sync daemon"),
        ],
        "ovnex-website": [
            ("index.html", "landing page"),
            ("api/rpc.php", "JSON-RPC proxy with stats fallback"),
            ("api/update_stats.php", "telemetry receiver + block_history"),
            ("api/presale_claim.php", "presale claims"),
            ("api/faucet_claim.php", "faucet claims"),
            ("lang/", "~20 language JSON files"),
        ],
        "ovnex-desktop-wallet": [
            ("main.js", "Electron main + IPC handlers"),
            ("ovnex_crypto.js", "zero-dep Keccak/Ed25519/Base58/AES engine"),
            ("OVNEX-GUI-Wallet.html", "GUI + RPC connect"),
            ("index.html", "preload-safe UI"),
        ],
        "ovnex-browser-wallet": [
            ("manifest.json", "MV3, storage-only"),
            ("popup.js", "vault + address generation"),
            ("ovnex_crypto.js", "shared crypto engine"),
        ],
        "ovnex-bridge-dex": [
            ("wOVNX.sol", "wrapped OVNX ERC-20"),
            ("contracts/OvnexBridge.sol", "lock/mint bridge"),
            ("contracts/OvnexPresale.sol", "presale contract"),
            ("relayer/bridge_relayer.py", "off-chain relayer"),
        ],
        "rust-core": [
            ("ovnex-crypto-wasm/src/lib.rs", "wasm skeleton"),
            ("ovnex-indexer-relayer/src/main.rs", "axum indexer skeleton"),
            ("docs/PQC_HYBRID_SPEC.md", "PQC hybrid spec draft"),
        ],
        "mainnet-launcher": [
            ("1_START_SEED_NODE.bat", "seed node launcher"),
            ("2_OPEN_FOUNDER_WALLET.bat", "founder wallet CLI"),
            ("3_START_SOLO_MINING.bat", "solo miner launcher"),
        ],
        "blockchain_backup": [
            ("data.mdb", "chain backup h=3937 sha256 02AE4EBF...7F07"),
            ("backup_manifest.json", "backup metadata"),
        ],
    }

    for c in d["components"]:
        cur.execute(
            "INSERT INTO components (id,name,path,language,size_mb,status,notes) VALUES (?,?,?,?,?,?,?)",
            (
                c["id"], c["name"], c["path"],
                _lang_of(c),
                c.get("size_mb"),
                c.get("status", ""),
                json.dumps({k: v for k, v in c.items()
                            if k not in ("id", "name", "path", "language", "size_mb", "status")},
                           ensure_ascii=False),
            ),
        )
        for fpath, role in comp_files.get(c["id"], []):
            cur.execute("INSERT INTO component_files (component_id,file,role) VALUES (?,?,?)",
                        (c["id"], fpath, role))

    # ── infrastructure ────────────────────────────────────────────────────
    infra = d["infrastructure"]
    notes = {
        "hostinger": "FTP deploy + SSH 65002; web root /domains/ovnex.io/public_html",
        "instabox_2": "primary seed node; SSH publickey-only, management blocked",
        "instabox_old": "auth fail",
        "instabox_1": "SSH key not added to panel",
        "daytona_1": "workspace expired",
        "daytona_2": "workspace expired",
        "environment_sh": "ephemeral, credentials rotate; ovnexd blocked by ICU/lib mismatch",
        "alwaysdata": "ovnexd stack smashing (bundled GLIBC clash); 524GB free disk",
        "azure": "dead since FAZ 16",
    }
    for key, v in infra.items():
        cur.execute(
            "INSERT INTO infrastructure (id,role,host,port,os,status,notes) VALUES (?,?,?,?,?,?,?)",
            (
                key,
                v.get("role", ""),
                v.get("host", ""),
                v.get("port") or v.get("ssh_port"),
                v.get("os", ""),
                v.get("status", ""),
                notes.get(key, ""),
            ),
        )

    # ── services ──────────────────────────────────────────────────────────
    cur.executemany(
        "INSERT INTO services (name,host,port,protocol,status) VALUES (?,?,?,?,?)",
        [
            ("ovnexd P2P", "instabox-2", 28080, "TCP", "NAT-blocked"),
            ("ovnexd RPC", "instabox-2", 28081, "HTTP JSON-RPC", "loopback only"),
            ("ovnexd ZMQ", "instabox-2", 28082, "ZMQ", "internal"),
            ("stratum pool", "pool.ovnex.io", 3333, "Stratum", "stopped (no miner)"),
            ("pool stats api", "pool.ovnex.io", 8080, "HTTP", "stopped"),
            ("website HTTPS", "ovnex.io", 443, "HTTPS", "live"),
            ("rpc proxy", "ovnex.io", 443, "HTTPS POST /api/rpc.php", "fallback mode"),
            ("telemetry receiver", "ovnex.io", 443, "HTTPS POST /api/update_stats.php", "live"),
            ("ftp deploy", "hostinger", 21, "FTP", "CI-only"),
            ("ssh web", "hostinger", 65002, "SSH", "active"),
        ],
    )

    # ── api_endpoints ─────────────────────────────────────────────────────
    for e in d["api_endpoints"]:
        cur.execute("INSERT INTO api_endpoints (path,method,purpose,scope) VALUES (?,?,?,?)",
                    (e["path"], e["method"], e["purpose"], "https://ovnex.io"))

    # ── wallets ───────────────────────────────────────────────────────────
    cur.execute("INSERT INTO wallets (label,address,note) VALUES (?,?,?)",
                ("governance_dev_fund / founder / burned-test",
                 d["wallets"]["governance_dev_fund"],
                 "Ayni adres 3 rolde: dev fee alicisi (konsensus), kurucu cuzdan, yakilmis test adresi. Bkz B-02."))
    pw = d["tokenomics"]["presale"]["wallets"]
    for label, addr in (("presale EVM/BSC", pw["evm"]),
                        ("presale TRON", pw["tron"]),
                        ("presale Solana", pw["solana"])):
        cur.execute("INSERT INTO wallets (label,address,note) VALUES (?,?,?)",
                    (label, addr, "Presale tahsilat adresi (private key AGENT_STATE.json icinde - B-01)"))

    # ── security_notes ────────────────────────────────────────────────────
    sec = [
        ("secrets", "OK", "ozel dosyalar .gitignore kapsaminda; git history denetimi temiz (2026-12-06)"),
        ("github_pat", "OK", "FAZ 30'da git gecmisinden silindi (filter-repo), remote token'siz"),
        ("agent_state", "RISK", "presale/EVM/TRON/Solana private key'leri duz metin; founder+admin parolalari (B-01)"),
        ("governance_address", "RISK", "dev fee adresi yakilmis test adresi olarak belgelenmis (B-02)"),
        ("testnet_devfee", "RISK", "testnet/stagenet governance PLACEHOLDER -> dev fee madencilere gidiyor (B-03)"),
        ("api_key", "WARN", "update_stats.php icindeki legacy API key rotasyon bekliyor"),
        ("rpc_proxy", "WARN", "tunel yokken sentetik stats.json verisi donuyor (B-06)"),
        ("checkpoints", "WARN", "gercek OVNX blok hash'leri ile doldurulmadi (B-13)"),
        ("bridge", "PLAN", "kontratlar yazildi, deploy/audit yok"),
        ("pqc", "PLAN", "arastirma fazi; mainnet_pqc=false"),
        ("ringct", "OK", "miktarlar gizli; bakiye/adres dagilimi zincirden okunamaz"),
        ("two_output_rule", "OK", "governance adresi tanimliyken 2 coinbase ciktisi zorunlu -> dev fee bypass imkansiz"),
    ]
    cur.executemany("INSERT INTO security_notes (area,status,detail) VALUES (?,?,?)", sec)

    # ── phases ────────────────────────────────────────────────────────────
    cur.executemany("INSERT INTO phases (id,date,summary) VALUES (?,?,?)",
                    [(ph["id"], ph["date"], ph["summary"]) for ph in d["phases"]])

    # ── findings ──────────────────────────────────────────────────────────
    cur.executemany("INSERT INTO findings (id,severity,title,area,status) VALUES (?,?,?,?,?)",
                    [(f["id"], f["severity"], f["title"], f["area"], f.get("status", "open"))
                     for f in d["findings"]])

    for fx in d.get("fixes_applied", []):
        cur.execute("INSERT INTO fixes_applied (file,change,verified) VALUES (?,?,?)",
                    (fx["file"], fx["change"], fx.get("verified", "")))

    # ── tasks ─────────────────────────────────────────────────────────────
    prio = ["P0", "P0", "P1", "P1", "P1", "P2", "P2", "P2", "P3", "P3"]
    for i, s in enumerate(d["next_steps"]):
        cur.execute("INSERT INTO tasks (priority,description,status) VALUES (?,?,?)",
                    (prio[i] if i < len(prio) else "P3", s, "open"))

    # ── metrics ───────────────────────────────────────────────────────────
    cur.executemany(
        "INSERT INTO metrics (metric,formula,reliability,notes) VALUES (?,?,?,?)",
        [
            ("max_supply", "sabit MONEY_SUPPLY = 100000000", "dogru", "zincir parametresi"),
            ("circulating_supply", "already_generated_coins / 1e8", "yanlis etiket",
             "aslinda toplam emisyon; RingCT nedeniyle gercek dolasim olculemez (B-11)"),
            ("hashrate", "difficulty / block_time(60)", "dogru", "ovnexd RPC"),
            ("pool_hashrate", "pool_stats.json -> hashrate", "yanlis etiket", "havuz hash'i ag hash'i gibi sunuluyor"),
            ("founder_balance", "kurucu cuzdan bakiyesi (~3.34M OVNX)", "kismi",
             "premine + dev fee birikimi; circulating_supply'dan buyuk gorunuyor"),
            ("block_reward_ovnx", "get_block_reward()", "dogru", "17.592 OVNX ilk blok"),
            ("dev_fee", "block_reward * 5 / 100", "dogru", "consensus enforced"),
        ],
    )

    # ── docs_index ────────────────────────────────────────────────────────
    docs = [
        ("docs/WHITEPAPER.md", 238, "teknik whitepaper v1.0"),
        ("docs/MINING_GUIDE.md", 236, "XMRig kurulum ve madencilik"),
        ("docs/NODE_SETUP.md", 273, "ovnexd kurulumu"),
        ("docs/security/THREAT_MODEL.md", 177, "tehdit modeli"),
        ("docs/security/PQC_ROADMAP.md", 177, "post-kuantum yol haritasi"),
        ("docs/security/cold_storage_policy.md", 94, "soguk saklama"),
        ("docs/security/supply_chain.md", 84, "tedarik zinciri"),
        ("METRICS_DEFINITIONS.md", 109, "metrik tanimlari ve bilinen tutarsizliklar"),
        ("CROSS_CHAIN_ROADMAP.md", 94, "kopru/EVM plani"),
        ("EXTENSION_THREAT_MODEL.md", 98, "uzanti tehdit modeli (bayat - B-07)"),
        ("KNOWN_BURNED_ADDRESSES.md", 23, "yakilmis adresler"),
        ("AI_MASTER_INSTRUCTIONS.md", 246, "ajan anayasasi (6 kural)"),
        ("HANDOVER_LOG.md", 976, "oturum gunlugu"),
        ("AGENT_STATE.json", 0, "ajan devir-teslim durumu (FAZ 30)"),
    ]
    cur.executemany("INSERT INTO docs_index (path,lines,topic) VALUES (?,?,?)", docs)

    # ── meta ──────────────────────────────────────────────────────────────
    meta = {
        "generated_by": "about/build_about_db.py",
        "source": "about/about.json + static tables",
        "schema_version": d["meta"]["schema_version"],
        "contains_secrets": "false",
        "project": "OVNEX (OVNX)",
        "height_at_scan": str(d["project"]["network_status"]["height"]),
    }
    cur.executemany("INSERT INTO db_meta (key,value) VALUES (?,?)", list(meta.items()))

    con.commit()

    # ── özet ──────────────────────────────────────────────────────────────
    tables = [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    views = [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")]
    print("DB:", DB)
    print("Tablolar:", len(tables), "->", ", ".join(tables))
    print("View'lar:", ", ".join(views))
    for tname in tables:
        n = cur.execute("SELECT COUNT(*) FROM %s" % tname).fetchone()[0]
        print(f"  {tname:22s} {n:4d} satir")
    con.close()


if __name__ == "__main__":
    main()
