# 04 — Bileşenler (tek tek)

Her alt proje için: ne yapar, hangi dosyalar, durum, notlar.

---

## 4.1 `ovnex-core/` — C++ daemon (sistemin kalbi)

| | |
|---|---|
| Taban | Zephyr Protocol fork (Monero/CryptoNote soyu) |
| Dil / build | C++17, CMake, GitHub Actions |
| Binary | `ovnexd`, `ovnex-wallet-cli`, `ovnex-wallet-rpc`, `ovnex-miner` |
| Kod | `src/` altında 30+ modül (`cryptonote_core`, `blockchain_db`, `p2p`, `rpc`, `wallet`, `ringct`, `seraphis_crypto`, `hardforks`, `oracle`...) |
| Commit örneği | `528471b32` (dev fee total_reward düzeltmesi), `aadb1120c` (decimal 8 fix) |

**OVNEX'e özgü değiştirilmiş dosyalar:**

| Dosya | Değişiklik |
|---|---|
| `src/cryptonote_config.h` | Coin adı, arz, portlar, adres prefix, genesis tx, governance adresi, OVNEX dev fee/premine sabitleri, tüm Zephyr hardfork'ları 99 |
| `src/cryptonote_core/cryptonote_tx_utils.cpp` | `construct_miner_tx()` → %95/%5 split + deterministik dev fee çıktısı; `get_reserve_reward`/`get_yield_reward` → 0 |
| `src/cryptonote_core/blockchain.cpp` | `validate_miner_transaction()` yeniden yazıldı: genesis 3M premine kontrolü, 2 çıktı zorunluluğu, dev fee miktarı+anahtar doğrulaması |
| `src/cryptonote_basic/cryptonote_basic_impl.cpp` | `get_block_reward()` genesis'te 3M OVNX döner |
| `src/hardforks/hardforks.cpp` | 2 fork'luk mainnet takvimi (blok 0 ve 10) |
| `src/oracle/*` | Derleniyor ama hiçbir yerden çağrılmıyor (stub) |

**Doğrulama durumu:** Kod okunarak doğrulandı; binary üretimi CI'da. Zincir h=3937'ye
kadar gerçek bloklarla ilerlemiş → dev fee mantığı pratikte çalışmış.

---

## 4.2 `ovnex-pool/` — Stratum madencilik havuzu

| | |
|---|---|
| Dil | Python 3 (asyncio + aiohttp) |
| Giriş | `stratum_server.py` (port **3333**), `miner_stats_api.py` (port **8080**) |
| Servisler | `ovnex-pool.service`, `ovnex-pool-api.service` (systemd) |
| Node bağlantısı | `http://127.0.0.1:28081/json_rpc` |
| Havuz ücreti | `POOL_FEE_PCT = 1.0` |
| Başlangıç share zorluğu | `SHARE_DIFF = 1000` |
| Şablon yenileme | 15 sn |
| Stats | `pool_stats.json` |

**Protokol:** `mining.subscribe` / `mining.authorize` / `mining.submit` — XMRig,
xmr-stak, cpuminer-opt uyumlu. `DEV_FEE_ADDR` sabiti governance adresiyle aynı.

**Bilinen sınırlama:** Şablon/validate mantığı "basitleştirilmiş" — her share'i blok
adayı gibi değerlendiriyor (kod içi yorum: *"Blok bul mu? (difficulty kontrolu burada
yapilir, basit versiyonda her share dene)"*). Üretim için ciddi bir share-difficulty
hesabı gerekiyor.

---

## 4.3 `ovnex-explorer/` — Blok gezgini

| | |
|---|---|
| Frontend | `explorer.html` (550 satır, canlı sitede `ovnex.io/explorer.html`) |
| Backend | `sync_explorer.py` — `127.0.0.1:28081` RPC → `ovnex.io/api/stats.json` (paramiko SFTP/HTTPS) |
| Yardımcı | `stats.json.template` |
| Güncelleme | 15 sn (kod), belgelerde 60 sn |

Zincirden **son 10 blok başlığı** (`get_block_headers_range`), yükseklik, zorluk,
hashrate, peer sayısı çekilir. `update_stats.php` tarafında **yükseklik gerileme
koruması** var (FAZ 30).

