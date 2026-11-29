# MiningPoolStats.stream — OVNEX Pool Submission

## Pool Information

| Field | Value |
|---|---|
| **Coin Name** | OVNEX |
| **Ticker** | OVNX |
| **Algorithm** | RandomX |
| **Pool Name** | OVNEX Official Pool |
| **Pool URL** | 172.174.131.15:3333 |
| **Pool Website** | https://ovnex.io/pool.html |
| **Pool Fee** | 0% (dev fee is protocol-level) |
| **Min Payout** | 1 OVNX |
| **Solo Mining** | No |

## Coin Information

| Field | Value |
|---|---|
| **GitHub** | https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core- |
| **Explorer** | https://ovnex.io/explorer.html |
| **Website** | https://ovnex.io/ |
| **Block Time** | 60 seconds |
| **Block Reward** | ~92.5 OVNX |
| **Network Hashrate API** | https://ovnex.io/api/stats.json (field: `hashrate`) |
| **Pool Hashrate API** | http://172.174.131.15:8080/api/pool (field: `pool_hashrate`) |
| **Height API** | https://ovnex.io/api/stats.json (field: `height`) |
| **Difficulty API** | https://ovnex.io/api/stats.json (field: `difficulty`) |

## API Endpoints (MiningPoolStats Format)

```
Network stats: https://ovnex.io/api/stats.json
Pool stats:    http://172.174.131.15:8080/api/pool
Miner stats:   http://172.174.131.15:8080/api/miner?address={miner}
Blocks:        http://172.174.131.15:8080/api/blocks
```

## XMRig Config

```json
{
  "pools": [{
    "url":  "172.174.131.15:3333",
    "user": "YOUR_OVNEX_ADDRESS",
    "pass": "x",
    "algo": "rx/0",
    "coin": "ovnex"
  }],
  "cpu": { "enabled": true, "max-threads-hint": 75 }
}
```

## Contact
info@ovnex.io
