#!/usr/bin/env python3
"""
OVNEX v1.2.2 Azure Deploy Script
- Uploads the new binary tarball
- Stops services, replaces binaries, restarts services
- Does NOT delete chain data
"""
import paramiko
import os
import sys
import time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
LOCAL_TAR  = r"C:\Ovnex_Blockhain\mainnet-launcher\ovnex-linux-x64-v1.2.2.tar.gz"
REMOTE_TAR = "/home/azureuser/ovnex-linux-x64-v1.2.2.tar.gz"

def run(ssh, cmd, timeout=120):
    print(f"  $ {cmd}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"    OUT: {out}")
    if err: print(f"    ERR: {err}")
    return out, err

def main():
    print("=== OVNEX v1.2.2 Azure Deploy ===")
    
    # Connect
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
    print(f"Bağlanıyor: {AZURE_USER}@{AZURE_HOST}...")
    ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=30)
    print("  Bağlantı kuruldu.")

    # Upload binary
    print(f"\nBinary yükleniyor ({os.path.getsize(LOCAL_TAR)//1024//1024} MB)...")
    sftp = ssh.open_sftp()
    sftp.put(LOCAL_TAR, REMOTE_TAR)
    sftp.close()
    print("  Yükleme tamamlandı.")

    # Verify upload
    out, _ = run(ssh, f"ls -lh {REMOTE_TAR}")

    # Stop services (keep chain data intact)
    print("\nServisler durduruluyor...")
    run(ssh, "sudo systemctl stop ovnex-node1 ovnex-node2 ovnex-stratum-pool ovnex-telemetry")
    time.sleep(3)
    run(ssh, "sudo systemctl status ovnex-node1 --no-pager -l | grep Active || true")

    # Backup old binaries
    print("\nEski binary'ler yedekleniyor...")
    run(ssh, "mkdir -p /home/azureuser/ovnex/bin_backup_v121 && cp /home/azureuser/ovnex/bin/ovnexd /home/azureuser/ovnex/bin_backup_v121/ 2>/dev/null || true")
    run(ssh, "cp /home/azureuser/ovnex/bin/ovnex-wallet-cli /home/azureuser/ovnex/bin_backup_v121/ 2>/dev/null || true")
    run(ssh, "cp /home/azureuser/ovnex/bin/ovnex-wallet-rpc /home/azureuser/ovnex/bin_backup_v121/ 2>/dev/null || true")

    # Extract new binaries
    print("\nYeni binary'ler çıkartılıyor...")
    run(ssh, f"tar -xzf {REMOTE_TAR} -C /home/azureuser/", timeout=60)
    
    # Find and move extracted files
    out, _ = run(ssh, "find /home/azureuser -maxdepth 2 -name 'ovnexd' -newer /home/azureuser/ovnex/bin_backup_v121/ovnexd 2>/dev/null | head -5")
    
    # Try common extraction paths
    run(ssh, """
extracted=$(find /home/azureuser -maxdepth 3 -name 'ovnexd' | grep -v backup | grep -v 'bin/ovnexd$' | head -1)
if [ -n "$extracted" ]; then
    extdir=$(dirname $extracted)
    echo "Extracted to: $extdir"
    cp $extdir/ovnexd /home/azureuser/ovnex/bin/ovnexd
    cp $extdir/ovnex-wallet-cli /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>/dev/null || true
    cp $extdir/ovnex-wallet-rpc /home/azureuser/ovnex/bin/ovnex-wallet-rpc 2>/dev/null || true
    chmod +x /home/azureuser/ovnex/bin/ovnexd /home/azureuser/ovnex/bin/ovnex-wallet-cli /home/azureuser/ovnex/bin/ovnex-wallet-rpc
    echo "Binaries replaced OK"
else
    echo "HATA: extracted binary bulunamadi - manuel kontrol gerekli"
    find /home/azureuser -maxdepth 3 -name 'ovnexd' 2>/dev/null
fi
""")

    # Verify new binary version
    print("\nBinary versiyon kontrolü...")
    run(ssh, "LD_LIBRARY_PATH=/home/azureuser/ovnex/lib /home/azureuser/ovnex/bin/ovnexd --version 2>/dev/null || /home/azureuser/ovnex/bin/ovnexd --version")

    # Restart services
    print("\nServisler yeniden başlatılıyor...")
    run(ssh, "sudo systemctl start ovnex-node1")
    time.sleep(5)
    run(ssh, "sudo systemctl start ovnex-node2 ovnex-stratum-pool ovnex-telemetry")
    time.sleep(8)

    # Check services
    print("\nServis durumları:")
    run(ssh, "sudo systemctl is-active ovnex-node1 ovnex-node2 ovnex-stratum-pool ovnex-telemetry")

    # Check block height
    print("\nZincir yüksekliği:")
    run(ssh, "curl -s http://127.0.0.1:28081/get_height 2>/dev/null || echo 'RPC henüz hazır değil'")

    # Clean up tarball
    run(ssh, f"rm -f {REMOTE_TAR}")

    print("\n=== GÖREV 2 ADIM 1 TAMAMLANDI ===")
    print("v1.2.2 binary Azure'a yüklendi, zincir verisi korundu.")
    
    ssh.close()

if __name__ == "__main__":
    main()
