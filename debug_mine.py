#!/usr/bin/env python3
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)

def run(ssh, cmd, timeout=30):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace").strip()
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out: print(out[:800])
    if err and len(err) < 300: print("ERR:", err[:200])
    return out

# Change log level to get more detail
print("=== Log level artırılıyor ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def http(port, path, data=None):
    d = json.dumps(data).encode() if data else None
    req = urllib.request.Request(f'http://127.0.0.1:{port}' + path, data=d, headers={'Content-Type':'application/json'} if d else {})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

# Enable verbose logging for blockchain verification
r = http(28081, '/set_log_categories', {'categories': 'blockchain:DEBUG,cn:DEBUG,verify:DEBUG'})
print('Log set:', r)
"
""")

# Wait for one mining attempt
print("30 saniye bekleniyor (verbose logla mine denemesi)...")
time.sleep(30)

# Get verbose log around mining failures
print("\n=== Verbose log - son 100 satır ===")
run(ssh, "tail -100 /home/azureuser/ovnex/logs/node1.log 2>/dev/null | grep -v 'SSL\\|ssl\\|epee\\|HTTP' | cat")

# Also check what the generate_block_template actually produces
print("\n=== getblocktemplate RPC ===")
run(ssh, r"""python3 -c "
import urllib.request, json
def jrpc(port, m, p={}):
    d = json.dumps({'jsonrpc':'2.0','id':'0','method':m,'params':p}).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}/json_rpc', data=d, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())

r = jrpc(28081, 'getblocktemplate', {
    'wallet_address': 'WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn',
    'reserve_size': 60
})
if 'result' in r:
    res = r['result']
    print('Height:', res.get('height'))
    print('Expected reward:', res.get('expected_reward'))
    print('Seed hash:', res.get('seed_hash','?')[:20])
    print('Status:', res.get('status'))
    print('Difficulty:', res.get('difficulty'))
else:
    print('Error:', r.get('error'))
"
""")

ssh.close()
