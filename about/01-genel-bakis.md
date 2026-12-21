# 01 — Genel Bakış

## Proje kimliği

| Alan | Değer |
|---|---|
| Ad | **OVNEX Blockchain** |
| Ticker | **OVNX** |
| Sınıf | CPU-mineable Layer-1 blockchain |
| Fork tabanı | **Zephyr Protocol** (`ZephyrProtocol/zephyr`) |
| Soy ağacı | Monero (CryptoNote) → Zephyr Protocol → **OVNEX** |
| Konsensüs | Proof-of-Work / **RandomX** (CPU-only, ASIC-dirençli) |
| Gizlilik | RingCT + Stealth Address + Bulletproofs+ (Monero mirası) |
| Blok süresi | 60 saniye |
| Maks arz | 100.000.000 OVNX (8 ondalık) |
| Premine | %3 = 3.000.000 OVNX (genesis, tek çıktı) |
| Dev fee | %5, **protokol seviyesinde** (coinbase 2. çıktı) |
| Oracle / Djed / ZSD / ZRS | **KAPALI** (`HF_VERSION_DJED = 99`) |
| P2P / RPC / ZMQ | 28080 / 28081 / 28082 |
| Adres | `Wt...`, 98 karakter, Base58, network byte `0x2C` |
| Web sitesi | https://ovnex.io/ (Hostinger, canlı) |
| E-posta | info@ovnex.io |
| GitHub | `ovnexblockhain/ovnex-protocol-ovnex-core-` |
| Lisans | BSD-3-Clause (upstream Monero/Zephyr) |
| Sürüm | core 1.0.0 / desktop wallet 1.2.2 / extension 0.2.0 |

## OVNEX nedir — ve ne değildir

Kod tabanından ve `AI_MASTER_INSTRUCTIONS.md` / `WHITEPAPER.md`'den çıkan tanım:

**Nedir**
- Tek başına çalışan, dış servise bağımlı olmayan bir CPU madencilik coini.
- Monero/Zephyr mirasını taşıyan gizlilik zinciri (RingCT, ring imzalar, stealth adres).
- Geliştirme bütçesini protokol seviyesinde (%5 dev fee) toplayan bir model.
- Sıfır bütçe ile kurulmuş, ücretsiz katman altyapı üzerinde çalışan bir ağ.

**Değildir**
- Stablecoin platformu değil (Zephyr'in Djed/ZSD/ZRS mekanizması tümüyle devre dışı).
- Oracle'a bağımlı bir ağ değil (`ORACLE_FORK_HEIGHT`/Djed hardfork'ları 99'a sabit).
- EVM uyumlu bir ağ **değil** — MetaMask'a "custom RPC" olarak eklenemez
  (`CROSS_CHAIN_ROADMAP.md` bunu açıkça yazıyor; köprü ihtiyacının sebebi bu).
- Henüz "quantum-proof" değil — PQC programı **araştırma fazında**.

## Depo haritası (kök)

```
C:\Ovnex_Blockhain\
├── ovnex-core/               C++ daemon (Zephyr fork) — 961 MB (git geçmişi dahil)
├── ovnex-desktop-wallet/     Electron cüzdan (v1.2.2) — 982 MB (node_modules)
├── ovnex-browser-wallet/     Chrome MV3 uzantı (v0.2.0) — 182 KB
├── ovnex-website/            ovnex.io (PHP + statik, 117 dosya) — 92 MB
├── ovnex-pool/               Stratum havuzu (Python) — 34 KB
├── ovnex-explorer/           Blok gezgini + sync daemon — 49 KB
├── ovnex-bridge-dex/         Solidity kontratlar + relayer — 60 KB
├── rust-core/                wasm + indexer iskeletleri — 25 KB
├── mainnet-launcher/         .bat başlatıcılar + Linux binary'ler — 593 MB
├── marketing-kit/            Duyuru/listeleme metinleri — 52 KB
├── docs/                     Whitepaper, mining/node kılavuzu, security/ — 64 KB
├── qa/                       Playwright testleri + raporlar — 42 MB
├── blockchain_backup/        data.mdb (h=3937, 6.5 MB) + manifest
├── deploy_backup_20261210*   Hostinger site yedekleri (5 adet)
├── artifacts/web-recovery    Web kurtarma çıktıları
├── assets/                   Logo
├── data/presale_claims/      Presale talep dizini
├── .github/workflows/        deploy-hostinger.yml, build-desktop-wallet.yml
├── ovnex_config.json         ⚠️ DEĞİŞTİRİLEMEZ parametre dosyası
├── AGENT_STATE.json          Ajan devir-teslim durumu (FAZ 30)
├── HANDOVER_LOG.md           976 satırlık oturum günlüğü (FAZ 29→12)
└── AI_MASTER_INSTRUCTIONS.md Ajanlar için "anayasa" (6 kural)
```

## Mevcut durum (tek paragraf)

Zincir **h=3937'de donmuş** durumda: ana seed node (Instabox-2) ayakta ve
`stats.json`'u besliyor ama SSH yönetim erişimi kapalı (yalnızca publickey, panelden
anahtar eklenmesi gerekiyor), dolayısıyla madencilik/stratum yeniden başlatılamıyor.
Web sitesi, explorer, presale/faucet API'leri ve cüzdan indirmeleri canlı çalışıyor.
`api/rpc.php` gerçek node'a ancak bir reverse SSH tüneli varsa bağlanıyor; tünel yoksa
`stats.json` tabanlı sentetik yanıt dönüyor. Kaynak kodda %5 dev fee, 3M OVNX genesis
premine ve oracle'ın kapatılması **uygulanmış ve doğrulanmış** durumda.

Detay: [09-bulgular-ve-riskler.md](09-bulgular-ve-riskler.md).
