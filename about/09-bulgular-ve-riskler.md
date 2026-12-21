# 09 — Bulgular ve Riskler

Kod tabanı okunarak çıkarılmış, **öncelik sıralı** bulgular. Her biri dosya kanıtıyla.
Hiçbiri düzeltilmedi; bu bölüm yalnızca tespittir.

---

## B-01 · P0 — Private key'ler `AGENT_STATE.json` içinde açık metin  ✅ DÜZELTİLDİ

`AGENT_STATE.json` içinde presale/EVM/TRON/Solana cüzdanlarının **private key'leri
düz metin** olarak duruyordu (`presale_wallets → private_keys`, 48 karakter) ve
telemetri API anahtarı da (`auto_stats_sync → api_key_ref`, 24 karakter) aynı dosyadaydı.

**Düzeltme (2026-12-21):**
- Her iki değer `AGENT_STATE.json`'dan çıkarıldı, yerine
  `<moved: GIZLI_OVNEX_ANAHTAR_YEDEGI_20261221.txt>` referansı kondu.
- Yedek dosyası oluşturuldu ve `.gitignore`'a **`GIZLI_*` joker kuralı** eklendi
  (önceden yalnız tek tek dosya adları listeleniyordu).
- Doğrulama: eski değerlerin sha256'sı dosyada yok (assert), JSON geçerli,
  `git ls-files` taramasında anahtarlar hiçbir izlenen dosyada bulunmuyor.
- **Kalan kullanıcı adımı:** yedek dosyayı parola yöneticisine taşı ve sil;
  presale/EVM/TRON/Solana anahtarlarını **rotasyona sok** (git geçmişinde duruyorlar).

---

## B-01b · P0 — Telemetri API anahtarı 11 izlenen dosyada gömülüydü  ✅ DÜZELTİLDİ

`api/update_stats.php`, kökteki `update_stats.php` kopyası, `stats_pusher_v3.sh`,
`ovnex-website/start_ovnex_node.sh` ve 6 eski script (`azure_*.py`, `session7*.py`,
`new_telem.sh`) aynı canlı anahtarı düz metin taşıyordu. Repo public olduğu için
herkes istediği zaman `stats.json`'a sahte veri POST edebiliyordu.

**Düzeltme (2026-12-21):**
- `api/update_stats.php`: gömülü anahtar **tamamen kaldırıldı**. Anahtar yalnızca
  `private/ovnex_api_key.php` (web kökü dışı) veya `OVNEX_TELEMETRY_KEY` ortam
  değişkeninden okunuyor; hiçbiri yoksa **503 `telemetry_not_configured`**.
  Ayrıca boş anahtarla `hash_equals('','')` açığı kapatıldı.
- `stats_pusher_v3.sh`: `OVNEX_TELEMETRY_KEY` veya `/data/.ovnex_telemetry_key`
  dosyasından okuyor, yoksa hata verip çıkıyor.
- `start_ovnex_node.sh`: operatöre dağıtılan scriptten anahtar çıkarıldı.
- Kökteki `update_stats.php`: aynı env/private-file mantığı.
- 6 ölü scriptte anahtar `__OVNEX_TELEMETRY_KEY__` yer tutucusuna çevrildi.
- **Yeni anahtar üretildi** (`GIZLI_TELEMETRY_KEY_YENI.txt`) ve sunucuya yüklenecek
  hazır dosya oluşturuldu (`GIZLI_private_ovnex_api_key.php`, 48 karakter, `php -l` temiz).

**Doğrulama:** 4 senaryo yerel `php -S` ile test edildi —
env yok → 503 · doğru anahtar → 200 · yanlış anahtar → 403 · boş anahtar → 403.
`git ls-files` taramasında eski anahtar artık hiçbir izlenen dosyada yok.

**Kalan kullanıcı adımları (sunucu erişimi gerekiyor):**
1. `GIZLI_private_ovnex_api_key.php` dosyasını
   `/home/u389331892/domains/ovnex.io/private/ovnex_api_key.php` olarak yükle.