---

## 4.4 `ovnex-website/` — ovnex.io (canlı)

117 dosya, PHP + statik HTML + çok dilli JSON. Hostinger'da
`/domains/ovnex.io/public_html/` altında yayında.

**Sayfalar (seçilmiş):**
`index.html` (57 KB, 834 satır), `about`, `wallet`, `mining`, `pool`, `explorer`,
`presale`, `bridge`, `faucet`, `whitepaper`, `roadmap`, `status`, `faq`, `glossary`,
`learn`, `mission`, `security`, `quantum`, `post-quantum`, `threat-model`,
`supply-chain`, `cold-storage`, `seed-security`, `clipboard-safety`, `terms`, `privacy`,
ve **kriptografi eğitim sayfaları**: `aes`, `des`, `rsa`, `ecc`, `sha`, `keccak`,
`base58`, `randomx`, `ringct`, `cryptography`.
**Çok dil:** `lang/` altında ~20 dil JSON'u (en, tr, de, fr, es, ar, zh, ja, ru...).
**Medya:** `media/` video (720p mp4 + webm), `assets/` logo, PWA `manifest.json` +
`service-worker.js`, `sitemap.xml`, `robots.txt`.

**PHP API'leri (`api/`):**

| Dosya | İşlev |
|---|---|
| `rpc.php` | **JSON-RPC HTTPS proxy.** 16 metoda izin verir. Önce `127.0.0.1:28081` (reverse SSH tüneli), yoksa `stats.json` tabanlı **sentetik** `get_info` döner (`_proxy: tunnel_live` / `stats_fallback`) |
| `update_stats.php` | Node telemetri alıcısı. `Authorization` / `X-API-Key` doğrulaması, API key'i web kökü dışındaki `private/ovnex_api_key.php`'den okur, `stats.json` + `block_history.json` (son 50 blok) + `update_log.txt` (200 satır) yazar |
| `stats.json` | Canlı zincir özeti (depodaki kopya bayat: `height: 0`) |
| `security.json` | Quantum/PQC durum beyanı |
| `summary.json.php` | CoinGecko/CMC/MiningPoolStats formatlı özet |
| `total_supply.php`, `circulating_supply.php` | Arz uç noktaları |
| `address_balance.php` | Adres bakiyesi (RPC üzerinden) |
| `explorer_search.php` | Blok/tx/adres arama |
| `faucet_claim.php` | Faucet talebi (24s rate limit) |
| `presale_claim.php` | Presale talebi (saatte 5/IP, aynı-origin CORS, TXID tekrar reddi) |
| `wallet_generate.php` | Web cüzdan anahtar üretimi |
| `presale_stats.json` | Presale sayaçları |

Kök seviyede ayrıca `rpc.php`, `update_stats.php`, `file_upload.php`, `htaccess_current.txt`
(alternatif/yedek kopyalar) var.

---

## 4.5 `ovnex-desktop-wallet/` — Electron masaüstü cüzdan

| | |
|---|---|
| Sürüm | **1.2.2** (`package.json`) |
| Runtime | Electron 28, Electron Builder 24 (nsis + portable) |
| Ana dosyalar | `main.js` (370), `renderer.js` (381), `preload.js` (36), `ovnex_crypto.js` (512), `OVNEX-GUI-Wallet.html` (747), `index.html` |
| Kripto | `ovnex_crypto.js` **v4** — sıfır harici bağımlılık: inline Keccak-256 (js-sha3 unrolled), Ed25519, AES-256-GCM |
| Kelime listesi | `monero_wordlist.txt` + `_wordlist_body.txt` (25 kelime seed) |
| Test | `test_wallet_vectors.js`, `test_vectors_full.js`, `verify*.py`, `debug_keccak*.mjs` (12+ debug varyantı — geçmiş hata ayıklama izleri) |

**`main.js` IPC yüzeyi:** `create-wallet`, `restore-wallet`, `open-wallet-dialog`,
`unlock-wallet`, `get-address`, `get-wallet-name`, `get-wallet-dir`, `list-wallets`,
`get-balance`, `get-network-stats`, `get-seed`, `get-transfers`, `send-transfer`,
`start-mining`, `stop-mining`, `mining-status`, `open-external`.

