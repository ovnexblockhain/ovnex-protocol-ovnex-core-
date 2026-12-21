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

---

## 9. DÜZELTME KAYDI — 2026-12-21 (`circulating_supply` hesap hatası)

`api/update_stats.php` içinde arz hesabı **blok başına 120 OVNX** varsayıyordu:

```php
$mined_atomic = $height * 120 * 100000000;   // ESKİ (YANLIŞ)
```

Gerçek emisyon `get_block_reward()` fonksiyonundan gelir:

```
reward(h) = (MONEY_SUPPLY - already_generated) >> 20     // target_minutes = 1
alt sınır  = 1.000.000 atom (0.01 OVNX/dk tail emission)
```

Bu, genesis sonrası ilk blok için **92.50640869 OVNX** demektir (120 değil).

| h | Eski (120 OVNX/blok) | Doğru (eğri) | Fark |
|---|---|---|---|
| 1 | 3.000.120 | 3.000.092,51 | +27 OVNX |
| 3.937 | 3.472.440 | 3.363.515,05 | +108.925 OVNX (%3,2 şişik) |
| 100.000 | 15.000.000 | 11.823.234,25 | +3,18M OVNX (%27 şişik) |

**Uygulanan düzeltmeler:**

1. `update_stats.php` — emisyon eğrisi birebir hesaplanıyor; pusher
   `already_generated_coins` gönderirse o değer (zincirin kendi verisi) kullanılıyor.
   `stats.json` artık **iki şemayı birlikte** yazıyor
   (`already_generated_coins`, `circulating_supply_ovnx`, `block_reward_ovnx`,
   `circulating_supply`, `last_updated` + `_updated`).
2. `circulating_supply.php` — uydurma `height * 4.75` tahmini kaldırıldı;
   yalnızca zincirin değeri dönüyor, yanıtta
   `X-OVNEX-Supply-Metric: total_emitted_supply` başlığı var.
3. `summary.json.php` — `total_emitted_supply` alanı eklendi, ölü Azure IP'leri
   (`172.174.131.15`) gerçek alan adlarıyla değiştirildi.
4. `stats_pusher_v3.sh` — `already_generated_coins` gönderiliyor; `source` alanı
   artık doğru anahtarla (`_source` değil) gidiyor.
5. `api/rpc.php` — tünel yokken yazma metotları (`send_raw_transaction`) **503**
   ile reddediliyor, yanıtlara `X-OVNEX-Data-Source: cache|live` başlığı eklendi.

> Kalan iş: `stats.json`'daki `already_generated_coins` değeri h=3937 için uzun süre
> tam `300000000000000` (yalnızca premine) göründü. Bu, node'un `get_info` değerinin
> doğru aktarılmadığını düşündürüyor. Pusher yeniden çalıştığında gerçek değer
> (~336.351.504.760.000) görünmeli; görünmüyorsa `get_info` çıktısı ayrıca incelenmeli.