2. `ovnex-website/api/update_stats.php` ve `stats_pusher_v3.sh`'i yayına al.
3. Node'da `/data/.ovnex_telemetry_key` dosyasına yeni anahtarı yaz (veya
   `OVNEX_TELEMETRY_KEY` ver) ve pusher'ı yeniden çalıştır.
4. Doğrula: `curl -s https://ovnex.io/api/stats.json | head` → `_updated` güncel olmalı.

---

## B-02 · P0 — Dev fee adresinin özel anahtarları kaynak kodda YAYINLANMIŞ  ✅ kısmen düzeltildi

**2026-12-21'de kod okuyarak çözüldü.** Önceki hâli "dev fee adresi = yakılmış test
adresi = kurucu cüzdan" idi; gerçek durum daha ağır:

1. `GOVERNANCE_WALLET_ADDRESS` (`WtTSWhEY...KsEHn`) aynı zamanda kurucu cüzdan ve
   genesis premine'in (3.000.000 OVNX) sahibi.
2. Bu adresin `spend_secret` + `view_secret` değerleri **kaynak kodun başlık yorumunda**
   düz metin duruyordu (`ovnex-desktop-wallet/ovnex_crypto.js`,
   `ovnex-browser-wallet/ovnex_crypto.js` — "verified reference vector").
3. Bu iki anahtardan türetilen adres, config'deki adresle **birebir aynı** (programatik
   doğrulama: `buildAddress()` çıktısı == `GOVERNANCE_WALLET_ADDRESS`).
4. `GIZLI_KURUCU_CUZDAN_SEED.txt` içindeki seed ise **başka bir adres** üretiyor
   (`WtTS5Yes11...NQmYvx`) ve bu adres hiçbir yerde kullanılmıyor → elde tutulan seed
   dev fee adresine ait değil.

**Sonuç:** repoyu okuyan herkes dev fee + premine bakiyesini harcayabilir. Git geçmişinde
de durduğu için silmek geriye dönük koruma sağlamaz.

**Yapılan (konsensüs dışı):**
- ✅ Anahtarlar iki kaynak dosyasının başlığından çıkarıldı (`[REDACTED-2026-12-21]`).
- ✅ Anahtarlar `GIZLI_KURUCU_KEY_VEKTORU_20261221.txt` (git dışı) yedeğine alındı.
- ✅ `KNOWN_BURNED_ADDRESSES.md` gerçek duruma göre yeniden yazıldı.
- ✅ Cüzdan testleri çalıştırıldı: redaksiyon sonrası `test_wallet_vectors.js`
  13/14 (kalan hata önceden vardı), cüzdan üret/geri yükle fonksiyonel testi PASS.

**Gereken (konsensüs değişikliği — onay bekliyor):** `GOVERNANCE_WALLET_ADDRESS`
yeni bir adresle değiştirilmeli + yeni hardfork + eski bakiyenin taşınması.
Ayrıntılı plan: `KNOWN_BURNED_ADDRESSES.md` §2.

**Etki:** Bu, projedeki en yüksek riskli maddedir — dolaşımdaki arzın tamamına yakını
(~3,36M OVNX) bu adreste duruyor.

---

## B-18 · P2 — Cüzdan checksum testleri 7/31 başarısız (önceden var)

`ovnex-desktop-wallet/test_vectors_full.js` çalıştırıldığında 7 test başarısız
(`valid address passes: Checksum mismatch`). Aynı test, **değiştirilmemiş** modülle
(git HEAD sürümü) de aynı sonucu veriyor → redaksiyonla ilgisi yok, önceden var olan
bir uyumsuzluk. `validateAddress()` üretilen adresleri kabul ediyor, yani sorun
muhtemelen test vektörlerindeki elle yazılmış adreslerde.

**Öneri:** Vektörleri `generateWallet()` çıktısıyla yeniden üret; `checksum` hesabının
`buildAddress()` ile aynı olduğunu tek bir yerde doğrula.

---

## B-03 · P1 — Testnet/Stagenet governance adresleri PLACEHOLDER

`cryptonote_config.h:327` ve `:347`:
```
"PLACEHOLDER_REPLACE_WITH_REAL_OVNX_TESTNET_ADDRESS"
"PLACEHOLDER_REPLACE_WITH_REAL_OVNX_STAGENET_ADDRESS"
```

