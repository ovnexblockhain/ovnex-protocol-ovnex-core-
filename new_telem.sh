#!/bin/bash
# OVNEX Live Telemetry v2 — server-side age calculation
# Artik last_block_age_sec ve server_timestamp da gonderiyor
# Boylece istemci tarafinda Date.now() fark hesabi yapilmiyor

API_KEY="ovnex_telemetry_7x9k2m4p"
RPC_NODE1="http://127.0.0.1:28081"
POOL_STATS="/home/azureuser/ovnex/pool/pool_stats.json"

while true; do
  # Node1 get_info
  RESP=$(curl -s --max-time 8 "$RPC_NODE1/get_info" 2>/dev/null)
  
  HEIGHT=$(echo "$RESP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('height',0))" 2>/dev/null || echo "0")
  DIFF=$(echo "$RESP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('difficulty',0))" 2>/dev/null || echo "0")
  STATUS=$(echo "$RESP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','OFFLINE'))" 2>/dev/null || echo "OFFLINE")
  TOP_HASH=$(echo "$RESP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('top_block_hash',''))" 2>/dev/null || echo "")
  ADJ_TIME=$(echo "$RESP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('adjusted_time',0))" 2>/dev/null || echo "0")
  
  # Sunucu tarafinda hashrate hesapla
  HR=$(( DIFF / 60 ))
  
  # Server-side timestamp (NTP senkronize)
  SRV_TS=$(date +%s)
  
  # Son blok zaman damgasini al (height-1 blok basligini sorgula)
  LAST_BLOCK_TS=0
  LAST_BLOCK_H=0
  if [ "$HEIGHT" -gt 0 ] 2>/dev/null; then
    LAST_H=$(( HEIGHT - 1 ))
    BLK_RESP=$(curl -s --max-time 8 -X POST "$RPC_NODE1/json_rpc" \
      -H 'Content-Type: application/json' \
      --data-binary "{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_block_header_by_height\",\"params\":{\"height\":${LAST_H}}}" 2>/dev/null)
    LAST_BLOCK_TS=$(echo "$BLK_RESP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('result',{}).get('block_header',{}).get('timestamp',0))" 2>/dev/null || echo "0")
    LAST_BLOCK_H=$LAST_H
  fi
  
  # Sunucu-tarafli yas hesabi: NTP'li server saati - blok timestamp
  # Bu sayi istemcinin sistem saatinden bagimsiz
  LAST_BLOCK_AGE=0
  if [ "$LAST_BLOCK_TS" -gt 0 ] && [ "$SRV_TS" -gt "$LAST_BLOCK_TS" ] 2>/dev/null; then
    LAST_BLOCK_AGE=$(( SRV_TS - LAST_BLOCK_TS ))
  fi
  
  # Son 6 blok bilgisi
  BLOCKS_JSON="[]"
  if [ "$HEIGHT" -gt 1 ] 2>/dev/null; then
    START_H=$(( HEIGHT > 7 ? HEIGHT - 6 : 1 ))
    END_H=$(( HEIGHT - 1 ))
    BLOCKS_RESP=$(curl -s --max-time 8 -X POST "$RPC_NODE1/json_rpc" \
      -H 'Content-Type: application/json' \
      --data-binary "{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_block_headers_range\",\"params\":{\"start_height\":${START_H},\"end_height\":${END_H}}}" 2>/dev/null)
    BLOCKS_JSON=$(echo "$BLOCKS_RESP" | python3 -c "
import sys,json
d=json.load(sys.stdin).get('result',{}).get('headers',[])
out=[]
for h in d:
    out.append('{\"height\":'+str(h.get('height',0))+',\"hash\":\"'+str(h.get('hash',''))[:16]+'...\",\"reward\":'+str(h.get('reward',0))+',\"timestamp\":'+str(h.get('timestamp',0))+',\"difficulty\":'+str(h.get('difficulty',0))+',\"num_txes\":'+str(h.get('num_txes',0))+'}')
print('['+','.join(out)+']')
" 2>/dev/null || echo "[]")
  fi
  
  # Pool stats (stratum pool varsa)
  MINERS_ONLINE=0
  POOL_HR=0
  if [ -f "$POOL_STATS" ]; then
    MINERS_ONLINE=$(python3 -c "import json; d=json.load(open('$POOL_STATS')); print(d.get('miners_online',0))" 2>/dev/null || echo "0")
    POOL_HR=$(python3 -c "import json; d=json.load(open('$POOL_STATS')); print(d.get('pool_hashrate',0))" 2>/dev/null || echo "0")
  fi
  
  # JSON payload olustur
  PAYLOAD=$(python3 -c "
import json, sys
payload = {
    'api_key': '${API_KEY}',
    'source': 'azure-seed-node',
    'height': ${HEIGHT},
    'difficulty': ${DIFF},
    'hashrate': ${HR},
    'status': '${STATUS}' if '${STATUS}' in ['OK','OFFLINE'] else 'OK',
    'top_block_hash': '${TOP_HASH}',
    'server_timestamp': ${SRV_TS},
    'adjusted_time': ${ADJ_TIME},
    'last_block_timestamp': ${LAST_BLOCK_TS},
    'last_block_age_sec': ${LAST_BLOCK_AGE},
    'last_block_height': ${LAST_BLOCK_H},
    'miners_online': ${MINERS_ONLINE},
    'pool_hashrate': ${POOL_HR},
    'blocks': ${BLOCKS_JSON}
}
print(json.dumps(payload))
" 2>/dev/null)
  
  if [ -n "$PAYLOAD" ]; then
    curl -s --max-time 8 -X POST "https://ovnex.io/api/update_stats.php" \
      -H "Content-Type: application/json" \
      -d "$PAYLOAD" > /dev/null 2>&1 || true
  fi
  
  sleep 20
done
