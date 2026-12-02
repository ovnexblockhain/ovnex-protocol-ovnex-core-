# -*- coding: utf-8 -*-
"""Check Hostinger server capabilities"""
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    "46.202.156.227", port=65002,
    username="u389331892", password="Stroame789!",
    timeout=15, allow_agent=False, look_for_keys=False
)
print("Hostinger connected")

cmds = [
    "uname -a",
    "which docker 2>/dev/null || echo NO_DOCKER",
    "which python3 && python3 --version",
    "cat /etc/os-release | head -5",
    "df -h /home/u389331892 | tail -1",
    "free -m | head -2",
    "ls /home/u389331892/",
]

for cmd in cmds:
    stdin, stdout, stderr = client.exec_command(cmd)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    print("[CMD]", cmd)
    print("[OUT]", out[:300])
    if err:
        print("[ERR]", err[:100])
    print()

client.close()