**Etki:** `construct_miner_tx` placeholder gördüğünde dev fee'yi **madenciye ekliyor**
ve bir uyarı logluyor. Testnet'te %5 dev fee **fiilen uygulanmıyor**. Bu, testnet
davranışının mainnet'ten farklı olması demek — dev fee regresyonları testnette
yakalanamaz.

**Öneri:** Testnet/stagenet için gerçek adres üret ve yerleştir.

---

## B-04 · P1 — Premine 40/30/30 bölünmesi sadece beyan

Genesis tek çıktı olarak 3.000.000 OVNX'i tek adrese veriyor; whitepaper'daki
%40 likidite / %30 köprü / %30 ekip bölünmesini **zorlayan hiçbir mekanizma yok** ve
zincir üstünde bu bölünme görünmüyor.

**Etki:** Whitepaper taahhüdü denetlenebilir değil. Yatırımcı/denetçi için şeffaflık
boşluğu.

**Öneri:** Bölünme yapıldıysa işlem kanıtlarını yayınla; yapılmadıysa whitepaper'ı
güncelle ("tek adreste, kullanım planı beyanidir" şeklinde).

---

## B-05 · P1 — Ağ fiilen tek düğüm (`peers = 0`)

`stats.json` ve `AGENT_STATE.json`: `incoming_connections_count = 0`,
`outgoing_connections_count = 0`, Nisan 2026'dan beri tüm sunucu denemelerinde peers 0.

**Etki:** Dağıtık konsensüs yok; tek düğüm çökerse zincir durur (durdu da — h=3937).
Bir düğümün geçmişi "gerçek" sayılıyor. 51% riski teorik değil, **yapısal**.

