#!/usr/bin/env python3
"""
Copy lib files from Azure to local, then upload to Instabox
Or better: create a tar of libs on Azure and direct download on Instabox
"""
import paramiko, subprocess, time, os

AZURE_HOST    = "172.174.131.15"
AZURE_USER    = "azureuser"
KEY_PATH      = r"C:\Ovnex_Blockhain\ovnex_key.pem"
INSTABOX_HOST = "ssh.instabox.sh"
INSTABOX_PORT = 2222
INSTABOX_USER = "ibssh_a3p3s6vtdb6o2appjkjju2la4y"

# Step 1: Create libs tarball on Azure and expose via HTTP (use ovnex.io API)
print("=== Azure'dan lib paketini Instabox'a indirme ===")

# Connect to Azure
azure_ssh = paramiko.SSHClient()
azure_ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
azure_ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Azure'a bağlandı.")

def azure_run(cmd, timeout=30):
    stdin, stdout, stderr = azure_ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  Azure: {out[:300]}")
    if err and len(err) < 200: print(f"  Azure ERR: {err[:150]}")
    return out

# Create libs package on Azure
print("\n1. Azure'da lib paketi oluşturuluyor...")
azure_run("ls /home/azureuser/ovnex/lib/ | head -20")
azure_run("""
cd /home/azureuser/ovnex
tar czf /tmp/ovnex-libs.tar.gz lib/
ls -lh /tmp/ovnex-libs.tar.gz
""", timeout=30)

# Check if Hostinger SSH works for quick upload
# Or use Azure's web server: upload libs to ovnex.io/api/
# For now, let's try to download libs directly on Instabox from Hostinger

# First, upload libs from Azure to Hostinger
print("\n2. Lib paketi Hostinger'a yükleniyor...")
import json
with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    secrets = json.load(f)

# Upload via paramiko from Azure
upload_to_hostinger = f"""
sshpass -p '{secrets["ssh_pass"]}' scp -P {secrets["ssh_port"]} -o StrictHostKeyChecking=no /tmp/ovnex-libs.tar.gz {secrets["ssh_user"]}@{secrets["ssh_host"]}:{secrets["web_path"]}/api/ovnex-libs-instabox.tar.gz 2>&1 | head -5 || echo "sshpass not available"
"""
out = azure_run(upload_to_hostinger, timeout=60)

# Fallback: use curl to upload to Hostinger or use a simpler approach
# Let's download libs locally and then SCP to Instabox
print("\n3. Lib paketi yerel indiriliyor...")
sftp_azure = azure_ssh.open_sftp()
sftp_azure.get("/tmp/ovnex-libs.tar.gz", r"C:\Ovnex_Blockhain\ovnex-libs.tar.gz")
sftp_azure.close()
size = os.path.getsize(r"C:\Ovnex_Blockhain\ovnex-libs.tar.gz")
print(f"İndirildi: {size//1024} KB")

azure_run("rm -f /tmp/ovnex-libs.tar.gz")
azure_ssh.close()

print("\n4. Lib paketi Instabox'a yükleniyor...")
result = subprocess.run([
    "scp", "-P", "2222",
    "-o", "StrictHostKeyChecking=no",
    "-o", "BatchMode=yes",
    r"C:\Ovnex_Blockhain\ovnex-libs.tar.gz",
    f"{INSTABOX_USER}@{INSTABOX_HOST}:/tmp/ovnex-libs.tar.gz"
], capture_output=True, text=True, timeout=120)
print(f"SCP result: {result.returncode}")
if result.stderr: print(f"SCP stderr: {result.stderr[:200]}")

print("\n5. Instabox'ta liblar kurulum + daemon başlatma...")
install_script = """
mkdir -p ~/ovnex/lib
cd /tmp
tar -xzf ovnex-libs.tar.gz
cp lib/*.so* ~/ovnex/lib/ 2>/dev/null || cp -r lib/* ~/ovnex/lib/
echo "Libs count: $(ls ~/ovnex/lib/ | wc -l)"

# Also install system packages
export DEBIAN_FRONTEND=noninteractive
sudo apt-get install -y libzmq5 libsodium23 libunbound8 libhidapi-libusb0 2>/dev/null | tail -3 || true

# Check ldd now
export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
ldd ~/ovnex/bin/ovnexd 2>&1 | grep "not found" || echo "All libs OK"

# Kill old daemon
pkill -f "ovnex/bin/ovnexd" 2>/dev/null || true
sleep 2

# Start daemon
mkdir -p ~/ovnex/node1 ~/ovnex/logs
export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
nohup ~/ovnex/bin/ovnexd \\
  --data-dir ~/ovnex/node1 \\
  --log-file ~/ovnex/logs/node1.log \\
  --log-level 1 \\
  --rpc-bind-ip 127.0.0.1 \\
  --rpc-bind-port 28081 \\
  --p2p-bind-port 28080 \\
  --add-exclusive-node 172.174.131.15:28080 \\
  --no-igd \\
  --out-peers 2 \\
  --in-peers 0 \\
  > ~/ovnex/logs/node1.stdout 2>&1 &
echo "Daemon PID: $!"
sleep 20
pgrep -f "ovnex/bin/ovnexd" && echo "RUNNING" || echo "STOPPED"
curl -s http://127.0.0.1:28081/get_height 2>/dev/null || echo "RPC not ready yet"
"""

result = subprocess.run([
    "ssh", "-p", "2222",
    "-o", "StrictHostKeyChecking=no",
    "-o", "BatchMode=yes",
    "-o", "ConnectTimeout=20",
    f"{INSTABOX_USER}@{INSTABOX_HOST}",
    f"bash -c '{install_script.replace(chr(39), chr(39)+chr(92)+chr(39)+chr(39))}'"
], capture_output=True, text=True, timeout=120)

# Since the script has quotes, write it to a file and execute it
with open(r"C:\Ovnex_Blockhain\instabox_install_libs.sh", "w", newline="\n") as f:
    f.write(install_script)

result = subprocess.run([
    "scp", "-P", "2222",
    "-o", "StrictHostKeyChecking=no",
    "-o", "BatchMode=yes",
    r"C:\Ovnex_Blockhain\instabox_install_libs.sh",
    f"{INSTABOX_USER}@{INSTABOX_HOST}:/tmp/install_libs.sh"
], capture_output=True, text=True, timeout=30)
print(f"SCP script: {result.returncode}")

result = subprocess.run([
    "ssh", "-p", "2222",
    "-o", "StrictHostKeyChecking=no",
    "-o", "BatchMode=yes",
    "-o", "ConnectTimeout=30",
    f"{INSTABOX_USER}@{INSTABOX_HOST}",
    "bash /tmp/install_libs.sh 2>&1"
], capture_output=True, text=True, timeout=120)
print(result.stdout[:2000])
if result.stderr: print("STDERR:", result.stderr[:300])
print(f"Exit: {result.returncode}")