**Sınırlar:**
- `send-transfer` → `{ ok:false, error: 'Outgoing transactions require ovnex-wallet-rpc...' }`
  (giden işlemler cüzdandan yapılamıyor; CLI/RPC gerekli).
- `get-transfers` → boş dizi döner.
- `SEED_NODE = "ovnex.io:28080"`, `POOL_ADDR = "pool.ovnex.io:3333"`,
  `STATS_API = "https://ovnex.io/api/stats.json"`.
- Klasör 982 MB (node_modules + `dist/` + `build/` çıktıları), kurulum dosyası kökte:
  `OVNEX-Desktop-Wallet-Setup-v1.2.1.exe` (70 MB).

---

## 4.6 `ovnex-browser-wallet/` — Chrome uzantısı (MV3)

| | |
|---|---|
| Sürüm | **0.2.0** |
| İzinler | yalnızca `storage`; host: `https://ovnex.io/*` |
| CSP | `default-src 'none'; script-src 'self'; connect-src https://ovnex.io` |
| Dosyalar | `manifest.json`, `background.js` (18), `popup.html/js/css`, `crypto_ovnx.js` (394), `ovnex_crypto.js` (512), `icons/` |
| Paket | `ovnex-chrome-wallet-beta.zip`, canlıda `ovnex.io/downloads/...` |

**Yapabildikleri:** yerel `Wt...` adres üretimi, AES-256-GCM + PBKDF2(100k, SHA-256)
şifreli kasa, 25 kelime seed yedeği, canlı ağ/pool istatistiği.
**Yapamadıkları:** RingCT işlem imzalama, bakiye gösterimi (miktarlar gizli).

**E2E:** Playwright ile doğrulanmış (`AGENT_STATE.chrome_extension.e2e_test = PASSED`,
98 karakter adres, 0 konsol hatası).

> Not: `EXTENSION_THREAT_MODEL.md` "henüz uzantı yok" diyor → **bayat doküman** (B-07).

---

## 4.7 `ovnex-bridge-dex/` — köprü + DEX kontratları

| | |
|---|---|
| Stack | Hardhat 2.19, Solidity ^0.8.20, OpenZeppelin 5 |
| Kontratlar | `wOVNX.sol`, `contracts/OvnexBridge.sol`, `contracts/OvnexPresale.sol` |
| Script/relayer | `scripts/deploy.js`, `relayer/bridge_relayer.py` |
| Ağlar | `bsc`, `bsc_testnet`, `ethereum` |

