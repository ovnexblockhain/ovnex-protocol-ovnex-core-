import paramiko

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(r"C:\Ovnex_Blockhain\ovnex_key.pem")
c.connect("172.174.131.15", 22, "azureuser", pkey=pkey, timeout=15)

def run(cmd, t=15):
    _, so, se = c.exec_command(cmd, timeout=t, get_pty=False)
    return so.read().decode("utf-8","replace").strip(), se.read().decode("utf-8","replace").strip()

# Full log - baslatma kismi
out,_ = run("cat ~/ovnex/logs/node1.log 2>/dev/null | head -60")
print("=== NODE1 LOG (ilk 60 satir) ===")
print(out)

# Hata kismi
out2,_ = run("grep -i 'error\\|exception\\|fail\\|crash\\|core\\|CRITICAL' ~/ovnex/logs/node1.log 2>/dev/null | head -20")
print("\n=== HATALAR ===")
print(out2)

# Systemd journal
out3,_ = run("sudo journalctl -u ovnex-node1 -n 30 --no-pager 2>/dev/null || journalctl -u ovnex-node1 -n 20 --no-pager 2>/dev/null | tail -20", t=10)
print("\n=== SYSTEMD JOURNAL ===")
print(out3[:600])

# Daha kisa calistirma testi
out4, err4 = run(
    "timeout 5 ~/ovnex/bin/ovnexd "
    "--data-dir /tmp/ovnex_test "
    "--rpc-bind-ip 127.0.0.1 "
    "--rpc-bind-port 29081 "
    "--p2p-bind-port 29080 "
    "--non-interactive "
    "2>&1 | head -20", t=15)
print("\n=== KISA TEST ===")
print((out4 or err4)[:600])

c.close()
