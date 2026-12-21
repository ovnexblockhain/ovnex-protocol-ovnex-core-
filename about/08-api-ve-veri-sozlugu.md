# 08 — API ve Veri Sözlüğü

## 1. Zincir RPC (ovnexd, port 28081)

Standart CryptoNote JSON-RPC. Sitedeki proxy'nin **izin verdiği** metotlar
(`api/rpc.php`):

```
get_info, get_height, get_block_count, get_last_block_header,
get_block_header_by_height, get_block_header_by_hash, get_block_headers_range,
get_block, get_transactions, get_outs, get_fee_estimate,
get_transaction_pool, send_raw_transaction
```

Listede olmayan her metot `403 {error: {code: -32601, message: "method_not_allowed"}}`
döner.

> Monero'nun aksine **`get_balance` yok** — miktarlar RingCT ile gizli. Bakiye için
> `ovnex-wallet-rpc` gerekir.

## 2. HTTPS API (ovnex.io/api/)

| Uç nokta | Metot | Girdi | Çıktı |
|---|---|---|---|
| `/api/rpc.php` | POST | JSON-RPC gövdesi | RPC sonucu + `_proxy: tunnel_live\|stats_fallback` |
| `/api/stats.json` | GET | — | Aşağıdaki şema |
| `/api/update_stats.php` | POST | Telemetri + API key | `{"ok":true,...}` |
| `/api/security.json` | GET | — | PQC durum beyanı |
| `/api/summary.json.php` | GET | — | CoinGecko/CMC/MiningPoolStats formatı |
| `/api/total_supply.php` | GET | — | `100000000` |
| `/api/circulating_supply.php` | GET | — | `already_generated_coins / 1e8` |
| `/api/address_balance.php` | GET/POST | `address` | Bakiye (RPC) |
| `/api/explorer_search.php` | GET | `q` (blok/tx/adres) | Sonuç kümesi |
| `/api/faucet_claim.php` | POST | `{address}` | `{success, ...}` |
| `/api/presale_claim.php` | POST | `{network, txid, address, amount, email}` | `{reference}` |
| `/api/presale_stats.json` | GET | — | Presale sayaçları |
| `/api/wallet_generate.php` | POST | — | Yeni adres/anahtar |

## 3. `stats.json` şeması

```jsonc
{
  "_updated": "ISO8601",          // son push zamanı
  "status": "LIVE",
  "network": "mainnet",
  "height": 3937,                 // zincir yüksekliği
  "hash": "...",                  // en üst blok hash
  "difficulty": 1,
  "hashrate": 0,                  // difficulty / 60
  "tx_count": 0,
  "fee_per_kb": 1000000,
  "already_generated_coins": 300000000000000,   // toplam emisyon (atom)
  "circulating_supply_ovnx": 3000000.0,          // = already_generated/1e8
  "block_reward_ovnx": 92.50640869,       // gerçek eğri; eski kopyada 17.59 (bayat)
  "dev_fee_percent": 5,
  "miner_percent": 95,
  "target": 60,
  "top_block_hash": "",
  "cumulative_difficulty": 1,
  "incoming_connections_count": 0,
  "outgoing_connections_count": 0,
  "white_peerlist_size": 0,
  "grey_peerlist_size": 0,
  "mainnet": true, "stagenet": false, "testnet": false,
  "version": "1.0.0",
  "genesis_time": 1764547200,
  "max_supply_ovnx": 100000000,
  "premine_ovnx": 3000000,
  "blocks": [ /* son 10 blok: height, hash, timestamp, reward, tx_count ... */ ]
}
```

Yan dosyalar: `api/block_history.json` (son 50 blok), `api/update_log.txt` (son 200 satır).

## 4. Havuz API (port 8080)

```
GET /api/pool                  → havuz genel durumu (hashrate, miner sayısı, son blok)
GET /api/miner?address=W...    → miner bazlı istatistik
GET /api/blocks                → havuzun bulduğu bloklar
```

Stratum (port 3333): `mining.subscribe`, `mining.authorize`, `mining.submit`.

XMRig örneği:
```json
{ "pools": [{ "url": "pool.ovnex.io:3333", "user": "Wt...", "algo": "rx/0", "coin": "ovnex" }] }
```

## 5. Metrik tanımları (`METRICS_DEFINITIONS.md`)

| Metrik | Hesap | Güvenilirlik |
|---|---|---|
| `max_supply` | Sabit 100.000.000 | ✅ Doğru |
| `circulating_supply` | `already_generated_coins / 1e8` | ⚠️ Aslında **toplam emisyon**; gerçek dolaşım ölçülemez (RingCT). Etiketin `total_emitted_supply` olması öneriliyor |
| `hashrate` | `difficulty / 60` | ✅ |
| `pool_hashrate` | Havuz `pool_stats.json`'dan | ⚠️ Yanlış etiketlenmiş |
| `founder_balance` | Kurucu cüzdan bakiyesi (3,34M OVNX) | ⚠️ `circulating_supply`'dan büyük görünüyor — premine + dev fee birikimi |

## 6. Cüzdan API yüzeyi

### Electron IPC (`main.js`)
`create-wallet`, `restore-wallet`, `open-wallet-dialog`, `unlock-wallet`,
`get-address`, `get-wallet-name`, `get-wallet-dir`, `list-wallets`, `get-balance`,
`get-network-stats`, `get-seed`, `get-transfers`, `send-transfer`,
`start-mining`, `stop-mining`, `mining-status`, `open-external`.

### Kripto motoru (`ovnex_crypto.js`, UMD)
- `generateWallet()` → `{address, mnemonic, spend, view}`
- Keccak-256, Ed25519, Base58 encode/decode, AES-256-GCM kasa
- Doğrulanmış test vektörü: spend/view secret → `Wt...` adres (98 krkt)
- Boş string Keccak-256: `c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470` ✅

## 7. Yerel dosya konumları (operasyon)

| Ne | Yol |
|---|---|
| Zincir verisi (Windows) | `%APPDATA%\ovnex-mainnet\` |
| Zincir verisi (Linux/Instabox) | `/data/ovnex-blockchain/lmdb/data.mdb` |
| Yerel yedek | `C:\Ovnex_Blockhain\blockchain_backup\data.mdb` |
| Cüzdan dosyaları (Electron) | `app.getPath('userData')/wallets` |
| Havuz stats | `/home/azureuser/ovnex/pool/pool_stats.json` (eski Azure) |
| Web kökü | `/domains/ovnex.io/public_html/` |
| Telemetri log | `/home/u389331892/domains/ovnex.io/public_html/api/update_log.txt` |
