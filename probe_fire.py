# -*- coding: utf-8 -*-
"""Probe Fire server from Hostinger jump host"""
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    "46.202.156.227", port=65002,
    username="u389331892", password="Stroame789!",
    timeout=15, allow_agent=False, look_for_keys=False
)
print("Hostinger connected")

# TCP probe
stdin, stdout, stderr = client.exec_command(
    "python3 -c 'import socket; s=socket.socket(); s.settimeout(5); r=s.connect_ex((\"45.33.110.60\",33237)); print(\"tcp33237 result:\",r)'"
)
print(stdout.read().decode(), stderr.read().decode())

# HTTP probe
stdin2, stdout2, stderr2 = client.exec_command(
    "curl -s --max-time 5 http://45.33.110.60:28081/ 2>&1 | head -c 300 || echo no_response"
)
print("http28081:", stdout2.read().decode())

# SSH client check
stdin3, stdout3, stderr3 = client.exec_command("which ssh 2>/dev/null && ssh -V 2>&1 || echo no_ssh")
print("ssh client:", stdout3.read().decode())

# Try SSH from Hostinger to Fire
stdin4, stdout4, stderr4 = client.exec_command(
    "ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no -p 33237 user@45.33.110.60 'echo FIRE_OK' 2>&1 || echo FIRE_SSH_FAIL"
)
print("SSH from Hostinger to Fire:", stdout4.read().decode(), stderr4.read().decode())

client.close()
