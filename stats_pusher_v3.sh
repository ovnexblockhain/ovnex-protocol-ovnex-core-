#!/bin/bash
# OVNEX Stats Pusher v3 - Instabox node -> Hostinger stats.json
# Blok listesi dahil push eder
# Kullanim: bash /data/stats_pusher_v3.sh
# Cron: */2 * * * * bash /data/stats_pusher_v3.sh >> /data/ovnex-logs/pusher.log 2>&1

API_URL="https://ovnex.io/api/update_stats.php"
# API anahtari kodda tutulmaz (B-01b). Kaynak: env veya /data/.ovnex_telemetry_key
API_KEY="${OVNEX_TELEMETRY_KEY:-}"
if [ -z "$API_KEY" ] && [ -f /data/.ovnex_telemetry_key ]; then
  API_KEY="$(cat /data/.ovnex_telemetry_key 2>/dev/null)"
fi
if [ -z "$API_KEY" ]; then
  echo "ERROR: telemetri anahtari yok (OVNEX_TELEMETRY_KEY veya /data/.ovnex_telemetry_key)" >&2
  exit 1
fi
LOG_FILE="/data/ovnex-logs/stats_pusher_v3.log"
mkdir -p /data/ovnex-logs

# get_info
INFO=$(curl -s --max-time 10 -X POST http://localhost:28081/json_rpc \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":"0","method":"get_info"}' 2>/dev/null)

if [ -z "$INFO" ]; then
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) ERROR: get_info failed" | tee -a "$LOG_FILE"
  exit 1
fi

H=$(echo "$INFO" | python3 -c "import sys,json; d=json.load(sys.stdin)['result']; print(d['height'])" 2>/dev/null)
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) height=$H"

# Son 10 blok headers
START_H=$((H - 10))
END_H=$((H - 1))
BLOCKS_RAW=$(curl -s --max-time 15 -X POST http://localhost:28081/json_rpc \
  -H 'Content-Type: application/json' \
  -d "{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_block_headers_range\",\"params\":{\"start_height\":$START_H,\"end_height\":$END_H}}" 2>/dev/null)

# Python ile parse edip push
python3 << PYEOF
import json, sys
from datetime import datetime, timezone
import urllib.request

info_raw = '''$INFO'''
blocks_raw = '''$BLOCKS_RAW'''

try:
    info = json.loads(info_raw)['result']
    blocks_data = json.loads(blocks_raw).get('result', {}).get('headers', [])
except Exception as e:
    print("JSON parse error:", e, file=sys.stderr)
    sys.exit(1)

blocks = []
for blk in reversed(blocks_data):
    blocks.append({
        "height": blk["height"],
        "hash": blk["hash"],
        "reward": blk["reward"],
        "difficulty": blk["difficulty"],
        "timestamp": blk["timestamp"],
        "source": "instabox-live-node"
    })

stats = {
    "height": info["height"],
    "synchronized": info["synchronized"],
    "difficulty": info["difficulty"],
    "hashrate": info["difficulty"] // 60,
    "tx_count": info.get("tx_count", 0),
    "tx_pool_size": info.get("tx_pool_size", 0),
    "top_block_hash": info.get("top_block_hash", ""),
    "block_time_target": 60,
    "peers": info.get("outgoing_connections_count", 0) + info.get("incoming_connections_count", 0),
    "blocks": blocks,
    "_updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "_source": "instabox-v3-push",
    "api_key": "$API_KEY"
}

payload = json.dumps(stats).encode("utf-8")
req = urllib.request.Request("$API_URL", data=payload,
    headers={"Content-Type": "application/json", "X-Api-Key": "$API_KEY"}, method="POST")
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = resp.read().decode()
        print("OK h=%d blocks=%d %s" % (info["height"], len(blocks), body[:80]))
except Exception as e:
    print("POST error:", e, file=sys.stderr)
    sys.exit(1)
PYEOF

echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) PUSH done h=$H" >> "$LOG_FILE"