**Öneri:** Public IP + açık 28080 ile en az 3 bağımsız node; `--add-exclusive-node`
kullanımını kaldır (eski hatalı config'te kendi kendine bağlanma vardı).

---

## B-06 · P1 — `rpc.php` tünel yokken sentetik veri döndürüyor

`api/rpc.php`: tünel başarısızsa `stats.json`'dan üretilmiş **sahte `get_info`** dönüyor.
Yanıt `_proxy: "stats_fallback"` alanıyla işaretli ama istemciler bunu kontrol etmiyor.

**Etki:** Explorer, cüzdan ve üçüncü taraf entegrasyonlar gerçek zincir yerine önbellek
verisi görebilir; `send_raw_transaction` gibi metotlar sessizce başarısız olabilir.
Entegrasyon geliştirenler için yanıltıcı.

**Öneri:** Fallback'te `X-OVNEX-Data-Source: cache` başlığı ekle ve yazma metotlarını
fallback'te **reddet**; UI'da "önbellek verisi" uyarısı göster.

---

## B-07 · P2 — Bayat dokümanlar

| Doküman | İddia | Gerçek |
|---|---|---|
| `EXTENSION_THREAT_MODEL.md` | "no code is published, no extension is live" | `ovnex-browser-wallet` v0.2.0 var, ZIP yayınlanmış, Playwright E2E geçmiş |
| `docs/WHITEPAPER.md §2.3` | "Address Prefix: `ovnx...`" | Gerçek prefix `Wt`, 98 karakter |
| `ovnex_config.json` | `"address_prefix": "ovnx"`, `"VERSION": "1.0.0"` | Uygulamada `Wt`; cüzdan 1.2.2 |
| `AI_MASTER_INSTRUCTIONS.md` | GitHub repo `batikentdurna/...` | `ovnexblockhain/ovnex-protocol-ovnex-core-` |
| `ovnex_config.json` | `ticker` vb. "IMMUTABLE" | Dosya gerçekte birden çok kez güncellenmiş (VERSION 1.0.0) |
| `ovnex-website/api/stats.json` (depo) | `height: 0, hash: "genesis_pending"` | Canlıda h=3937 — depodaki kopya bayat |
| `ovnex-pool/README.md` | Azure IP'leri (172.174.131.15) | Azure ölü; Instabox kullanılıyor |

**Öneri:** Dokümanları tek bir "kaynak-of-truth" tablosuna bağla; sürüm alanlarını
CI'da doğrula.

---

## B-08 · P2 — Sürüm/dağıtım karmaşası

- `ovnex-desktop-wallet/package.json` = **1.2.2**
- Kökteki kurulum: `OVNEX-Desktop-Wallet-Setup-v1.2.1.exe`
- `AGENT_STATE.desktop_wallet_exe.filename` = **v1.2.0**, GitHub tag "v1.5.0", wallet CI hedefi "v1.7.0"
- Sitede indirilen: `/downloads/...-v1.2.0.exe` ve `-v1.1.0.exe`

**Etki:** Kullanıcı hangi .exe'nin güncel olduğunu bilemez; SHA256 doğrulaması
(`SHA256SUMS.txt`) yalnız bir dosyayı kapsıyor.

**Öneri:** Tek sürüm numarası + tek indirme sayfası + otomatik SHA256 yayını.

---

## B-09 · P2 — Havuz share doğrulaması basitleştirilmiş

`ovnex-pool/stratum_server.py` içinde şablon doğrulaması "her share'i blok adayı gibi"
değerlendiriyor; gerçek share-difficulty ayrımı ve vardiff yok (`SHARE_DIFF` sabit 1000).

**Etki:** Havuz istatistikleri ve ödeme hesabı hatalı olur; düşük zorluklu sahte
share'lerle istatistik manipülasyonu mümkün.

**Öneri:** Monero havuz standardına (vardiff, share pencere, ödeme şeması PPLNS)
uygun yeniden yazım veya mevcut açık kaynak havuz yazılımına geçiş.

---

## B-10 · P2 — Emisyon eğrisi ile "100M cap" ifadesi

`get_block_reward` CryptoNote eğrisi + `FINAL_SUBSIDY_PER_MINUTE = 0.01 OVNX/dk`
tail emission kullanıyor. Eğri `MONEY_SUPPLY`'ye asimptotik yaklaşır ama tail emission
süresiz devam ettiği için uzun vadede toplam arz 100M'yi aşar.

**Etki:** Whitepaper "Max Supply: 100.000.000" diyor. Uzun vadede (yüzyıllar) bu
sayı aşılır. Borsa/listeleme formlarında yanlış beyan riski.

**Öneri:** "Nominal/maksimum eğri tavanı 100M; kalıcı tail emission nedeniyle uzun
vadede bu tavanı aşabilir" şeklinde düzeltme.

---

## B-11 · P2 — `circulating_supply` yanlış etiket

`METRICS_DEFINITIONS.md` bunu zaten kabul ediyor: alan aslında **toplam emisyon**
(`already_generated_coins/1e8`). RingCT nedeniyle gerçek dolaşım ölçülemez.
Ayrıca `founder_balance` (3,34M) > `circulating_supply` (3,0M) görünüyor.

**Öneri:** API alanını `total_emitted_supply` olarak yeniden adlandır, yanında
`circulating_supply: null` + `"reason": "confidential"` döndür.

---

## B-12 · P3 — Üretim paketinde hata ayıklama artıkları  (kısmen zaten çözülmüş)

`ovnex-desktop-wallet/` içinde 12+ `debug_keccak*.mjs`, `debug_rc*.mjs`,
`debug_trace*.mjs`, `verify1*.py`, `py_keccak_check.py` dosyası var.

**Düzeltme notu (2026-12-21):** `package.json → build.files` zaten
`!debug_*.mjs`, `!verify*.py`, `!_*.py`, `!analyze.js`, `!decode_test.js`
istisnalarını içeriyor — yani dosyalar pakete girmiyor, sadece repoda duruyor.
Kalan küçük açık: `test_wallet_vectors.js`, `test_vectors_full.js`,
`py_keccak_check.py` (desen `*.test.js` olduğu için yakalanmıyor).

**Kalan iş:** `test_*.js` / `py_keccak_check.py` için de istisna ekle veya `tests/`
altına taşı.

---

## B-13 · P3 — Checkpoint'ler doldurulmamış

`src/checkpoints/` mevcut ama gerçek OVNEX blok hash'leriyle doldurulmadığı için
51% / uzun menzilli reorganizasyon koruması pratikte yok.

**Öneri:** Mevcut 3.937 bloktan periyodik checkpoint üret ve binary'ye göm.

---

## B-14 · P3 — Faucet/presale dağıtımı manuel

`faucet_claim.php` ve `presale_claim.php` yalnızca talep kaydediyor; OVNX gönderimi
otomatik değil. `data/presale_claims/` içinde işlenmiş kayıt yok.

**Etki:** Operasyonel yük, kullanıcı güveni riski (talep edip ödeme almayanlar).

**Öneri:** `ovnex-wallet-rpc transfer` ile yarı otomatik dağıtım + kuyruk tablosu.

---

## B-15 · P3 — `website/` içinde yedek ve test dosyaları  (sunucu tarafı zaten kapalı)

`bridge.html.bak`, `pool.html.bak`, `presale.html.bak`, `faucet.html.bak`,
`quantum.html.bak`, `wallet.html.bak` gibi kopyalar repoda duruyor; ayrıca kökte
`rpc.php`/`update_stats.php`/`file_upload.php` kopyaları var.

**Düzeltme notu (2026-12-21):** `.htaccess` zaten `.bak|md|log|exp|ini|env|sql|pyc`
desenini `[F]` ile reddediyordu. Bu turda `.old|orig|save|copy|tmp|swp` eklendi,
ayrıca `/data/`, `/private/`, `/api/private/` dizinleri kapatıldı.
Kalan iş yalnızca repodaki `.bak` dosyalarının silinmesi (işlevsel etkisi yok).

---

## B-16 · P1 — Canlı arz hesabı yanlış formül kullanıyordu  ✅ DÜZELTİLDİ

`ovnex-website/api/update_stats.php` arz hesabında **blok başına 120 OVNX** varsayıyordu:

```php
$mined_atomic = $height * 120 * 100000000;   // ESKİ — yanlış
```

Gerçek emisyon `(MONEY_SUPPLY - generated) >> 20` → ilk blok **92.50640869 OVNX**.
120 OVNX varsayımı h=3937 için arzı ~109 bin OVNX (%3,2), h=100.000 için ~3,18 milyon
OVNX (%27) şişiriyordu. Ayrıca `circulating_supply.php` içinde `height * 4.75` gibi
tamamen uydurma bir tahmin bloğu vardı.

**Yapılan düzeltme (2026-12-21):**
- `update_stats.php`: emisyon eğrisi birebir hesaplanıyor; pusher `already_generated_coins`
  gönderirse zincirin kendi değeri kullanılıyor. `stats.json` artık iki şemayı birlikte yazıyor.
- `circulating_supply.php`: uydurma tahminler kaldırıldı, yalnız zincir değeri +
  `X-OVNEX-Supply-Metric` başlığı.
- `stats_pusher_v3.sh`: `already_generated_coins` gönderiliyor, `source` anahtarı düzeltildi.
- `summary.json.php`: `total_emitted_supply` alanı + gerçek pool/seed host'ları.
Doğrulama: PHP `-l` (syntax) ve yerel `php -S` ile uçtan uca HTTP testi yapıldı.

---

## B-17 · P1 — `stats.json` için iki farklı şema yazılıyordu

`sync_live_explorer.py` (`already_generated_coins`, `circulating_supply_ovnx`,
`block_reward_ovnx`) ile `update_stats.php` (`circulating_supply`, `last_updated`)
**farklı alan adlarıyla** aynı dosyayı yazıyordu. Son yazan kazandığı için
`circulating_supply.php` çoğu zaman hiçbir alanı bulamıyor, uydurma tahmine düşüyordu
(ve `rpc.php` fallback'inde `last_updated` boş dönüyordu — kod `_updated` yazıyordu).

**Düzeltme:** `update_stats.php` iki şemayı birlikte yazıyor; `rpc.php` hem
`_updated` hem `last_updated` okuyor. Kalan iş: yalnızca tek üretici bırakmak
(`sync_live_explorer.py` emekliye ayrılmalı).

---

## Özet tablo

| ID | Öncelik | Başlık | Durum |
|---|---|---|---|
| B-01 | **P0** | Private key'ler AGENT_STATE.json'da açık | ✅ düzeltildi (rotasyon kullanıcıda) |
| B-01b | **P0** | Telemetri API anahtarı 11 dosyada gömülü | ✅ düzeltildi (deploy kullanıcıda) |
| B-02 | **P0** | Dev fee adresinin özel anahtarları kaynak kodda yayınlanmış | ⚠️ kısmi — hardfork onayı bekliyor |
| B-03 | P1 | Testnet/stagenet governance PLACEHOLDER | açık |
| B-04 | P1 | Premine 40/30/30 bölünmesi doğrulanamaz | açık |
| B-05 | P1 | Ağ tek düğüm (peers=0) | açık — erişim gerekli |
| B-06 | P1 | rpc.php sentetik fallback | ✅ düzeltildi |
| B-07 | P2 | Bayat dokümanlar (6 dosya) | ✅ düzeltildi |
| B-08 | P2 | Sürüm/dağıtım karmaşası | kısmi |
| B-09 | P2 | Havuz share doğrulaması zayıf | açık |
| B-10 | P2 | 100M cap ifadesi tail emission ile çelişiyor | ✅ düzeltildi |
| B-11 | P2 | circulating_supply yanlış etiket | ✅ düzeltildi |
| B-12 | P3 | Debug dosyaları pakette | zaten çözülmüş (küçük kalıntı) |
| B-13 | P3 | Checkpoint'ler boş | açık |
| B-14 | P3 | Faucet/presale manuel dağıtım | açık |
| B-15 | P3 | Web kökünde .bak / kopya dosyalar | ✅ sunucu tarafı kapalı |
| B-16 | P1 | Arz hesabı yanlış (120 OVNX/blok) | ✅ düzeltildi |
| B-17 | P1 | stats.json çift şema | ✅ düzeltildi |
| B-18 | P2 | Cüzdan checksum testleri 7/31 başarısız (önceden var) | açık |

## Uygulanan düzeltmelerin listesi (2026-12-21)

| Dosya | Değişiklik |
|---|---|
| `ovnex-website/api/update_stats.php` | Gerçek emisyon eğrisi + `already_generated_coins` desteği + çift şema çıktısı |
| `ovnex-website/api/circulating_supply.php` | Uydurma tahminler kaldırıldı, başlık eklendi |
| `ovnex-website/api/rpc.php` | Fallback'te yazma metotları 503, `X-OVNEX-Data-Source` başlığı, `_updated`/`last_updated` uyumu |
| `ovnex-website/api/summary.json.php` | `total_emitted_supply`, ölü Azure IP'leri temizlendi |
| `ovnex-website/.htaccess` | `.old/.orig/.save/.copy/.tmp/.swp` + `/data/`, `/private/`, `/api/private/` kapatıldı |
| `stats_pusher_v3.sh` | `already_generated_coins` + `source` anahtarı |
| `ovnex_config.json` | `address_prefix: "Wt"` |
| `AI_MASTER_INSTRUCTIONS.md` | Repo URL + adres prefix |
| `docs/WHITEPAPER.md` | Adres prefix + 100M/tail emission notu |
| `EXTENSION_THREAT_MODEL.md` | Gerçek uzantı durumu (v0.2.0) |
| `ovnex-pool/README.md` | Ölü Azure IP'leri, doğru deploy talimatı |
| `METRICS_DEFINITIONS.md` | §9 düzeltme kaydı + emisyon tablosu |
| `AGENT_STATE.json` | private key + telemetri anahtarı çıkarıldı (referans) |
| `.gitignore` | `GIZLI_*` joker kuralı eklendi |
| `ovnex-website/api/update_stats.php` | gömülü API anahtarı kaldırıldı, 503 guard |
| `stats_pusher_v3.sh`, `start_ovnex_node.sh`, kök `update_stats.php` | anahtar env/dosyadan |
| `azure_*.py`, `session7*.py`, `new_telem.sh` | anahtar yer tutucuya çevrildi |
| `ovnex-desktop-wallet/ovnex_crypto.js`, `ovnex-browser-wallet/ovnex_crypto.js` | dev fee adresinin spend/view secret'ları başlıktan çıkarıldı |
| `KNOWN_BURNED_ADDRESSES.md` | gerçek duruma göre yeniden yazıldı (yakılmış değil, ele geçirilebilir) |
