# OVNEX NODE SETUP GUIDE

## Official Mainnet Seed Node

```
IP   : 172.174.131.15
Port : 28080
```

Connect your node using:
```
--add-exclusive-node 172.174.131.15:28080
```

## Quick Start (Linux)

```bash
curl -sL https://ovnex.io/start_ovnex_node.sh | bash
```

## Manual Setup

### Requirements
- Ubuntu 22.04+ or Debian 12+
- 4 GB RAM (8 GB recommended)
- 50 GB disk
- 4 GB swap (critical for RandomX)

### Download Binary

```bash
wget https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.0.0/ovnex-linux-x64-v1.0.0.tar.gz
tar -xzf ovnex-linux-x64-v1.0.0.tar.gz
chmod +x ovnexd ovnex-wallet-cli
```

### Run Node

```bash
./ovnexd \
  --data-dir ~/.ovnex/data \
  --rpc-bind-ip 127.0.0.1 \
  --rpc-bind-port 28081 \
  --p2p-bind-port 28080 \
  --add-exclusive-node 172.174.131.15:28080 \
  --non-interactive \
  --detach
```

### Check Status

```bash
curl -s http://127.0.0.1:28081/json_rpc \
  -d '{"jsonrpc":"2.0","id":"0","method":"get_info"}'
```

## Network Parameters

| Parameter | Value |
|-----------|-------|
| Coin | OVNEX (OVNX) |
| Algorithm | RandomX (CPU-only) |
| Max Supply | 100,000,000 OVNX |
| Block Time | 60 seconds |
| Dev Fee | 5% (protocol-level) |
| Premine | 3% (3M OVNX genesis) |
| P2P Port | 28080 |
| RPC Port | 28081 |
| Seed Node | 172.174.131.15:28080 |

## Miner Kit

Download: https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip

Pool: pool.ovnex.io:3333

## Resources

- Website: https://ovnex.io
- Explorer: https://ovnex.io/explorer.html
- GitHub: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-
- Whitepaper: https://ovnex.io/whitepaper.html
