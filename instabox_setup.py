#!/usr/bin/env python3
"""
Instabox test node setup:
1. Test SSH connection
2. Download v1.2.2 binary
3. Start ovnexd syncing from Azure
4. Create test wallet
5. Report address
"""
import paramiko, time, os

INSTABOX_HOST = "ssh.instabox.sh"
INSTABOX_PORT = 2222
INSTABOX_USER = "ibssh_a3p3s6vtdb6o2appjkjju2la4y"
AZURE_HOST    = "172.174.131.15"
BINARY_URL    = "https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.2.2/ovnex-linux-x64-v1.2.2.tar.gz"

def run(ssh, cmd, timeout=60):
    print(f"$ {cmd[:100]}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  OUT: {out[:400]}")
    if err and "warning" not in err.lower() and len(err) < 300:
        print(f"  ERR: {err[:200]}")
    return out, err

print("=== Instabox SSH bağlantısı test ediliyor ===")
ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
try:
    ssh.connect(INSTABOX_HOST, port=INSTABOX_PORT, username=INSTABOX_USER, timeout=30)
    print("BAĞLANDI!")
except Exception as e:
    print(f"BAĞLANTI HATASI: {e}")
    exit(1)

# System info
print("\n--- Sistem bilgisi ---")
run(ssh, "uname -a")
run(ssh, "free -h")
run(ssh, "df -h / | tail -1")

# Check if ovnexd already installed
out, _ = run(ssh, "which ovnexd 2>/dev/null || ls ~/ovnex/bin/ovnexd 2>/dev/null || echo 'NOT INSTALLED'")
already_installed = "NOT INSTALLED" not in out

if not already_installed:
    print("\n--- Binary indiriliyor ---")
    # Try wget first, then curl
    run(ssh, f"wget -q --show-progress '{BINARY_URL}' -O /tmp/ovnex-v122.tar.gz 2>&1 || curl -L '{BINARY_URL}' -o /tmp/ovnex-v122.tar.gz", timeout=180)
    run(ssh, "ls -lh /tmp/ovnex-v122.tar.gz 2>/dev/null || echo 'Download failed'")

    print("\n--- Binary kuruluyor ---")
    install = """
mkdir -p ~/ovnex/bin ~/ovnex/node1 ~/ovnex/logs ~/ovnex/wallet
cd /tmp
tar -xzf ovnex-v122.tar.gz 2>/dev/null
BINDIR=$(find /tmp -maxdepth 3 -name 'ovnexd' | head -1 | xargs dirname)
echo "BIN DIR: $BINDIR"
if [ -n "$BINDIR" ]; then
    cp $BINDIR/ovnexd ~/ovnex/bin/
    cp $BINDIR/ovnex-wallet-cli ~/ovnex/bin/ 2>/dev/null || true
    cp $BINDIR/ovnex-wallet-rpc ~/ovnex/bin/ 2>/dev/null || true
    chmod +x ~/ovnex/bin/ovnexd ~/ovnex/bin/ovnex-wallet-cli 2>/dev/null || true
    echo "OK: Installed"
else
    echo "ERROR: ovnexd not found in tarball"
    ls /tmp/
fi
    """
    run(ssh, install, timeout=60)
    
    # Check libs
    run(ssh, "ldd ~/ovnex/bin/ovnexd 2>&1 | grep 'not found' | head -5")
    
    # Install missing libs if any
    # Try apt or find alternatives
    out, _ = run(ssh, "ldd ~/ovnex/bin/ovnexd 2>&1 | grep 'not found'")
    if "protobuf" in out.lower():
        print("libprotobuf eksik - kurulmaya çalışılıyor...")
        run(ssh, "sudo apt-get install -y libprotobuf23 2>/dev/null || sudo apt-get install -y libprotobuf-dev 2>/dev/null || true", timeout=60)
else:
    print("ovnexd zaten kurulu.")
    run(ssh, "~/ovnex/bin/ovnexd --version 2>/dev/null || echo 'version check needed'")

# Check if daemon is already running
out, _ = run(ssh, "pgrep -f ovnexd | head -1 || echo 'NOT RUNNING'")
daemon_running = "NOT RUNNING" not in out

if not daemon_running:
    print("\n--- ovnexd başlatılıyor (Azure'a bağlanarak sync) ---")
    start_daemon = f"""
mkdir -p ~/ovnex/node1 ~/ovnex/logs
nohup ~/ovnex/bin/ovnexd \
  --data-dir ~/ovnex/node1 \
  --log-file ~/ovnex/logs/node1.log \
  --log-level 1 \
  --rpc-bind-ip 127.0.0.1 \
  --rpc-bind-port 28081 \
  --p2p-bind-port 28080 \
  --add-exclusive-node {AZURE_HOST}:28080 \
  --no-igd \
  --out-peers 1 \
  --in-peers 0 \
  > ~/ovnex/logs/node1.stdout 2>&1 &
echo "Daemon PID: $!"
"""
    run(ssh, start_daemon)
    print("Daemon başlatıldı, 15 saniye bekleniyor...")
    time.sleep(15)
else:
    print(f"Daemon zaten çalışıyor: {out}")

# Check daemon
print("\n--- Daemon durumu ---")
run(ssh, "pgrep -f ovnexd | head -3 || echo 'NOT RUNNING'")
run(ssh, "tail -10 ~/ovnex/logs/node1.log 2>/dev/null || tail -10 ~/ovnex/logs/node1.stdout 2>/dev/null || echo 'No log yet'")

# Check height
time.sleep(5)
run(ssh, "curl -s http://127.0.0.1:28081/get_height 2>/dev/null || echo 'RPC not ready'")

print("\n=== Instabox setup tamamlandi ===")
print("Sonraki adım: test cüzdanı oluştur + sync bekle + transfer yap")
ssh.close()
