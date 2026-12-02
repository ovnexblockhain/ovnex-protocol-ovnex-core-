# -*- coding: utf-8 -*-
"""Simple port scan of Fire server via Hostinger"""
import paramiko
import time

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    "46.202.156.227", port=65002,
    username="u389331892", password="Stroame789!",
    timeout=15, allow_agent=False, look_for_keys=False
)
print("Hostinger connected")

# Write a python script to the remote server and run it
script_content = (
    "import socket\n"
    "host='45.33.110.60'\n"
    "results=[]\n"
    "for port in range(30000,45000):\n"
    "    s=socket.socket()\n"
    "    s.settimeout(0.2)\n"
    "    r=s.connect_ex((host,port))\n"
    "    s.close()\n"
    "    if r==0:\n"
    "        results.append(port)\n"
    "        print('OPEN:',port)\n"
    "print('SCAN_DONE',results)\n"
)

# Write script via SFTP
sftp = client.open_sftp()
with sftp.file("/tmp/scan.py", "w") as f:
    f.write(script_content)
sftp.close()

print("Script uploaded, running scan...")
stdin, stdout, stderr = client.exec_command("timeout 120 python3 /tmp/scan.py 2>&1", timeout=130)
out = stdout.read().decode()
print("Result:", out[:1000])

client.close()
