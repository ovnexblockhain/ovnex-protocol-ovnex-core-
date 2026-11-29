════════════════════════════════════════════════════════════════
 OVNEX (OVNX) — CPU Miner Paketi v2.0
 Website:  https://ovnex.io/
 GitHub:   https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-
════════════════════════════════════════════════════════════════

GENEL BİLGİ
───────────
OVNEX, RandomX algoritmasıyla CPU kullanılarak kazılabilen bir Layer-1
blockchain'dir. Bu paket OVNEX Mainnet havuzuna %100 şeffaf bağlantı sağlar.

HAVUZ BİLGİLERİ
───────────────
  Havuz Adresi : 172.174.131.15:3333
  Algoritma    : RandomX (rx/0)
  Blok Ödülü   : ~92.5 OVNX/blok (Miner %95 / Dev Fee %5)
  Blok Süresi  : 60 saniye
  Max Arz      : 100,000,000 OVNX

CÜZDAN OLUŞTURMA
─────────────────
  Linux:   ./ovnex-wallet-cli --generate-new-wallet benimcuzdan
  Windows: ovnex-wallet-cli.exe --generate-new-wallet benimcuzdan
  
  Seed kelimelerini güvenli bir yere kaydedin!
  "W" ile başlayan adresinizi mining'de kullanın.

WINDOWS KURULUM
───────────────
1. xmrig'i https://github.com/xmrig/xmrig/releases adresinden indirin
   → xmrig-X.X.X-msvc-win64.zip
2. xmrig.exe dosyasını windows/ klasörüne kopyalayın
3. windows/config.json içindeki "WALLET_ADRESINIZI_BURAYA_YAZIN" kısmını
   kendi OVNEX adresinizle değiştirin
4. start_mining.bat dosyasını çalıştırın
   
   VEYA komut satırından:
   cd windows
   start_mining.bat <OVNEX_ADRESINIZ> [thread_sayisi]

LİNUX KURULUM
─────────────
1. xmrig'i indirin:
   wget https://github.com/xmrig/xmrig/releases/download/v6.22.2/xmrig-6.22.2-linux-x64.tar.gz
   tar xzf xmrig-6.22.2-linux-x64.tar.gz
   cp xmrig-6.22.2/xmrig linux/

2. Script'e çalışma izni verin:
   chmod +x linux/start_mining.sh

3. Başlatın:
   ./linux/start_mining.sh <OVNEX_ADRESINIZ> [thread_sayisi]

CANLAK AĞDAN BİLGİLER
─────────────────────
  Explorer   : https://ovnex.io/explorer.html
  Stats API  : https://ovnex.io/api/stats.json
  Pool Sayfası: https://ovnex.io/pool.html
  Seed Node  : 172.174.131.15:28080

ŞEFFAFLIK NOTU
──────────────
Bu paketteki tüm config'lerde donate-level=0 ayarlanmıştır.
Hashratin'in %100'ü doğrudan OVNEX Mainnet havuzuna gider.
Hiçbir gizli yönlendirme yoktur.

Blok ödülünün %95'i kazanan madenciye, %5'i protokol geliştirme
fonuna (otomatik, on-chain kurallarla) gider.
════════════════════════════════════════════════════════════════
