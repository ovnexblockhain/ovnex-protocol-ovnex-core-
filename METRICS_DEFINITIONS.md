# OVNEX — Metrics Definitions
# Bu dosya hangi metriğin neyi ölçtüğünü ve nasıl hesaplandığını tanımlar.
# Tutarsızlıkları ve bilinen sınırlamaları belgeler.

---

## 1. `total_supply` / `max_supply`

| Alan | Değer | Kaynak | Güvenilirlik |
|---|---|---|---|
| `api/total_supply.php` | `100000000` (100M OVNX) | Sabit kod | Zincir parametresidir (`MONEY_SUPPLY` from `ovnex_config.json`) |
| `summary.json → max_supply` | `100000000` | Sabit kod | ✓ |

Durum: **Doğru ve sabit.** Zincir tarafından mühürlüdür.

---

## 2. `circulating_supply`

| Alan | Şu Anki Değer | Kaynak | SORUN |
|---|---|---|---|
| `api/circulating_supply.php` | `3000000.00` | `stats.json → already_generated_coins / 1e8` | Eksik |
| `stats.json → circulating_supply_ovnx` | `3000000.0` | ovnexd `get_info → already_generated_coins` | Yanlış hesaplama |

**Bilinen tutarsızlık (2026-11-30):**
`already_generated_coins = 300000000000000` atom birimi.
`300000000000000 / 1e8 = 3,000,000.00 OVNX` — bu YANLIZ DEĞİL, çünkü:
- Genesis premine = 3,000,000 OVNX (blok 0)
- Dev fee akumulasyonu (`founder_balance = 3,348,867 OVNX`) kurucu cüzdanında bekliyor

`already_generated_coins` Monero/Zephyr forklarında sadece **madenci ödüllerini** (toplam emisyonu) içerir,
kurucu cüzdanındaki birikmiş bakiyeyi ayrıca saymaz. Bu nedenle `circulating_supply ≈ 3,000,000`
teknik olarak doğrudur: toplam zincir emisyonu 3M OVNX.

**Ancak:** `founder_balance` (3.34M OVNX) > `circulating_supply` (3M OVNX) gibi görünüyor.
Bu, kurucu cüzdanının hem premine hem dev fee birikimini tuttuğunu ve hiç transfer yapılmadığını
gösteriyor. Gerçek dolaşımdaki (kullanıcı cüzdanlarındaki) arz ölçülemiyor:
CryptoNote gizliliği nedeniyle zincir, hangi adresin kaç OVNX tuttuğunu açıklamaz.

**Düzeltme planı:** `circulating_supply` etiketini `total_emitted_supply` olarak değiştir.
Kullanıcı elindeki gerçek dolaşım ölçülemez; bu teknik sınırlamayı web sitesinde açıkla.

---

## 3. `hashrate` (network)

| Alan | Hesaplama | Güvenilirlik |
|---|---|---|
| `stats.json → hashrate` | `difficulty / block_time (60s)` | ✓ — ovnexd RPC'den |
| `pool_stats.json → network_hashrate` | Aynı | ✓ |

---

## 4. `pool_hashrate`

| Alan | Şu Anki Değer | Kaynak | SORUN |
|---|---|---|---|
| `pool_stats.json → pool_hashrate` | `7501 H/s` | `sync_live_explorer.py → pool.get("hashrate")` | Yanlış etiketleme |

**Bilinen tutarsızlık (2026-11-30):**
`pool_hashrate` alanına **ağ hashrate'i** (`network_hashrate`) yazılıyor.
`stratum_server.py`'deki `stats_writer_loop()`, share gelmeden `pool_hr = 0` döndürüyor.
`sync_live_explorer.py` patch ile fallback: `pool_hr = max(pool_hr, stats.hashrate if miners > 0)`.
Bu, havuzun gerçek ölçülen hashrate'ini değil ağın tahmini hashrate'ini gösteriyor.

**Düzeltme:** Share tabanlı gerçek ölçüm için `SHARE_DIFF=50` ile miner'ların share
göndermesi gerekiyor. Miner'lar 24 saatte en az 1 share gönderdikten sonra değer sıfırdan farklı olacak.
O zamana kadar `pool_hashrate` alanını `pool_hashrate_estimated` ve kaynak notunu `network_hr_fallback` ile işaretle.

---

## 5. `founder_balance`

| Alan | Kaynak | Güvenilirlik |
|---|---|---|
| `stats.json → founder_balance_ovnx` | `wallet-rpc get_balance(asset_type=ZEPH)` | ✓ — 15s'de güncelleniyor |

Durum: Doğru. Kurucu cüzdanının anlık bakiyesi.

---

## 6. Pool `connected_miners`

Kaynak: `stratum_server.py → stats_writer_loop()` → `pool_stats.json`.
Gerçek zamanlı bağlı istemci sayısı (`state.clients` dict uzunluğu, authorized olanlar).
Doğru ölçüm.

---

## 7. Presale Claim ve Faucet Claim Durumları

| Durum | Anlamı |
|---|---|
| `queued` | Talep alındı, işlenmedi |
| `processing` | Manuel veya otomatik ödeme hazırlanıyor |
| `paid` | TX hash ile gönderildi |
| `failed` | Geçersiz adres veya başka sorun |

**Önemli:** Presale claim'lerde `txid` alanı **ödeme onayı değildir**.
Kullanıcının yaptığı ödemeyi kanıtlayan TX hash'idir. OVNX gönderildiğinde
ayrıca `ovnx_txid` alanı doldurulmalıdır.

---

## 8. `address_balance.php` güvenlik notu

CryptoNote gizlilik modelinde bir adresin bakiyesi zincir üzerinden ölçülemez
(view key olmadan). `address_balance.php` yalnızca ağ durumunu ve pool istatistiklerini
döndürüyor; gerçek adres bakiyesi değil. Bu sınırlama web sitesinde açıklanmalıdır.
