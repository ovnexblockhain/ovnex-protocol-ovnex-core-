# OVNEX — Sistem Dokümantasyonu (`about/`)

Bu klasör, `C:\Ovnex_Blockhain` altındaki **tüm OVNEX yığınının** kod tabanından
yeniden çıkarılmış (reverse-documented) açıklamasıdır. Hiçbir dosya değiştirilmedi;
sadece okundu, analiz edildi ve belgelendi.

> Tarama tarihi: 2026-12-21 · Kaynak: yerel çalışma dizini
> Zincir durumu: **h = 3937 (donmuş)**, üretim yok, `peers = 0`
> Son commit: `2437204 faz30`

## Bu klasörde ne var?

| Dosya | İçerik |
|---|---|
| [01-genel-bakis.md](01-genel-bakis.md) | Proje kimliği, ne olduğu / ne olmadığı, soy ağacı, mevcut durum özeti |
| [02-mimari.md](02-mimari.md) | Protokol mimarisi: konsensüs, blok ödülü, %5 dev fee, oracle'ın kapatılması, hardfork takvimi, emisyon eğrisi, adres formatı |
| [03-tokenomi.md](03-tokenomi.md) | Arz, premine, dev fee, presale fiyatlandırması, cüzdanlar |
| [04-bilesenler.md](04-bilesenler.md) | 15+ alt projenin tek tek analizi (core, pool, explorer, cüzdanlar, site, bridge, rust-core, launcher...) |
| [05-altyapi.md](05-altyapi.md) | Sunucular, SSH/FTP erişimleri, GitHub Actions, deploy zinciri, canlı URL'ler |
| [06-guvenlik.md](06-guvenlik.md) | Tehdit modeli, sır yönetimi, yakılmış adresler, PQC yol haritası, gitignore denetimi |
| [07-durum-ve-yol-haritasi.md](07-durum-ve-yol-haritasi.md) | FAZ 1 → FAZ 30 kronolojisi, tamamlananlar, bekleyenler |
| [08-api-ve-veri-sozlugu.md](08-api-ve-veri-sozlugu.md) | Tüm HTTP/RPC uç noktaları, `stats.json` şeması, metrik tanımları |
| [09-bulgular-ve-riskler.md](09-bulgular-ve-riskler.md) | **Kritik bulgular**: çelişkiler, tutarsız dokümanlar, teknik riskler (öncelik sıralı) |
| `about.json` | Aynı bilginin makine-okunur tek dosyalık modeli |
| `ovnex.db` | SQLite veritabanı (15 tablo, sorgulanabilir) |
| `build_about_db.py` | `ovnex.db`'yi üreten yeniden-çalıştırılabilir script |

> **2026-12-21 güncellemesi:** Bu klasörün ilk sürümünden sonra 8 kod hatası ve 6 doküman
> hatası düzeltildi. Tam liste ve doğrulama yöntemleri için [09-bulgular-ve-riskler.md](09-bulgular-ve-riskler.md)
> → "Uygulanan düzeltmelerin listesi" bölümü.

## Veritabanı

```bash
sqlite3 about/ovnex.db ".tables"
sqlite3 about/ovnex.db "SELECT name, role, status FROM components;"
sqlite3 about/ovnex.db "SELECT * FROM findings ORDER BY severity;"
```

Tablolar: `project`, `network_params`, `tokenomics`, `hardforks`, `components`,
`component_files`, `infrastructure`, `services`, `api_endpoints`, `wallets`,
`security_notes`, `phases`, `tasks`, `findings`, `metrics`, `docs_index`.

## Sırlar (secrets) hakkında

Bu dokümantasyon **hiçbir gizli değer içermez**. Aşağıdaki dosyalar sadece *isim*
olarak geçer, içerikleri kopyalanmamıştır:

- `.ovnex_secrets.json` (GitHub PAT, SSH, FTP, şifreler)
- `GIZLI_KURUCU_CUZDAN_SEED.txt`, `GIZLI_PRESALE_CUZDAN_SEED.txt`
- `ADMIN_CREDENTIALS.txt`, `ovnex_key.pem`
- Cüzdan private key / seed alanları (AGENT_STATE.json içinde de yer alıyor)

Bu dosyalar `.gitignore` içindedir; `about/` klasörünü commit ederken bunlara
referans veren gerçek değerleri asla eklemeyin.
