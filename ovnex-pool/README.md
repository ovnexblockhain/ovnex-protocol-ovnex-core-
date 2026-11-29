# OVNEX Stratum Mining Pool

## Files
- `stratum_server.py`    — Stratum JSON-RPC server (port 3333), pulled from live Azure
- `miner_stats_api.py`   — Per-miner stats HTTP API (port 8080)
- `ovnex-pool.service`   — systemd unit for pool
- `ovnex-pool-api.service` — systemd unit for stats API

## Deploy to Azure
```bash
scp -i ovnex_key.pem stratum_server.py miner_stats_api.py azureuser@172.174.131.15:/home/azureuser/ovnex/pool/
sudo cp ovnex-pool.service ovnex-pool-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ovnex-pool ovnex-pool-api
```

## Miner API Endpoints
- `GET http://172.174.131.15:8080/api/pool`
- `GET http://172.174.131.15:8080/api/miner?address=W...`
- `GET http://172.174.131.15:8080/api/blocks`

## XMRig Config
```json
{ "pools": [{ "url":"172.174.131.15:3333","user":"YOUR_OVNEX_ADDRESS","algo":"rx/0","coin":"ovnex" }] }
```
