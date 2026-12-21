# 02 — Protokol Mimarisi

Kaynak: `ovnex-core/src/**` (C++), özellikle
`cryptonote_config.h`, `cryptonote_core/cryptonote_tx_utils.cpp`,
`cryptonote_core/blockchain.cpp`, `cryptonote_basic/cryptonote_basic_impl.cpp`,
`hardforks/hardforks.cpp`, `src/oracle/`.

## 1. Ağ parametreleri (`cryptonote_config.h`)

| Sabit | Değer | Not |
|---|---|---|
| `CRYPTONOTE_NAME` | `"ovnex"` | |
| `MONEY_SUPPLY` | `10.000.000.000.000.000` atom | 100M OVNX × 10⁸ |
| `EMISSION_SPEED_FACTOR_PER_MINUTE` | 20 | → blok başına shift = 20 (`target_minutes = 60/60 = 1`, `20 - (1-1)`) |
| `FINAL_SUBSIDY_PER_MINUTE` | 1.000.000 atom | 0.01 OVNX/dk tail emission |
| `DIFFICULTY_TARGET_V2` | 60 sn | mainnet |
| `CRYPTONOTE_MINED_MONEY_UNLOCK_WINDOW` | 60 blok | coinbase kilidi |
| `CRYPTONOTE_BLOCK_GRANTED_FULL_REWARD_ZONE_V5` | 300.000 | tam ödül bölgesi |
| `CRYPTONOTE_PUBLIC_ADDRESS_BASE58_PREFIX` | `0x1D7B2` | → `Wt...` |
| integrated / subaddress | `0x11D7B2` / `0x21D7B2` | |
| P2P / RPC / ZMQ | 28080 / 28081 / 28082 | |
| Testnet | prefix `0x2D7B2`, portlar 38080/38081/38082 | |
| Stagenet | prefix `0x3D7B2`, portlar 48080/48081/48082 | |

`namespace config` içinde mainnet için ayrıca:
- `GENESIS_TX` — 2026-11-25'te ovnexd log'undan alınmış **gerçek** genesis tx hex'i
  (`023c01ff0001...9c0efc00000000`).
- `GOVERNANCE_WALLET_ADDRESS` — dev fee alıcısı:
  `WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn`
- testnet/stagenet governance adresleri **hâlâ `PLACEHOLDER_...`** (bkz. bulgular).

Genesis zaman damgası: `1764547200` = **2026-11-22 00:00:00 UTC**.

## 2. Blok ödülü ve emisyon

`get_block_reward()` (`cryptonote_basic_impl.cpp:79`):

```
already_generated == 0  →  reward = 300.000.000.000.000 atom (3M OVNX genesis premine)
aksi halde             →  base = (MONEY_SUPPLY - already_generated) >> 20
                          base < FINAL_SUBSIDY*1  ise  base = 0.01 OVNX
                          blok ağırlığı medyanın üstündeyse ceza (penalty) uygulanır
```

Yani klasik CryptoNote emisyon eğrisi + **kalıcı tail emission** (0.01 OVNX/dk =
0.01 OVNX/blok @60sn). Genesis sonrası ilk blok ödülü **92,50640869 OVNX**
(`get_block_reward()` → `(10^16 - 3×10^14) >> 20`; `core` commit `96965f24c`
mesajındaki "92.5 OVNX/block" ile uyumlu).

> ⚠️ Dikkat: `api/stats.json` (depodaki kopya) `block_reward_ovnx = 17.592186044416`
> diyor — bu **eski/bayat** bir değerdir, gerçek ödül 92.5064 OVNX'tir. 2026-12-21'de
> `update_stats.php` eğriyi doğru hesaplayacak şekilde düzeltildi (bkz. 09 / B-16).

> Not: Eğri `MONEY_SUPPLY`'ye **asimptotik** yaklaşır; tail emission devam ettiği için
> teorik toplam arz 100M'yi çok uzun vadede aşabilir. Whitepaper'daki "cap = 100M"
> ifadesi pratikte "eğrinin referans tavanı" olarak okunmalıdır.

## 3. %5 Dev Fee — protokol seviyesinde

### Üretim (miner tx) — `construct_miner_tx()` (`cryptonote_tx_utils.cpp:140`)

```cpp
if (already_generated_coins != 0 && hf_version >= HF_VERSION_DEV_FEE) {
    dev_fee      = block_reward * OVNEX_DEV_FEE_PERCENT / 100;   // %5
    miner_reward = block_reward - dev_fee;                       // %95
}
```
- `block_reward` = taban ödül + **tüm işlem ücretleri** (`fee_map["ZEPH"]`).
- `vout[0]` → madenci (%95), `vout[1]` → dev fund (%5).
- Dev fee çıktısı **deterministik anahtar** ile üretilir:
  `gov_key = get_deterministic_keypair_from_height(height)` +
  `get_deterministic_output_key(...)` → node herkes için aynı çıktıyı yeniden üretebilir.
