# -*- coding: utf-8 -*-
"""Try different users/ports for Fire server"""
import paramiko
import socket

FIRE_HOST = "45.33.110.60"
SSH_KEY = r"C:\Users\osman\.ssh\id_ed25519"

# Try to establish a low-level TCP connection first to check actual state
print("=== TCP Connectivity Check ===")
test_ports = [22, 33237, 34869, 2222, 1022, 3022, 4022, 5022]
reachable_ports = []

for port in test_ports:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(3)
    r = s.connect_ex((FIRE_HOST, port))
    s.close()
    status = {0: "OPEN", 111: "REFUSED", 110: "TIMEOUT"}.get(r, "ERROR_{}".format(r))
    print("  Port {}: {} (errno={})".format(port, status, r))
    if r == 0:
        reachable_ports.append(port)

if not reachable_ports:
    print("\nNo SSH ports reachable. Trying with paramiko (may work despite errno issues)...")
    
    # Try paramiko with timeout
    users = ["user", "root", "ovnex", "ubuntu", "debian", "admin"]
    ports_to_try = [33237, 22, 34869, 2222]
    
    pkey = paramiko.Ed25519Key.from_private_key_file(SSH_KEY)
    
    for port in ports_to_try:
        for user in users[:3]:  # just try first 3
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            try:
                client.connect(FIRE_HOST, port=port, username=user, pkey=pkey, 
                              timeout=8, allow_agent=False, look_for_keys=False,
                              banner_timeout=10)
                print("SUCCESS: user={} port={}".format(user, port))
                stdin, stdout, stderr = client.exec_command("hostname")
                print("  hostname:", stdout.read().decode().strip())
                client.close()
                break
            except paramiko.AuthenticationException:
                print("  user={} port={}: AUTH_FAIL (port is open!)".format(user, port))
                reachable_ports.append(port)
                break
            except (paramiko.ssh_exception.NoValidConnectionsError, 
                    paramiko.ssh_exception.SSHException,
                    OSError, ConnectionRefusedError) as e:
                print("  user={} port={}: {}".format(user, port, type(e).__name__))
                break
            finally:
                try:
                    client.close()
                except:
                    pass
else:
    print("Reachable ports:", reachable_ports)
    pkey = paramiko.Ed25519Key.from_private_key_file(SSH_KEY)
    for port in reachable_ports:
        for user in ["user", "root", "ovnex", "ubuntu", "debian"]:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            try:
                client.connect(FIRE_HOST, port=port, username=user, pkey=pkey,
                              timeout=10, allow_agent=False, look_for_keys=False)
                print("SUCCESS: user={} port={}".format(user, port))
                stdin, stdout, stderr = client.exec_command("hostname && docker ps")
                print(stdout.read().decode())
                client.close()
            except paramiko.AuthenticationException:
                print("  user={} port={}: AUTH_FAIL".format(user, port))
            except Exception as e:
                print("  user={} port={}: {}".format(user, port, type(e).__name__))
            finally:
                try:
                    client.close()
                except:
                    pass
