# -*- coding: utf-8 -*-
"""Scan Fire server ports from Hostinger"""
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    "46.202.156.227", port=65002,
    username="u389331892", password="Stroame789!",
    timeout=15, allow_agent=False, look_for_keys=False
)
print("Hostinger connected")

scan_script = """
python3 << 'PYEOF'
import socket
host = "45.33.110.60"
open_ports = []
# Common SSH ports + custom range
ports = [22, 2222, 2223, 1022, 10022, 20022, 33237, 34869, 44444, 55555, 
         28080, 28081, 38080, 38081, 443, 80, 8080, 8443]
for port in ports:
    s = socket.socket()
    s.settimeout(2)
    r = s.connect_ex((host, port))
    s.close()
    if r == 0:
        open_ports.append(port)
        print(f"OPEN: {port}")
    elif r == 111:
        print(f"REFUSED: {port}")
    else:
        pass  # timeout/filtered
print("OPEN PORTS:", open_ports)
PYEOF
"""

stdin, stdout, stderr = client.exec_command(scan_script, timeout=120)
print(stdout.read().decode())
print(stderr.read().decode()[:200])
client.close()