**`wOVNX.sol`:** ERC-20/BEP-20, 18 ondalık, `MAX_SUPPLY = 100.000.000e18`.
Mint/burn yalnızca `bridgeAddress` (owner tarafından rotasyonlu), `Pausable`,
`Ownable2Step`, inline OZ arayüzleri (audit okunabilirliği için npm'siz).
L1 8 ondalık ↔ EVM 18 ondalık oranı: 1 OVNX = 1e8 atom ↔ 1 wOVNX = 1e18 wei.

**Durum:** **Deploy edilmemiş.** `CROSS_CHAIN_ROADMAP.md` gereksinimleri (audit,
reserve proof, testnet E2E) tamamlanmadan canlıya alınmaması gerektiğini yazıyor.
`test/` klasörü boş.

---

## 4.8 `rust-core/` — Rust + PQC iskeleti

| Modül | İçerik | Durum |
|---|---|---|
| `ovnex-crypto-wasm` | `Cargo.toml` + `src/lib.rs` | **İSKELET** — wasm-bindgen, sha3, ed25519-dalek; `wasm-pack build` yapılmamış |
| `ovnex-indexer-relayer` | `Cargo.toml` + `src/main.rs` | **İSKELET** — axum, tokio, reqwest, serde, sqlx |
| `docs/PQC_HYBRID_SPEC.md` | Hibrit PQC mimari taslağı | Belge |

README dürüst: modüllerin çoğu (keccak.rs, ed25519.rs, ml_dsa.rs, rpc.rs, db.rs, api.rs)
**yok**. Yerel makinede Rust kurulu değil; AlwaysData'da rustc/cargo 1.90 var ama
`wasm32-unknown-unknown` hedefi ve rustup yok.

---

## 4.9 `mainnet-launcher/` — Windows başlatıcılar + Linux binary'ler

| Dosya | İşlev |
|---|---|
| `1_START_SEED_NODE.bat` | `ovnexd.exe` başlatır, P2P 28080 / RPC 28081 / ZMQ 28082, veri dizini `%APPDATA%\ovnex-mainnet` |
| `2_OPEN_FOUNDER_WALLET.bat` | `ovnex-wallet-cli` ile kurucu cüzdanı açar |
| `3_START_SOLO_MINING.bat` | `ovnex-miner` solo madencilik (RandomX, %5 dev fee uyarısı, `MINING_ADDRESS` düzenlenmeli) |
| `linux-v1.0.0`, `-run29`, `v1.2.0`, `v1.2.0-final` | Linux binary setleri (`ovnexd`, `ovnex-wallet-cli`, `ovnex-wallet-rpc`, `lib/`, `run_ovnexd.sh`) |
| Arşivler | `ovnex-linux-x64-v1.1.0.tar.gz`, `-v1.2.0(-final).zip`, `-v1.2.2.tar.gz`, `-v1.2.3.tar.gz`, `ovnex-linux-x64-main-29.zip` |
| `sync_live_explorer.py` | Explorer köprüsünün kopyası |

593 MB — büyük ölçüde binary arşivleri. FAZ 28'de git takibinden çıkarıldı.

---

## 4.10 `docs/` ve `docs/security/`

| Dosya | Satır | İçerik |
|---|---|---|
| `WHITEPAPER.md` | 238 | Teknik whitepaper v1.0 (mimari, tokenomi, mining, güvenlik, DEX) |
| `MINING_GUIDE.md` | 236 | XMRig kurulumu, solo/pool, donanım önerileri |
| `NODE_SETUP.md` | 273 | `ovnexd` kurulumu, portlar, systemd |
| `security/THREAT_MODEL.md` | 177 | Tehdit modeli |
| `security/PQC_ROADMAP.md` | 177 | 3 fazlı post-kuantum planı |
| `security/cold_storage_policy.md` | 94 | Soğuk saklama politikası |
| `security/supply_chain.md` | 84 | Tedarik zinciri güvenliği |

Kök seviyede ayrıca `METRICS_DEFINITIONS.md` (109), `CROSS_CHAIN_ROADMAP.md` (94),
`EXTENSION_THREAT_MODEL.md` (98), `KNOWN_BURNED_ADDRESSES.md` (23),
`WEBSITE_FIX_REPORT.md` (rapor), `INSTABOX_APPEAL_DRAFT.md` (itiraz taslağı).

---

## 4.11 `marketing-kit/`

`1_BITCOINTALK_ANN_THREAD.txt`, `2_REDDIT_AND_DISCORD_POSTS.md`,
`3_TWITTER_VIRAL_THREAD.md`, `4_LISTING_APPLICATIONS.md`,
`coingecko_cmc_application.md`, `miningpoolstats_submission.md`,
`whitepaper_full.md`. Hepsi **taslak**; gönderim kanıtı yok.

---

## 4.12 `qa/`

Playwright testleri (`playwright_faz21.mjs`, `quick_faz22.mjs`,
`quick_overflow_test.mjs`), `visual_qa.py`, raporlar (`report.json`, `report.md`,
`playwright_faz21_report.json`) ve `screenshots/`. 42 MB — çoğu ekran görüntüsü.
Site duman testi + taşma/overflow görsel kontrolü yapılmış.

---

## 4.13 Yedek / arşiv klasörleri

| Klasör | İçerik |
|---|---|
| `blockchain_backup/` | `data.mdb` (6,5 MB, h=3937, sha256 `02AE4EBF...7F07`) + `backup_manifest.json` — **ağın tek tam zincir yedeği** |
| `deploy_backup_20261210` … `e` | Hostinger site yedeği (5 tarihsel kopya, `api/`, `assets/`, `.well-known/`, `errors/`) |
| `website_backup_faz18/` | FAZ 18 site yedeği (46 MB) |
| `artifacts/web-recovery/` | Web kurtarma çıktıları |
| `assets/` | `ovnex_logo.png` |
| `data/presale_claims/` | Presale talep dizini (`index.html` koruma) |
