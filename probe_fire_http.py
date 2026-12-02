# -*- coding: utf-8 -*-
"""Probe Fire server HTTP/HTTPS from Hostinger"""
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    "46.202.156.227", port=65002,
    username="u389331892", password="Stroame789!",
    timeout=15, allow_agent=False, look_for_keys=False
)
print("Hostinger connected")

# Check what's on port 80/443
for port in [80, 443]:
    scheme = "https" if port == 443 else "http"
    cmd = "curl -s -k --max-time 10 -I {}://45.33.110.60:{}/".format(scheme, port)
    stdin, stdout, stderr = client.exec_command(cmd)
    out = stdout.read().decode()[:500]
    print("Port {}:\n{}".format(port, out))

# Check ovnexd status if running on http
stdin2, stdout2, stderr2 = client.exec_command(
    "curl -s -k --max-time 10 http://45.33.110.60/json_rpc 2>&1 | head -c 300 || echo no_resp"
)
print("Monero RPC on 80:", stdout2.read().decode())

# Check if docker daemon is accessible via tcp
stdin3, stdout3, stderr3 = client.exec_command(
    "curl -s --max-time 5 http://45.33.110.60:2375/ 2>&1 | head -c 200 || echo no_docker_tcp"
)
print("Docker TCP 2375:", stdout3.read().decode())

client.close()
print("Done")
