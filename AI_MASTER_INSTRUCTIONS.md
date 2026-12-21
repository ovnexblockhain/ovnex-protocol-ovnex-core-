# OVNEX BLOCKCHAIN — AI MASTER INSTRUCTIONS
## "Hafıza & Anayasa" Dosyası / Memory & Constitution File
### Version: 1.0 | Created: 2026-11-22 | Phase: PHASE_1_INIT

> **TÜM AI AJANLARI İÇİN ZORUNLU OKUMA — MANDATORY READ FOR ALL AI AGENTS**
> Bu dosyayı okumadan hiçbir kod değişikliği yapamazsın.
> You MUST read this file before making any code changes.

---

## 1. PROJECT IDENTITY / PROJE KİMLİĞİ

| Parametre | Değer |
|---|---|
| **Project Name** | OVNEX Blockchain |
| **Ticker Symbol** | OVNX |
| **Config File** | `ovnex_config.json` (IMMUTABLE — değiştirme) |
| **State File** | `AGENT_STATE.json` (her işlem sonrası güncelle) |
| **GitHub Repo** | `https://github.com/batikentdurna/ovnex-protocol-ovnex-core-` |
| **Official Website** | `https://ovnex.io/` |
| **Official Email** | `info@ovnex.io` |
| **Phase** | PHASE_1_INIT |

---

## 2. ARCHITECTURE / MİMARİ

OVNEX is a **CPU-mineable Layer-1 blockchain** forked from **Zephyr Protocol**
(which itself is a fork of Monero/CryptoNote lineage).

```
Monero (CryptoNote) → Zephyr Protocol → OVNEX Blockchain
```

**Core Properties:**
- **Consensus:** Proof-of-Work, RandomX algorithm (CPU-only, ASIC-resistant)
- **Privacy:** RingCT + Stealth Addresses (inherited from Monero lineage)
- **Fork Base:** ZephyrProtocol/zephyr (GitHub, last active June 2025)
- **What OVNEX is:** A pure, standalone CPU-mineable Layer-1 coin — NO external oracle dependency, NO stablecoin mechanism, NO cross-chain relay required at genesis.
- **What OVNEX is NOT:** A stablecoin platform, a DeFi protocol, or an oracle-dependent network.

---

## 3. TOKENOMICS / TOKEN EKONOMİSİ

