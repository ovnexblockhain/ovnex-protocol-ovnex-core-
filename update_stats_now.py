"""
OVNEX Stats Sync v3 - Instabox RPC -> Hostinger stats.json guncelleme
Gercek son 10 blok + live height/difficulty/hashrate
"""
import json, io, sys, subprocess
from datetime import datetime, timezone

try:
    import paramiko
except ImportError:
    import subprocess as sp
    sp.run([sys.executable, '-m', 'pip', 'install', 'paramiko', '-q'])
    import paramiko

with open(r'C:\Ovnex_Blockhain\.ovnex_secrets.json', encoding='utf-8') as f:
    s = json.load(f)

IB_SSH = ['ssh', '-p', '2222', '-o', 'StrictHostKeyChecking=accept-new', '-o',
          'BatchMode=yes', '-o', 'ConnectTimeout=15',
          'ibssh_xjnfvpbpzjsk3w3hpuaglc5hv4@ssh.instabox.sh']

def rpc(method, params=None):
    payload = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}})
    # escape for shell
    escaped = payload.replace('"', '\\"')
    cmd = f'curl -s --max-time 20 -X POST http://localhost:28081/json_rpc -H "Content-Type: application/json" -d "{escaped}"'
    r = subprocess.run(IB_SSH + [cmd], capture_output=True, text=True, timeout=35)
    return json.loads(r.stdout)

print("get_info...")
info = rpc("get_info")["result"]
h = info["height"]
print(f"height={h} sync={info['synchronized']} diff={info['difficulty']}")

# Son 10 blok: h-10..h-1
start_h = max(0, h - 10)
end_h = h - 1
print(f"get_block_headers_range {start_h}..{end_h}...")
bhr = rpc("get_block_headers_range", {"start_height": start_h, "end_height": end_h})
headers = bhr.get("result", {}).get("headers", [])
print(f"Got {len(headers)} block headers")

blocks = []
for blk in reversed(headers):  # newest first
    blocks.append({
        "height": blk["height"],
        "hash": blk["hash"],
        "reward": blk["reward"],
        "difficulty": blk["difficulty"],
        "timestamp": blk["timestamp"],
        "source": "instabox-live-node"
    })

# Hostinger'dan mevcut stats.json oku
client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh_port = int(s.get('ssh_port', 65002))
client.connect(s['ssh_host'], port=ssh_port, username=s['ssh_user'], password=s['ssh_pass'], timeout=20, look_for_keys=False)
sftp = client.open_sftp()
web_path = s.get('web_path', '/home/u389331892/domains/ovnex.io/public_html')

try:
    with sftp.open(web_path + '/api/stats.json') as rf:
        old = json.load(rf)
    print(f"Mevcut stats: h={old.get('height')} updated={old.get('_updated')}")
except Exception as e:
    print(f"Mevcut okunamadi: {e}")
    old = {}

# stats.json guncelle
stats = dict(old)
stats.update({
    "height": h,
    "synchronized": info["synchronized"],
    "difficulty": info["difficulty"],
    "hashrate": info["difficulty"] // 60,
    "tx_count": info.get("tx_count", 0),
    "tx_pool_size": info.get("tx_pool_size", 0),
    "top_block_hash": info.get("top_block_hash", ""),
    "block_time_target": 60,
    "peers": info.get("outgoing_connections_count", 0) + info.get("incoming_connections_count", 0),
    "blocks": blocks,
    "_updated": datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    "_source": "instabox-live-rpc-v3",
    "_node": "ibssh_xjnfvpbpzjsk3w3hpuaglc5hv4@ssh.instabox.sh"
})

content = json.dumps(stats, indent=2, ensure_ascii=False).encode('utf-8')
sftp.putfo(io.BytesIO(content), web_path + '/api/stats.json')
sftp.close()
client.close()
print(f"SUCCESS: h={h} blocks={len(blocks)} updated={stats['_updated']}")
print(f"Latest block: h={blocks[0]['height'] if blocks else 'N/A'} hash={blocks[0]['hash'][:16] if blocks else 'N/A'}...")
