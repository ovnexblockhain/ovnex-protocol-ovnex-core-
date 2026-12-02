import paramiko, json

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(r"C:\Ovnex_Blockhain\ovnex_key.pem")
c.connect("172.174.131.15", 22, "azureuser", pkey=pkey, timeout=15)

def run(cmd, t=15):
    _, so, se = c.exec_command(cmd, timeout=t, get_pty=False)
    return so.read().decode("utf-8","replace").strip()

print("SERVISLER:", run("systemctl is-active ovnex-node1 ovnex-node2 2>/dev/null | tr '\n' '|'"))
print("PID:", run("ps aux | grep ovnexd | grep -v grep | awk '{print $1,$11,$12}' | head -4"))

# get_info
cmd_info = (
    "curl -s --max-time 8 -X POST http://127.0.0.1:28081/json_rpc "
    "-H 'Content-Type: application/json' "
    "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_info\"}' 2>/dev/null"
)
info1 = run(cmd_info)
print("NODE1 INFO:", info1[:600])

try:
    r = json.loads(info1).get("result", {})
    print("  height=%s status=%s busy=%s peer=%s" % (
        r.get("height"), r.get("status"),
        r.get("busy_syncing"), r.get("outgoing_connections_count")))
except:
    pass

# mining status
ms = run("curl -s --max-time 5 http://127.0.0.1:28081/mining_status 2>/dev/null")
print("MINING:", ms[:200])

# node log
log = run("tail -12 ~/ovnex/logs/node1.log 2>/dev/null")
print("LOG:\n" + log)

c.close()
