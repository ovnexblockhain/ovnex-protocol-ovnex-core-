# 03 — Tokenomi

Kaynaklar: `ovnex_config.json` (dondurulmuş), `AI_MASTER_INSTRUCTIONS.md §3`,
`docs/WHITEPAPER.md §3`, `cryptonote_config.h`, `AGENT_STATE.json`.

## 1. Arz

| Kalem | Değer |
|---|---|
| Maks arz | 100.000.000 OVNX |
| Atomik birim | `ovnx-atom` = 10⁻⁸ |
| Ondalık | 8 |
| Premine | 3.000.000 OVNX (%3), genesis blok, **tek çıktı** |
| Madencilikle dağıtılacak | 97.000.000 OVNX (%97) |
| Tail emission | 0.01 OVNX/dk (≈0.01 OVNX/blok) — süresiz |
| İlk blok ödülü | 92,50640869 OVNX (genesis sonrası, her blokta azalır) |

## 2. Blok ödülü dağıtımı

```
Blok ödülü = taban ödül + işlem ücretleri
├── %95  → madenci (vout[0])
└── %5   → GOVERNANCE_WALLET_ADDRESS / dev fund (vout[1], protokol zorunlu)
```

Bu bölünme **konsensüs kuralıdır**: eksik/yanlış dev fee çıktısı olan blok tüm dürüst
nodelar tarafından reddedilir. Havuz operatörü %1-2 ek komisyon alabilir
(`ovnex-pool/stratum_server.py → POOL_FEE_PCT = 1.0`), bu protokol dışıdır.

## 3. Premine kullanım planı (beyan edilen)

`WHITEPAPER.md §3.2`:

| Amaç | Oran | Miktar |
|---|---|---|
| İlk DEX likiditesi (wOVNX köprüsü) | %40 | 1.200.000 OVNX |
| Köprü başlangıç rezervi | %30 | 900.000 OVNX |
| Kurucu / çekirdek ekip operasyonu | %30 | 900.000 OVNX |

> On-chain zorlama yoktur: genesis tek çıktı olarak tüm 3M OVNX'i kurucu adresine
> verir; 40/30/30 bölünmesi sadece beyandır (bkz. bulgular B-04).

## 4. Presale (ön satış)

`AGENT_STATE.json → presale_pricing` (2026-12-10 kullanıcı kararı):

| Alan | Değer |
|---|---|
| Kur | Sabit: **1 USD = 63 OVNX** (≈0.015873 USD/OVNX) |
| Minimum alım | 1 USD |
| Maksimum alım | 5.000 USD |
| Ayrılan arz | 3.000.000 OVNX (≈47.619 USD değerinde) |
| Ağ ücreti (UI) | 0.001 OVNX (yalnızca arayüz; hardfork olmadan konsensüs ücreti değişmez) |
| Kabul edilen ağlar | EVM (BSC/ETH), TRON (TRC-20), Solana |
| Talep akışı | `POST /api/presale_claim.php` → TXID + adres kaydı → **manuel** admin incelemesi |
| Depolama | `data/presale_claims/` altında JSON + kilitli rate-limit dosyaları |

Tahsilat cüzdanları (`AGENT_STATE.json`):
- EVM/BSC/ETH: `0x26E373ef5F237443A2eBEfa496805332763dce21`
- TRON: `TWMJCcXQSccTXtN4k3fZaBuWTyJT1QDtAM`
- Solana: `9Hy9GiMV2J1WK8Bxjk3nXamLRGAVXmn7N96eRtGPYS2k`

Bu adreslerin **private key'leri `AGENT_STATE.json` içinde açık metin olarak** duruyor →
bkz. bulgular B-01 (P0 güvenlik).

## 5. Faucet

`/api/faucet_claim.php`: adres başına 24 saatte 1, IP başına 24 saatte 1 talep.
Adres `^Wt[0-9A-Za-z]{85,105}$` deseniyle doğrulanır. Talepler dosyaya yazılır,
dağıtım manueldir. Oran `faucet.html` içinde tanımlıdır.

## 6. Cüzdanlar (zincir üstü)

| Cüzdan | Adres | Not |
|---|---|---|
| Kurucu / dev fund | `WtTSWhEY...KsEHn` (98 krkt) | `GOVERNANCE_WALLET_ADDRESS` ile **aynı** |
| Presale | `GIZLI_PRESALE_CUZDAN_SEED.txt` (git dışı) | |
| Yakılmış test adresi #1 | `WtTSWhEY...KsEHn` | `KNOWN_BURNED_ADDRESSES.md` — aynı adres! |

Bu üçünün çakışması en kritik bulgudur: [09](09-bulgular-ve-riskler.md) B-02.

## 7. Listeleme / piyasa durumu

- Borsa listelemesi **yok**. `marketing-kit/4_LISTING_APPLICATIONS.md`,
  `coingecko_cmc_application.md`, `miningpoolstats_submission.md` hazır başvuru metinleri.
- `api/summary.json.php` CoinGecko/CMC/MiningPoolStats formatında uç nokta sağlıyor.
- Likidite/köprü **canlı değil**: `CROSS_CHAIN_ROADMAP.md` "No bridge or cross-chain
  contracts are live" diyor; `wOVNX.sol` deploy edilmemiş.
