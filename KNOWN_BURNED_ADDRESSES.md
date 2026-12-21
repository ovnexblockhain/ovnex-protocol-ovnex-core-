# OVNEX — Dev Fee / Kurucu Adresi: GERÇEK DURUM

> Son güncelleme: 2026-12-21 (FAZ 31) — önceki sürüm bu adresi "yakılmış test adresi"
> olarak tanımlıyordu. **Bu yanlıştı.** Aşağıdaki durum kod okuyarak kanıtlanmıştır.

## Adres

```
WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn
```

Bu adres **üç ayrı rolde** kullanılıyor:

| Rol | Kaynak |
|---|---|
| **%5 dev fee alıcısı** (konsensüs kuralı) | `cryptonote_config.h → GOVERNANCE_WALLET_ADDRESS` |
| **Kurucu cüzdan** | `AGENT_STATE.json → founder_wallet.address` |
| **Premine sahibi** (blok 0'daki 3.000.000 OVNX) | `stats.json → founder_address` |

## Kritik bulgu: özel anahtarları HERKESE AÇIK

Adresin `spend_secret` ve `view_secret` değerleri 2026-12-21'e kadar cüzdan kaynak
kodunun **başlık yorumunda** ("verified reference vector") düz metin duruyordu:

- `ovnex-desktop-wallet/ovnex_crypto.js`
- `ovnex-browser-wallet/ovnex_crypto.js`

Kanıt: bu iki hex değerinden `buildAddress()` ile türetilen adres, `GOVERNANCE_WALLET_ADDRESS`
ile **birebir aynı** (2026-12-21'de programatik olarak doğrulandı).
Değerler `git` geçmişinde de mevcut olduğu için silinmeleri geriye dönük koruma sağlamaz.

> **Sonuç:** Bu adresteki tüm bakiye (premine + birikmiş dev fee) repoyu okuyan
> herhangi biri tarafından harcanabilir. Adres **yakılmış değil, ele geçirilebilir** durumda.

## Seed dosyası ile adres UYUŞMUYOR

`GIZLI_KURUCU_CUZDAN_SEED.txt` içindeki 64 karakterlik seed'den türetilen adres:

```
WtTS5Yes11y4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA85SoFsMumzawQG5qN8WgtzMfamPXjKVjp9KMSE1zHEw3G5vmYNQmYvx
```

Bu adres **hiçbir yerde** kullanılmıyor (ne config'de, ne zincirde, ne sitede) ve
bakiye içermiyor. Yani elde tutulan seed, dev fee adresine ait **değil**.

## Yapılması gerekenler

### 1. Acil (konsensüs dışı, yapıldı)
- ✅ Anahtarlar kaynak kod başlıklarından çıkarıldı (2 dosya).
- ✅ Anahtarlar `GIZLI_KURUCU_KEY_VEKTORU_20261221.txt` (git dışı) dosyasına alındı.
- ⚠️ Bunlar koruma değil, sadece yeni sızıntıyı durdurur. Git geçmişi hâlâ açık.

### 2. Zorunlu (konsensüs değişikliği — kullanıcı onayı gerekir)

`GOVERNANCE_WALLET_ADDRESS` yeni, anahtarı yalnız sizde olan bir adresle değiştirilmeli:

1. Yeni cüzdan üret (çevrimdışı makinede):
   `ovnex-wallet-cli --generate-new-wallet founder_v6`
2. Yeni `Wt...` adresini `cryptonote_config.h` içine yaz:
   - mainnet `GOVERNANCE_WALLET_ADDRESS`
   - testnet / stagenet placeholder'ları da gerçek adreslerle doldur
3. `hardforks.cpp` içine yeni bir fork ekle (örn. `v3`, aktif yükseklik = mevcut+1)
   ve dev fee doğrulamasını **yeni fork'tan itibaren** yeni adrese bağla
   (`validate_miner_transaction` içindeki `validate_governance_reward_key` çağrısı
   fork yüksekliğine duyarlı hale getirilmeli).
4. Tüm node'ları güncelle (şu an tek node olduğu için teknik olarak uygulanabilir).
5. Eski adresteki bakiyeyi **yeni adrese taşı** (anahtarlar elimizde olduğu için mümkün;
   bu işlem zincir üstünde herkes tarafından görülür).

> Not: Eski adreste biriken dev fee, hardfork'tan sonra da orada kalır. Taşınmazsa
> o miktar kayıp sayılmalıdır (ve rakip harcayabilir).

### 3. Kalıcı hijyen
- Yeni anahtarlar asla kaynak kod, yorum, test vektörü veya git'e girmemeli.
- Test vektörleri için **sentetik** (zincirde bakiyesi olmayan) anahtarlar kullanılmalı.
- `.gitignore` `GIZLI_*` kuralı ile korunuyor.

## Bu dosya neyi değiştirir?

Eski `KNOWN_BURNED_ADDRESSES.md` metni:
> "Bu adres ekran görüntüsüne girdi ve güvensiz sayılır. Seed/Key kalıcı olarak silindi."

Gerçek durum:
> Anahtar silinmemiş — repoda yayınlanmış. Adres canlı dev fee alıcısı. Bakiye risk altında.

## Doğrulama komutları (gelecekte tekrar kontrol için)

```bash
# 1) Config'deki governance adresi
grep -n "GOVERNANCE_WALLET_ADDRESS" ovnex-core/src/cryptonote_config.h

# 2) Seed dosyasındaki adres ile aynı mı?
node -e "const C=require('./ovnex-desktop-wallet/ovnex_crypto.js');const fs=require('fs');
const s=fs.readFileSync('GIZLI_KURUCU_CUZDAN_SEED.txt','utf8').split(/\r?\n/).map(l=>l.trim()).find(l=>/^[0-9a-f]{64}$/.test(l));
console.log(C.deriveKeysFromSeed(C.fromHex(s)).address)"

# 3) Kaynak kodda sızmış anahtar var mı? (0 dönmeli)
grep -rcE "(spend|view)_secret\s*=\s*[0-9a-f]{64}" ovnex-desktop-wallet/oxnex_crypto.js ovnex-browser-wallet/ovnex_crypto.js
```