| Parametre | Değer |
|---|---|
| **Max Supply** | 100,000,000 OVNX (100 Milyon) |
| **Decimal Places** | 8 (1 OVNX = 100,000,000 atomic units) |
| **Block Time** | 60 saniye (target) |
| **Premine** | %3 = 3,000,000 OVNX (Genesis Block'ta) |
| **Dev Fee** | %5 (Her blok ödülünün %5'i — protokol seviyesinde) |
| **Mining** | Kalan %95 blok ödülü madencilere |
| **Premine Kullanımı** | Likidite sağlama + Bridge başlangıç sermayesi + Kurucu harcamaları |

### Dev Fee Mechanism (Protokol Seviyesi — Hardcoded)
Her üretilen blokta coinbase transaction iki çıktı (output) içerecek:
1. **Madenci Output:** `block_reward * 95 / 100`
2. **Dev Fund Output:** `block_reward * 5 / 100` → `DEV_FUND_ADDRESS` (cryptonote_config.h içinde sabit)

Bu mekanizma C++ daemon içinde hardcoded olacak. Hiçbir madenci veya pool operatörü bunu bypass edemez.

---

## 4. NETWORK PORTS / AĞ PORTLARI

| Port | Kullanım |
|---|---|
| **28080** | P2P (node-to-node iletişim) |
| **28081** | RPC (wallet ve uygulama erişimi) |
| **28082** | ZMQ (event yayını) |

---

## 5. BUILD STRATEGY / DERLEME STRATEJİSİ

### ⚠️ KRİTİK KURAL: YEREL PC'DE C++ DERLEME YAPILMAYACAK

- **Yerel ortam:** Windows, 16GB RAM, RX560 GPU — C++ derlemesi için UYGUN DEĞİL
- **Bütçe:** 0 TL
- **Derleme Yöntemi:** GitHub Actions CI/CD (Ücretsiz tier, bulut sunucuları)

### GitHub Actions Build Parametreleri
```yaml
# Zorunlu cmake flags:
# -DUSE_UPNP=OFF        → miniupnp issue #62 bypass (Zephyr open bug)
# -DBUILD_TESTS=OFF     → build süresini kısalt
# -DCMAKE_BUILD_TYPE=Release
# -j2                   → free-tier 2-core runner RAM limiti koru (7GB)
# ccache                → zorunlu, sonraki build'ları ~20 dk'ya indirir

# Artifact path'lerini düzelt:
# Zephyr'in depends.yml içinde hardcoded "monero/monero" path'leri var
# → Bunları "ovnex-protocol/ovnex-core" ile değiştir
```

### Build Targets
| Platform | Method | Expected Time |
|---|---|---|
| Linux (Ubuntu 22.04) | Native apt deps + cmake | ~90-120 dk (cold), ~20 dk (cached) |
| Windows (.exe) | MSYS2 + mingw | ~90 dk (cold), ~25 dk (cached) |
| macOS | Homebrew + cmake | ~60 dk (cold) |

---

## 6. ZEPHYR FORK — KRİTİK FARKLAR / CRITICAL DIFFERENCES FROM ZEPHYR

### ⚠️ ORACLE VE STABLECOİN MEKANİZMASI — DEVRE DIŞI BIRAKILACAK

Zephyr Protocol, kendi içinde **Djed Protocol** tabanlı iki stablecoin barındırır:
- **ZSD** (Zephyr Stable Dollar) — fiyat sabitlenmiş coin
- **ZRS** (Zephyr Reserve Shares) — rezerv token

Bu mekanizma, dış dünyadan fiyat verisi çeken bir **Pricing Oracle** sunucusuna bağımlıdır.

**OVNEX bu mekanizmayı KULLANMAYACAK ve KULLANAMAZ çünkü:**
1. Dış oracle sunucusu sıfır bütçede sürdürülemez
2. OVNEX saf, bağımsız bir CPU coini olarak tasarlanmıştır
3. Oracle bağımlılığı zinciri dış servislere mahkum eder

### ÇÖZÜM STRATEJİSİ (Task 3 ve Task 4'te uygulanacak):

**Seçenek A — Tercih Edilen:** Oracle/stablecoin transaction type'larını ve Djed mekanizmasını kaynak koddan tamamen çıkar. Sadece standart CryptoNote transfer tx'lerini bırak.

**Seçenek B — Fallback:** Oracle activation hardfork yüksekliğini `ORACLE_FORK_HEIGHT = 99999999` olarak ayarla. Bu, Oracle'ın pratikte hiçbir zaman aktive olmayacağı anlamına gelir (100 milyon blok = ~190 yıl). Ağ standart Monero gibi çalışır.

**KURAL: Hangi ajan Task 3'ü uygularsa, bu iki seçenekten birini seçmeli ve AGENT_STATE.json'a kaydetmelidir.**

### DİĞER ZEPHYR FARKLARI:
- Coin ismi, ticker, adres prefix tamamen değiştirilecek (OVNX, `Wt...` prefix — Base58 0x1D7B2, 98 karakter)
- Genesis block yeniden oluşturulacak (yeni timestamp, yeni nonce)
- Zephyr seed node'ları → OVNX seed node'larıyla değiştirilecek
- Checkpoint'ler sıfırlanacak

---

## 7. ROADMAP / YOL HARİTASI

```
FAZ 1 — INIT (Şu an)
├── Hafıza dosyaları + klasör iskeleti ✅
├── Zephyr fork klonlama
├── Coin parametrelerini değiştirme (OVNX config)
├── %5 Dev Fee protokol implementasyonu
├── %3 Premine genesis block
└── GitHub Actions build.yml

FAZ 2 — TESTNET
├── Testnet'te genesis block üretme
├── İlk blok ödülü doğrulama (dev fee %5 kontrol)
├── Madenci (XMRig) uyumluluğu testi
└── RPC endpoint testleri

FAZ 3 — MAINNET LAUNCH
├── Mainnet genesis
├── Seed node'lar (Windows DDNS + ücretsiz Linux VPS)
├── Madencilik havuzu (ovnex-pool)
└── Blok gezgini (ovnex-explorer)

FAZ 4 — DEX & BRIDGE
├── wOVNX (Wrapped OVNEX) akıllı kontratı (BSC/Solana)
├── PancakeSwap / Raydium likidite havuzu
└── Yerel Bridge sistemi
```

---

## 8. DIRECTORY STRUCTURE / PROJE KLASÖR YAPISI

```
C:\Ovnex_Blockhain\
├── AI_MASTER_INSTRUCTIONS.md   ← Bu dosya — tüm ajanlar okur
├── ovnex_config.json            ← Coin parametreleri — DEĞİŞTİRME
├── AGENT_STATE.json             ← Vardiya takibi — her işlem sonrası güncelle
│
├── ovnex-core/                  ← C++ blockchain kaynak kodu (Zephyr fork)
│   ├── src/
│   │   ├── cryptonote_config.h  ← Coin parametreleri burada değiştirilecek
│   │   └── ...
│   ├── .github/workflows/
│   │   └── build.yml            ← GitHub Actions CI/CD
│   └── ...
│
├── ovnex-pool/                  ← Madencilik havuzu (Node.js / Python)
├── ovnex-explorer/              ← Blok gezgini web sitesi
├── ovnex-bridge-dex/            ← wOVNX kontratı + Bridge
└── docs/
    ├── WHITEPAPER.md
    ├── MINING_GUIDE.md
    └── NODE_SETUP.md
```

---

## 9. STRICT RULES FOR ALL AI AGENTS / TÜM AI AJANLARI İÇİN KESİN KURALLAR

### KURAL 1 — ZORUNLU OKUMA
Her ajan işe başlamadan önce şu üç dosyayı OKUMAK ZORUNDADIR:
1. `AI_MASTER_INSTRUCTIONS.md` (bu dosya)
2. `ovnex_config.json`
3. `AGENT_STATE.json`

### KURAL 2 — YASAKLI DEĞİŞİKLİKLER
Hiçbir ajan `ovnex_config.json` içindeki şu değerleri DEĞİŞTİREMEZ:
- `project_name`, `ticker`
- `max_supply`, `decimal_places`
- `block_time_seconds`
- `premine_percentage`, `dev_fee_percentage`
- `network_ports` (p2p: 28080, rpc: 28081, zmq: 28082)

Bu değerlerin değiştirilmesi gerekiyorsa, önce kullanıcıdan onay alınmalıdır.

### KURAL 3 — ZORUNLU DURUM GÜNCELLEMESI
Her ajan işlemini tamamladıktan sonra `AGENT_STATE.json` dosyasını şu bilgilerle güncellemek ZORUNDADIR:
- `last_active_agent`: Kendi adı/modeli
- `completed_tasks`: Yaptığı işlemleri listeye ekle
- `current_task_in_progress`: Şu an devam eden iş
- `next_steps_for_next_agent`: Bir sonraki ajanın ne yapması gerektiği
- `known_issues_or_blockers`: Karşılaşılan sorunlar

### KURAL 4 — DERLEME YASAĞI
Hiçbir ajan yerel Windows makinesinde `cmake`, `make`, `g++`, `cl.exe` veya benzeri derleme komutu çalıştırmaya çalışmaz. Derleme YALNIZCA GitHub Actions üzerinde yapılır.

### KURAL 5 — ORACLE YASAĞI
Hiçbir ajan Zephyr'in Djed/ZSD/ZRS/Oracle mekanizmasını OVNEX ağında aktive etmez. Bu mekanizma ya kaldırılacak ya da `ORACLE_FORK_HEIGHT = 99999999` ile kalıcı olarak ertelenecektir.

### KURAL 6 — GERİ DÖNÜŞSÜZ İŞLEM YASAĞI
Genesis block hash'i bir kez üretilip mainnet'e yayınlandıktan sonra hiçbir ajan onu değiştiremez. Genesis değişikliği ancak kullanıcının açık onayıyla yeni bir chain başlatarak yapılabilir.

---

## 10. DEX & BRIDGE STRATEGY / DEX VE KÖPRÜ STRATEJİSİ

OVNEX mainnet kurulduktan sonra:

1. **wOVNX (Wrapped OVNEX)** — ERC-20/BEP-20 uyumlu akıllı kontrat (BSC veya Solana'da deploy edilecek)
2. **Bridge Sistemi** — Kullanıcılar native OVNX'i lock edip wOVNX mint edebilecek; tersi de mümkün
3. **DEX Listeleme** — PancakeSwap (BSC) veya Raydium (Solana) üzerinde 0 maliyet ile likidite havuzu açılacak
4. **Başlangıç Likiditesi** — %3 premine'in bir kısmı bridge başlangıç rezervi olarak kullanılacak

**Not:** Bu aşama Faz 4'te gerçekleşecek. `ovnex-bridge-dex/` klasörü şu an boş, Faz 4'te akıllı kontrat kodu buraya yazılacak.

---

*Son güncelleme: 2026-11-22 | Güncelleyen: Kiro (OVNEX Baş Mimarı)*
*Bir sonraki güncelleme: Zephyr fork klonlandıktan ve coin parametreleri değiştirildikten sonra*
