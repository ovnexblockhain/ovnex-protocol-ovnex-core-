# 07 — Durum ve Yol Haritası

## 1. FAZ kronolojisi (HANDOVER_LOG.md + AGENT_STATE.json)

| FAZ | Tarih | Özet |
|---|---|---|
| 1 | 2026-11-22 | Kuruluş: hafıza dosyaları, klasör iskeleti, Zephyr fork, config, build.yml |
| 2–4 | Kasım | Testnet/mainnet hazırlık, dev fee implementasyonu, ilk derlemeler |
| 5 | 2026-11-26 | v1.2.0 binary deploy, node kurulumu |
| 8–10 | 2026-11-29 | Cüzdan/anahtar üretimi, explorer, pool, ilk transferler |
| 11–12 | 2026-11-30 | `.exe` yayını, güvenlik temizliği, CI düzeltmeleri |
| 16 | 2026-12-02 | Azure ÖLDÜ; Instabox ana node; Daytona ikincil; stats.json canlı |
| 17 | 2026-12-06 | Zincir yedeği (h=3937), gitignore denetimi, otomatik stats sync, PQC dokümanları, video optimizasyonu |
| 21–22 | 2026-12-08 | Web düzeltmeleri, Playwright QA |
| 28 | 2026-12-13 | Yeni Instabox kurulumu, stats sync düzeltmesi, video 45MB→4MB+12MB, cüzdan RPC endpoint'leri güncellendi |
| 29 | 2026-12-20 | Rust-core iskeletleri, EnvSh/AlwaysData denemeleri |
| 30 | 2026-12-20 | **P0 güvenlik:** PAT git geçmişinden silindi, token'sız remote, `connect_ssh.py` temiz; `rpc.php` gerçek proxy + fallback; `update_stats.php` yükseklik koruması; cüzdan v1.2.2 ölü IP'lerden arındırıldı |

Son commit: `2437204 faz30: update AGENT_STATE machines/next_steps, HANDOVER_LOG FAZ30 entry`.

## 2. Neyin gerçekten bittiği (kod kanıtıyla)

| İş | Kanıt |
|---|---|
| Zincir çalıştı | 3.937 blok üretildi, `data.mdb` yedeği var |
| %5 dev fee | `construct_miner_tx` + `validate_miner_transaction` kodda ve bloklarda |
| %3 premine | Genesis tek çıktı 3M OVNX, validation zorunlu |
| Oracle kapalı | Tüm Djed hardfork'ları 99, reserve/yield = 0 |
| Web sitesi | ovnex.io canlı, 20+ sayfa, çok dilli, PWA |
| Explorer | stats.json + explorer.html çalışıyor |
| Masaüstü cüzdan | Electron 1.2.2, gerçek Ed25519/Keccak üretimi test vektörüyle doğrulanmış |
| Chrome uzantısı | v0.2.0, Playwright E2E PASSED |
| Kontratlar | `wOVNX.sol`, `OvnexBridge.sol`, `OvnexPresale.sol` yazıldı (deploy yok) |
| Güvenlik temizliği | PAT purge, gitignore audit, tehdit modeli, PQC yol haritası |

## 3. Neyin bitmediği

| İş | Neden |
|---|---|
| **Madencilik** | Instabox-2'ye SSH erişimi yok → `--start-mining` başlatılamıyor; h=3937'de donmuş |
| **P2P ağı** | `peers=0`; portlar NAT arkasında; birden fazla node birbirine bağlanamıyor |
| **Gerçek RPC** | `rpc.php` yalnız reverse SSH tüneli varsa gerçek node'a ulaşıyor |
| **Bridge/DEX** | Kontratlar deploy edilmedi, relayer test edilmedi, audit yok |
| **Presale teslimi** | Talepler manuel işleniyor; dağıtım otomasyonu yok |
| **Borsa listelemesi** | Başvurular taslak |
| **Rust/PQC modülleri** | Sadece iskelet; wasm derlemesi yok |
| **Cron otomasyonu** | Hiçbir ortamda kurulu değil |
| **Checkpoint'ler** | Gerçek hash'lerle doldurulmadı |

## 4. Sıradaki adımlar (AGENT_STATE `next_steps` önceliklendirilmiş)

**P0 — kullanıcı aksiyonu**
1. Instabox panelinden `ibssh_vq4r...` ve `ibssh_gvzd...` kullanıcılarına 2 SSH public key ekle.
2. Daytona panelinden aynı anahtarları ekle.
3. Eski GitHub PAT'i iptal et, yenisini `.ovnex_secrets.json`'a yaz.

**P1 — zincir canlandırma**
4. SSH açılınca: `ovnexd --start-mining <founder_addr> --mining-threads 1` → h=3938+
5. Reverse SSH tüneli (Instabox/EnvSh → Hostinger `127.0.0.1:28081`) → `rpc.php` gerçek node'a bağlanır
6. Stats pusher yeniden otomatik güncellemeye başlar

**P2 — dağıtım kalitesi**
7. GitHub Actions ile Ubuntu 22.04 uyumlu `ovnexd` derle (Boost 1.74 / ICU 70) → AlwaysData
8. Wallet v1.2.2 CI tetikle → GitHub Release v1.7.0
9. Birden fazla public node + DDNS ile gerçek P2P

**P3 — genişleme**
10. FAZ 31: `ovnex-crypto-wasm` MVP (wasm-pack build, keccak/ed25519 testleri)
11. Bridge testnet E2E + audit
12. Presale dağıtım otomasyonu

## 5. Ölçülebilir durum (son bilinen)

| Metrik | Değer | Kaynak |
|---|---|---|
| Yükseklik | 3.937 | `stats.json` / `data.mdb` |
| Son güncelleme | 2026-12-20T17:06Z | `AGENT_STATE.auto_stats_sync` |
| Peer (in/out) | 0 / 0 | stats.json |
| Zorluk | 1 (donmuş) | stats.json |
| Hashrate | 0 H/s | stats.json |
| Dolaşım (emisyon) | 3.000.000 OVNX | `already_generated_coins / 1e8` |
| Blok ödülü | 92,5064 OVNX (gerçek eğri; stats.json'daki 17,59 bayat) | `get_block_reward()` |
| Zincir boyutu | 6,5 MB | `blockchain_backup/data.mdb` |
