# -*- coding: utf-8 -*-
"""Scan lower port ranges of Fire server"""
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    "46.202.156.227", port=65002,
    username="u389331892", password="Stroame789!",
    timeout=15, allow_agent=False, look_for_keys=False
)
print("Hostinger connected")

# Scan 1-30000
script_content = (
    "import socket\n"
    "host='45.33.110.60'\n"
    "for port in range(1,30000):\n"
    "    s=socket.socket()\n"
    "    s.settimeout(0.15)\n"
    "    r=s.connect_ex((host,port))\n"
    "    s.close()\n"
    "    if r==0 or r==111:\n"
    "        print('PORT',port,'r=',r)\n"
    "print('DONE')\n"
)

sftp = client.open_sftp()
with sftp.file("/tmp/scan2.py", "w") as f:
    f.write(script_content)
sftp.close()

print("Running scan 1-30000...")
stdin, stdout, stderr = client.exec_command("timeout 150 python3 /tmp/scan2.py 2>&1", timeout=160)
out = stdout.read().decode()
print("Result:", out[:2000])
client.close()
