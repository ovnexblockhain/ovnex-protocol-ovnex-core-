#!/usr/bin/env python3
"""
Extract v1.2.2 binaries on Azure, replace old ones, restart services.
Chain data is NOT touched.
"""
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

def run(ssh, cmd, timeout=60):
    print(f"$ {cmd[:100]}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout, get_pty=False)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  OUT: {out[:300]}")
    if err and "warning" not in err.lower(): print(f"  ERR: {err[:200]}")
    return out

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Connected.")

# 1. Extract tarball
print("\n--- Extracting tarball ---")
run(ssh, "mkdir -p /home/azureuser/v122_extract && tar -xzf /home/azureuser/ovnex-v122.tar.gz -C /home/azureuser/v122_extract/", timeout=60)
run(ssh, "find /home/azureuser/v122_extract -name 'ovnexd' -o -name 'ovnex-wallet-rpc' -o -name 'ovnex-wallet-cli' 2>/dev/null")

# 2. Find binary directory
out = run(ssh, "find /home/azureuser/v122_extract -name 'ovnexd' | head -1")
if not out:
    # Maybe it extracted to a different structure
    run(ssh, "ls /home/azureuser/v122_extract/")
    run(ssh, "find /home/azureuser/v122_extract -type f | head -20")
    print("ERROR: ovnexd not found in extract. Checking structure...")
    out = run(ssh, "find /home/azureuser/v122_extract -type f -name '*.sh' -o -name 'ovnexd' | head -10")

print(f"\nFound ovnexd at: {out}")

# 3. Stop services
print("\n--- Stopping services ---")
run(ssh, "sudo systemctl stop ovnex-node1 ovnex-node2 ovnex-stratum-pool ovnex-telemetry 2>/dev/null || true")
time.sleep(4)

# 4. Backup old binaries
print("\n--- Backing up old binaries ---")
run(ssh, "mkdir -p /home/azureuser/ovnex/bin_bak_v121")
run(ssh, "cp /home/azureuser/ovnex/bin/ovnexd /home/azureuser/ovnex/bin_bak_v121/ 2>/dev/null || true")
run(ssh, "cp /home/azureuser/ovnex/bin/ovnex-wallet-cli /home/azureuser/ovnex/bin_bak_v121/ 2>/dev/null || true")
run(ssh, "cp /home/azureuser/ovnex/bin/ovnex-wallet-rpc /home/azureuser/ovnex/bin_bak_v121/ 2>/dev/null || true")

# 5. Install new binaries - try multiple extraction structures
install_cmd = """
set -e
EXTRACT_DIR=/home/azureuser/v122_extract
BIN_DIR=/home/azureuser/ovnex/bin

# Find ovnexd
OVNEXD=$(find $EXTRACT_DIR -name 'ovnexd' -type f | head -1)
if [ -z "$OVNEXD" ]; then
    echo "ERROR: ovnexd not found"
    exit 1
fi
SRC_DIR=$(dirname $OVNEXD)
echo "Source dir: $SRC_DIR"

# Copy binaries
cp "$SRC_DIR/ovnexd" "$BIN_DIR/ovnexd"
[ -f "$SRC_DIR/ovnex-wallet-cli" ] && cp "$SRC_DIR/ovnex-wallet-cli" "$BIN_DIR/ovnex-wallet-cli"
[ -f "$SRC_DIR/ovnex-wallet-rpc" ] && cp "$SRC_DIR/ovnex-wallet-rpc" "$BIN_DIR/ovnex-wallet-rpc"

# Copy libs if present
[ -d "$SRC_DIR/../lib" ] && cp "$SRC_DIR/../lib/"*.so* /home/azureuser/ovnex/lib/ 2>/dev/null || true
[ -d "$SRC_DIR/lib" ] && cp "$SRC_DIR/lib/"*.so* /home/azureuser/ovnex/lib/ 2>/dev/null || true

chmod +x "$BIN_DIR/ovnexd" "$BIN_DIR/ovnex-wallet-cli" "$BIN_DIR/ovnex-wallet-rpc" 2>/dev/null || true
echo "Binaries installed OK"
ls -lh "$BIN_DIR/"
"""
print("\n--- Installing new binaries ---")
run(ssh, install_cmd, timeout=30)

# 6. Verify version
print("\n--- Version check ---")
run(ssh, "/home/azureuser/ovnex/bin/ovnexd --version 2>&1 || LD_LIBRARY_PATH=/home/azureuser/ovnex/lib /home/azureuser/ovnex/bin/ovnexd --version 2>&1 || echo 'version check needs daemon run'")

# 7. Restart services
print("\n--- Restarting services ---")
run(ssh, "sudo systemctl start ovnex-node1")
time.sleep(8)
run(ssh, "sudo systemctl start ovnex-node2 ovnex-stratum-pool ovnex-telemetry")
time.sleep(5)

# 8. Check services
print("\n--- Service status ---")
run(ssh, "sudo systemctl is-active ovnex-node1 ovnex-node2 ovnex-stratum-pool ovnex-telemetry")

# 9. Check height (chain should resume from where it left off)
time.sleep(5)
print("\n--- Chain height ---")
run(ssh, "curl -s http://127.0.0.1:28081/get_height")

# 10. Cleanup
run(ssh, "rm -rf /home/azureuser/v122_extract /home/azureuser/ovnex-v122.tar.gz")
print("\n=== v1.2.2 kurulumu tamamlandi ===")
ssh.close()
