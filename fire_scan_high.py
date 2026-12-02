# -*- coding: utf-8 -*-
"""Scan 45000-65535 on Fire server"""
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    "46.202.156.227", port=65002,
    username="u389331892", password="Stroame789!",
    timeout=15, allow_agent=False, look_for_keys=False
)
print("Hostinger connected")

script_content = (
    "import socket\n"
    "host='45.33.110.60'\n"
    "for port in range(45000,65536):\n"
    "    s=socket.socket()\n"
    "    s.settimeout(0.15)\n"
    "    r=s.connect_ex((host,port))\n"
    "    s.close()\n"
    "    if r==0 or r==111:\n"
    "        print('PORT',port,'r=',r)\n"
    "print('DONE')\n"
)

sftp = client.open_sftp()
with sftp.file("/tmp/scan3.py", "w") as f:
    f.write(script_content)
sftp.close()

print("Running scan 45000-65535...")
stdin, stdout, stderr = client.exec_command("timeout 120 python3 /tmp/scan3.py 2>&1", timeout=130)
out = stdout.read().decode()
print("Result:", out[:2000])
client.close()
