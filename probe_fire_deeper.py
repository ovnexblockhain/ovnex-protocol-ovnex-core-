# -*- coding: utf-8 -*-
"""Deeper probe of Fire server 80/443"""
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    "46.202.156.227", port=65002,
    username="u389331892", password="Stroame789!",
    timeout=15, allow_agent=False, look_for_keys=False
)
print("Hostinger connected")

script = """
python3 << 'PYEOF'
import socket

host = "45.33.110.60"
# Raw TCP banner grab on port 80
try:
    s = socket.socket()
    s.settimeout(5)
    s.connect((host, 80))
    s.send(b"GET / HTTP/1.0\r\nHost: 45.33.110.60\r\n\r\n")
    data = s.recv(512)
    s.close()
    print("PORT 80 BANNER:", repr(data[:200]))
except Exception as e:
    print("PORT 80 ERROR:", e)

# Port 443
try:
    import ssl
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    s2 = socket.socket()
    s2.settimeout(5)
    s2.connect((host, 443))
    ss = ctx.wrap_socket(s2, server_hostname=host)
    ss.send(b"GET / HTTP/1.0\r\nHost: 45.33.110.60\r\n\r\n")
    data2 = ss.recv(512)
    ss.close()
    print("PORT 443 BANNER:", repr(data2[:200]))
except Exception as e:
    print("PORT 443 ERROR:", e)

PYEOF
"""

stdin, stdout, stderr = client.exec_command(script, timeout=30)
print(stdout.read().decode())
err = stderr.read().decode()
if err:
    print("STDERR:", err[:200])

# Try SSH port scan broader range
script2 = """
python3 << 'PYEOF'
import socket
host = "45.33.110.60"
# scan 1000-65535 in chunks looking for SSH banners
ranges = [(1000,2000),(5000,6000),(10000,11000),(20000,21000),(30000,35000),(40000,50000)]
for start, end in ranges:
    for port in range(start, end):
        s = socket.socket()
        s.settimeout(0.3)
        r = s.connect_ex((host, port))
        s.close()
        if r == 0:
            print(f"OPEN: {port}")
PYEOF
"""
print("Scanning extended port range (this takes ~2 minutes)...")
stdin2, stdout2, stderr2 = client.exec_command(script2, timeout=180)
print(stdout2.read().decode()[:1000])

client.close()
