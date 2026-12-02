#!/usr/bin/env python3
"""Test various Instabox auth methods"""
import paramiko, socket

HOST = "ssh.instabox.sh"
PORT = 2222
USER = "ibssh_a3p3s6vtdb6o2appjkjju2la4y"

def test_auth(method, **kwargs):
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        ssh.connect(HOST, port=PORT, username=USER, timeout=15, **kwargs)
        print(f"[OK] {method}")
        stdin, stdout, stderr = ssh.exec_command("id", timeout=10)
        print(f"  id: {stdout.read().decode().strip()}")
        stdin, stdout, stderr = ssh.exec_command("uname -a", timeout=10)
        print(f"  os: {stdout.read().decode().strip()}")
        ssh.close()
        return True
    except paramiko.AuthenticationException as e:
        print(f"[AUTH FAIL] {method}: {e}")
    except Exception as e:
        print(f"[ERROR] {method}: {type(e).__name__}: {e}")
    return False

# Test 1: No auth (some systems)
test_auth("no_password", password="", allow_agent=False, look_for_keys=False)

# Test 2: User as password
test_auth("user_as_pass", password=USER, allow_agent=False, look_for_keys=False)

# Test 3: Common defaults
for pwd in ["instabox", "password", "ibssh", "root", "admin", "123456", ""]:
    if test_auth(f"password={pwd!r}", password=pwd, allow_agent=False, look_for_keys=False):
        break

# Test 4: Check SSH banner for hints
print("\n--- SSH Banner ---")
try:
    transport = paramiko.Transport((HOST, PORT))
    transport.start_client(timeout=10)
    banner = transport.get_banner()
    print(f"Banner: {banner}")
    # Check auth methods
    try:
        transport.auth_none(USER)
    except paramiko.BadAuthenticationType as e:
        print(f"Allowed methods: {e.allowed_types}")
    transport.close()
except Exception as e:
    print(f"Banner error: {e}")