- Governance adres dizesinde `"PLACEHOLDER"` varsa dev fee **madenciye eklenir**
  (geliştirme kolaylığı; mainnet'te geçerli değil).
- Genesis (`already_generated_coins == 0`) dev fee içermez.
- `tx.version = 2`, `unlock_time = height + 60`.

### Doğrulama — `validate_miner_transaction()` (`blockchain.cpp:1400`)

1. **Genesis özel kuralı:** `vout.size() == 1` ve miktar tam `OVNEX_PREMINE_AMOUNT`
   (300.000.000.000.000) olmalı.
2. Normal blok: çıktı sayısı 1 veya 2; governance adresi yapılandırılmışsa
   **2 çıktı zorunlu** (tek çıktı ile %100'ü almak imkânsız).
3. Tüm çıktılar `txout_zephyr_tagged_key` tipinde olmalı.
4. Coinbase toplamı = `base_reward + fee_map["ZEPH"]` olmalı.
5. `vout[1]` miktarı tam `total_reward * 5 / 100` olmalı (taban ödül + ücretler).
6. `vout[1]` açık anahtarı `validate_governance_reward_key(height, addr, 1, ...)` ile
   deterministik olarak eşleşmeli.

Son commit konusu tam bu noktayı düzeltiyor:
`528471b32 fix(blockchain): validate_miner_transaction dev fee uses total_reward (base+fees)`.

## 4. Oracle / stablecoin'in kapatılması

Strateji **Seçenek B** uygulanmış (kaynak silmek yerine erişilemez yüksekliğe sabitleme):

```cpp
#define HF_VERSION_DJED   99   // ve PR_UPDATE, V5, V6, V7, AUDIT, PAUSE, AUDIT_EXTENSION, V11 → hepsi 99
#define YIELD_FORK_HEIGHT 99999999
#define AUDIT_FORK_HEIGHT 99999999
#define HF_VERSION_V11_FORK_HEIGHT 99999999
#define UNAUDITABLE_ZEPH_AMOUNT 0
```

`src/oracle/` hâlâ derleniyor (`pricing_record.cpp`, `asset_types.h`) ama **hiçbir
koddan çağrılmıyor**. `get_reserve_reward()` ve yield fonksiyonları her zaman 0 döner.
Sonuç: yalnızca `tx.version = 2` (standart CryptoNote/RingCT) işlemler geçerli.

## 5. Hardfork takvimi (`hardforks/hardforks.cpp`)

| Ağ | v1 | v2 | `version_1_till` |
|---|---|---|---|
| Mainnet | blok 0, ts 1764547200 | **blok 10**, ts 1764547800 | 9 |
| Testnet | blok 1 | blok 5 | 4 |
| Stagenet | blok 1 | blok 5 | 4 |

**İki fork dışında hiçbir şey yok.** Zephyr'in 11 fork'luk stablecoin geçmişi yok sayılıyor.
Dev fee `HF_VERSION_DEV_FEE = 1` olduğu için pratikte **blok 1'den itibaren** aktif
(v2'ye kadar versiyon 1 olduğundan `>= 1` koşulu sağlanıyor).

## 6. İşlem modeli ve gizlilik

| Katman | Mekanizma |
|---|---|
| Alıcı gizliliği | Stealth address (tek kullanımlık çıktı anahtarı) |
| Gönderici gizliliği | Ring imzaları (decoy karıştırma) |
| Miktar gizliliği | RingCT + Pedersen commitment |
| Aralık ispatı | Bulletproofs+ (max 16 çıktı) |
| View tag | `derive_view_tag` (hızlı tarama) |

Gizlilik nedeniyle **bakiye/adres dağılımı zincirden okunamaz** — bu, explorer'da
"circulating supply" metriğinin neden yalnızca *toplam emisyonu* gösterebildiğini
açıklar (`METRICS_DEFINITIONS.md §2`).

## 7. Adres formatı

```
prefix byte : 0x2C (44) + varint base58 prefix 0x1D7B2
görünüm     : "Wt" ile başlar, 98 karakter
örnek       : WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn
```

Base58 alfabesi CryptoNote bloğu → `Wt` + Base58(spend‖view‖checksum). Doğrulama
`get_account_address_from_str()` ile yapılır; `ovnex_crypto.js` test vektörü bu
adresi spend/view secret'tan yeniden üretiyor.

## 8. Derleme ve hedefler

- **Yerel derleme YASAK** (AI_MASTER_INSTRUCTIONS Kural 4). Tüm derlemeler
  GitHub Actions'ta: `ovnex-core/.github/workflows/build.yml`
  (Ubuntu 22.04 + Windows MSYS2/MinGW64, ccache, `-j2`).
- Zorunlu cmake bayrakları: `-DUSE_UPNP=OFF -DBUILD_TESTS=OFF -DCMAKE_BUILD_TYPE=Release`.
- Çıktı binary'leri: **`ovnexd`**, `ovnex-wallet-cli`, `ovnex-wallet-rpc`, `ovnex-miner`.
- Ek workflow'lar: `depends.yml` (bağımlılık derleme), `gitian.yml` (deterministik
  derleme), `copyright.yml` (yıllık bakım).
- Ek: `Dockerfile` mevcut; AlwaysData/EnvSh denemelerinde GLIBC/ICU uyumsuzluğu
  nedeniyle binary çalıştırılamadı (bkz. 09).
