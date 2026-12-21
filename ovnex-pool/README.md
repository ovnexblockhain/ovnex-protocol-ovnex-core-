# OVNEX Stratum Mining Pool

## Files
- `stratum_server.py`    — Stratum JSON-RPC server (port 3333), node'a `127.0.0.1:28081` üzerinden bağlanır
- `miner_stats_api.py`   — Per-miner stats HTTP API (port 8080)
- `ovnex-pool.service`   — systemd unit for pool
- `ovnex-pool-api.service` — systemd unit for stats API

> Güncelleme 2026-12-21: eski Azure seed node (172.174.131.15) öldüğü için
> belgelerdeki tüm Azure IP'leri kaldırıldı. Pool, node ile **aynı makinede**
> (loopback) çalışacak şekilde tasarlanmıştır.

## Deploy (node ile aynı sunucuda)

```bash
sudo mkdir -p /opt/ovnex/pool
sudo cp stratum_server.py miner_stats_api.py /opt/ovnex/pool/
sudo cp ovnex-pool.service ovnex-pool-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ovnex-pool ovnex-pool-api
```

Dışarıdan erişim için 3333 (stratum) ve 8080 (stats) portlarını açmanız gerekir;
`stratum_server.py` içindeki `NODE_RPC` değeri node'un RPC adresine işaret etmelidir.

## Miner API Endpoints
- `GET http://<pool-host>:8080/api/pool`
- `GET http://<pool-host>:8080/api/miner?address=W...`
- `GET http://<pool-host>:8080/api/blocks`

## XMRig Config

```json
{
  "pools": [
    {
      "url": "pool.ovnex.io:3333",
      "user": "YOUR_OVNEX_ADDRESS",
      "pass": "x",
      "algo": "rx/0",
      "coin": "ovnex"
    }
  ]
}
```

## Bilinen sınırlama

`stratum_server.py` share doğrulaması basitleştirilmiş bir sürümdür
(`SHARE_DIFF = 1000` sabit, vardiff yok; her share blok adayı gibi denenir).
Üretim için PPLNS ödeme şeması ve gerçek share/vardiff ayrımı gerekir.
